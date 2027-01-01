"""The round body in a mesh, such as that of a rocket with fins, solved by GHOST.

A cut along the axis, between the fins, shows the outline of the body. The estimate from a mesh
misses waves that run along and around such a body, above all near the nose and the tail. GHOST's
solver for bodies of revolution has them, so it gives the body, and the estimate gives what the
fins add to it. See "Round body" in GRIM_Backend/docs/PO_SOLVER_METHOD.md.
"""
import math
from functools import lru_cache
from typing import NamedTuple

import numpy as np

from GRIM_Backend.geometry.orientation import welded

# Cuts around the axis that are tried. Fins stand at even angles, so these are at odd ones.
_CUTS = 29
# How far, per body size, a corner may lie off the outline and still be on the round body.
_ON_THE_BODY = 1e-3
# How much farther a piece of its skin may, in depths of the flat sides of the mesh. A flat that the body
# really has lies deeper.
_FLATS_DEEP = 2.0
# How much more than the skin turns over such a piece it may lean from the skin, and how much in all, in radians.
# At a pointed tip few triangles meet, and they lean a lot.
_LEANS, _MOST_LEANT = math.radians(5.0), math.radians(60.0)
# What share of the round body the mesh must show; the feet of fins and wings hide the rest.
_LEAST_SHOWN = 0.6
# Triangles that the search looks at; a finer mesh is thinned out for it.
_MOST_TRIED = 20_000
# How many times three triangles are tried for the axis, and how many others tell which line is the best.
_THREES, _JUDGES = 2000, 500
# How far apart, per body size, two solids may lie and still count as joined: the play of a shoulder
# in its bore, or between two flat faces.
_PLAY = 2e-3
# Two points of an outline that are this near to each other, per body size, are one where solids join.
_SAME = 2.5e-4
# A point this near to the axis, per body size, is on it.
_ON_THE_AXIS = 1e-6
# Triangles are looked at in a number of points: up to this extent, per body size, in this number squared.
_LOOKED_AT = ((0.02, 1), (0.1, 6), (np.inf, 16))
# Skin all the way around the axis but outside the body, per surface of the body: with more of it, the
# body that was found is only a part.
_MOST_LEFT = 0.05
# An axis this near to one of the mesh, in radians, and per body size, is that one.
_NEARLY_STRAIGHT = 5e-5
# How far the outline may be off the mesh where points are left out, in wavelengths.
NEAR = 1e-3
# Elements of the outline for GHOST. Its own 20 change the average near the nose by up to 0.03 dB.
_PER_WAVELENGTH = 12
# Seconds that GHOST took on four processors for a frequency, for each element that is not on a
# straight tube in each mode, and for each pair of elements in each mode. These told 0.7 to 1.3 times
# what it took: three rockets, 0.6 to 3 m long, and a body without a straight part, 0.5 to 20 GHz.
_START, _PER_BENT, _PER_PAIR = 1.2, 8.5e-4, 7.0e-7


class PartsApart(ValueError):
    """Round solids on one axis that do not join: how long the longest is, and all of them together."""

    def __init__(self, longest, whole):
        self.longest, self.whole = longest, whole
        super().__init__(self.told(""))

    def told(self, unit, scale=1.0):
        """What is wrong, with the lengths in this ``unit``, which is ``scale`` of those of the mesh."""
        if self.longest > 0.995 * self.whole:
            return "A round part inside or around the longest one lies apart from it. Draw them so that they touch."
        return (f"The round parts of this mesh lie apart: the longest is {self.longest / scale:.4g} of "
                f"{self.whole / scale:.4g} {unit}".rstrip() + " long. Draw them so that they touch.")


class RoundBody(NamedTuple):
    """A body of revolution in the frame and units of its mesh.

    ``outline`` holds points (radius, height) from one end of the axis to the other, from the
    top down. The height counts from ``foot`` along ``axis``. ``skin`` numbers what covers the
    piece after each point but the last. ``shown`` is the share of its surface in the mesh, and
    ``mixed`` the share of that on which the skin is not the one of the outline. The mesh has
    about so many flat ``sides`` around it. ``drawn`` numbers the triangles of the mesh that
    are those of the body, if it is made of several solids; it is empty otherwise.
    """

    axis: np.ndarray
    foot: np.ndarray
    outline: np.ndarray
    skin: np.ndarray
    shown: float
    mixed: float
    sides: int
    drawn: np.ndarray = np.zeros(0, int)


def across(axis):
    """Two directions square to ``axis`` and to each other, right-handed with it."""
    one = np.cross(axis, np.eye(3)[np.argmin(np.abs(axis))])
    one /= np.linalg.norm(one)
    return one, np.cross(axis, one)


def _straight(axis, foot):
    """The same line, on an axis of the mesh if it is nearly one, and pointing up along it.

    The mesh is one unit large.
    """
    main = np.argmax(np.abs(axis))
    axis = np.copysign(1.0, axis[main]) * axis / np.linalg.norm(axis)
    if np.linalg.norm(axis - np.eye(3)[main]) < _NEARLY_STRAIGHT:
        axis = np.eye(3)[main]
    foot = foot - (foot @ axis) * axis
    return axis, np.where(np.abs(foot) < _NEARLY_STRAIGHT, 0.0, foot)


@lru_cache(maxsize=None)
def _in_a_triangle(count):
    """Points in a triangle, each as the shares of its corners: the middles of ``count`` squared alike parts."""
    whole = 3 * count
    return np.array([[one, two, whole - one - two] for first in (1, 2) for one in range(first, whole, 3)
                     for two in range(first, whole - one, 3)]) / whole


def _faces_around(axis, foot, middle, normals):
    """Which triangles face around the axis, as the sides of a fin do and those of a round body do not."""
    around = np.cross(axis, middle - foot)
    around /= np.maximum(np.linalg.norm(around, axis=1), 1e-300)[:, None]
    return np.abs(np.einsum("ij,ij->i", normals, around)) >= 0.2


def _fitted_axis(axis, foot, triangles, normals, area, near=False):
    """The line near this one that the most normals of the skin meet, as those of a round body do.

    ``near`` is for a line that is nearly right already: other skin counts next to nothing then.
    """
    # The middles of the sides stand for a whole triangle: so it doesn't matter how a face is cut into them.
    lever = np.cross(0.5 * (triangles + triangles[:, [1, 2, 0]]), normals[:, None])
    summed, squared = lever.sum(axis=1), np.einsum("tci,tcj->tij", lever, lever).reshape(-1, 9)
    corner = np.cross(triangles, normals[:, None])
    # How far beside the line a normal may pass and still count, from step to step.
    for limit in (0.003,) * 4 if near else (0.1, 0.03, 0.01, 0.003, 0.003):
        moment = np.cross(foot, axis)
        # The distance of the axis from the lines through each triangle, along its normal.
        apart = (normals @ moment)[:, None] + corner @ axis
        least, most = apart.min(axis=1), apart.max(axis=1)
        # The nearest line, or the middle one. That is right for the wide faces of a coarse tube, too, and tells
        # them from a wing, whose large triangles all have some line that meets the axis.
        apart = 0.5 * np.abs(least + most) if near else np.maximum(np.maximum(least, -most), 0.0)
        apart /= np.maximum(np.linalg.norm(np.cross(normals, axis), axis=1), 0.05)
        weight = area / (1.0 + (apart / limit) ** 2) ** (2 if near else 1)
        turning = (weight @ squared).reshape(3, 3)
        both = np.einsum("t,ti,tj->ij", weight, summed, normals)
        moving = np.linalg.pinv(np.einsum("t,ti,tj->ij", 3.0 * weight, normals, normals), rcond=1e-9)
        _, found = np.linalg.eigh(turning - both @ moving @ both.T)
        axis = found[:, np.argmax(np.abs(found.T @ axis))]
        moment = -moving @ both.T @ axis
        foot = np.cross(axis, moment)
    apart = normals @ moment + summed @ axis / 3.0
    met = np.abs(apart) < 0.01 * np.maximum(np.linalg.norm(np.cross(normals, axis), axis=1), 0.05)
    return axis, foot, float(area[met].sum() / area.sum())


