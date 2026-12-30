"""Mirror images of placed points and lines, x to -x, y to -y or z to -z in the CAD frame.

A mirror image is a row like those of the placement CSV, so every check of a
placement covers it too. A placement gets none where the CSV already holds it:
one on the plane between is its own image, and some files list both sides.
On a sheet that lies in that plane the image is on the other side of the sheet.
A line can also be read with the left and right of its 2-D drawing swapped.
"""

from itertools import groupby

import numpy as np

from GRIM_Backend.assembly.values import MIRROR_AXES
from ghost_backend.geometry.triangle_tree import TriangleTree

SUFFIX = " (mirror)"
# Two placements are the same one within this part of the largest coordinate.
SAME_PLACE = 1.0e-4
# A mirror image nearer than this to its original is worth a question.
NEAR_ITSELF_M = 0.01
# Of a line's length: below it lines cross, above it they run on top of each other.
_CROSSING = 0.05
_SAME_WAY = np.cos(np.deg2rad(15.0))
_SMOOTH_TURN = np.deg2rad(45.0)
# The cosine between the outward directions of two sides. Those at the same place count as the two
# sides of a sheet if they are clearly more than a right angle apart. A feature on the mirror plane
# may be at the edge of a thin solid fin as well, which has one, so there they must be opposite.
_TWO_SIDES, _OPPOSITE = -0.1, -0.9999


def mirror_axes(settings):
    """{dataset ID: axis} of those whose response settings ask for a mirror image too."""
    return {key: value["mirror"] for key, value in settings.items() if value.get("mirror", False)}


def _signs(axis):
    return np.where(np.array(MIRROR_AXES) == axis, -1.0, 1.0)


def flipped_ids(settings):
    """The dataset IDs whose 2-D drawing has left and right the other way around."""
    return tuple(key for key, value in settings.items() if value.get("flip_drawing", False))


def mirrored_point_pattern(pattern):
    """The response of the mirror-image feature, in its own local frame.

    Its normal and roll reference are the mirrored ones, whichever axis it is, so
    its local y axis is the opposite of the mirrored y axis. A look at azimuth a
    sees what the feature shows at -a. VV and HH stay; the cross-pol changes sign.
    """
    amplitude = np.array(pattern.amplitude[::-1], copy=True)
    amplitude[..., pattern.channel_indices["VH"]] *= -1.0
    azimuths = -np.asarray(pattern.azimuths)[::-1]
    for value in (azimuths, amplitude):
        value.setflags(write=False)
    return pattern._replace(azimuths=azimuths, amplitude=amplitude)


def _names(names):
    return ", ".join(names[:5]) + (", \u2026" if len(names) > 5 else "")


def _same_place(rows):
    """Within which distance two placements of a file are the same one, in its units."""
    ends = ("",) if "x" in rows[0] else ("1", "2")
    return SAME_PLACE * max(abs(row[axis + end]) for row in rows for end in ends for axis in "xyz")


def _outward(rows):
    """The directions out of the skin: of points, or halfway along the segments of lines."""
    if "nx" in rows[0]:
        found = np.array([[row["nx"], row["ny"], row["nz"]] for row in rows], float)
    else:
        found = np.array([[row[f"n1{axis}"] + row[f"n2{axis}"] for axis in "xyz"] for row in rows], float)
    return found / np.maximum(np.linalg.norm(found, axis=1), 1e-300)[:, None]


def _lines(rows):
    """{line_id: (dataset_id, its segments (n, 2, 3), their outward directions (n, 3))}"""
    found = {}
    for row, outward in zip(rows, _outward(rows) if rows else ()):
        _dataset, segments, sides = found.setdefault(str(row["line_id"]), (str(row["dataset_id"]), [], []))
        segments.append([[row["x1"], row["y1"], row["z1"]], [row["x2"], row["y2"], row["z2"]]])
        sides.append(outward)
    return {key: (dataset, np.array(segments, float), np.array(sides))
            for key, (dataset, segments, sides) in found.items()}


