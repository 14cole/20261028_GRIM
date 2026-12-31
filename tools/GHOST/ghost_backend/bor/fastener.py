"""The response of a round fastener in a flat skin, as Assembly adds it to a vehicle.

The drawing holds the fastener's half outline and the first bit of the skin around it. GHOST
carries the skin on to four round plates, solves each with and without the fastener, and
subtracts. The edge of a plate still changes that difference: it weakens the wave that runs
along the skin, and it scatters the fastener's own waves back to it. Both follow a known law
in the plate's radius, so four radii are enough to tell the value on a skin without an edge.
"""
import math
from typing import Any, Dict, List, NamedTuple, Sequence, Tuple

import numpy as np
from scipy.special import wofz

from ghost_backend.assembly.curved_skin import ELEVATIONS
from ghost_backend.bor.kernels import C0, ETA0

PLATES = 4
# In wavelengths: the first plate's margin around the fastener, the step between the radii, the
# plates' thickness and the metal left below the fastener's deepest point.
MARGIN, STEP, THICKNESS, FLOOR = 2.0, 1.0 / 3.0, 0.2, 0.05
# The added skin's panels per wavelength in the denser medium beside them, and at least those per
# wavelength in air, for the weak looks on bare metal and light coatings. Next to the fastener, whose field
# varies over its own size, and at all corners they are smaller and grow by a factor from one to the next.
# A coated fastener can return less than a hundredth of what its plate returns: without the small
# ones at the plate's corners (in wavelengths) the plate's own error showed in the difference. Those
# at the fastener's corners (in shares of the line, in wavelengths at most) are for narrow gaps, and also
# stand on the skin's side of them: with larger ones there a small filled gap was up to 7 dB off.
SKIN_PANELS, PANELS_IN_AIR, GROWTH, CORNER = 10, 20, 2.0, 0.005
OWN_CORNER, OWN_CORNER_LIMIT, OWN_GROWTH, TURN = 0.1, 0.02, 1.5, 15.0
# The four plates must fit together at these looks, which are solved in addition: the limit of their
# misfit over the fastener's response, for a small one and more for each wavelength of its size.
CHECK_LOOKS, MISFIT, MISFIT_PER_WAVELENGTH = np.arange(15.0, 76.0, 10.0), 0.7, 0.3
SKIN_MESSAGE = ("The skin must reach the right end of the drawing as bare metal (TYPE 2), or as a coating "
                "over metal: TYPE 3 on top, TYPE 5 between layers, TYPE 4 at the metal.")


class Skin(NamedTuple):
    """What the drawing says: the fastener's segments without the level skin, and the skin's lines."""
    fastener: List[Dict[str, Any]]
    radius: float                 # where the skin begins
    right: float                  # where the drawing ends
    lines: List[Tuple[Dict[str, Any], float, bool]]     # segment, height, drawn away from the axis; top first
    media: List[int]              # the skin's layers, top first
    materials: List[int]          # all of the drawing
    lowest: float
    detail: float                 # the shortest line of the fastener
    size: float                   # how far it reaches from the middle of the skin
    corners: dict                 # where the fastener's outline turns or branches, with the size of what is there


def _with(segment, points, **changes):
    properties = list(segment["properties"]) + [""] * (5 - len(segment["properties"]))
    for index, value in changes.pop("properties", {}).items():
        properties[index] = str(value)
    pairs = [dict(x1=float(a[0]), y1=float(a[1]), x2=float(b[0]), y2=float(b[1]))
             for a, b in zip(points[:-1], points[1:])]
    return dict(segment, properties=properties, point_pairs=pairs, **changes)