def _axes_of_three(triangles, normals, area):
    """The best lines that three triangles tell, if these belong to the same tube or cone.

    The normals of a tube or a cone make one angle with its axis, and meet it. Large fins and wings, which pull
    at a line that is fitted to all of the skin, make no difference here.
    """
    drawn = np.random.default_rng(0).choice(len(area), 3 * _THREES + _JUDGES, p=area / area.sum())
    some, judges = drawn[:3 * _THREES].reshape(-1, 3), drawn[3 * _THREES:]
    one, two, three = np.moveaxis(normals[some], 1, 0)
    axis = np.cross(one - two, one - three)
    length = np.linalg.norm(axis, axis=1)
    some, axis = some[length > 0.01], axis[length > 0.01] / length[length > 0.01, None]
    # Each normal and the axis span a plane through both. The foot lies in all three planes, and square to the axis.
    beside = np.cross(normals[some], axis[:, None])
    planes = np.concatenate([beside, axis[:, None]], axis=1)
    apart = np.concatenate([np.einsum("tij,tij->ti", beside, triangles[some].mean(axis=2)),
                            np.zeros((len(some), 1))], axis=1)
    foot = np.einsum("tij,tj->ti", np.linalg.pinv(planes, rcond=1e-6), apart)
    # How near the normals of the others meet each line, as in the fit.
    beside = np.cross(axis[:, None], normals[judges])
    apart = np.einsum("jcx,tjx->tjc", triangles[judges], beside) - np.einsum("tx,tjx->tj", foot, beside)[..., None]
    apart = 0.5 * np.abs(apart.min(axis=2) + apart.max(axis=2))
    apart /= np.maximum(np.linalg.norm(beside, axis=2), 0.05)
    # A round body has skin on every side of its axis, a wing on two: the direction with less of it counts.
    around = np.einsum("tj,tjx,tjy->txy", (1.0 + (apart / 0.003) ** 2) ** -2.0, beside, beside)
    return [(axis[best], foot[best]) for best in np.argsort(-np.linalg.eigvalsh(around)[:, 1])[:3]]


def _likely_axes(triangles, normals, area):
    """The lines that may be the axis, the likeliest first."""
    middle = triangles.mean(axis=1)
    center = area @ middle / area.sum()
    corners = triangles - center
    summed = corners.sum(axis=1)
    spread = (np.einsum("t,tci,tcj->ij", area, corners, corners)
              + np.einsum("t,ti,tj->ij", area, summed, summed))
    tried = [(axis, center) for axis in np.linalg.eigh(spread)[1].T]
    tried += [(axis, foot) for axis in np.eye(3) for foot in (center, np.zeros(3))]
    found = [_fitted_axis(axis, foot, triangles, normals, area) for axis, foot in tried]
    lines = {}
    for axis, foot, met in found:
        axis, foot = _straight(axis, foot)
        # An axis of the mesh goes first where others are as good, as in a sphere.
        lines.setdefault(tuple(np.round([*axis, *foot], 3)), (met + 0.01 * (axis.max() == 1.0), axis, foot))
    likely = [each[1:] for each in sorted(lines.values(), key=lambda each: -each[0])][:3]
    for axis, foot in _axes_of_three(triangles, normals, area):
        axis, foot = _straight(*_fitted_axis(axis, foot, triangles, normals, area, near=True)[:2])
        if all(np.abs(np.subtract((axis, foot), other)).max() > 1e-3 for other in likely):
            likely.append((axis, foot))
    return likely


def _cut(corner, radius, height, turn, angle):
    """The outlines in a half plane from the axis, each with the triangles of its pieces.

    ``corner`` numbers the corners of the triangles, whose distance from the axis, height along it
    and ``turn`` around it are given. The first outlines go from the axis to the axis, from the top
    down, the longest first. Then come those of rings, all the way around. The solid lies to the right
    of each of them.
    """
    away = angle - turn
    beside, out = radius * np.sin(away), radius * np.cos(away)
    above = beside >= 0.0
    side = above[corner]
    crossed = np.flatnonzero(side.any(axis=1) & ~side.all(axis=1))
    # Triangles without a surface have a corner twice.
    crossed = crossed[(corner[crossed] != corner[crossed][:, [1, 2, 0]]).all(axis=1)]
    if not len(crossed):
        return []
    # The two sides of each triangle that cross the plane, and where.
    begin, end = corner[crossed], corner[crossed][:, [1, 2, 0]]
    row, column = np.nonzero(above[begin] != above[end])
    one, two = begin[row, column], end[row, column]
    rises = np.where(above[two], 1, -1).reshape(-1, 2)
    one, two = np.minimum(one, two), np.maximum(one, two)
    share = beside[one] / (beside[one] - beside[two])
    outward = out[one] + share * (out[two] - out[one])
    # Between two corners the flat triangle lies a bit inside the round body.
    round_ = radius[one] + share * (radius[two] - radius[one])
    near = (out[one] > 0.8 * radius[one]) & (out[two] > 0.8 * radius[two])
    points = np.stack([np.where(near, round_, outward), height[one] + share * (height[two] - height[one])], axis=1)
    number = np.unique(one * len(radius) + two, return_inverse=True)[1].ravel()
    outward, points, number = (value.reshape(-1, 2, *value.shape[1:]) for value in (outward, points, number))
    outside = outward > _ON_THE_AXIS
    ends = np.flatnonzero(outside[:, 0] != outside[:, 1])
    at = {}
    for piece, pair in enumerate(number.tolist()):
        for each in pair:
            at.setdefault(each, []).append(piece)

    def beyond(piece, knot):
        """The piece of the same solid on the other side of this knot, or None."""
        here = at[knot]
        if len(here) == 2:
            return here[here[0] == piece]
        # Solids that share corners meet here. A solid lies to the right of the way from where its
        # triangles rise through the plane to where they fall: counterclockwise between a piece that
        # falls here and one that rises. Of two faces on each other each keeps to its own solid.
        end = [int(number[each, 0] != knot) for each in here]
        ways = [points[each, 1 - far] - points[each, far] for each, far in zip(here, end)]
        rise = [int(rises[each, far]) for each, far in zip(here, end)]
        turned = [math.atan2(way[1], way[0]) - 1e-3 * up for way, up in zip(ways, rise)]
        order = np.argsort(np.mod(turned, 2.0 * math.pi)).tolist()
        own = here.index(piece)
        other = order[(order.index(own) - rise[own]) % len(order)]
        return here[other] if rise[other] == -rise[own] else None

    lines, used = [], set()
    for piece in ends.tolist():
        if piece in used:
            continue
        used.add(piece)
        far = int(outside[piece, 1])
        (inner, outer), (low, high) = points[piece, [1 - far, far]], outward[piece, [1 - far, far]]
        line, faces = [(0.0, inner[1] + low / (low - high) * (outer[1] - inner[1])), tuple(outer)], [piece]
        knot = int(number[piece, far])
        while (piece := beyond(piece, knot)) is not None and piece not in used:
            used.add(piece)
            far = int(number[piece, 0] == knot)
            faces.append(piece)
            knot = int(number[piece, far])
            if not outside[piece, far]:
                low, high = outward[piece, far], outward[piece, 1 - far]
                last = points[piece, 1 - far, 1]
                line.append((0.0, last + high / (high - low) * (points[piece, far, 1] - last)))
                lines.append((np.array(line), crossed[faces]))
                break
            line.append(tuple(points[piece, far]))
    lines = [(line, faces) if line[0, 1] > line[-1, 1] else (line[::-1], faces[::-1]) for line, faces in lines]
    lines.sort(key=lambda each: -np.ptp(each[0][:, 1]))
    for first in np.flatnonzero(outside.all(axis=1)).tolist():
        if first in used:
            continue
        line, faces, piece, knot = [], [], first, int(number[first, 0])
        while piece is not None and piece not in used:
            used.add(piece)
            far = int(number[piece, 0] == knot)
            line.append(points[piece, 1 - far])
            faces.append(piece)
            knot = int(number[piece, far])
            piece = beyond(piece, knot)
        if piece == first and len(faces) > 2:
            line, faces = np.array([*line, line[0]]), crossed[faces]
            turned = np.sum(line[:-1, 0] * line[1:, 1] - line[1:, 0] * line[:-1, 1])
            lines.append((line, faces) if turned < 0.0 else (line[::-1], faces[::-1]))
    lines = [_without_spikes(*_unfolded(line, faces)) for line, faces in lines]
    return [each for each in lines if np.ptp(each[0], axis=0).max() > _SAME]


