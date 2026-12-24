"""Estimate a bare-metal body's response from its surface mesh.

Each triangle returns its physical-optics field, integrated exactly over the
triangle, where the radar sees it. Every sharp outer edge adds the part of edge
diffraction that physical optics leaves out (Ufimtsev's fringe field of the
wedge). One bounce is counted: corners, ducts and inlets return more than this
says, and waves that creep along or around the body are left out. See "Body
estimate from a mesh" in NUMERICAL_METHODS.md.

The result is an ordinary radar-frame body file, marked as an estimate.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import tempfile

import numpy as np

from ghost_backend.assembly.line_expansion import C0, _pol_unit_vectors
from ghost_backend.geometry.frames import UNIT_SCALE, to_axis_frame

SCHEMA = "ghost.assembly.mesh-estimate.v1"
# One of the keys every GRIM writer keeps, so the assembled vehicle carries it too.
RECORD_KEY = "component_provenance_json"

# Neighbors that turn by more than this meet in an edge; less is a curved skin.
SHARP_EDGE_DEG = 30.0
# Pieces the skin is cut into where another part of the body may hide it, per
# body size, and how many of them are traced.
_PIECES_ACROSS = 80
_MAX_PIECES = 120_000
_MAX_TRACED = 20_000
_LOOKS_PER_TASK = 8


def _welded(triangles, extent):
    """Vertex number of every corner, with vertices closer than 1e-6 extents joined."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree

    points, corner = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    pairs = cKDTree(points).query_pairs(1e-6 * extent, output_type="ndarray")
    if len(pairs):
        links = coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(points),) * 2)
        corner = connected_components(links, directed=False)[1][corner.ravel()]
    return corner.reshape(-1, 3)


def _neighbors(corner):
    """Triangle sides that meet in pairs, and those that meet nothing.

    A side is numbered 3 * triangle + its first corner.
    """
    begin, end = corner.ravel(), corner[:, [1, 2, 0]].ravel()
    low, high = np.minimum(begin, end), np.maximum(begin, end)
    order = np.lexsort((high, low))
    start = np.flatnonzero(np.diff(low[order], prepend=-1) | np.diff(high[order], prepend=-1))
    count = np.diff(start, append=len(order))
    pair = start[count == 2]
    first, second = order[pair], order[pair + 1]
    return first, second, begin[first] != begin[second], order[start[count == 1]]