def read_drawing(snapshot, meters_per_unit=0.0254) -> Skin:
    """Split a drawing into the fastener and the skin that leaves it at the right."""
    from ghost_backend.bor.dispatch import BOR_ENDPOINT_WELD_TOLERANCE_M, _chains_from_snapshot
    chains = _chains_from_snapshot(snapshot, 1.0)
    tolerance = BOR_ENDPOINT_WELD_TOLERANCE_M / meters_per_unit
    same = lambda a, b: math.dist(a, b) <= tolerance
    ends = [(chain, last, tuple(chain.pts[-1 if last else 0])) for chain in chains for last in (False, True)]
    free = [(chain, last, point) for chain, last, point in ends
            if point[0] > tolerance and sum(same(point, other) for *_, other in ends) == 1]
    right = max(float(chain.pts[:, 0].max()) for chain in chains)
    if not free:
        raise ValueError("The outline is closed. For a fastener in a flat skin, end the drawing on the skin "
                         "around the fastener. GHOST adds the rest of the skin.")
    if any(abs(point[0] - right) > tolerance for *_, point in free):
        x = min(point[0] for *_, point in free)
        raise ValueError(f"A line ends at X = {x:g}. All lines of the skin must end at the same X, and nothing "
                         f"may lie farther out. This drawing reaches X = {right:g}.")
    free.sort(key=lambda entry: -entry[2][1])
    types, media = [chain.seg_type for chain, *_ in free], []
    if types != [2]:
        if len(types) < 2 or types[0] != 3 or types[-1] != 4 or set(types[1:-1]) - {5}:
            raise ValueError(SKIN_MESSAGE)
        media = [free[0][0].pos_mat]
        for chain, *_ in free[1:-1]:
            if media[-1] not in (chain.pos_mat, chain.neg_mat):
                raise ValueError(f"Segment '{chain.name}' must separate material {media[-1]} above it from the next one.")
            media.append(chain.neg_mat if chain.pos_mat == media[-1] else chain.pos_mat)
        if free[-1][0].pos_mat != media[-1]:
            raise ValueError(f"Segment '{free[-1][0].name}' must have material {media[-1]}, the skin's lowest layer.")
    if all(abs(point[1]) > tolerance for *_, point in free):
        height = min((point[1] for *_, point in free), key=abs)
        raise ValueError(f"The skin must lie at Y = 0. This drawing has it at Y = {height:g}.")
    # Points of the level skin itself do not belong to the fastener.
    kept = {id(chain): (0, len(chain.pts)) for chain in chains}
    for chain, last, point in free:
        first, stop = kept[id(chain)]
        step = -1 if last else 1
        index = stop - 1 if last else first
        while first <= index + step < stop and abs(chain.pts[index + step, 1] - point[1]) <= tolerance:
            index += step
        kept[id(chain)] = (first, index + 1) if last else (index, stop)
    radius = max(float(chain.pts[slice(*kept[id(chain)]), 0].max()) for chain in chains)
    if radius <= tolerance:
        raise ValueError("The drawing holds only skin. Draw the fastener's half outline from the axis to the skin.")
    segments, fastener, detail, size = snapshot["segments"], [], radius, radius
    for chain in chains:
        points = [tuple(p) for p in chain.pts[slice(*kept[id(chain)])].tolist()]
        for piece in zip(points[:-1], points[1:]):
            detail = min(detail, math.dist(*piece))
        size = max([size, *(math.hypot(x, max(y, 0.0)) for x, y in points)])
        for entry in free:
            if entry[0] is chain and points[-1 if entry[1] else 0][0] < radius - tolerance:
                points.insert(len(points) if entry[1] else 0, (radius, entry[2][1]))
        if len(points) > 1:
            fastener.append(_with(segments[chain.row], points))
    lines = [(segments[chain.row], float(point[1]), last) for chain, last, point in free]
    lowest = min(float(chain.pts[:, 1].min()) for chain in chains)
    corners = _corners(fastener, [(radius, height) for _, height, _ in lines], tolerance)
    sides = {3: 1, 4: 1, 5: 2}                # how many of a segment's sides are a material, by TYPE
    materials = {flag for chain in chains for flag in (chain.pos_mat, chain.neg_mat)[:sides.get(chain.seg_type, 0)]}
    return Skin(fastener, radius, right, lines, media, sorted(materials), lowest, detail, size, corners)