def _facet_height(path):
    """How far a line of straight segments can lie beside the curve it stands for."""
    along = path[:, 1] - path[:, 0]
    length = np.linalg.norm(along, axis=1)
    direction = along / np.maximum(length, 1e-300)[:, None]
    following = np.roll(direction, -1, axis=0)
    turn = np.arccos(np.clip(np.sum(direction * following, axis=1), -1.0, 1.0))
    if np.linalg.norm(path[-1, 1] - path[0, 0]) > 1e-6 * length.sum():
        turn[-1] = 0.0
    turn[turn > _SMOOTH_TURN] = 0.0  # a corner is drawn, not approximated
    longest = np.maximum(length, np.roll(length, -1))
    return float(np.max(0.5 * longest * np.tan(turn / 4.0), initial=0.0))


def other_side(outward, other, limit=_TWO_SIDES):
    """Whether two outward directions belong to the two sides of a sheet, not to one skin or its corner."""
    return np.sum(np.multiply(outward, other), axis=-1) < limit


def _pairs(points, segments, distances):
    """(point, segment) index pairs that hold every pair within the distance of the point."""
    if len(points) * len(segments) <= 200_000:
        return [np.divmod(np.arange(len(points) * len(segments)), len(segments))]
    # A segment is a triangle without a width.
    return TriangleTree(segments[:, [0, 1, 1]]).within(points, distances * (1.0 + 1e-9))


def _near(points, segments, distance, outward=None, limit=_OPPOSITE):
    """Which points lie within a distance of any of the segments.

    ``outward`` holds the directions out of the skin at the points and at the segments. A segment on
    the other side of a sheet is not near then.
    """
    start, along = segments[:, 0], segments[:, 1] - segments[:, 0]
    square = np.maximum(np.sum(along * along, axis=1), 1e-300)
    found = np.zeros(len(points), bool)
    for point, segment in _pairs(points, segments, np.full(len(points), distance)):
        offset, way = points[point] - start[segment], along[segment]
        part = np.clip(np.sum(offset * way, axis=1) / square[segment], 0.0, 1.0)
        near = np.linalg.norm(offset - part[:, None] * way, axis=1) <= distance
        if outward is not None:
            near &= ~other_side(outward[0][point], outward[1][segment], limit)
        found[point[near]] = True
    return found


def _spots(path):
    """Points that stand for a line: the middles of eight stretches of each segment, and its two ends."""
    fractions = (np.arange(8) + 0.5) / 8.0
    along = (path[:, 1] - path[:, 0])[:, None]
    return np.concatenate([
        (path[:, 0, None] + along * fractions[:, None]).reshape(-1, 3), [path[0, 0], path[-1, 1]]])


def _of_spots(sides):
    """The outward directions at the ``_spots`` of a line, from those of its segments."""
    return np.concatenate([np.repeat(sides, 8, axis=0), sides[[0, -1]]])


def line_there_already(paths, others, outward=None):
    """The first (line, other line) of which one runs along the other for its whole length, or None.

    Each line is its segments (n, 2, 3). Both lists are in the same units, and tell by their index.
    ``outward`` holds the directions out of the skin (n, 3) of the segments, for both lists.
    """
    if not paths or not others:
        return None
    same = SAME_PLACE * max(np.abs(path).max() for path in (*paths, *others))

    def runs_along(path, other, sides=None):
        return _near(
            _spots(path), other, same, sides and (_of_spots(sides[0]), sides[1]), _TWO_SIDES).all()

    low, high = (np.array([side(path, axis=(0, 1)) for path in others]) for side in (np.min, np.max))
    for index, path in enumerate(paths):
        bottom, top = path.min(axis=(0, 1)), path.max(axis=(0, 1))
        within = np.all((bottom >= low - same) & (top <= high + same), axis=1)
        around = np.all((low >= bottom - same) & (high <= top + same), axis=1)
        for other in np.flatnonzero(within | around):
            sides = (outward[0][index], outward[1][other]) if outward else None
            if (within[other] and runs_along(path, others[other], sides)
                    or around[other] and runs_along(others[other], path, sides and sides[::-1])):
                return index, int(other)
    return None