def _unfolded(line, faces):
    """The outline without its ways into a joint and back out, whose two sides lie on each other.

    The mesh reader drops triangles that two solids have in common. What is left makes one solid of them.
    """
    place = np.unique(np.round(line, 9), axis=0, return_inverse=True)[1].ravel()
    if place.max() > len(line) - 2 - (line[0, 0] > 0.0):
        return line, faces
    kept, begin, now = [], [], 0
    while now < len(line):
        kept.append(now)
        for back in np.flatnonzero(place == place[now])[:0:-1]:
            fold = line[now:back + 1]
            length = np.linalg.norm(np.diff(fold, axis=0), axis=1).sum()
            area = 0.5 * abs(np.sum(fold[:-1, 0] * fold[1:, 1] - fold[1:, 0] * fold[:-1, 1]))
            if length > _PLAY and area < 0.5 * _SAME * length:
                now = back
                break
        begin.append(now)
        now += 1
    return line[kept], faces[begin[:-1]]


def _without_spikes(line, faces):
    """The outline without the ways along a face and back, and without pieces of next to no length."""
    side = np.diff(line, axis=0)
    long = np.linalg.norm(side, axis=1)
    if (long > 1e-6).all() and (np.einsum("ij,ij->i", side[1:], side[:-1]) > -0.9999 * long[1:] * long[:-1]).all():
        return line, faces
    line, faces, now = list(line), list(faces), 1
    while now < len(line) - 1:
        before, after = line[now] - line[now - 1], line[now + 1] - line[now]
        one, two = math.hypot(*before), math.hypot(*after)
        if min(one, two) > 1e-6 and before @ after > -0.9999 * one * two:
            now += 1
            continue
        del line[now], faces[now - 1 if one <= two else now]
        now = max(now - 1, 1)
    return np.array(line), np.array(faces)


def _dotted(line, step):
    """Points along the line, its corners among them, and the piece that each is on."""
    side = np.diff(line, axis=0)
    count = np.maximum(1, np.ceil(np.linalg.norm(side, axis=1) / step)).astype(int)
    piece = np.repeat(np.arange(len(side)), count)
    place = (np.arange(len(piece)) - np.repeat(np.cumsum(count) - count, count)) / count[piece]
    return (np.concatenate([line[piece] + place[:, None] * side[piece], line[-1:]]),
            np.append(piece, len(side) - 1))


def _within(line, points, skin=_ON_THE_BODY):
    """Which points (radius, height) lie in the solid with this outline, or on its skin."""
    inside = _nearest_on(line, points)[1] <= skin
    (r1, h1), (r2, h2) = line[:-1].T, line[1:].T
    left = np.flatnonzero(~inside)
    for some in np.split(left, range(4096, len(left), 4096)):
        radius, height = points[some, :1], points[some, 1:]
        crosses = (h1 > height) != (h2 > height)
        at = r1 + (height - h1) / np.where(h1 == h2, 1.0, h2 - h1) * (r2 - r1)
        inside[some] = (crosses & (at > radius)).sum(axis=1) % 2 == 1
    return inside


def _holds(line, other, skin=_ON_THE_BODY):
    """Whether the other outline lies in the solid with this one, or on its skin."""
    return bool(_within(line, _dotted(other, 5.0 * _PLAY)[0], skin).all())


def _nearest_on(line, points):
    """The nearest point of the line to each of these, how far it is, and the piece that it is on.

    Of two that are as near it is the one farther along the line.
    """
    from scipy.spatial import cKDTree

    dots, on = _dotted(line, 0.25 * _PLAY)
    piece = np.clip(on[cKDTree(dots).query(points)[1]][:, None] + [1, 0, -1], 0, len(line) - 2)
    begin, along = line[piece], line[piece + 1] - line[piece]
    share = np.einsum("ijk,ijk->ij", points[:, None] - begin, along) / np.maximum(
        np.einsum("ijk,ijk->ij", along, along), 1e-300)
    spots = begin + np.clip(share, 0.0, 1.0)[..., None] * along
    away = np.linalg.norm(spots - points[:, None], axis=2)
    nearest = np.arange(len(points)), away.argmin(axis=1)
    return spots[nearest], away[nearest], piece[nearest]