def _corners(segments, starts, tolerance):
    """The ends of all lines but those that go straight on, more or less, and those on the axis.

    Each comes with the shortest line that ends there, or the distance to the next corner if it is
    shorter: the mouth of a gap is narrower than its walls are deep.
    """
    from ghost_backend.geometry.io import _weld_point_keys
    points, ways, lengths = list(starts), [(1.0, 0.0)] * len(starts), [math.inf] * len(starts)     # the skin leaves to the right
    for segment in segments:
        for pair in segment["point_pairs"]:
            a, b = (pair["x1"], pair["y1"]), (pair["x2"], pair["y2"])
            length = math.dist(a, b)
            way = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
            points += [a, b]
            ways += [way, (-way[0], -way[1])]
            lengths += [length, length]
    keys, meeting, shortest = _weld_point_keys(points, tolerance), {}, {}
    for key, way, length in zip(keys, ways, lengths):
        meeting.setdefault(key, []).append(way)
        shortest[key] = min(length, shortest.get(key, length))
    straight = lambda one, *others: len(others) == 1 and (
        one[0] * others[0][0] + one[1] * others[0][1] <= -math.cos(math.radians(TURN)))
    corners = {point: key for point, key in zip(points, keys) if point[0] > tolerance and not straight(*meeting[key])}
    return {point: min([shortest[key], *(math.dist(point, other) for other in corners if corners[other] != key)])
            for point, key in corners.items()}


def _pieces(a, b, wavelength, start=0.0, end=0.0, growth=GROWTH):
    """Points from ``a`` to ``b``, close together at an end that has the length of its first piece."""
    length = math.dist(a, b)
    room = length / 2.0 if start and end else length

    def grown(step):
        taken = [0.0]
        while 0.0 < step < wavelength / 20.0 and taken[-1] + 1.5 * step <= room:
            taken.append(taken[-1] + step)
            step *= growth
        return taken

    shares = [s / length for s in grown(start)] + [1.0 - s / length for s in grown(end)[::-1]]
    return [a, *((a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s) for s in shares[1:-1]), b]


def _first(point, corners, wavelength):
    """The length of the panel at a corner of the fastener, or 0 where it has none."""
    return min(OWN_CORNER * corners.get(point, 0.0), OWN_CORNER_LIMIT * wavelength)


def _fine(a, b, corners, wavelength):
    """Points from ``a`` to ``b`` with small panels at the fastener's corners."""
    return _pieces(a, b, wavelength, _first(a, corners, wavelength), _first(b, corners, wavelength), OWN_GROWTH)


def _fine_at_corners(segment, corners, wavelength):
    """A segment of the fastener with small panels at its corners, unless the drawing counts them itself."""
    if int(float(str(segment["properties"][1]).strip() or 0)) > 0:
        return segment
    points = []
    for pair in segment["point_pairs"]:
        points += _fine((pair["x1"], pair["y1"]), (pair["x2"], pair["y2"]), corners, wavelength)[bool(points):]
    return _with(segment, points)


def _bare_skin(fastener, skin: Skin, height, wavelength):
    """One line of the skin in the fastener's place, as ``(points, N)`` from the axis outward.

    Where the fastener itself is level with this line, such as the top of a flush head or a coating
    that goes on over it, the bare skin keeps the fastener's panels.
    """
    close, lines, end = 1e-3 * skin.detail, [], (0.0, height)
    level = [(*sorted([(pair["x1"], height), (pair["x2"], height)]), segment["properties"][1])
             for segment in fastener for pair in segment["point_pairs"]
             if max(abs(pair["y1"] - height), abs(pair["y2"] - height)) <= close]
    for left, right, count in [*sorted(level), ((skin.radius, height), None, None)]:
        if left[0] - end[0] > close:                    # the mouth of a gap, or a head that is not level
            lines.append((_fine(end, left, skin.corners, wavelength), 0))
        if right:
            lines.append(([left, right], count))
            end = right
    return lines