def _side_by_side(first, second, facing, same, above):
    """Which part of each second segment runs along the first one: its (from, to), as shares of it.

    ``facing`` is the direction out of the skin there. Two lines on a round skin can lie ``above``
    each other, as each follows it in straight pieces of its own, but not beside each other.
    """
    along = first[:, 1] - first[:, 0]
    length = np.linalg.norm(along, axis=1)
    along = along / length[:, None]
    facing = facing - np.sum(facing * along, axis=1)[:, None] * along
    facing = facing / np.linalg.norm(facing, axis=1)[:, None]
    ends = second - first.mean(axis=1, keepdims=True)
    low, high = np.zeros(len(first)), np.ones(len(first))
    for way, bound in ((along, 0.5 * length), (np.cross(facing, along), same), (facing, above)):
        start, end = np.einsum("nej,nj->en", ends, way)
        with np.errstate(divide="ignore", invalid="ignore"):
            crossed = (np.array([[-1.0], [1.0]]) * bound - start) / (end - start)
        low, high = np.maximum(low, np.fmin(*crossed)), np.minimum(high, np.fmax(*crossed))
    return low, high


def _ends(path, same):
    """Where a line ends, jumps or turns back. An outline that comes back to its start has no ends."""
    before, way = np.roll(path, 1, axis=0), path[:, 1] - path[:, 0]
    stops = np.linalg.norm(path[:, 0] - before[:, 1], axis=1) > same
    stops |= np.sum(way * np.roll(way, 1, axis=0), axis=1) < 0.0
    return np.concatenate([path[stops, 0], before[stops, 1]])


def _parting(first, second, sides, same, limit):
    """How much of what two lines share is only that one of them leaves the other smoothly.

    The rounded corner of a door stays beside a seam that ends where it begins, and 1.4 times as long
    up to twice the distance. Two drawings of one curve can be up to ``limit`` off it each, so lines
    part only where they get further from each other than both together.
    """
    apart = max(2.0 * limit, 2.0 * same)
    if not len(_ends(second, same)):        # an outline can start anywhere, also where they part
        first, second, sides = second, first, sides[::-1]
    way = [path[:, 1] - path[:, 0] for path in (first, second)]
    length = [np.linalg.norm(each, axis=1) for each in way]
    one, two = (np.concatenate(each) for each in zip(
        *_pairs(first.mean(axis=1), second, 0.5 * length[0] + 2.0 * apart)))
    kept = ~other_side(sides[0][one], sides[1][two]) & ((first is not second) | (one < two))
    one, two = one[kept], two[kept]
    along = np.abs(np.sum(way[0][one] * way[1][two], axis=1)) / (length[0][one] * length[1][two])
    start = np.cumsum(length[1]) - length[1]

    def beside(distance, same_way=_SAME_WAY):
        """The (from, to) of each run along the second line that has the first one within the distance."""
        low, high = _side_by_side(first[one], second[two], sides[0][one] + sides[1][two], distance, 2.0 * limit)
        kept = (high > low) & (along >= same_way)
        if not kept.any():
            return np.zeros((0, 2))
        low, high = (start[two[kept]] + share[kept] * length[1][two[kept]] for share in (low, high))
        order = np.argsort(low)
        low, high = low[order], np.maximum.accumulate(high[order])
        new = np.r_[True, low[1:] > high[:-1] + same]
        return np.stack([low[new], high[np.r_[new[1:], True]]], axis=1)

    near, twice = beside(same), beside(2.0 * same)
    ends = np.concatenate([_ends(first, same), _ends(second, same)])
    parting = 0.0
    for places in beside(apart, 0.5):
        inner, outer = (runs[(runs[:, 0] < places[1]) & (runs[:, 1] > places[0])] for runs in (near, twice))
        if not len(inner):
            continue
        reach = np.array([inner[0, 0], inner[-1, 1]])
        for end, place in enumerate(places):
            piece = np.searchsorted(start, place, side="right") - 1
            point = second[piece, 0] + (place - start[piece]) / length[1][piece] * way[1][piece]
            if np.linalg.norm(ends - point, axis=1).min(initial=np.inf) > 1.5 * apart:
                reach[end] += (reach[end] - outer[-end, end]) / (np.sqrt(2.0) - 1.0)
        kept = np.clip(inner, reach[0], max(reach))
        parting += np.sum(inner[:, 1] - inner[:, 0]) - np.sum(kept[:, 1] - kept[:, 0])
    return parting