def _crossing(points, away, other, on, allowed):
    """Where the way over these points first goes into the solid with the other outline, or None.

    ``away`` and ``on`` tell how far each point is from that outline, and the piece of it that is next;
    ``allowed`` which points it may go in after. Returns the point before, the place and the piece.
    """
    step = np.diff(points, axis=0)
    long = np.linalg.norm(step, axis=1)
    near = np.flatnonzero(allowed[:-1] & (away[:-1] + away[1:] <= long + 1e-6) & (long > 0.0))
    if not len(near):
        return None
    piece = np.clip(np.concatenate([on[near], on[near + 1]]).reshape(2, -1, 1) + [-1, 0, 1], 0, len(other) - 2)
    piece = np.concatenate(piece, axis=1)
    begin, along = other[piece], other[piece + 1] - other[piece]
    way, apart = step[near][:, None], begin - points[near][:, None]
    cross = lambda one, two: one[..., 0] * two[..., 1] - one[..., 1] * two[..., 0]
    turned = cross(way, along)
    # The solid is on the right of its outline. Faces that lie on each other cross at next to no angle.
    into = turned > 0.01 * long[near][:, None] * np.linalg.norm(along, axis=-1)
    turned = np.where(into, turned, 1.0)
    share, place = cross(apart, along) / turned, cross(apart, way) / turned
    # In single precision, a way that begins on a face may do so some 1e-7 behind it.
    gone = np.append(0.0, np.cumsum(long))
    least = np.where(gone[near] < 1e-9, -1e-6 / long[near], 0.0)[:, None]
    share = np.where(into & (share >= least) & (share <= 1.0) & (place >= 0.0) & (place <= 1.0), share, 2.0)
    for first in np.flatnonzero((share <= 1.0).any(axis=1)).tolist():
        which = int(share[first].argmin())
        before, part = near[first], share[first, which]
        # Where it only touches a corner, it is not in that solid a little farther on.
        onward = gone[before] + part * long[before] + 0.5 * _SAME
        onward = np.array([[np.interp(onward, gone, points[:, 0]), np.interp(onward, gone, points[:, 1])]])
        if _within(other, onward, 2e-6)[0]:
            return before, points[before] + part * step[before], piece[first, which]
    return None


def _goes_in(own, other, piece, spot):
    """Whether the way along the other outline goes on from this spot into the solid with the outline ``own``."""
    ahead = np.concatenate([spot[None], other[piece + 1:]])
    if other[0, 0] > 0.0:
        # The outline of a ring comes back to where it begins.
        ahead = np.concatenate([ahead, other[1:piece + 1], spot[None]])
    points = _dotted(ahead, 0.25 * _PLAY)[0]
    points = points[np.logical_and.accumulate(_within(own, points, 0.5 * _SAME))]
    return bool((_nearest_on(own, points)[1] > _SAME).any())


def _meeting(line, others, last, own):
    """Where the way along ``line`` first meets another outline from outside, or None.

    The one numbered ``last`` was left at the start of the line, so it counts once the way has been
    clear of it. One that goes on inside of this solid, whose whole outline is ``own``, is not met there.
    Returns the piece of the line, the point, the number of the other outline, its piece and the point
    there.
    """
    points, piece = _dotted(line, 0.25 * _PLAY)
    side = np.diff(line, axis=0)[piece]
    onward = side / np.maximum(np.linalg.norm(side, axis=1), 1e-300)[:, None]
    outward = np.stack([-onward[:, 1], onward[:, 0]], axis=1)
    begun = np.maximum.accumulate(np.linalg.norm(points - points[0], axis=1) >= _SAME) | (last is None)
    gone = np.append(0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1)))
    best = None
    for number, other in others.items():
        spots, away, on = _nearest_on(other, points)
        toward, ahead = (np.einsum("ij,ij->i", spots - points, way) for way in (outward, onward))
        # A layer thinner than the play is clear at half the distance that the way gets from it.
        play = _PLAY
        if number == last:
            # A band farther off the skin than it is thick comes near again, but not as near.
            farthest = int(np.argmax(away))
            # Faces that lie on each other all the way are never clear of each other.
            play = max(2e-6, min(_PLAY, 0.5 * (away[farthest] + away[farthest:].min())))
        # What lies behind has been passed, as where a sleeve begins at a joint.
        meets = begun & (away < play) & (toward >= -0.5 * away - 1e-6) & (ahead >= -0.1 * away - 1e-6)
        allowed = np.ones(len(points), bool)
        if number == last:
            clear = np.flatnonzero(away >= play)
            meets[:clear[0] if len(clear) else len(meets)] = False
            allowed = np.maximum.accumulate(away) >= 0.5 * _SAME
        found = []
        while meets.any():
            first = int(np.argmax(meets))
            if not _goes_in(own, other, on[first], spots[first]):
                break
            passed = np.flatnonzero(~meets[first:])
            meets[:first + passed[0] if len(passed) else len(meets)] = False
        if meets.any():
            # In single precision, two faces on each other are up to some 1e-7 apart.
            while first + 1 < len(points) and away[first + 1] < away[first] - 2e-6:
                first += 1
            found = [(gone[first] + away[first], (piece[first], points[first], number, on[first], spots[first]))]
        crossed = _crossing(points, away, other, on, allowed)
        while crossed is not None and _goes_in(own, other, crossed[2], crossed[1]):
            # The other one stands out by less than the play there, and goes on inside.
            allowed[:crossed[0] + 1] = False
            crossed = _crossing(points, away, other, on, allowed)
        if crossed is not None:
            before, spot, into = crossed
            reached = gone[before] + np.linalg.norm(spot - points[before])
            if not found or reached <= found[0][0] + 0.25 * _PLAY:
                found = [(reached, (piece[before], spot, number, into, spot))]
        # Of two that are met at the same place, such as the end of a tube and a plate in it, the nearer one.
        if found and (best is None or found[0][0] < best[0] - 1e-9):
            best = found[0]
    return best and best[1]


def _touching(solids):
    """The solids on the axis, and the rings that touch them or each other there: no ring wing on struts."""
    rings = [each for each in solids if each[0][0, 0] > 0.0]
    solids = [each for each in solids if each[0][0, 0] == 0.0]
    for _ in range(len(rings)):
        near = [any(_nearest_piece(line, _dotted(ring, _PLAY)[0])[0].min() <= _PLAY for line, _ in solids)
                for ring, _ in rings]
        solids += [ring for ring, one in zip(rings, near) if one]
        rings = [ring for ring, one in zip(rings, near) if not one]
    return solids