def plate(snapshot, skin: Skin, radius, wavelength, with_fastener=True, panels=None):
    """The closed drawing of one round plate, with the fastener or with the bare skin in its place.

    Lengths are in the drawing's units, ``panels`` those of ``skin_panels``. What a fastener adds can
    be a thousandth of what its plate returns. So both plates have the same panels wherever they are
    alike, and the solver weighs their equations by the same materials: then their errors cancel.
    """
    near, corner = min(skin.detail, skin.radius / 8.0), CORNER * wavelength
    fastener = [_fine_at_corners(segment, skin.corners, wavelength) for segment in skin.fastener]
    segments = fastener[:] if with_fastener else []
    for (segment, height, outward), least in zip(skin.lines, panels or [SKIN_PANELS] * len(skin.lines)):
        # The added skin can do with fewer panels per wavelength than usual. More of them in the
        # drawing's own skin count for it too.
        drawn = str(segment["properties"][1]).strip()
        density = lambda usual: drawn if drawn.startswith("-") else str(-usual)
        start = (skin.radius, height)
        beside = min(near, _first(start, skin.corners, wavelength) or near)
        outer = _pieces(start, (radius, height), wavelength, beside, corner), density(least)
        for points, count in [outer] if with_fastener else [*_bare_skin(fastener, skin, height, wavelength), outer]:
            segments.append(_with(segment, points if outward else points[::-1], properties={1: count}))
    back = min(skin.lines[-1][1] - THICKNESS * wavelength, skin.lowest - FLOOR * wavelength)
    segments += _edge_and_back(skin, radius, back, density(SKIN_PANELS), wavelength)
    return dict(snapshot, segments=segments, segment_count=len(segments), _bor_other_materials=skin.materials)


def _edge_and_back(skin: Skin, radius, back, density, wavelength=0.0):
    top, heights = skin.lines[0][0], [height for _, height, _ in skin.lines]
    corner = CORNER * wavelength
    below = (_pieces((radius, heights[-1]), (radius, back), wavelength, corner, corner)
             + _pieces((radius, back), (0.0, back), wavelength, corner)[1:])
    edge = [_with(top, _pieces((radius, upper), (radius, lower), wavelength, corner, corner), name="edge of the plate",
                  properties={0: 3, 1: density, 3: medium, 4: 0})
            for medium, upper, lower in zip(skin.media, heights[:-1], heights[1:])]
    return edge + [_with(top, below, name="back of the plate", seg_type="2",
                         properties={0: 2, 1: density, 2: 0, 3: 0, 4: 0})]


def closing_segments(segments, meters_per_unit):
    """Editor segments that carry a fastener's drawing on to a plate, for checks and pictures of it."""
    from ghost_backend.geometry.io import Segment
    skin = read_drawing({"segments": [
        dict(name=segment.name, properties=list(segment.properties), point_pairs=[
            dict(x1=x1, y1=y1, x2=x2, y2=y2)
            for x1, y1, x2, y2 in zip(segment.x[::2], segment.y[::2], segment.x[1::2], segment.y[1::2])])
        for segment in segments]}, meters_per_unit)
    radius, added = 2.0 * skin.right, []
    for segment, height, outward in skin.lines:
        points = [(skin.right, height), (radius, height)]
        added.append(_with(segment, points if outward else points[::-1]))
    added += _edge_and_back(skin, radius, skin.lowest - skin.right, 0)
    ends = lambda segment, a, b: [pair[key] for pair in segment["point_pairs"] for key in (a, b)]
    return [Segment(segment["name"], segment["properties"][0], segment["properties"],
                    ends(segment, "x1", "x2"), ends(segment, "y1", "y2")) for segment in added]


def plate_radii(skin: Skin, wavelength):
    return [skin.radius + (MARGIN + STEP * index) * wavelength for index in range(PLATES)]


def skin_panels(skin: Skin, materials, frequency_ghz):
    """Panels per wavelength for each line of the added skin, counted as the solver does: in the denser medium beside it."""
    media = [materials.get_medium(medium, frequency_ghz) for medium in skin.media]
    index = [1.0, *(abs(eps * mu) ** 0.5 for eps, mu in media), 1.0]
    return [max(SKIN_PANELS, math.ceil(PANELS_IN_AIR / max(sides))) for sides in zip(index, index[1:])]


