#!/usr/bin/env python3
"""Triangulated platform surfaces for feature placement and shadowing."""

import math
from pathlib import Path

import numpy as np

from ghost_backend.geometry.triangle_tree import TriangleTree


def _mesh_extent(triangles):
    """Return the largest Cartesian span."""
    vertices = np.asarray(triangles, dtype=float).reshape(-1, 3)
    spans = np.max(vertices, axis=0) - np.min(vertices, axis=0)
    return max(float(np.max(spans)), 1.0)


def _data_lines(path: str):
    with open(path, "r", encoding="utf-8-sig") as stream:
        for number, raw in enumerate(stream, 1):
            text = raw.split("#", 1)[0].strip()
            if text:
                yield number, text.split()


def read_facet(path: str) -> np.ndarray:
    """Read an indexed ASCII CUBIT/Coreform ``.facet`` triangle/quad mesh."""
    rows = iter(_data_lines(path))
    try:
        first_number, first = next(rows)
    except StopIteration:
        raise ValueError(f"{path}: empty .facet file.")
    if len(first) != 2:
        raise ValueError(
            f"{path}:{first_number}: expected 'n_vertices n_facets'. This "
            "reader supports indexed ASCII CUBIT/Coreform .facet files."
        )
    try:
        n_vertices, n_facets = (int(value) for value in first)
    except ValueError as exc:
        raise ValueError(
            f"{path}:{first_number}: vertex/facet counts must be integers."
        ) from exc
    if n_vertices < 3 or n_facets < 1:
        raise ValueError(f"{path}: .facet counts must be at least 3 vertices/1 facet.")

    def required_row(section, index):
        try:
            return next(rows)
        except StopIteration as exc:
            raise ValueError(
                f"{path}: ended before declared {section} {index + 1}."
            ) from exc

    vertices = {}
    for index in range(n_vertices):
        number, tokens = required_row("vertex", index)
        if len(tokens) != 4:
            raise ValueError(f"{path}:{number}: expected 'vertex_id x y z'.")
        try:
            identifier = int(tokens[0])
            point = np.asarray([float(value) for value in tokens[1:]], dtype=float)
        except ValueError as exc:
            raise ValueError(f"{path}:{number}: invalid vertex row.") from exc
        if identifier in vertices:
            raise ValueError(f"{path}:{number}: duplicate vertex id {identifier}.")
        if not np.all(np.isfinite(point)):
            raise ValueError(f"{path}:{number}: vertex contains NaN/infinity.")
        vertices[identifier] = point

    triangles = []
    facet_ids = set()
    for index in range(n_facets):
        number, tokens = required_row("facet", index)
        if len(tokens) not in (4, 5):
            raise ValueError(
                f"{path}:{number}: facets require an id plus 3 or 4 vertex ids."
            )
        try:
            facet_id = int(tokens[0])
            ids = [int(value) for value in tokens[1:]]
        except ValueError as exc:
            raise ValueError(f"{path}:{number}: invalid facet connectivity.") from exc
        if facet_id in facet_ids:
            raise ValueError(f"{path}:{number}: duplicate facet id {facet_id}.")
        facet_ids.add(facet_id)
        try:
            polygon = [vertices[value] for value in ids]
        except KeyError as exc:
            raise ValueError(
                f"{path}:{number}: facet references unknown vertex id {exc.args[0]}."
            ) from exc
        triangles.append([polygon[0], polygon[1], polygon[2]])
        if len(polygon) == 4:
            triangles.append([polygon[0], polygon[2], polygon[3]])
    try:
        extra_number, _extra = next(rows)
    except StopIteration:
        pass
    else:
        raise ValueError(
            f"{path}:{extra_number}: data follows the declared facet count."
        )

    return np.asarray(triangles, dtype=float)


def _is_facet_with_materials(path):
    with open(path, "r", encoding="utf-8-sig", errors="replace") as stream:
        return "FACET FILE" in stream.readline().upper()