def _joined(lines, least=_ON_THE_BODY):
    """The outer outline of these solids, and the triangles of its pieces; None if they do not join.

    What lies outside of another one by no more than ``least`` is a part of it.
    """
    lines = dict(enumerate(lines))
    for number, (line, _) in list(lines.items()):
        if any(other != number and _holds(lines[other][0], line, least) for other in lines):
            del lines[number]
    if len(lines) == 1:
        return next(iter(lines.values()))
    if not lines or not any(line[0, 0] == 0.0 for line, _ in lines.values()):
        return None
    now = max((number for number in lines if lines[number][0][0, 0] == 0.0), key=lambda n: lines[n][0][0, 1])
    (line, faces), last, points, found = lines[now], None, [lines[now][0][:1]], []
    for _ in range(4 * len(lines)):
        met = _meeting(line, {n: lines[n][0] for n in lines if n != now}, last, lines[now][0])
        if met is None:
            break
        piece, spot, other, begin, there = met
        points.append(line[1:piece + 1])
        found.append(faces[:piece])
        next_line, next_faces = lines[other]
        ring = next_line[0, 0] > 0.0
        ahead, back = line[piece + 1] - line[piece], next_line[begin + 1] - there
        share = (next_line[begin + 1] - line[piece]) @ ahead / (ahead @ ahead)
        if (0.0 < np.linalg.norm(back) < _PLAY and (ring or begin + 2 < len(next_line)) and -1e-6 < share < 1.0
                and back @ ahead < -0.9 * np.linalg.norm(back) * np.linalg.norm(ahead)):
            # The way has gone a little past the corner of the other one, along a face that lies on this.
            there, begin = next_line[begin + 1], (begin + 1) % (len(next_line) - 1)
            spot = line[piece] + max(share, 0.0) * ahead
        if np.linalg.norm(spot - there) > _SAME:
            points += [spot[None], there[None]]
            found += [faces[piece:piece + 1], next_faces[begin:begin + 1]]
        else:
            points.append(there[None])
            found.append(faces[piece:piece + 1])
        line, faces = np.concatenate([there[None], next_line[begin + 1:]]), next_faces[begin:]
        if ring:
            line = np.concatenate([line, next_line[1:begin + 1], there[None]])
            faces = np.concatenate([faces, next_faces[:begin + 1]])
        now, last = other, now
    else:
        return None
    if line[-1, 0] != 0.0:
        return None
    points, found = np.concatenate([*points, line[1:]]), np.concatenate([*found, faces])
    kept = np.linalg.norm(np.diff(points, axis=0), axis=1) > 1e-9
    points, found = _without_spikes(np.concatenate([points[:1], points[1:][kept]]), found[kept])
    return (points, found) if all(_holds(points, other, least) for other, _ in lines.values()) else None


def _nearest_piece(line, points):
    """How far each point (radius, height) is from the line, and the piece of it that is next.

    In the size of the body, to a small part of ``_ON_THE_BODY``.
    """
    from scipy.spatial import cKDTree

    step = 0.5 * _ON_THE_BODY
    side = np.diff(line, axis=0)
    count = np.maximum(1, np.ceil(np.linalg.norm(side, axis=1) / step)).astype(int)
    piece = np.repeat(np.arange(len(side)), count)
    place = (np.arange(len(piece)) - np.repeat(np.cumsum(count) - count, count) + 0.5) / count[piece]
    away, found = cKDTree(line[piece] + place[:, None] * side[piece]).query(points)
    return away, piece[found]


def _surface(line):
    """The surface that each piece of the line sweeps around the axis."""
    return math.pi * (line[1:, 0] + line[:-1, 0]) * np.linalg.norm(np.diff(line, axis=0), axis=1)


def _sides(triangles, axis):
    """How many flat sides go around the axis in most of these triangles, whose foot is at 0."""
    one, two = across(axis)
    turn = np.arctan2(triangles @ two, triangles @ one)
    step = np.abs(np.mod(turn - np.roll(turn, 1, axis=1) + math.pi, 2.0 * math.pi) - math.pi).max(axis=1)
    # What a triangle shows from the side counts, so those of a flat end do not.
    spread = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    seen = np.linalg.norm(spread - (spread @ axis)[:, None] * axis, axis=1)
    order = np.argsort(step)
    seen = np.cumsum(seen[order])
    middle = step[order][np.searchsorted(seen, 0.5 * seen[-1])]
    # Every quarter turn is a corner, as fins and symmetric meshes have it.
    return int(np.clip(4 * round(math.pi / (2.0 * middle)), 24, 1440))