def shared_stretch(rows, responses, limit):
    """(line, other line, length, place) of the longest stretch that two lines share, or None.

    ``rows`` are those that are added up, mirror images too. ``responses`` tells which dataset IDs
    have the same response: {dataset ID: anything that is equal then}. A line can also run over
    itself. ``limit`` is how far a line may be off the skin, in the units of the rows. Up to that,
    or 1% of the shorter line, two lines share a stretch because of how they were drawn.
    """
    lines = _lines(rows)
    if not lines:
        return None
    names, same = list(lines), _same_place(rows)
    datasets, paths, sides = zip(*lines.values())
    segments, outward = np.concatenate(paths), np.concatenate(sides)
    line = np.repeat(np.arange(len(names)), [len(path) for path in paths])
    answers = [responses[dataset] for dataset in datasets]
    response = np.array([answers.index(answer) for answer in answers])[line]
    step = segments[:, 1] - segments[:, 0]
    length = np.linalg.norm(step, axis=1)
    way = step / length[:, None]
    found = []
    for one, two in _pairs(segments.mean(axis=1), segments, 0.5 * length + same + 2.0 * limit):
        kept = (one < two) & (response[one] == response[two])
        one, two = one[kept], two[kept]
        kept = (np.abs(np.sum(way[one] * way[two], axis=1)) >= _SAME_WAY) & ~other_side(outward[one], outward[two])
        one, two = one[kept], two[kept]
        low, high = _side_by_side(segments[one], segments[two], outward[one] + outward[two], same, 2.0 * limit)
        kept = high > low
        found.append(np.stack(
            [line[one], line[two], two, (low + high) / 2.0, (high - low) * length[two]], axis=1)[kept])
    found = np.concatenate(found)
    if not len(found):
        return None
    pairs, pair = np.unique(found[:, :2].astype(int), axis=0, return_inverse=True)
    shared, whole = np.bincount(pair.ravel(), found[:, 4]), np.bincount(line, length)
    allowed = np.maximum(10.0 * same, np.minimum(limit, 0.01 * whole[pairs].min(axis=1)))
    for worst in np.argsort(allowed - shared, kind="stable"):
        if shared[worst] <= allowed[worst]:
            return None
        both = pairs[worst]
        shared[worst] -= _parting(*(paths[each] for each in both), [sides[each] for each in both], same, limit)
        if shared[worst] > allowed[worst]:
            break
    else:
        return None
    _one, _two, segment, share, _length = max(found[pair.ravel() == worst], key=lambda each: each[4])
    place = segments[int(segment), 0] + share * step[int(segment)]
    return names[pairs[worst, 0]], names[pairs[worst, 1]], float(shared[worst]), place


def _line_images(rows, same, axis):
    """(lines whose mirror image is missing in the file, those that it holds in part)"""
    lines = _lines(rows)
    if not lines:
        return set(), ()
    boxes = {key: (path.min(axis=(0, 1)), path.max(axis=(0, 1))) for key, (_d, path, _out) in lines.items()}
    keys = list(lines)
    low, high = (np.array([boxes[key][side] for key in keys]) for side in (0, 1))
    datasets = np.array([lines[key][0] for key in keys])
    missing, covered = set(), []
    signs, across = _signs(axis), MIRROR_AXES.index(axis)
    for key, (dataset, path, outward) in lines.items():
        image, out = path * signs, _of_spots(outward * signs)
        height = _facet_height(path)
        reach = same + 2.0 * height
        bottom, top = image.min(axis=(0, 1)) - reach, image.max(axis=(0, 1)) + reach
        beside = [keys[index] for index in np.flatnonzero(
            (datasets == dataset) & np.all((low <= top) & (high >= bottom), axis=1))]
        # The ends count too, as a line can reach further on one side.
        points, ends = _spots(image), np.array([image[0, 0], image[-1, 1]])
        weights = np.r_[np.repeat(np.linalg.norm(image[:, 1] - image[:, 0], axis=1), 8), 0.0, 0.0]
        there = np.zeros(len(points), bool)
        if beside:
            there = _near(points, np.concatenate([lines[other][1] for other in beside]), same,
                          (out, np.concatenate([lines[other][2] for other in beside])))
        closed = np.linalg.norm(ends[1] - ends[0]) <= same
        for other in beside:
            if there.all():
                break
            _dataset, twin, twin_out = lines[other]
            twin_ends = np.array([twin[0, 0], twin[-1, 1]])
            meets = closed or np.linalg.norm(
                ends[:, None] - twin_ends, axis=2).min(axis=1).max() <= same
            if meets and _near(points, twin, same + height + _facet_height(twin), (out, twin_out)).all():
                there[:] = True
        if there.all():
            continue
        missing.add(key)
        crosses = path[..., across].min() < -same and path[..., across].max() > same
        if crosses or np.sum(weights[there]) > _CROSSING * np.sum(weights):
            covered.append(key)
    return missing, tuple(covered)