def skin_impedances(skin: Skin, materials, frequency_ghz, scale, aspects_deg):
    """The skin's impedance over that of free space, for VV and for HH, at each aspect."""
    k0 = 2.0 * math.pi * frequency_ghz * 1e9 / C0
    along = np.sin(np.radians(np.asarray(aspects_deg, dtype=float))) ** 2
    result = []
    for channel in ("VV", "HH"):
        if skin.media:
            surface = np.zeros(len(along), dtype=complex)
            heights = [height for _, height, _ in skin.lines]
            for medium, upper, lower in list(zip(skin.media, heights[:-1], heights[1:]))[::-1]:
                eps, mu = materials.get_medium(medium, frequency_ghz)
                across = complex(eps * mu) - along              # squared; 0 for air and a wave along the skin
                normal = np.where(across == 0.0, 1e-9, np.sqrt(across))
                turn = 1j * np.tan(k0 * normal * (upper - lower) * scale) / normal
                electric, magnetic = (across / eps, eps) if channel == "VV" else (mu, across / mu)
                surface = (surface + electric * turn) / (1.0 + magnetic * surface * turn)
        else:
            flag = int(float(str(skin.lines[0][0]["properties"][2]).strip() or 0))
            if materials.is_tapered_impedance(flag):
                raise ValueError("The skin around a fastener must have the same impedance everywhere, not a taper.")
            surface = np.full(len(along), complex(materials.get_impedance(flag, frequency_ghz)) / ETA0)
        result.append(surface)
    return result


def skin_admittances(skin: Skin, materials, frequency_ghz, scale, aspects_deg):
    """Per channel and aspect, what weakens a wave that runs along the skin: impedance (VV), admittance (HH)."""
    impedance, other = skin_impedances(skin, materials, frequency_ghz, scale, aspects_deg)
    with np.errstate(divide="ignore", invalid="ignore"):
        return [impedance, np.where(other == 0.0, np.inf, 1.0 / other)]


def endless_skin(differences, radii, wavenumber, aspects_deg, admittance):
    """The complex difference on a skin without an edge, from those on ``PLATES`` plates.

    ``differences`` has one row per plate and one column per aspect; radii and wavenumber share
    a length unit. On a plate, the wave at the fastener is that of the endless skin plus the one
    from the front edge, a Fresnel integral for the skin's own ``admittance`` (Sommerfeld's half
    plane; for a coating, the ground wave), that of a wave along the skin. It enters twice, on the
    way in and out. A fastener that is not a point answers the edges' waves differently than the
    direct wave. These terms have known phases and unknown sizes, so they are fitted: least squares
    with a prior size.

    Also returns how far the plates are from any such sum, in the differences' unit: about their
    noise, or much more if the edges send something else, such as a wave that the coating guides.
    """
    theta = np.radians(np.asarray(aspects_deg, dtype=float))
    radii = np.asarray(radii, dtype=float)[:, None]
    k = wavenumber * radii
    sine, cosine = np.sin(theta), np.maximum(np.cos(theta), 1e-6)
    focus = 1.0 / np.sqrt(sine + 2.0 / (math.pi * k))         # a round edge gathers its wave at the axis
    scaled = lambda x: wofz(1j * x)                           # exp(x**2) erfc(x)
    turn = np.exp(0.25j * math.pi)
    distance = turn * np.sqrt(2.0 * k) * np.sin(0.25 * math.pi - 0.5 * theta)
    metal = np.isinf(admittance)
    known = np.where(metal, 0.0, admittance)
    ground = np.where(metal, 1.0 / (turn * np.sqrt(0.5 * math.pi * k)), known * scaled(turn * np.sqrt(0.5 * k) * known))
    front = 0.5 * np.exp(-distance ** 2) * (ground / cosine - scaled(distance)) * focus
    expected = (1.0 + front) ** 2
    ray = focus / np.sqrt(4.0 * math.pi * k)
    unknown = np.stack([8.0 * ray * cosine * np.exp(-1j * k * (1.0 - sine)),              # by the front edge
                        8.0 * ray * np.exp(-1j * k * (1.0 + sine)),                       # by the back edge
                        8.0 * ray ** 2 * cosine * np.exp(-2j * k * (1.0 - sine)),         # by the front edge twice
                        2.0 / np.sqrt(k) * np.exp(-2j * k) * np.ones(len(theta))])        # out to the edge and back
    result, misfit = np.zeros(len(theta), dtype=complex), np.zeros(len(theta))
    # Along the skin itself only V on bare metal arrives. All else fades out on its way.
    for index in np.flatnonzero((np.abs(np.asarray(aspects_deg, dtype=float) - 90.0) > 1e-9) | (admittance == 0.0)):
        rays = unknown[:, :, index]
        covariance = 0.03 ** 2 * np.eye(len(radii)) + rays.T @ rays.conj()
        weights = np.linalg.solve(covariance, expected[:, index]).conj()
        found = np.asarray(differences)[:, index]
        result[index] = weights @ found / (weights @ expected[:, index])
        rest = found - result[index] * expected[:, index]
        misfit[index] = math.sqrt(max((rest.conj() @ np.linalg.solve(covariance, rest)).real, 0.0) / max(len(radii) - 1, 1))
    return result, misfit