def find_round_body(triangles, skin=None, *, cancel_check=None):
    """The round body that most of these triangles belong to, or None.

    ``skin`` numbers what covers each triangle; without it all are alike.
    """
    triangles = np.asarray(triangles, float)
    size = float(np.ptp(triangles.reshape(-1, 3), axis=0).max())
    skin = np.zeros(len(triangles), int) if skin is None else np.asarray(skin, int)
    corner = welded(triangles, size)
    points = np.empty((corner.max() + 1, 3))
    points[corner.ravel()] = triangles.reshape(-1, 3) / size
    spread = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    double = np.linalg.norm(spread, axis=1)
    normals, area = spread / np.maximum(double, 1e-300)[:, None], 0.5 * double / size ** 2
    middle = points[corner].mean(axis=1)
    # The large ones, such as those of fins in two triangles a side, all count, or the few that are taken would
    # pull the axis toward them.
    some = np.arange(len(triangles)) % math.ceil(len(triangles) / _MOST_TRIED) == 0
    large = area > 2.0 / _MOST_TRIED * area.sum()
    part = np.where(large, area, area * (area[~large].sum() / max(area[some & ~large].sum(), 1e-300)))
    some = np.flatnonzero(some | large)
    part = part[some]

    def shown_by(line, flat, looked, weight, covers=None):
        """The share of the surface of this outline that lies in the mesh, and which triangles do.

        ``flat`` holds (radius, height) of all corners, and ``looked`` the triangles that count, each
        with this ``weight`` and with the part of it that lies on the outline. If the skin that covers
        each piece of the outline is given, only that counts in the share.
        """
        numbers = corner[looked]
        used = np.zeros(len(flat), bool)
        used[numbers] = True
        used = np.flatnonzero(used)
        near = np.zeros(len(flat), bool)
        near[used] = _nearest_piece(line, flat[used])[0] < _ON_THE_BODY
        near = near[numbers]
        on = near.all(axis=1)
        # A tube can have triangles from end to end, and a sleeve or a conduit cover a part of them.
        counts, extent = near.any(axis=1) & (weight > 0.0), np.ptp(flat[numbers], axis=1).max(axis=1)
        seen, least = 0.0, -1.0
        for most, count in _LOOKED_AT:
            some = np.flatnonzero(counts & (extent > least) & (extent <= most))
            one = which = np.arange(len(some))
            if count > 1:
                # A regular mesh has the same triangles many times around the axis.
                same = np.round(flat[numbers[some]].reshape(len(some), 6), 5)
                _, one, which = np.unique(np.column_stack([same, skin[looked[some]]]), axis=0,
                                          return_index=True, return_inverse=True)
            one = some[one]
            away, piece = _nearest_piece(line, (_in_a_triangle(count) @ flat[numbers[one]]).reshape(-1, 2))
            shown = away < _ON_THE_BODY
            if covers is not None:
                shown &= covers[piece] == np.repeat(skin[looked[one]], count ** 2)
            shown = shown.reshape(len(one), count ** 2).mean(axis=1)
            seen, least = seen + float(weight[some] @ shown[which.ravel()]), most
        return float(seen / _surface(line).sum()), on

    def cuts(axis, foot, toward=None):
        """The outlines in each half plane, (radius, height) of all corners, and which way the plane goes.

        With ``toward`` only those in the one that goes this way.
        """
        one, two = across(axis)
        angles = 2.0 * math.pi * (np.arange(_CUTS) + 0.317) / _CUTS
        if toward is not None:
            angles = np.arctan2([toward @ two], [toward @ one])
        apart = points - foot
        height, first, second = apart @ axis, apart @ one, apart @ two
        radius, turn = np.hypot(first, second), np.arctan2(second, first)
        flat = np.stack([radius, height], axis=1)
        for angle in angles.tolist():
            if cancel_check is not None and cancel_check():
                raise InterruptedError("Canceled.")
            found = _cut(corner, radius, height, turn, angle)
            if found and found[0][0][0, 0] == 0.0:
                yield found, flat, math.cos(angle) * one + math.sin(angle) * two

    # Only skin that a round body can have counts, or a cut along a fin could show the sides of the fin.
    best = None
    for axis, foot in _likely_axes(triangles[some] / size, normals[some], part):
        round_ = np.where(_faces_around(axis, foot, middle[some], normals[some]), 0.0, part)
        own = None
        for lines, flat, way in cuts(axis, foot):
            shown, _ = shown_by(lines[0][0], flat, some, round_)
            if own is None or shown > own[0] + 1e-9:
                own = shown, axis, foot, lines, flat, way
        if own is None or own[0] < 0.9 * _LEAST_SHOWN:
            continue
        # A pod can be shown as well as the body, but has less skin around it, and a disk in a wing next to none.
        line = own[3][0][0]
        most = own[0] * float((line[1:, 0] + line[:-1, 0]) @ np.abs(np.diff(line[:, 1])))
        if best is None or most > 1.01 * best[0]:
            best = most, *own[1:]
        # Nothing else can have more skin than a round body with more than half of it all.
        if own[0] > 0.95 and math.pi * most > 0.5 * part.sum():
            break
    if best is None:
        return None
    _, axis, foot, lines, flat, way = best
    bare = ~_faces_around(axis, foot, middle, normals)
    round_ = np.where(bare[some], part, 0.0)

    def round_ones(lines, flat, least):
        """The longest outline, and those outside of it by ``least`` that the mesh shows all around, too."""
        return lines[:1] + [
            each for each in lines[1:] if each[0][:, 0].max() > _ON_THE_BODY
            and not _holds(lines[0][0], each[0], least)
            and shown_by(each[0], flat, some, round_)[0] >= _LEAST_SHOWN]

    def around_it(which):
        """Which of 72 directions around the axis these triangles cover, each in nine places."""
        one, two = across(axis)
        seen = points[corner[which]] - foot
        begin = np.arctan2(seen.mean(axis=1) @ two, seen.mean(axis=1) @ one)
        turn = np.mod(np.arctan2(seen @ two, seen @ one) - begin[:, None] + math.pi, 2.0 * math.pi) - math.pi
        turn[flat[corner[which], 0] < _SAME] = 0.0
        low, high = turn.min(axis=1), turn.max(axis=1)
        turn = (begin + low)[:, None] + (high - low)[:, None] * (np.arange(9) + 0.5) / 9
        return np.floor(turn / (2.0 * math.pi) % 1.0 * 72).astype(int) % 72

    def drawn_in(line, faces, seen, solids):
        """The numbers of the triangles of these solids, whose outline this is, and ``seen`` lie on it.

        ``faces`` are the triangles of its pieces. Empty if fins belong to one of the solids, and for one
        solid with nothing inside.
        """
        from scipy.sparse import coo_array
        from scipy.sparse.csgraph import connected_components
        from scipy.spatial import cKDTree

        on = seen.copy()
        for each, _ in solids:
            on |= shown_by(each, flat, every, area)[1]
        # The faces of a joint inside the body are round, too, and may be on none of these outlines.
        inside = np.flatnonzero(~on & bare)
        on[inside] = _within(line, flat[corner[inside]].reshape(-1, 2)).reshape(-1, 3).all(axis=1)
        ends = np.concatenate([corner[:, :2], corner[:, 1:]])
        solid = connected_components(coo_array(
            (np.ones(len(ends)), ends.T), shape=2 * [len(points)]), directed=False)[1][corner[:, 0]]
        round_ = np.bincount(solid, area * on) > 0.999 * np.bincount(solid, area)
        # A flat strip on the skin is as near to the outline, but goes around only a part of it. The halves
        # of a tube go around it together: they reach as far along the axis and out from it.
        drawn = np.flatnonzero(round_[solid])
        number, which = np.unique(solid[drawn], return_inverse=True)
        reach = np.full((len(number), 4), -np.inf)
        for column, value in enumerate((flat[:, 0], -flat[:, 0], flat[:, 1], -flat[:, 1])):
            np.maximum.at(reach[:, column], which, value[corner[drawn]].max(axis=1))
        pairs = cKDTree(reach).query_pairs(_ON_THE_BODY, output_type="ndarray")
        alike = connected_components(coo_array(
            (np.ones(len(pairs)), pairs.T), shape=2 * [len(number)]), directed=False)[1]
        covers = np.zeros((alike.max(initial=0) + 1, 72), bool)
        covers[np.repeat(alike[which], 9), around_it(drawn).ravel()] = True
        round_[number] = covers.mean(axis=1)[alike] >= 0.75
        drawn = round_[solid]
        alone = len(solids) == 1 and not (drawn & ~seen).any() and len(np.unique(solid[drawn])) == 1
        # Each piece of the outline must be one of theirs, also the short ones, as those of a skirt.
        own = _surface(line)[drawn[faces]].sum() > 0.999 * _surface(line).sum()
        return np.flatnonzero(drawn & (own and not alone))

    def left_around(line, on):
        """The skin outside of this outline that goes all the way around, and up to where it lies."""
        left = np.flatnonzero(~on & bare)
        left = left[~_within(line, flat[corner[left]].mean(axis=1))]
        # What three quarters of the directions have is all the way around, and the edges and tips of many
        # fins are not.
        parts = np.bincount(around_it(left).ravel(), np.repeat(area[left] / 9, 9), minlength=72)
        return 72 * float(np.sort(parts)[17]), flat[corner[left], 1]

    # The tips and edges of fins pull a bit at the axis. That of the skin in this cut is more exact, as long as
    # the outlines there show no less of it.
    def on_these(lines, flat):
        """Which of the triangles that count lie on the round outlines of a cut."""
        return bare[some] & np.any(
            [shown_by(each, flat, some, round_)[1] for each, _ in round_ones(lines, flat, _SAME)], axis=0)

    looked = on_these(lines, flat)
    most = part[looked].sum()
    for _ in range(3):
        nearer = _straight(*_fitted_axis(
            axis, foot, points[corner[some]], normals[some], np.where(looked, part, 0.0))[:2])
        cut = next(cuts(*nearer, way), None)
        if cut is None:
            break
        looked = on_these(*cut[:2])
        seen = part[looked].sum()
        if not seen or seen < 0.9999 * most:
            break
        (axis, foot), (lines, flat, _), most = nearer, cut, seen
    (line, faces), solids, every = lines[0], lines[:1], np.arange(len(triangles))
    if len(lines) > 1:
        # Do other solids lie on the same axis? Then the body is what they are together.
        # A thin layer on the body is one of its solids, if that gives an outline.
        for least in (_SAME, _ON_THE_BODY):
            tried = [(_touching(round_ones(lines, around, least)), around) for lines, around, _ in cuts(axis, foot)]
            # In a cut along a fin, that can look like one more solid. What most cuts show is right.
            usual = np.bincount([len(each) for each, _ in tried]).argmax()
            best, several = None, []
            for each, around in tried:
                if len(each) != usual or usual < 2:
                    continue
                several += [one[:, 1] for one, _ in each]
                found = _joined(each, least)
                if found is not None:
                    # The most of the skin, and the least that is not in the mesh, as where a fin is cut.
                    on = _surface(found[0]).sum() * (
                        2.0 * shown_by(found[0], around, some, round_)[0] - 1.0)
                    if best is None or on > best[0] + 1e-9:
                        best = on, *found, each, around
            if best is not None or not several:
                break
        if best is not None:
            _, line, faces, solids, flat = best
        elif several:
            raise PartsApart(size * max(map(np.ptp, several)), size * np.ptp(np.concatenate(several)))
    shown, on = shown_by(line, flat, every, np.where(bare, area, 0.0))
    if shown < _LEAST_SHOWN:
        return None
    # A ring around a short part of the body stays with the estimate, as fins do.
    left, heights = left_around(line, on)
    ends = np.concatenate([line[:, 1], heights.ravel()])
    if left > _MOST_LEFT * _surface(line).sum() and (
            np.ptp(heights) > 0.5 * np.ptp(line[:, 1]) or np.ptp(ends) > 1.02 * np.ptp(line[:, 1])):
        raise PartsApart(size * np.ptp(line[:, 1]), size * np.ptp(ends))
    drawn = drawn_in(line, faces, on, solids)
    alike, _ = shown_by(line, flat, every, np.where(bare, area, 0.0), skin[faces])
    shown = min(shown, 1.0)
    return RoundBody(axis, foot * size, line * size, skin[faces], shown, max(0.0, 1.0 - alike / shown),
                     _sides(triangles[on] - foot * size, axis), drawn)