def _taken(tree, tree_sides, places, sides, same):
    """Which places have one of the tree's points, unless it is on the other side of a sheet."""
    distance, nearest = tree.query(places)
    found = distance <= same
    # Several can be at one place.
    for index in np.flatnonzero(found)[other_side(sides[found], tree_sides[nearest[found]], _OPPOSITE)]:
        there = tree.query_ball_point(places[index], same)
        found[index] = not other_side(sides[index], tree_sides[there], _OPPOSITE).all()
    return found


def _point_images(rows, same, axis):
    from scipy.spatial import cKDTree

    if not rows:
        return set()
    places = np.array([[row["x"], row["y"], row["z"]] for row in rows], float)
    outward, signs = _outward(rows), _signs(axis)
    datasets = np.array([str(row["dataset_id"]) for row in rows])
    missing = set()
    for dataset in dict.fromkeys(datasets):
        members = np.flatnonzero(datasets == dataset)
        there = _taken(cKDTree(places[members]), outward[members],
                       places[members] * signs, outward[members] * signs, same)
        missing.update(str(rows[index]["placement_id"]) for index in members[~there])
    return missing


def ids_without_image(rows, kind):
    """{axis: the placements whose mirror image the file does not hold, in file order}"""
    if not rows:
        return {}
    same, key = _same_place(rows), "placement_id" if kind == "point" else "line_id"
    names = tuple(dict.fromkeys(str(row[key]) for row in rows))
    found = {}
    for axis in MIRROR_AXES:
        missing = _point_images(rows, same, axis) if kind == "point" else _line_images(rows, same, axis)[0]
        found[axis] = tuple(name for name in names if name in missing)
    return found


def _image_of_point(row, axis):
    return {**row, **{key: 0.0 - row[key] for key in (axis, f"n{axis}", f"roll_{axis}")}}


def _turned_around(group):
    """The same line from its end to its start: its drawing's right side is where the left was."""
    turned = []
    for index, row in enumerate(reversed(group), 1):
        copy = {**row, "segment_index": index}
        for end, other in (("1", "2"), ("2", "1")):
            copy.update({f"{axis}{end}": row[f"{axis}{other}"] for axis in "xyz"})
            copy.update({f"n{end}{axis}": row[f"n{other}{axis}"] for axis in "xyz"})
        turned.append(copy)
    return turned


def _image_of_line(group, axis):
    """The image runs the other way, so that its cut is the mirror image of the drawn one."""
    return [{**row, **{key: 0.0 - row[key] for key in (f"{axis}1", f"{axis}2", f"n1{axis}", f"n2{axis}")}}
            for row in _turned_around(group)]


def flip_drawings(rows, datasets):
    """The line rows, with the left and right of the 2-D drawing swapped for ``datasets``."""
    if not datasets:
        return list(rows)
    result = []
    for _line_id, group in groupby(rows, key=lambda row: str(row["line_id"])):
        group = list(group)
        result.extend(_turned_around(group) if str(group[0]["dataset_id"]) in datasets else group)
    return result


def with_images(rows, every_row, kind, axes):
    """The rows in use, followed by the mirror images of those in ``axes``, {dataset ID: axis}.

    ``every_row`` is the whole file. A placement that is left out there still
    keeps its place, so an image does not bring it back.
    """
    if not axes or not rows:
        return list(rows)
    key = "placement_id" if kind == "point" else "line_id"
    used, missing = {str(row[key]) for row in rows}, set()
    for axis in dict.fromkeys(axes.values()):
        relevant = [row for row in every_row if axes.get(str(row["dataset_id"])) == axis]
        if kind == "point":
            missing |= _point_images(relevant, _same_place(every_row), axis)
            continue
        without, covered = _line_images(relevant, _same_place(every_row), axis)
        missing |= without
        covered = [name for name in covered if name in used]
        if covered:
            raise ValueError(
                f"The mirror image of {_names(covered)} would lie over a line that is there already, "
                f"which would then count twice. Give a stretch along {axis} = 0 a line name of its own, "
                f"split a line that crosses {axis} = 0 there, or uncheck Mirror.")
    names = {str(row[key]) for row in every_row}
    groups = {}
    for row in rows:
        if str(row["dataset_id"]) in axes and str(row[key]) in missing:
            groups.setdefault(str(row[key]), []).append(row)
    images = []
    for name, group in groups.items():
        image_name, axis = name + SUFFIX, axes[str(group[0]["dataset_id"])]
        while image_name in names:
            image_name += SUFFIX
        names.add(image_name)
        for copy in ([_image_of_point(group[0], axis)] if kind == "point" else _image_of_line(group, axis)):
            images.append({**copy, key: image_name, "_mirror_of": name, "_mirror_axis": axis})
    return [*rows, *images]