def _finer(snapshot, factor):
    from ghost_backend.runs.quality import scale_snapshot_panel_density
    return dict(scale_snapshot_panel_density(snapshot, factor), _bor_certification_refinement_factor=float(factor),
                _bor_certification_base_segment_n=[segment["properties"][1] for segment in snapshot["segments"]])


def _runs(snapshot, geometry_units, frequency_ghz, mesh_certification, fine_factor, material_base_dir=None):
    """The skin, its materials, the plates' radii and the solves ``(plate, with fastener, finer mesh, body)``, largest first."""
    from ghost_backend.bor.dispatch import _material_base_dir_for_snapshot, _unit_scale_to_meters
    from ghost_backend.twod.preparation import prepare_geometry
    scale = _unit_scale_to_meters(geometry_units)
    skin = read_drawing(snapshot, scale)
    wavelength = C0 / (frequency_ghz * 1e9) / scale
    radii = plate_radii(skin, wavelength)
    base_dir = _material_base_dir_for_snapshot(snapshot, material_base_dir)
    *_, materials, _ = prepare_geometry(plate(snapshot, skin, radii[0], wavelength), base_dir, geometry_units, mode="bor")
    panels = skin_panels(skin, materials, frequency_ghz)
    runs = [(index, present, False, plate(snapshot, skin, radii[index], wavelength, present, panels))
            for index in reversed(range(PLATES)) for present in (True, False)]
    if mesh_certification:
        runs = [(index, present, False, dict(body, _bor_require_surface_wave_sampling=True))
                for index, present, _, body in runs]
        runs = [(0, present, True, _finer(body, fine_factor)) for index, present, _, body in runs if index == 0] + runs
    return skin, materials, radii, runs


def estimate_fastener_resources(geometry_snapshot, frequency_ghz, aspects_deg, *, geometry_units="inches",
                                mesh_certification=True, fine_factor=1.5, **controls):
    """The most demanding of the solves behind one frequency, as ``estimate_bor_resources`` tells it."""
    from ghost_backend.bor.dispatch import estimate_bor_resources
    *_, runs = _runs(geometry_snapshot, geometry_units, float(frequency_ghz), mesh_certification, fine_factor,
                     controls.get("material_base_dir"))
    first = {finer: body for _, present, finer, body in reversed(runs) if present}
    return max((estimate_bor_resources(body, frequency_ghz, aspects_deg, geometry_units=geometry_units,
                                       mesh_certification=False, **controls) for body in first.values()),
               key=lambda estimate: estimate["estimated_peak_gb"])


def _amplitudes(result):
    return np.array([[complex(row["rcs_amp_real"], row["rcs_amp_imag"]) for row in result["co_solved_samples"][channel]]
                     for channel in ("VV", "HH")])