def simplified(outline, skin, away):
    """The outline without the points that lie within ``away`` of the line past them.

    The ends stay, and the points where the skin changes. Also returns the skin of each piece.
    """
    outline, skin = np.asarray(outline, float), np.asarray(skin)
    fixed = [0, *(np.flatnonzero(np.diff(skin)) + 1).tolist(), len(outline) - 1]
    kept, spans = set(fixed), list(zip(fixed, fixed[1:]))
    while spans:
        begin, end = spans.pop()
        if end - begin < 2:
            continue
        side = outline[end] - outline[begin]
        between = outline[begin + 1:end] - outline[begin]
        share = np.clip(between @ side / max(side @ side, 1e-300), 0.0, 1.0)
        off = np.linalg.norm(between - share[:, None] * side, axis=1)
        farthest = int(np.argmax(off))
        if off[farthest] > away:
            middle = begin + 1 + farthest
            kept.add(middle)
            spans += [(begin, middle), (middle, end)]
    kept = np.array(sorted(kept))
    return outline[kept], skin[kept[:-1]]


def _leveled(line, off):
    """The line with stretches that keep to one radius within ``off`` made exactly parallel to the axis.

    GHOST solves what repeats along a straight tube once, and a mesh has its rounding.
    """
    line, begin = line.copy(), 0
    for end in range(1, len(line) + 1):
        if end == len(line) or abs(line[end, 0] - line[begin, 0]) > off:
            line[begin:end, 0] = line[begin:end, 0].mean()
            begin = end
    return line


def _angle(one, two):
    """The angle between directions that have any length, in radians."""
    return np.arccos(np.clip(np.einsum("...i,...i->...", one, two) / np.maximum(
        np.linalg.norm(one, axis=-1) * np.linalg.norm(two, axis=-1), 1e-300), -1.0, 1.0))


def pieces_of(body, triangles):
    """Which of these triangles (..., 3, 3) are pieces of the round skin: on it, and facing as it does there.

    Such a piece leans from the skin by less than the skin turns from corner to corner of it. So a small one
    beside a real edge, which lies near the skin too, is told by its direction.
    """
    size = float(np.ptp(body.outline, axis=0).max())
    flat = body.outline[:, 0].max() / size * (1.0 - math.cos(math.pi / body.sides))
    # Places next to the corners, as a corner on a rim is on two pieces of the outline, and last the middle,
    # which lies deepest.
    middle = triangles.mean(axis=-2, keepdims=True)
    points = np.concatenate([triangles + 0.1 * (middle - triangles), middle], axis=-2) - body.foot
    height = points @ body.axis
    out = points - height[..., None] * body.axis
    radius = np.linalg.norm(out, axis=-1)
    away, piece = (each.reshape(height.shape) for each in _nearest_piece(
        body.outline / size, np.stack([radius, height], axis=-1).reshape(-1, 2) / size))
    near = (away < _ON_THE_BODY + _FLATS_DEEP * flat).all(axis=-1)
    # Which way the skin faces at each place. The outline runs from the top down.
    down = np.diff(body.outline, axis=0)[piece]
    skin = down[..., :1] * body.axis - down[..., 1:] * out / np.maximum(radius[..., None], 1e-300)
    turns = _angle(skin[..., :3, :], skin[..., [1, 2, 0], :]).max(axis=-1)
    own = np.cross(triangles[..., 1, :] - triangles[..., 0, :], triangles[..., 2, :] - triangles[..., 0, :])
    return near & (_angle(skin[..., 3, :], own) < np.minimum(turns + _LEANS, _MOST_LEANT))


def mesh_of(body, away):
    """The triangles of the round body, with the sides of its mesh, and the skin of each."""
    line, skin = simplified(body.outline, body.skin, away)
    one, two = across(body.axis)
    turn = 2.0 * math.pi * np.arange(body.sides) / body.sides
    out = np.cos(turn)[:, None] * one + np.sin(turn)[:, None] * two
    ring = body.foot + line[:, None, :1] * out + line[:, None, 1:] * body.axis
    a, b, c, d = ring[:-1], np.roll(ring, -1, axis=1)[:-1], ring[1:], np.roll(ring, -1, axis=1)[1:]
    triangles = np.concatenate([np.stack([a, c, d], axis=2), np.stack([a, d, b], axis=2)], axis=1)
    skin = np.repeat(skin, triangles.shape[1])
    triangles = triangles.reshape(-1, 3, 3)
    corner = welded(triangles, body.outline.max() - body.outline.min())
    keep = (corner != np.roll(corner, 1, axis=1)).all(axis=1)
    return triangles[keep], skin[keep]


def _drawing(line, skin, impedance):
    """The outline as GHOST reads it, in meters: one segment for each stretch of one skin.

    ``impedance`` is that of each skin over free space, with bare metal as number 0.
    """
    from GRIM_Backend.po.calculation.coated_skin import ETA0

    if impedance is not None:                   # a coating of 0 ohm is metal
        skin = np.where(np.asarray(impedance)[skin] == 0.0, 0, skin)
    begin = [0, *(np.flatnonzero(np.diff(skin)) + 1).tolist()]
    segments = [dict(
        name=f"body {number}", seg_type=2,
        properties=[2, -_PER_WAVELENGTH, int(skin[first]) if impedance is not None else 0, 0, 0],
        point_pairs=[dict(x1=one[0], y1=one[1], x2=two[0], y2=two[1])
                     for one, two in zip(line[first:last].tolist(), line[first + 1:last + 1].tolist())])
        for number, (first, last) in enumerate(zip(begin, begin[1:] + [len(skin)]), 1)]
    values = [] if impedance is None else (ETA0 * np.asarray(impedance)).tolist()
    rows = [[str(number), "constant", *map(repr, (value.real, value.imag) * 2)]
            for number, value in enumerate(values) if number and number in skin]
    return dict(title="round body", segment_count=len(segments), segments=segments, ibcs=rows, dielectrics=[])