def read_facet_with_materials(path):
    """Read an ASCII ``.facet`` file that starts with ``FACET FILE``, as CAD and
    ray-tracing programs exchange it, with a material number for each facet.

    Return ``(triangles, block number of each triangle, block names)``. A block is a
    material number, or a part where the whole file has one number.
    """
    with open(path, "r", encoding="utf-8-sig", errors="replace") as stream:
        lines = stream.read().splitlines()
    place = 1

    def line(what):
        nonlocal place
        if place >= len(lines):
            raise ValueError(f"{path}: the file ends before {what}.")
        place += 1
        return lines[place - 1].strip()

    def count(what):
        first = line(what).split()
        if not first or not first[0].isdigit():
            raise ValueError(f"{path}:{place}: expected {what}.")
        return [int(value) if value.isdigit() else 0 for value in first]

    def table(rows, columns, what):
        nonlocal place
        begin, place = place, place + rows
        if place > len(lines):
            raise ValueError(f"{path}: the file ends before {what}.")
        try:
            values = np.array([row.split()[:columns] for row in lines[begin:place]], float)
        except ValueError:
            values = np.zeros(0)
        if values.shape != (rows, columns) or not np.all(np.isfinite(values)):
            raise ValueError(f"{path}: {what} after line {begin} cannot be read.")
        return values

    triangles, materials, parts, names = [], [], [], []
    for _part in range(count("the number of parts")[0]):
        name = line("the name of a part") or f"Part {_part + 1}"
        if line("the mirror line of a part").split()[:1] != ["0"]:
            raise ValueError(
                f"{path}: part {name} is to be mirrored on reading, which this reader does not do. "
                "Export the whole body.")
        vertices = table(count("the number of points")[0], 3, "the points")
        for _piece in range(count("the number of pieces")[0]):
            piece = line("the name of a piece") or name
            number, corners = (count("the number of facets and of their corners") + [0])[:2]
            if corners not in (3, 4):
                raise ValueError(f"{path}:{place}: facets need 3 or 4 corners, not {corners}.")
            facets = table(number, corners + 1, "the facets").astype(int)
            if number and (facets[:, :corners].min() < 1 or facets[:, :corners].max() > len(vertices)):
                raise ValueError(f"{path}: a facet of {piece} uses a point that the file does not hold.")
            cut = np.array([[0, 1, 2], [0, 2, 3]][:corners - 2])
            triangles.append(vertices[facets[:, :corners][:, cut] - 1].reshape(-1, 3, 3))
            materials.append(np.repeat(facets[:, corners], len(cut)))
            if piece not in names:
                names.append(piece)
            parts.append(np.full(len(triangles[-1]), names.index(piece)))
    if not sum(map(len, triangles)):
        raise ValueError(f"{path}: the file holds no facets.")
    triangles, materials, parts = map(np.concatenate, (triangles, materials, parts))
    present, blocks = np.unique(materials, return_inverse=True)
    if len(present) > 1:
        return triangles, blocks.reshape(-1), tuple(f"Material {number}" for number in present)
    present, blocks = np.unique(parts, return_inverse=True)
    return triangles, blocks.reshape(-1), tuple(names[index] for index in present)


# Coreform Cubit names its facet files .fac, and in its examples Exodus files .exo, .e and .g.
_EXODUS_SUFFIXES = (".exo", ".e", ".g", ".gen")
SURFACE_SUFFIXES = (".stl", ".facet", ".fac", *_EXODUS_SUFFIXES)


def is_surface_file(path):
    return Path(path).suffix.lower() in SURFACE_SUFFIXES