def _rows(frequency_ghz, aspects_deg, amplitudes, metadata):
    rows = []
    for aspect, value in zip(aspects_deg, amplitudes):
        linear = 4.0 * math.pi * abs(value) ** 2
        rows.append(dict(frequency_ghz=float(frequency_ghz), theta_inc_deg=float(aspect), theta_scat_deg=float(aspect),
                         rcs_linear=linear, rcs_db=10.0 * math.log10(max(linear, 1e-300)),
                         rcs_amp_real=float(value.real), rcs_amp_imag=float(value.imag),
                         rcs_amp_phase_deg=float(math.degrees(math.atan2(value.imag, value.real))),
                         linear_residual=metadata["residual_norm_max"],
                         linear_backward_error=metadata["backward_error_max"]))
    return rows


def _solve_one(snapshot, frequency_ghz, aspects_deg, geometry_units, mesh_certification, policy, report, controls):
    from ghost_backend.bor import dispatch
    from ghost_backend.bor.checkpoints import _combine
    from ghost_backend.bor.factor import IllConditioned
    from ghost_backend.bor.samples import channel_buffers, finish_channels
    from ghost_backend.runs.quality import evaluate_mesh_convergence
    skin, materials, radii, runs = _runs(snapshot, geometry_units, frequency_ghz, mesh_certification, policy["fine_factor"],
                                         controls.get("material_base_dir"))
    scale = dispatch._unit_scale_to_meters(geometry_units)
    looks = [*aspects_deg, *CHECK_LOOKS]
    # Whatever the look, the edges' waves reach the fastener along the skin.
    admittances = skin_admittances(skin, materials, frequency_ghz, scale, [90.0] * len(looks))
    impedances = skin_impedances(skin, materials, frequency_ghz, scale, 90.0 - ELEVATIONS)
    fields, records = {}, []
    for number, (index, present, finer, body) in enumerate(runs):
        try:
            result = dispatch.solve_monostatic_rcs_bor(
                body, [frequency_ghz], looks, geometry_units=geometry_units, **controls,
                progress_callback=lambda done, total, message, start=number: report(start + done / max(total, 1), len(runs), message))
        except IllConditioned as error:
            if not skin.materials:
                raise
            raise RuntimeError(f"At {frequency_ghz:g} GHz GHOST cannot solve this fastener: one of its materials is too thin "
                               "for this wavelength. If it fills a narrow gap that is less than a tenth of a wavelength deep "
                               "in this material, draw the gap empty.") from error
        if mesh_certification:
            dispatch._require_touching_quadrature(result, "fine" if finer else "base")
        fields[index, present, finer] = _amplitudes(result)
        records.append(result["metadata"])
    k0 = 2.0 * math.pi * frequency_ghz * 1e9 / C0 * scale
    difference = lambda index, finer=False: fields[index, True, finer] - fields[index, False, finer]
    straight = np.asarray(looks) == 0.0                       # V and H are the same look there

    def estimate(change=0.0):
        plates = np.array([difference(index) + change for index in range(PLATES)])
        values, misfits = map(np.array, zip(*(
            endless_skin(plates[:, channel], radii, k0, looks, admittances[channel]) for channel in range(2))))
        values[:, straight] = values[:, straight].mean(axis=0)
        return values, misfits

    amplitudes, misfits = estimate()
    strength, rest = (np.linalg.norm(part[:, len(aspects_deg):], axis=1) for part in (amplitudes, misfits))
    misfit = [float(value) for value in rest / np.maximum(strength, 1e-300)]
    if max(misfit) > MISFIT + MISFIT_PER_WAVELENGTH * skin.size * k0 / (2.0 * math.pi):
        raise RuntimeError(f"At {frequency_ghz:g} GHz GHOST cannot tell this fastener from the edges of its plates. Either it "
                           "returns too little, or a thick coating with little loss guides a wave along the skin, which "
                           "comes back from the edges.")
    metadata = _combine(records)
    metadata["per_frequency"] = [_combine([row for record in records for row in record["per_frequency"]])]
    metadata.update(geometry_kind="fastener", frequency_count=1, aspect_count=len(aspects_deg),
                    elevation_count=len(aspects_deg), output_aspect_count=len(set(aspects_deg)), expanded_to_360=False,
                    published_mesh="base", survey_mode=not mesh_certification,
                    mesh_convergence_certified=bool(mesh_certification), certified_entry_point=bool(mesh_certification),
                    fastener_in_flat_skin=[dict(frequency_ghz=float(frequency_ghz), radius=skin.radius,
                                                plate_radii=radii, geometry_units=str(geometry_units),
                                                misfit=dict(zip(("VV", "HH"), misfit)),
                                                skin_impedance=[[[float(z.real), float(z.imag)] for z in pair]
                                                                for pair in zip(*impedances)])])
    metadata["quality_gate"]["mesh_convergence_certified"] = bool(mesh_certification)
    rows = [_rows(frequency_ghz, aspects_deg, values, metadata) for values in amplitudes]
    if mesh_certification:
        gates = {}
        for channel, values in enumerate(estimate(difference(0, True) - difference(0))[0]):
            finer = _rows(frequency_ghz, aspects_deg, values, metadata)
            gates[("VV", "HH")[channel]] = evaluate_mesh_convergence({"samples": rows[channel]}, {"samples": finer}, **{
                key: policy[key] for key in ("rms_limit_db", "max_abs_limit_db", "complex_rms_limit", "complex_max_limit",
                                             "phase_rms_limit_deg", "phase_max_limit_deg", "phase_floor_relative")})
        violations = [f"{name}: {gate['reason']}" for name, gate in gates.items() if not gate["passed"]]
        metadata["mesh_convergence"] = dict(
            schema="ghost.solver.mesh-convergence.v1", passed=not violations, fine_factor=policy["fine_factor"],
            published_mesh="base", policy=policy, polarizations=gates, violations=violations,
            max_abs_db=max(gate["max_abs_db"] for gate in gates.values()),
            reason="; ".join(violations) or "The fastener's response on the smallest plate agrees on both meshes")
        if violations:
            raise RuntimeError("Certified BoR mesh convergence failed: " + "; ".join(violations))
    channels = channel_buffers(1, aspects_deg, False)
    for name, values in zip(("VV", "HH"), rows):
        for row in values:
            channels[name].append(row)
    return dict(result, samples=finish_channels(channels, False), co_solved_samples=channels, metadata=metadata)