def _facing_alike(corner):
    """Which triangles to turn so that neighbors face the same side, and the part of each."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    count = len(corner)
    first, second, alike, _open = _neighbors(corner)
    first, second = first // 3, second // 3
    # Every triangle stands here twice, as drawn and turned (+ count).
    turned = np.where(alike, 0, count)
    rows = np.concatenate([first, first + count])
    columns = np.concatenate([second + turned, second + count - turned])
    label = connected_components(
        coo_matrix((np.ones(len(rows)), (rows, columns)), shape=(2 * count,) * 2),
        directed=False)[1]
    drawn, other = label[:count], label[count:]
    if np.any(drawn == other):
        raise ValueError("The outside of the mesh is unclear: following the skin around leads "
                         "to its inside. Repair the mesh, or export it again as a solid.")
    part = np.unique(np.minimum(drawn, other), return_inverse=True)[1].ravel()
    turn = drawn > other
    # Keep the way most triangles of a part are drawn.
    most = np.bincount(part, np.where(turn, 1.0, -1.0)) > 0.0
    return turn ^ most[part], part


class MeshShape:
    """Outward triangles, sharp outer edges and what may hide them, in meters."""

    def __init__(self, triangles, *, flip_normals=False):
        triangles = np.asarray(triangles, float)
        if triangles.ndim != 3 or triangles.shape[1:] != (3, 3) or not len(triangles):
            raise ValueError("The mesh holds no triangles.")
        if not np.all(np.isfinite(triangles)):
            raise ValueError("The mesh holds coordinates that are not numbers.")
        self.extent = float(np.ptp(triangles.reshape(-1, 3), axis=0).max())
        if self.extent <= 0.0:
            raise ValueError("The mesh has no size.")
        corner = _welded(triangles, self.extent)
        keep = ((corner[:, 0] != corner[:, 1]) & (corner[:, 1] != corner[:, 2])
                & (corner[:, 2] != corner[:, 0]))
        single = np.zeros(len(triangles), bool)
        single[np.unique(np.sort(corner, axis=1), axis=0, return_index=True)[1]] = True
        keep &= single
        if not keep.any():
            raise ValueError("The mesh holds no triangles.")
        triangles, corner = triangles[keep], corner[keep]

        def turned(which):
            triangles[which] = triangles[which][:, ::-1]
            corner[which] = corner[which][:, ::-1]

        turn, part = _facing_alike(corner)
        turned(turn ^ bool(flip_normals))
        spread = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        size = np.linalg.norm(spread, axis=1)
        weight = np.bincount(part, size)
        center = np.stack([np.bincount(part, size * triangles.mean(axis=1)[:, axis]) / weight
                           for axis in range(3)], axis=1)
        volume = np.bincount(part, np.einsum(
            "ij,ij->i", triangles[:, 0] - center[part], spread)) / 6.0
        rest = np.linalg.norm([np.bincount(part, spread[:, axis]) for axis in range(3)], axis=0)
        loose = rest > 1e-6 * weight
        first, second, _alike, alone = _neighbors(corner)
        loose[part[alone // 3]] = True
        # A closed part says itself which side is out. An open one is only reported.
        turned(((volume < 0.0) & ~loose)[part])
        self.part_count, self.open_part_count = len(loose), int(loose.sum())
        self.inward_open_parts = int(np.count_nonzero(
            loose & (volume < -0.01 * (0.5 * weight) ** 1.5)))
        self.triangles = triangles
        self.area_normals = 0.5 * np.cross(
            triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        self.area = np.linalg.norm(self.area_normals, axis=1)
        self.normals = self.area_normals / np.maximum(self.area, 1e-300)[:, None]

        # Turn of the skin across every shared side, and whether it bulges out there.
        first, second, _alike, _alone = _neighbors(corner)
        face, other = first // 3, second // 3
        head, tail = triangles[face, first % 3], triangles[face, (first % 3 + 1) % 3]
        length = np.linalg.norm(tail - head, axis=1)
        third = triangles[other, (second % 3 + 2) % 3]
        turn = np.arccos(np.clip(np.einsum(
            "ij,ij->i", self.normals[face], self.normals[other]), -1.0, 1.0))
        inner = np.einsum("ij,ij->i", third - head, self.normals[face]) > 0.0
        sharp = turn > math.radians(SHARP_EDGE_DEG)
        self.inner_corner_length = float(length[sharp & inner].sum())
        # How far flat facets stray from the curved skin they stand for.
        self.sag = np.zeros(len(triangles))
        smooth = ~sharp
        for side in (face, other):
            np.maximum.at(self.sag, side[smooth],
                          (2.0 * self.area[side] / length * turn / 8.0)[smooth])
        outer = sharp & ~inner
        self.edges = np.stack([head[outer], tail[outer]], axis=1)
        self.edge_faces = np.stack([face[outer], other[outer]], axis=1)
        self.edge_angle = math.pi + turn[outer]             # outside the wedge

        # A triangle with the whole body behind its plane is never hidden.
        corners = triangles.reshape(-1, 3)
        try:
            from scipy.spatial import ConvexHull, QhullError
            corners = corners[ConvexHull(corners).vertices]
        except QhullError:
            corners = np.unique(corners, axis=0)
        ahead = np.concatenate([
            (self.normals[at:at + 2048] @ corners.T).max(axis=1)
            for at in range(0, len(triangles), 2048)])
        self.free = ahead <= np.einsum(
            "ij,ij->i", self.normals, triangles[:, 0]) + 1e-5 * self.extent

    def coarse_above_ghz(self, share=0.05):
        """Frequency above which the facets of ``share`` of the skin are too flat."""
        order = np.argsort(self.sag)[::-1]
        reached = np.searchsorted(np.cumsum(self.area[order]), share * self.area.sum())
        sag = float(self.sag[order[min(reached, len(order) - 1)]])
        return math.inf if sag <= 0.0 else C0 / (16.0 * sag) / 1e9


def _split(triangles, owner, longest):
    """Halve triangles across their longest side until none is longer than ``longest``."""
    done, owners = [triangles[:0]], [owner[:0]]
    while len(triangles):
        sides = np.linalg.norm(triangles - triangles[:, [1, 2, 0]], axis=2)
        side = sides.argmax(axis=1)
        big = sides.max(axis=1) > longest
        done.append(triangles[~big])
        owners.append(owner[~big])
        triangles, side, owner = triangles[big], side[big], owner[big]
        row = np.arange(len(triangles))
        a, b, c = (triangles[row, (side + step) % 3] for step in range(3))
        middle = 0.5 * (a + b)
        triangles = np.concatenate([np.stack([a, middle, c], 1), np.stack([middle, b, c], 1)])
        owner = np.concatenate([owner, owner])
    return np.concatenate(done), np.concatenate(owners)


def _phase_integral(p0, p1, p2):
    """Mean of exp(j*phase) over triangles whose corners have these phases."""
    x, y = p1 - p0, p2 - p0
    # Start from the corner that puts the largest difference in the divisor.
    size = np.stack([np.abs(y), np.abs(x - y), np.abs(x)])
    choice = size.argmax(axis=0)
    base = np.choose(choice, (p0, p1, p1))
    x = np.choose(choice, (x, p0 - p1, p2 - p1))
    y = np.choose(choice, (y, p2 - p1, p0 - p1))

    def ramp(z):
        return np.exp(0.5j * z) * np.sinc(z / (2.0 * math.pi))

    small = np.abs(y) < 1e-3
    safe = np.where(small, 1.0, y)
    exact = (np.exp(1j * y) * ramp(x - y) - ramp(x)) / (1j * safe)
    series = 0.5 + 1j * (x + y) / 6.0 - (x * x + x * y + y * y) / 24.0
    return 2.0 * np.exp(1j * base) * np.where(small, series, exact)


def _fringe(angle, look):
    """Fringe coefficients (field along, field across the edge) of a metal wedge.

    ``angle`` is the open angle outside the wedge and ``look`` the angle of the
    look from the first face, both across the edge. Backscatter only.
    """
    n = angle / math.pi
    pole = (np.abs(look - 0.5 * math.pi) < 1e-5) | (np.abs(angle - look - 0.5 * math.pi) < 1e-5)
    look = np.where(pole, look + 2e-5, look)
    scale = np.sin(math.pi / n) / n
    direct = scale / (np.cos(math.pi / n) - 1.0)
    mirrored = scale / (np.cos(math.pi / n) - np.cos(2.0 * look / n))
    # What physical optics already holds, from each face that is lit.
    optics = (np.where(look < math.pi, -0.5 * np.tan(look), 0.0)
              + np.where(angle - look < math.pi, -0.5 * np.tan(angle - look), 0.0))
    return direct - mirrored + optics, direct + mirrored - optics


class MeshBody:
    """The estimate of one mesh over a fixed set of looks."""

    def __init__(self, shape, occluder=None):
        from ghost_backend.geometry.occlusion import Occluder

        self.shape = shape
        self._occluder = Occluder(shape.triangles) if occluder is None else occluder
        free = np.flatnonzero(shape.free)
        rest = np.flatnonzero(~shape.free)
        longest = max(shape.extent / _PIECES_ACROSS,
                      math.sqrt(4.0 * shape.area[rest].sum() / _MAX_PIECES))
        cut, owner = _split(shape.triangles[rest], rest, longest)
        self._corners = np.concatenate([shape.triangles[free], cut])
        owner = np.concatenate([free, owner])
        self._normals = 0.5 * np.cross(self._corners[:, 1] - self._corners[:, 0],
                                       self._corners[:, 2] - self._corners[:, 0])
        # Out by a hair, so that a piece is not hidden by its own triangle.
        self._lift = max(10.0 * self._occluder.bias, 1e-7 * shape.extent)
        middle = cut.mean(axis=1)
        self._group = np.concatenate([
            np.full(len(free), -1), self._grouped(middle, shape.normals[owner[len(free):]], longest)])
        self._traced = middle[self._chosen] + self._lift * shape.normals[
            owner[len(free):]][self._chosen]

        ends, faces = shape.edges, shape.edge_faces
        pieces = np.where(shape.free[faces].all(axis=1), 1, np.maximum(1, np.ceil(
            np.linalg.norm(ends[:, 1] - ends[:, 0], axis=1) / longest))).astype(int)
        edge = np.repeat(np.arange(len(ends)), pieces)
        step = np.arange(len(edge)) - np.repeat(np.cumsum(pieces) - pieces, pieces)
        side = (ends[:, 1] - ends[:, 0])[edge] / pieces[edge, None]
        self._edge_middle = ends[edge, 0] + (step + 0.5)[:, None] * side
        self._edge_length = np.linalg.norm(side, axis=1)
        self._edge_along = side / np.maximum(self._edge_length, 1e-300)[:, None]
        self._edge_up = shape.normals[faces[edge, 0]]
        # Into the first face, away from the edge.
        self._edge_in = np.cross(self._edge_up, self._edge_along)
        self._edge_angle = shape.edge_angle[edge]
        self._edge_free = shape.free[faces[edge]].all(axis=1)
        out = self._edge_up + shape.normals[faces[edge, 1]]
        out /= np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None]
        self._edge_seen_from = self._edge_middle + self._lift * out
        self._occluder.prepare_acceleration()

    def _grouped(self, middle, normals, size):
        """Which traced point speaks for each piece: itself, or a near one like it."""
        if len(middle) <= _MAX_TRACED:
            self._chosen = np.arange(len(middle))
            return self._chosen
        facing = np.argmax(np.concatenate([normals, -normals], axis=1), axis=1)
        while True:
            cell = np.floor((middle - middle.min(axis=0)) / size).astype(np.int64)
            keys = np.column_stack([cell, facing])
            _, self._chosen, group = np.unique(keys, axis=0, return_index=True, return_inverse=True)
            if len(self._chosen) <= _MAX_TRACED:
                return group.ravel()
            size *= 1.25

    def fields(self, directions, frequencies_ghz, *, cancel_check=None, report=None, workers=None):
        """Axis-frame (F_vv, F_hh, F_vh) as an array (look, frequency, 3)."""
        from ghost_backend.execution.options import fresh_cpu_budget

        looks = np.asarray(directions, float)
        k = 2.0 * math.pi * np.asarray(frequencies_ghz, float) * 1e9 / C0
        result = np.zeros((len(looks), len(k), 3), complex)
        vertical, horizontal = _pol_unit_vectors(looks)
        tasks = [slice(at, at + _LOOKS_PER_TASK) for at in range(0, len(looks), _LOOKS_PER_TASK)]

        def canceled():
            return cancel_check is not None and cancel_check()

        def run(part):
            if canceled():
                raise InterruptedError("Mesh estimate canceled; existing file kept.")
            result[part] = self._some(looks[part], k, vertical[part], horizontal[part], cancel_check)

        workers = fresh_cpu_budget(interactive=True) if workers is None else int(workers)
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = [pool.submit(run, part) for part in tasks]
            try:
                for done, future in enumerate(futures, 1):
                    future.result()
                    if report is not None:
                        report(done, len(futures))
            except BaseException:
                for future in futures:
                    future.cancel()
                raise
        return result

    def _some(self, looks, k, vertical, horizontal, cancel_check):
        count = len(looks)
        faced = looks @ self._normals.T
        lit = faced > 0.0
        hidden = self._group >= 0
        rows, columns = np.nonzero(lit[:, hidden])
        wanted = np.zeros((count, len(self._traced)), bool)
        wanted[rows, self._group[hidden][columns]] = True
        rows, columns = np.nonzero(wanted)
        wanted[rows, columns] = self._occluder._rays_clear(
            self._traced[columns], looks[rows], self._occluder.bias, cancel_check)
        lit[:, hidden] &= wanted[:, self._group[hidden]]

        # Angle of each look around each edge, from its first face.
        across = np.mod(np.arctan2(looks @ self._edge_up.T, looks @ self._edge_in.T), 2 * math.pi)
        across = np.where(across > 2 * math.pi - 1e-9, 0.0, across)
        reach = across <= self._edge_angle
        rows, columns = np.nonzero(reach & ~self._edge_free)
        reach[rows, columns] = self._occluder._rays_clear(
            self._edge_seen_from[columns], looks[rows], self._occluder.bias, cancel_check)

        field = np.zeros((count, len(k), 3), complex)
        for row, look in enumerate(looks):
            pieces = np.flatnonzero(lit[row])
            path = 2.0 * (self._corners[pieces] @ look)
            weight = faced[row, pieces]
            edges = np.flatnonzero(reach[row])
            along_v = self._edge_along[edges] @ vertical[row]
            along_h = self._edge_along[edges] @ horizontal[row]
            slant = self._edge_along[edges] @ look
            transverse = np.maximum(1.0 - slant * slant, 1e-9)
            electric, magnetic = _fringe(self._edge_angle[edges], across[row, edges])
            strength = np.stack([
                electric * along_v ** 2 - magnetic * along_h ** 2,
                electric * along_h ** 2 - magnetic * along_v ** 2,
                (electric + magnetic) * along_v * along_h,
            ]) * self._edge_length[edges] / transverse
            edge_path = 2.0 * (self._edge_middle[edges] @ look)
            for column, wavenumber in enumerate(k):
                skin = -1j * wavenumber / (2.0 * math.pi) * np.sum(
                    weight * _phase_integral(*(wavenumber * path.T)))
                field[row, column, :2] = skin
                phase = (np.exp(1j * wavenumber * edge_path)
                         * np.sinc(wavenumber * slant * self._edge_length[edges] / math.pi))
                field[row, column] += strength @ phase / (2.0 * math.pi)
        return field


def _shape_warnings(shape, frequencies_ghz):
    """What makes this mesh or band a poor match for the estimate."""
    low, high = float(np.min(frequencies_ghz)), float(np.max(frequencies_ghz))
    found = []
    across = shape.extent * low * 1e9 / C0
    if across < 5.0:
        found.append(
            f"The body is only {across:.2g} wavelengths long at {low:g} GHz. The estimate suits "
            "bodies of many wavelengths, and can be far off here.")
    limit = shape.coarse_above_ghz()
    if high > limit:
        found.append(
            f"The mesh is too coarse for {high:g} GHz: flat triangles stand for curved skin. It "
            f"is good to about {limit:.2g} GHz. Export it with a finer tolerance.")
    if shape.inward_open_parts:
        found.append(
            "The mesh has holes and its triangles seem to face inward, so the wrong side would "
            "return. Turn on Flip mesh normals, or use a closed mesh.")
    elif shape.open_part_count:
        found.append(
            "The mesh has holes. Only the outer side of its triangles returns anything, and the "
            "radar can see through the holes. A closed mesh is safer.")
    if shape.inner_corner_length > 0.0 or shape.part_count > 1:
        found.append(
            "The body has inner corners or separate parts, such as a wing against the fuselage. "
            "What bounces between them is not counted, so the real return is higher where the "
            "radar looks into such a corner.")
    return found


def check_estimate_grid(frequencies_ghz, azimuths_deg, elevations_deg):
    """The three axes as arrays; ValueError says what is wrong with them."""
    from ghost_backend.assembly.expand_wing_sections import _check_grid_size
    from ghost_backend.assembly.fields import validate_radar_grid

    frequencies = np.asarray(frequencies_ghz, float).ravel()
    if (not len(frequencies) or not np.all(np.isfinite(frequencies)) or frequencies.min() <= 0.0
            or np.any(np.diff(frequencies) <= 0.0)):
        raise ValueError("Enter frequencies above 0 GHz, from low to high.")
    azimuths, elevations = validate_radar_grid(azimuths_deg, elevations_deg)
    _check_grid_size(azimuths, elevations, frequencies)
    return frequencies, azimuths, elevations


def estimate_body_from_mesh(mesh, *, units, output_grim, frequencies_ghz, azimuths_deg,
                            elevations_deg, flip_normals=False, cancel_check=None,
                            progress_callback=None):
    """Write the estimated response of ``mesh`` as a body file, nose at azimuth 0.

    The mesh is in the CAD frame: +x right, +y nose, +z up. Returns the written
    path, the warnings and the shape's facts.
    """
    from ghost_backend.assembly.fields import (
        _record_metadata_advisory, assembly_response_physics_sha256, export_radar_grim,
        radar_frame_basis,
    )
    from ghost_backend.execution.provenance import sha256_file
    from ghost_backend.geometry.surface import read_surface_mesh
    from ghost_backend.io.grim import _save_grim_npz

    def report(done, message):
        if cancel_check is not None and cancel_check():
            raise InterruptedError("Mesh estimate canceled; existing file kept.")
        if progress_callback is not None:
            progress_callback(int(done), 100, message)

    source = Path(mesh)
    key = str(units).strip().lower()
    if key not in UNIT_SCALE:
        raise ValueError("Choose the units of the mesh.")
    frequencies, azimuths, elevations = check_estimate_grid(
        frequencies_ghz, azimuths_deg, elevations_deg)
    destination = str(output_grim)
    if not destination.lower().endswith(".grim"):
        destination += ".grim"
    destination = os.path.abspath(destination)

    report(0, "Reading the mesh")
    digest = sha256_file(str(source))
    shape = MeshShape(to_axis_frame(read_surface_mesh(str(source))) * UNIT_SCALE[key],
                      flip_normals=flip_normals)
    warnings = _shape_warnings(shape, frequencies)
    report(3, "Finding which parts can hide others")
    body = MeshBody(shape)
    directions, basis = radar_frame_basis(azimuths, elevations)
    field = body.fields(
        directions, frequencies, cancel_check=cancel_check,
        report=lambda done, total: report(5 + 90 * done / total, "Estimating the body"))
    scatter = np.empty(field.shape[:2] + (2, 2), complex)
    scatter[..., 0, 0], scatter[..., 1, 1] = field[..., 0], field[..., 1]
    scatter[..., 0, 1] = scatter[..., 1, 0] = field[..., 2]
    radar = np.einsum("nai,nfab,nbj->nfij", basis, scatter, basis)

    report(96, "Saving")
    handle, staged = tempfile.mkstemp(
        prefix=f".{os.path.basename(destination)}.tmp.", suffix=".grim",
        dir=os.path.dirname(destination))
    os.close(handle)
    try:
        _saved, payload = export_radar_grim(
            staged, bor_result=None, placements=[], frequencies_ghz=frequencies,
            azimuths_deg=azimuths, elevations_deg=elevations, source_path=source.name,
            history=f"estimate from the mesh {source.name}: one bounce, bare metal",
            cancel_check=cancel_check, _return_payload=True, _save=False)
        amplitude = payload.pop("_amp")
        grid = amplitude.shape[:3]
        for channel, (row, column) in enumerate(((0, 0), (1, 1), (0, 1))):
            amplitude[..., channel] = radar[:, :, row, column].reshape(grid)
        payload["rcs_amp_real"], payload["rcs_amp_imag"] = amplitude.real, amplitude.imag
        payload["rcs_power"] = (4.0 * math.pi * np.abs(amplitude) ** 2).astype(np.float32)
        payload["rcs_phase"] = np.angle(amplitude).astype(np.float32)
        _record_metadata_advisory(payload, (
            f"The body response is an estimate from the mesh {source.name}, not a solver "
            "result: one bounce on bare metal."))
        payload[RECORD_KEY] = np.asarray(json.dumps({
            "schema": SCHEMA,
            "mesh": source.name,
            "mesh_sha256": digest,
            "mesh_units": key,
            "triangle_count": len(shape.triangles),
            "sharp_edge_count": len(shape.edges),
            "sharp_edge_deg": SHARP_EDGE_DEG,
            "nose_azimuth_deg": 0.0,
            "response_sha256": assembly_response_physics_sha256(
                dict(payload, _amp=amplitude), source.name),
            "model_scope": "bare metal; one bounce with shadowing; sharp outer edges; no "
                           "multiple bounces, creeping or traveling waves",
            "warnings": warnings,
        }, sort_keys=True))
        _save_grim_npz(payload, staged)
        report(99, "Saving")
        os.replace(staged, destination)
    finally:
        if os.path.exists(staged):
            os.unlink(staged)
    if progress_callback is not None:
        progress_callback(100, 100, "Body estimate saved")
    return {"output": destination, "warnings": warnings,
            "triangle_count": len(shape.triangles), "sharp_edge_count": len(shape.edges)}


def mesh_estimate_record(payload):
    """The estimate record of a body file, or None when it is not an estimate."""
    if RECORD_KEY not in payload:
        return None
    try:
        raw = np.asarray(payload[RECORD_KEY]).reshape(()).item()
        record = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else str(raw))
    except (TypeError, ValueError):
        return None
    return record if isinstance(record, dict) and record.get("schema") == SCHEMA else None


def estimate_is_unchanged(payload, record, label="Body response"):
    """Whether the file still holds the looks as estimated, with the nose at azimuth 0."""
    from ghost_backend.assembly.fields import assembly_response_physics_sha256
    try:
        return assembly_response_physics_sha256(payload, label) == record.get("response_sha256")
    except (TypeError, ValueError, KeyError):
        return False