def read_surface_blocks(path):
    """Return ``(triangles (n, 3, 3), block number of each, block names)`` of a surface mesh.

    Exodus files hold blocks, and so do facet files with material numbers. The other
    formats give one block without a name. A mesh without any area is refused.
    """
    triangles, block, names = _read_blocks(path)
    if len(triangles):
        size = np.linalg.norm(np.cross(
            triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1)
        if not size.max() > 1e-14 * np.ptp(triangles.reshape(-1, 3), axis=0).max() ** 2:
            raise ValueError(f"{path}: no triangle of this mesh has an area.")
    return triangles, block, names


def _read_blocks(path):
    suffix = Path(path).suffix.lower()
    if suffix in _EXODUS_SUFFIXES:
        from GRIM_Backend.geometry.exodus import read_exodus
        return read_exodus(path)
    facets = suffix in (".facet", ".fac")
    if facets and _is_facet_with_materials(path):
        return read_facet_with_materials(path)
    if facets:
        triangles = read_facet(path)
    elif suffix == ".stl":
        from ghost_backend.geometry.occlusion import read_stl
        triangles = read_stl(path)
    else:
        raise ValueError(
            f"{path}: supported surface extensions are {', '.join(SURFACE_SUFFIXES)}.")
    return triangles, np.zeros(len(triangles), int), ("",)


def read_surface_mesh(path: str) -> np.ndarray:
    """Triangles of a supported surface mesh, see ``read_surface_blocks``."""
    return read_surface_blocks(path)[0]


def _closest_on_segments(point, starts, ends):
    edges = ends - starts
    lengths_squared = np.einsum("ij,ij->i", edges, edges)
    parameter = np.divide(
        np.einsum("ij,ij->i", point - starts, edges),
        lengths_squared,
        out=np.zeros_like(lengths_squared),
        where=lengths_squared > 0.0,
    )
    parameter = np.clip(parameter, 0.0, 1.0)
    return starts + parameter[:, None] * edges


_AT_TIP = 0.05            # of the shortest side of a triangle, how far from its corner a place may be
_BLUNT = 10.0             # degrees off the mean from which the triangles around a corner make a point
_UNEVEN = 30.0            # degrees that their slopes may differ: the corner of a thin fin has steep sides and flat ends
_WIDEST_SIDE = 119.0      # degrees around a tip from one triangle to the next: three sides, as of a box, make a corner


class TriangleSurface:
    """Exact closest-point/face-normal queries on a triangle surface.

    CAD programs write triangles without area where a corner lies on another face's
    side. They have no direction and add no surface, so ``triangles`` leaves them out.
    The topology report counts them, because they join the sides of their neighbors.

    Closed pieces that are drawn inside out are turned, so their normals point outward.
    ``flip_normals`` is for open pieces, which cannot tell which side is out.
    ``turned_count`` is the number of triangles that no longer face the way they were drawn.
    An open piece can be a sheet, such as a fin without thickness. Both of its sides are out, however
    many of them are drawn. ``open_piece`` is the number of the open piece of each triangle, or -1.
    """

    def __init__(self, triangles, *, flip_normals=False):
        self.triangles = np.asarray(triangles, dtype=float)
        if self.triangles.ndim != 3 or self.triangles.shape[1:] != (3, 3):
            raise ValueError("triangles must have shape (n, 3, 3).")
        if len(self.triangles) == 0 or not np.all(np.isfinite(self.triangles)):
            raise ValueError("triangle surface must be finite and nonempty.")
        turn, self.open_piece = self._turned_outward(self.triangles, bool(flip_normals))
        self.turned_count = int(np.count_nonzero(turn))
        if turn.any():
            self.triangles = self.triangles.copy()
            self.triangles[turn] = self.triangles[turn][:, ::-1]
        raw = np.cross(
            self.triangles[:, 1] - self.triangles[:, 0],
            self.triangles[:, 2] - self.triangles[:, 0],
        )
        magnitude = np.linalg.norm(raw, axis=1)
        extent = _mesh_extent(self.triangles)
        self.extent = float(extent)
        self._drawn = self.triangles
        solid = magnitude > 1e-14 * extent * extent
        if not solid.any():
            raise ValueError("No triangle of the surface has an area.")
        if not solid.all():
            self.triangles, raw, magnitude = self.triangles[solid], raw[solid], magnitude[solid]
            self.open_piece = self.open_piece[solid]
        self.face_normals = raw / magnitude[:, None]
        self.centroids = np.mean(self.triangles, axis=1)
        from scipy.spatial import cKDTree
        self._centroid_tree = cKDTree(self.centroids)
        self._box_tree = TriangleTree(self.triangles)
        self._topology_report = None
        self._sheets, self._around = {-1: False}, None

    def _on_a_sheet(self, faces):
        """Which of these triangles belong to a sheet."""
        from GRIM_Backend.geometry.orientation import is_sheet

        pieces = self.open_piece[faces].tolist()
        for piece in set(pieces) - set(self._sheets):
            mine = self.open_piece == piece
            self._sheets[piece] = is_sheet(self.triangles[mine]) and self._open_to_both_sides(mine)
        return np.array([self._sheets[piece] for piece in pieces], bool)

    def _open_to_both_sides(self, mine):
        """Whether one can look out of the mesh from either side of these triangles.

        The sides of a body that share no corners are open pieces of their own, too, but nothing can be
        seen from inside it.
        """
        from ghost_backend.geometry.occlusion import Occluder

        if mine.all():
            return True
        if self._around is None:
            self._around = Occluder(self.triangles)
        chosen = np.flatnonzero(mine)
        chosen = chosen[np.linspace(0, len(chosen) - 1, min(24, len(chosen))).astype(int)]
        count = np.arange(200) + 0.5                    # evenly over all directions
        up, turn = 1.0 - count / 100.0, np.pi * (1.0 + 5.0 ** 0.5) * count
        looks = np.stack([np.sqrt(1.0 - up ** 2) * np.cos(turn), np.sqrt(1.0 - up ** 2) * np.sin(turn), up], axis=1)
        clear = self._around.visible_many(self.centroids[chosen], looks, 1e-6 * self.extent).T
        front = self.face_normals[chosen] @ looks.T > 0.0
        return bool(min(clear[front].mean(), clear[~front].mean()) > 0.1)

    @staticmethod
    def _turned_outward(triangles, flip):
        """Which triangles to turn for normals that point outward, and the open piece of each, or -1."""
        from GRIM_Backend.geometry.orientation import (
            outside, same_corners, shared_faces, welded,
        )

        turn, piece = np.full(len(triangles), flip), np.full(len(triangles), -1)
        size = float(np.ptp(triangles.reshape(-1, 3), axis=0).max())
        corner = welded(triangles, size)
        sliver = ((corner[:, 0] == corner[:, 1]) | (corner[:, 1] == corner[:, 2])
                  | (corner[:, 2] == corner[:, 0]))
        whole = np.flatnonzero(~sliver)
        whole = whole[~shared_faces(triangles[whole], corner[whole])]
        if not len(whole):
            return turn, piece
        # What is drawn twice turns with the first one of its kind.
        number, way = same_corners(corner[whole])
        first, kind = np.unique(2 * number + way, return_index=True, return_inverse=True)[1:]
        once = whole[first]
        try:
            found = outside(triangles[once], corner[once], flip_open=flip)
        except ValueError:          # no side is out: leave it as drawn, for the report
            return turn, piece
        turn[whole] = found.turn[kind.ravel()]
        piece[whole] = np.where(found.open[found.part], found.part, -1)[kind.ravel()]
        # Slivers thinner than the joining distance turn with a neighbor.
        near = np.full(corner.max() + 1, flip)
        near[corner[whole]] = turn[whole][:, None]
        turn[sliver] = near[corner[sliver, 0]]
        return turn, piece

    @property
    def topology_report(self):
        """Lazily reconstruct edge topology for placement/shadow QA."""
        if self._topology_report is None:
            from GRIM_Backend.geometry.quality import audit_triangle_topology
            drawn = self._drawn
            if len(drawn) > len(self.triangles):
                # Two corners in one place leave a line, which joins nothing.
                shortest = np.linalg.norm(drawn - drawn[:, [1, 2, 0]], axis=2).min(axis=1)
                drawn = drawn[shortest > 2e-9 * self.extent]
            self._topology_report = audit_triangle_topology(drawn)
        return self._topology_report

    @staticmethod
    def _closest_on_triangles(point, tris):
        a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
        raw = np.cross(b - a, c - a)
        raw_squared = np.einsum("ij,ij->i", raw, raw)
        projected = point - (
            np.einsum("ij,ij->i", point - a, raw) / raw_squared
        )[:, None] * raw

        v0, v1, v2 = b - a, c - a, projected - a
        d00 = np.einsum("ij,ij->i", v0, v0)
        d01 = np.einsum("ij,ij->i", v0, v1)
        d11 = np.einsum("ij,ij->i", v1, v1)
        d20 = np.einsum("ij,ij->i", v2, v0)
        d21 = np.einsum("ij,ij->i", v2, v1)
        denominator = d00 * d11 - d01 * d01
        bary_b = (d11 * d20 - d01 * d21) / denominator
        bary_c = (d00 * d21 - d01 * d20) / denominator
        inside = (
            (bary_b >= -1e-12) & (bary_c >= -1e-12)
            & (bary_b + bary_c <= 1.0 + 1e-12)
        )

        candidates = [
            np.where(inside[:, None], projected, np.inf),
            _closest_on_segments(point, a, b),
            _closest_on_segments(point, b, c),
            _closest_on_segments(point, c, a),
        ]
        candidate_distance = np.stack([
            np.einsum("ij,ij->i", value - point, value - point)
            for value in candidates
        ])
        choice = np.argmin(candidate_distance, axis=0)
        distance = candidate_distance[choice, np.arange(len(tris))]
        closest = np.stack(candidates)[choice, np.arange(len(tris))]
        return distance, closest

    def nearest(self, points, *, normal_hints=None):
        """Return distance, closest point, wound face normal, and facet index.

        A point on a shared mesh edge has two or more equally valid incident
        face normals.  ``normal_hints`` may provide one nonzero vector per
        query; among faces tied at the exact closest distance, the returned
        face is the one whose wound normal best aligns with that hint, then the
        nearest one, then the lowest index.  This keeps a line or point
        feature's explicitly supplied outward frame from being rejected merely
        because triangle storage order owned the tie.  On a sheet that is drawn
        from the other side only, the returned normal is that of the hint's side.
        """
        query = np.atleast_2d(np.asarray(points, dtype=float))
        if query.ndim != 2 or query.shape[1] != 3 or not np.all(np.isfinite(query)):
            raise ValueError("surface query points must have shape (n,3) and be finite.")
        hints = None
        if normal_hints is not None:
            hints = np.atleast_2d(np.asarray(normal_hints, dtype=float))
            if hints.shape != query.shape or not np.all(np.isfinite(hints)):
                raise ValueError("normal_hints must contain one finite 3-vector per point.")
            magnitude = np.linalg.norm(hints, axis=1)
            if np.any(magnitude <= 1e-12):
                raise ValueError("normal_hints contains a zero-length vector.")
            hints = hints / magnitude[:, None]
        distances = np.empty(len(query))
        nearest = np.empty_like(query)
        indices = np.empty(len(query), dtype=int)
        if not len(query):
            return distances, nearest, self.face_normals[indices], indices

        # Faces this close to the closest one count as tied with it.
        tie = 256.0 * np.finfo(float).eps * np.maximum(
            max(1.0, self.extent), np.linalg.norm(query, axis=1))
        # The triangle with the nearest centroid bounds the distance tightly.
        seeds = self._centroid_tree.query(query)[1]
        bound = np.concatenate([
            self._closest_on_triangles(query[part], self.triangles[seeds[part]])[0]
            for part in self._parts(len(query))])
        limits = (np.sqrt(bound) + 2.0 * tie) * (1.0 + 1e-12)
        for owners, triangle_ids in self._box_tree.within(query, limits):
            squared, closest = (np.concatenate(pieces) for pieces in zip(*(
                self._closest_on_triangles(query[owners[part]], self.triangles[triangle_ids[part]])
                for part in self._parts(len(owners)))))
            first = np.flatnonzero(np.diff(owners, prepend=-1))
            points_here = owners[first]
            minimum = np.minimum.reduceat(squared, first)
            if hints is None:
                alignment = np.zeros(len(owners))
            else:
                alignment = np.einsum("ij,ij->i", self.face_normals[triangle_ids], hints[owners])
                nearest_squared = np.repeat(minimum, np.diff(first, append=len(owners)))
                tied = np.sqrt(squared) <= np.sqrt(nearest_squared) + tie[owners]
                behind = np.flatnonzero(tied & (alignment < 0.0))
                alignment[behind[self._on_a_sheet(triangle_ids[behind])]] *= -1.0      # both its sides are out
                alignment[~tied] = -np.inf
            chosen = np.lexsort((triangle_ids, squared, -alignment, owners))[first]
            distances[points_here] = np.sqrt(minimum)
            nearest[points_here] = closest[chosen]
            indices[points_here] = triangle_ids[chosen]
        normals = self.face_normals[indices]
        if hints is not None:
            behind = np.flatnonzero(np.einsum("ij,ij->i", normals, hints) < 0.0)
            normals[behind[self._on_a_sheet(indices[behind])]] *= -1.0
        return distances, nearest, normals, indices

    def at_tips(self, points, *, limit):
        """The outward directions of the points at the tip of a pointed nose or tail, else NaN.

        The triangles that touch a tip face all around it, so none of them tells which way it points.
        That is their mean, weighted by their angles there. ``limit`` is how far off a point may be.
        """
        _distances, places, _normals, faces = self.nearest(points)
        found = np.full(places.shape, np.nan)
        corners = self.triangles[faces]
        side = np.linalg.norm(np.roll(corners, -1, axis=1) - corners, axis=2).min(axis=1)
        away = np.linalg.norm(corners - places[:, None], axis=2)
        for index in np.flatnonzero(away.min(axis=1) <= np.minimum(limit, _AT_TIP * side)):
            tip, close = corners[index, away[index].argmin()], 1e-3 * side[index]
            around = np.unique(np.concatenate([each for _owners, each in self._box_tree.within(tip[None], np.array([close]))]))
            off = np.linalg.norm(self.triangles[around] - tip, axis=2)
            here = off.argmin(axis=1)
            touching = np.flatnonzero(off.min(axis=1) <= close)
            around, here = self.triangles[around[touching]], here[touching]
            legs = [around[np.arange(len(around)), (here + step) % 3] - tip for step in (1, 2)]
            facing = np.cross(*legs)
            size = np.linalg.norm(facing, axis=1)
            facing /= size[:, None]
            mean = np.arctan2(size, np.einsum("ij,ij->i", *legs)) @ facing
            length = np.linalg.norm(mean)
            if length < 1e-9:
                continue
            mean /= length
            rise = facing @ mean
            level = facing - rise[:, None] * mean
            level = level[np.linalg.norm(level, axis=1) > math.sin(math.radians(_BLUNT))]
            if not len(level) or rise.min() <= 0.0 or np.degrees(np.ptp(np.arcsin(np.minimum(rise, 1.0)))) > _UNEVEN:
                continue
            across = np.cross(mean, level[0])
            turn = np.sort(np.arctan2(level @ across / np.linalg.norm(across), level @ level[0] / np.linalg.norm(level[0])))
            if np.diff(turn, append=turn[0] + 2.0 * np.pi).max() <= math.radians(_WIDEST_SIDE):
                found[index] = mean
        return found

    @staticmethod
    def _parts(count, size=16384):
        """Slices small enough for the exact test to stay in the CPU cache."""
        return [slice(start, start + size) for start in range(0, count, size)]

    def distance(self, points):
        return self.nearest(points)[0]

    def normal(self, points):
        return self.nearest(points)[2]