def solve_fastener_rcs_bor(
    geometry_snapshot: 'Dict[str, Any]',
    frequencies_ghz: 'Sequence[float]',
    elevations_deg: 'Sequence[float]',
    geometry_units: 'str' = "inches",
    progress_callback=None,
    mesh_certification: 'bool' = True,
    mesh_convergence_policy: 'Dict[str, Any]' = None,
    **controls: 'Any',
) -> 'Dict[str, Any]':
    """VV and HH of a round fastener alone, on a flat skin without an edge.

    ``elevations_deg`` are aspects from the axis, 0 (straight at the skin) to 90 (along it), as in
    ``solve_monostatic_rcs_bor``, which also takes the other ``controls``. The plates follow the
    wavelength, so each frequency has its own. All plates are solved on the drawn mesh; with
    ``mesh_certification`` the smallest one also on a finer mesh, and the change must pass the limits.
    """
    from ghost_backend.bor.checkpoints import merge_frequency_results
    from ghost_backend.runs.quality import validate_mesh_convergence_policy
    policy = validate_mesh_convergence_policy(mesh_convergence_policy)
    aspects = [float(value) for value in elevations_deg]
    if not aspects or not all(0.0 <= value <= 90.0 for value in aspects):
        raise ValueError("A flat skin is seen at elevations from 0 to 90 degrees.")
    frequencies = [float(value) for value in frequencies_ghz]
    if not frequencies or not all(math.isfinite(value) and value > 0.0 for value in frequencies):
        raise ValueError("Frequencies must be positive finite GHz values.")
    results = []
    for index, frequency in enumerate(frequencies):
        def report(done, total, message, *, _index=index, _frequency=frequency):
            if progress_callback is not None:
                progress_callback(int(1000 * (_index + done / total)), 1000 * len(frequencies),
                                  f"Plate {min(int(done) + 1, total)} of {total}: {message}")
        results.append(_solve_one(geometry_snapshot, frequency, aspects, geometry_units, bool(mesh_certification),
                                  policy, report, controls))
    return results[0] if len(results) == 1 else merge_frequency_results(results, frequencies)