def image_questions(rows, kind, scale):
    """What to check about the mirror images in ``rows``: any that may count something twice."""
    from scipy.spatial import cKDTree

    if kind == "point":
        key, places = "placement_id", np.array([[row["x"], row["y"], row["z"]] for row in rows], float)
        ends = np.stack([places, places], axis=1)
    else:
        key = "line_id"
        ends = np.array([[[row[f"{axis}{end}"] for axis in "xyz"] for end in "12"] for row in rows], float)
        places = ends.mean(axis=1)
    images, images_of = {}, {}
    for index, row in enumerate(rows):
        if "_mirror_of" in row:
            images.setdefault(str(row[key]), []).append(index)
            images_of[str(row[key])] = str(row["_mirror_of"])
    questions, near, outward = [], {}, _outward(rows)
    for name, members in images.items():
        axis = rows[members[0]]["_mirror_axis"]
        # The image of what is on a fin's side is on the other side, however thin the fin is.
        if 2.0 * np.abs(ends[members][..., MIRROR_AXES.index(axis)]).max() * scale < NEAR_ITSELF_M and not other_side(
                outward[members], outward[members] * _signs(axis), _OPPOSITE).all():
            near[images_of[name]] = axis
    for axis in dict.fromkeys(near.values()):
        names = [name for name in near if near[name] == axis]
        one = len(names) == 1
        questions.append(
            f"{len(names)} {kind}{' lies' if one else 's lie'} less than {500.0 * NEAR_ITSELF_M:g} mm "
            f"from {axis} = 0, so {'it counts' if one else 'each counts'} twice, once on each "
            f"side ({_names(names)}). Where there is only one, set its {axis} to 0.")
    same = _same_place(rows)
    datasets = np.array([str(row["dataset_id"]) for row in rows])
    placed = np.array(["_mirror_of" not in row for row in rows])
    # Both sides may be in the file, measured or digitized one by one.
    beside = np.zeros(len(rows), bool)
    for dataset in dict.fromkeys(datasets[~placed]):
        drawn, mirrored = (np.flatnonzero((datasets == dataset) & which) for which in (placed, ~placed))
        spots = np.concatenate([ends[mirrored], places[mirrored, None]], axis=1)
        beside[mirrored] = _near(
            spots.reshape(-1, 3), ends[drawn], NEAR_ITSELF_M / scale,
            (np.repeat(outward[mirrored], 3, axis=0), outward[drawn])).reshape(-1, 3).all(axis=1)
    taken, doubled, given = {}, {}, {}
    for name, members in images.items():
        dataset = datasets[members[0]]
        if beside[members].all() and images_of[name] not in near:
            given.setdefault(dataset, []).append(images_of[name])
        if dataset not in taken:
            others = placed & (datasets != dataset)
            taken[dataset] = (cKDTree(places[others]), outward[others]) if others.any() else None
        if taken[dataset] and _taken(*taken[dataset], places[members], outward[members], same).all():
            doubled.setdefault(dataset, []).append(images_of[name])
    for dataset, names in given.items():
        questions.append(
            f"The mirror image of {len(names)} {kind}{'' if len(names) == 1 else 's'} of {dataset} "
            f"({_names(names)}) lies less than {1000.0 * NEAR_ITSELF_M:g} mm from another {kind} of "
            f"{dataset}. If the file holds both sides already, each counts twice: uncheck Mirror.")
    for dataset, names in doubled.items():
        questions.append(
            f"The mirror image of {len(names)} {kind}{'' if len(names) == 1 else 's'} of {dataset} "
            f"({_names(names)}) lies where another part already has a {kind}. If that part is the "
            "same feature on the other side, it counts twice: turn off one of the two.")
    return questions