def _angles_needed(reach, wavenumber):
    """How many steps from one end to the other tell the whole response, over any angle.

    The field over the angle from the axis is a sum of cosines, whose number is set by the size.
    """
    waves = 2.0 * wavenumber * reach
    return int(math.ceil(waves + 6.0 * waves ** (1.0 / 3.0) + 12.0))


def _between(values, angles):
    """The field at any angles from the axis, from its values at even steps from 0 to pi."""
    from scipy.fft import dct

    steps = len(values) - 1
    share = dct(values.real, type=1, axis=0) + 1j * dct(values.imag, type=1, axis=0)
    share /= steps
    share[[0, -1]] *= 0.5
    return np.concatenate([np.cos(np.outer(some, np.arange(steps + 1))) @ share
                           for some in np.array_split(angles, max(1, len(angles) // 4096))])


def lines_of(body, unit=1.0):
    """Lines in the CAD frame that show the round body: along it, and around it where it bends.

    What lies inside, such as the wall of a nozzle, is left out.
    """
    from GRIM_Backend.geometry.frames import CAD2AXIS

    one, two = across(body.axis)
    line, _ = simplified(body.outline, body.skin, _ON_THE_BODY * np.ptp(body.outline[:, 1]))
    wide, back = int(np.argmax(line[:, 0])), np.flatnonzero(np.diff(line[:, 1]) > 0.0)
    line = line[back[back < wide].max(initial=-1) + 1:back[back >= wide].min(initial=len(line) - 1) + 1]
    turn = 2.0 * math.pi * np.arange(97) / 96
    out = np.cos(turn)[:, None] * one + np.sin(turn)[:, None] * two
    ring = (body.foot + line[:, None, :1] * out + line[:, None, 1:] * body.axis) @ CAD2AXIS * unit
    along = np.diff(line, axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    bent = np.einsum("ij,ij->i", along[1:], along[:-1]) < math.cos(math.radians(20.0))
    return [*np.swapaxes(ring[:, :-1:24], 0, 1), *ring[1:-1][bent]]


def seconds_of(body, frequencies_ghz, unit=1.0):
    """How long GHOST takes about for the round body at these frequencies. ``unit`` is in meters."""
    from ghost_backend.assembly.line_expansion import C0

    per_meter = np.asarray(frequencies_ghz, float) * 1e9 / C0 * unit
    step = np.diff(body.outline, axis=0)
    length = np.linalg.norm(step, axis=1)
    elements, bent = (1.15 * _PER_WAVELENGTH * per_meter * part.sum()
                      for part in (length, length[np.abs(step[:, 0]) > 1e-4 * length]))
    modes = 2.0 * math.pi * per_meter * body.outline[:, 0].max() + 13.0
    return float((_START + (_PER_BENT * bent + _PER_PAIR * elements ** 2) * modes).sum())


def solved_fields(body, directions, frequencies_ghz, *, impedance=None, cancel_check=None, report=None):
    """GHOST's (F_vv, F_hh, F_vh) of the round body, in meters, as an array (look, frequency, 3).

    ``directions`` point at the radar. V and H are those of the frame of the body: V in the plane
    of its z axis. ``impedance`` is (skin, frequency), over that of free space, with bare metal as
    number 0; None is bare metal all over. ``report(seconds)`` hears how long it still takes.
    """
    import threading
    import time

    from ghost_backend.assembly.fields import bodies_from_bor_solver_result
    from ghost_backend.assembly.line_expansion import C0, _pol_unit_vectors
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.execution.options import fresh_cpu_budget

    looks = np.asarray(directions, float)
    one, two = across(body.axis)
    turned = np.stack([looks @ one, looks @ two, looks @ body.axis], axis=1)
    angle = np.arctan2(np.hypot(turned[:, 0], turned[:, 1]), turned[:, 2])
    # The parts of V and H of the frame along those of the body's own axis.
    frame = np.stack([one, two, body.axis])
    own = np.stack(_pol_unit_vectors(turned), axis=1) @ frame
    given = np.stack(_pol_unit_vectors(looks), axis=1)
    parts = np.einsum("nix,njx->nij", own, given) ** 2
    mixed = np.einsum("nix,njx->nij", own, given).prod(axis=2)
    middle = 0.5 * (body.outline[:, 1].max() + body.outline[:, 1].min())
    outline = body.outline - [0.0, middle]
    reach = float(np.hypot(*outline.T).max())
    place = looks @ (body.foot + middle * body.axis)
    needed, which = np.unique(np.round(np.degrees(angle), 9), return_inverse=True)
    result = np.empty((len(looks), len(frequencies_ghz), 3), complex)
    # GHOST tells next to nothing while it works, so another thread watches the clock and the button.
    expected = [seconds_of(body, [frequency]) for frequency in frequencies_ghz]
    stop, ended, going = threading.Event(), threading.Event(), [0, time.monotonic()]

    def watch():
        while not (ended.wait(0.25) or stop.is_set()):
            column, begun = going
            left = sum(expected[column + 1:]) + max(
                0.1 * expected[column], expected[column] - (time.monotonic() - begun))
            try:
                if cancel_check is not None and cancel_check():
                    raise InterruptedError
                if report is not None:
                    report(left)
            except InterruptedError:
                stop.set()

    watcher = threading.Thread(target=watch, daemon=True)
    watcher.start()
    try:
        for column, frequency in enumerate(np.asarray(frequencies_ghz, float).tolist()):
            going[:] = column, time.monotonic()
            wavenumber = 2.0 * math.pi * frequency * 1e9 / C0
            away = NEAR * C0 / (frequency * 1e9)
            line, skin = simplified(outline, body.skin, away)
            line = _leveled(line, 0.1 * away)
            line[[0, -1], 0] = 0.0
            steps = _angles_needed(reach, wavenumber)
            few = len(needed) <= steps
            solved = bodies_from_bor_solver_result(solve_monostatic_rcs_bor(
                _drawing(line, skin, None if impedance is None else impedance[:, column]), [frequency],
                needed.tolist() if few else (180.0 * np.arange(steps + 1) / steps).tolist(),
                geometry_units="meters", workers=fresh_cpu_budget(interactive=True),
                abort_event=stop))[frequency]
            field = np.stack([solved["amp_vv"], solved["amp_hh"]], axis=1)
            field = (field if few else _between(field, np.radians(needed)))[which.ravel()]
            field = field * np.exp(2j * wavenumber * place)[:, None]
            result[:, column, :2] = np.einsum("ni,nij->nj", field, parts)
            result[:, column, 2] = np.einsum("ni,ni->n", field, mixed)
            pace = (time.monotonic() - going[1]) / expected[column]     # of this computer
            expected[column + 1:] = [each * pace for each in expected[column + 1:]]
    finally:
        ended.set()
        watcher.join()
    return result
