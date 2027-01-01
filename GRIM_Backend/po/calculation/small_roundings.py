"""Roundings much smaller than the wavelength, which are edges to the radar.

The front of a thin fin, the lip of a duct or a small fillet turns the skin within a fraction
of a wavelength. However finely it is drawn, it returns what one edge does that joins the skin
on both sides of it. Every bend of the mesh there is given its share of such an edge: the one
that joins the skin within ``JOINED`` wavelengths around the bend. Along a larger rounding these
edges follow each other with less bend each, and fade out where physical optics is enough.
See GRIM_Backend/docs/PO_SOLVER_METHOD.md.
"""
import math
from typing import NamedTuple

import numpy as np

from GRIM_Backend.po.calculation.look_workers import stop_if as _stop_if

# So much of the skin, in wavelengths along it, is joined in one edge.
JOINED = 0.2
# Up to the first radius, in wavelengths, a rounding is one of edges, and from the second on none.
SMALL_RADIUS, LARGE_RADIUS = 0.3, 0.5
# A rounding ends in flat skin on both sides: within so many of its radii there is a stretch, one
# radius long, that bends by no more than the first share of what the rounding does over that
# length. From the second share on the skin goes around a body, such as a tube or the tip of a nose.
_BESIDE = 8.0
_FLAT = 0.1, 0.25
# Between them it bends by more than the second angle, in degrees. Up to the first one it is
# only the unevenness of a mesh.
_LEAST_BEND = 12.0, 24.0
# Less than the first share of a sharp bend beside it is no rounding of that edge, but the skin of a
# body that the edge is on. From the second share on it is one.
_EVEN = 0.1, 0.25
# Sharp bends are not joined where the skin bends by so much, in degrees, within twice the length
# that is joined: it goes around the tip of a body or a bar there.
_AROUND = 200.0, 230.0
# A bend of more than this angle, in degrees, is an edge that was drawn as one, as at a square cut
# end. It ends the rounding beside it. A smaller one can be part of a rounding in few steps.
_DRAWN_EDGE = 70.0
# Where the skin bends in both directions it is a ball and no edge: from the first share, of the
# smaller to the larger bend, to the second.
_BALL = 0.5, 0.8
# The edges are found for wavelengths that lie this factor apart, and shared by those between.
_APART = math.sqrt(2.0)
# A triangle this much larger than the one beside it is a wall next to a rounding.
_WALL = 3.0
# A side is crossed by the way along the skin, and not followed, at more than this cosine.
_ACROSS = 0.7
# The skin behind a step beside an edge runs along that edge: it leans to its axis by less than this sine.
# The body at the root of a swept fin does not.
_BESIDE_IT = 0.3
# A side within this cosine of the axis of a rounding, or 4 degrees, is its axis.
_ALONG = 0.9976
# The bend of the skin is a mean over the triangles so many steps around.
_ROUNDS = 2
# Edges are taken together in cells of this size, in wavelengths, if their directions are within
# one part in so many of each other.
_CELL = 1.0 / 24.0
_ALIKE = 4.0
# Bends of less than this share of the largest one near them are those of the wall beside a rounding.
_WALL_BENDS = 0.25
# Two triangles that bend by less than this, in degrees, may be one facet of a rounding in few steps.
_LEVEL = 5.0
# A bend is on the same rounding as one of so many near it if that has up to 4 times or a quarter of its
# radius, and the axes and the skin at both have directions within these cosines of each other.
_NEAREST, _ALIKE_AXIS, _ALIKE_UP = 32, 0.95, 0.8
# A rounding with bends that are edges by themselves has no more of them than this.
_FEW = 8
# The direction of such a wall is known to a third of this.
_LEAST_LEAN = math.radians(1.0)
# So much of the bends within a rounding are all of them.
_MOST = 0.9
# A way along the skin goes over so many triangles at most, and so many are kept at once, about.
_MOST_STEPS = 2_000
_AT_ONCE = 500_000
# The six different entries of a symmetric matrix, and where each of the nine finds its own.
_PAIRS = np.array([[0, 1, 2, 0, 0, 1], [0, 1, 2, 1, 2, 2]])
_SQUARE = np.array([[0, 3, 4], [3, 1, 5], [4, 5, 2]])


class JoinedEdges(NamedTuple):
    """Edges that stand for small roundings. ``share`` is their strength, (edge, rung)."""

    middle: np.ndarray
    along: np.ndarray           # unit direction
    length: np.ndarray
    normals: np.ndarray         # of the skin on both sides, (edge, 2, 3)
    lean: np.ndarray            # how far the triangles there lean from it, (edge, 2)
    clear: np.ndarray           # how far the skin on both sides rises over the middle, (edge, 2)
    angle: np.ndarray           # open angle outside
    faces: np.ndarray           # triangles where the skin that is joined ends, (edge, 2)
    share: np.ndarray
    walls: np.ndarray           # where the skin that is joined ends past the rounding, (edge, 2)


class LowSteps(NamedTuple):
    """Steps too low to be edges, which hide none either. ``share`` tells how much, (height, rung)."""

    height: np.ndarray
    share: np.ndarray

    @classmethod
    def of(cls, heights):
        """These steps, one height in meters for each rung."""
        # The same to the nanometer is one.
        height, which = np.unique(np.round(heights, 9), return_inverse=True)
        share = (np.arange(len(height))[:, None] == which).astype(float)
        return cls(height[height > 0.0], share[height > 0.0])

    def with_others(self, heights):
        """Together with steps of these heights, one for each rung."""
        return self.of(np.maximum(self.height @ self.share, heights))


class _Way(NamedTuple):
    """The triangles along the skin on both sides of some bends, one row for each.

    ``bend`` numbers the bend that the way belongs to and ``past`` its side, 0 or 1. ``start`` and
    ``stop`` are the distances where the way enters the triangle and leaves it, at ``point``.
    ``flat`` is the direction of the triangle around the axis of the bend, ``enter`` and ``leave``
    that of the curved skin at both ends. ``crossed`` is the triangle side where the way leaves,
    ``side`` numbers the bend there, and ``turn`` tells by how much the skin bends out at it. Where
    the way ends they are -1 and 0.
    """

    bend: np.ndarray
    past: np.ndarray
    face: np.ndarray
    start: np.ndarray
    stop: np.ndarray
    point: np.ndarray
    flat: np.ndarray
    enter: np.ndarray
    leave: np.ndarray
    crossed: np.ndarray
    side: np.ndarray
    turn: np.ndarray


def _within(value, low, high):
    """1 up to ``low``, 0 from ``high`` on, and even between."""
    return np.clip((high - value) / (high - low), 0.0, 1.0)


def _wrapped(angle):
    return np.mod(angle + math.pi, 2.0 * math.pi) - math.pi


def rungs_of(wavelengths):
    """The rungs, which are the wavelengths that the edges are found for, and how much each counts
    for those asked for, (rung, wavelength)."""
    step = np.log(np.asarray(wavelengths, float)) / math.log(_APART)
    low = np.floor(step + 1e-9)
    part = np.clip(step - low, 0.0, 1.0)
    rungs = np.unique(np.concatenate([low, low[part > 0.0] + 1.0]))
    shares = (rungs[:, None] == low) * (1.0 - part) + (rungs[:, None] == low + 1.0) * part
    return _APART ** rungs, shares


class Roundings:
    """The bends of a skin of triangles, and how they join.

    ``point`` numbers the corners of the triangles, those at one place alike. ``first`` and
    ``second`` number the triangle sides that meet, 3 * triangle + first corner, and ``turn`` is by
    how much the skin bends there, less than 0 where it bends inward. ``sharp`` bends are edges by
    themselves, and ``single`` ones only by what lies beside them. ``alike`` tells where both
    triangles have the same side out, and ``border`` where the skin changes its material. Details
    smaller than ``finest`` do not count.

    A side longer than ``longest`` is cut into pieces, and each of them is a bend: what stands beside one
    piece, such as a pylon on a wing, says nothing about the others.
    """

    def __init__(self, triangles, point, normals, area, corner_normals, finest, first, second, turn,
                 sharp, single, alike, border, longest):
        self.triangles, self.point, self.normals, self.area = triangles, point.ravel(), normals, area
        self.corner_normals, self.finest = corner_normals, finest
        start, end = triangles[first // 3, first % 3], triangles[first // 3, (first % 3 + 1) % 3]
        side = end - start
        length = np.linalg.norm(side, axis=1)
        side /= np.maximum(length, 1e-300)[:, None]
        # The pieces of each side follow each other, and ``number`` is that of its first one.
        self.pieces = np.maximum(np.ceil(length / longest - 1e-9), 1).astype(int)
        self.pieces[(np.abs(turn) <= 1e-6) & ~border] = 1
        self.begins = np.cumsum(self.pieces) - self.pieces
        self.of = of = np.repeat(np.arange(len(first)), self.pieces)
        first, second, turn, sharp, single, alike, border = (
            which[of] for which in (first, second, turn, sharp, single, alike, border))
        self.first, self.second, self.turn, self.sharp, self.border = first, second, turn, sharp, border
        self.single = single
        self.drawn = sharp & (turn > math.radians(_DRAWN_EDGE))
        # Where the skin that belongs to one edge ends.
        self.ends = border | self.drawn
        self.across = np.full(3 * len(triangles), -1)
        self.across[first[alike]], self.across[second[alike]] = second[alike], first[alike]
        self.number = np.full(3 * len(triangles), -1)
        self.number[first] = self.number[second] = self.begins[of]
        self.start, self.side, self.length = start[of], side[of], (length / self.pieces)[of]
        self.middle = self.start + ((np.arange(len(of)) - self.begins[of] + 0.5) * self.length)[:, None] * self.side
        self.halfway = 0.5 * (start + end)[of]

    def end_at(self, bends):
        """The skin ends at these bends, as where its material changes."""
        self.border, self.ends = self.border | bends, self.ends | bends

    def _bent(self, largest):
        """Find about which axis the skin bends at each side, its radius, and how much of a ball it is.

        A radius of more than ``largest`` counts as none.
        """
        count = len(self.triangles)
        smooth = np.flatnonzero(~self.sharp | self.single)
        face, other, side = self.first[smooth] // 3, self.second[smooth] // 3, self.side[smooth]
        # Every side bends the skin by its turn, over its length, and half of it is in each triangle.
        # Triangles tell that only together with those around them, but not across to a wall.
        bends = 0.5 * (self.turn * self.length)[smooth, None] * side[:, _PAIRS[0]] * side[:, _PAIRS[1]]
        total = np.stack([np.bincount(face, part, count) + np.bincount(other, part, count)
                          for part in bends.T], axis=1)
        size = np.maximum(self.area, 1e-300)
        once = self.begins[self.of[smooth]] == smooth
        near = [(mine[some], beside[some])
                for mine, beside in ((face[once], other[once]), (other[once], face[once]))
                for some in [self.area[beside] <= _WALL * self.area[mine]]]
        for _ in range(_ROUNDS):
            more, larger = total.copy(), size.copy()
            for mine, beside in near:
                more += np.stack([np.bincount(mine, part, count) for part in total[beside].T], axis=1)
                larger += np.bincount(mine, size[beside], count)
            total, size = more, larger
        total = (total / size[:, None])[:, _SQUARE]
        steep = np.linalg.norm(total, axis=(1, 2)) * largest > 1.0
        self.axis, self.radius = self.side.copy(), np.full(len(self.turn), math.inf)
        self.ball = np.zeros(len(self.turn))
        some = steep[face] | steep[other]
        face, other, some = face[some], other[some], smooth[some]
        # The two triangles together tell the axis, and the one that bends more the rest.
        axis = np.linalg.eigh(total[face] + total[other])[1][:, :, 2]
        axis *= np.where(np.einsum("ij,ij->i", axis, self.side[some]) < 0.0, -1.0, 1.0)[:, None]
        bent = np.stack([np.einsum("ij,ijk,ik->i", axis, total[near], axis) for near in (face, other)])
        more = np.where(bent[0] > bent[1], face, other)
        bent = np.maximum(bent.max(axis=0), 1e-300)
        # The long sides of a mesh in strips lie along the rounding, and tell its axis better.
        straight = np.einsum("ij,ij->i", axis, self.side[some]) > _ALONG
        axis[straight] = self.side[some[straight]]
        self.axis[some], self.radius[some] = axis, 1.0 / bent
        self.ball[some] = np.clip((np.einsum("ijj->i", total[more]) - bent) / bent, 0.0, 1.0)

    def _piece(self, number, point):
        """The piece where each point lies, on the sides whose first pieces have these numbers."""
        place = np.einsum("ij,ij->i", point - self.start[number], self.side[number])
        place = np.clip(place / np.maximum(self.length[number], 1e-300), 0, self.pieces[self.of[number]] - 1)
        return np.where(number < 0, number, number + place.astype(int))

    def _around(self, bends):
        """Two directions square to the axis of each bend: up from the skin, and on to its second side."""
        axis = self.axis[bends]
        up = self.normals[self.first[bends] // 3] + self.normals[self.second[bends] // 3]
        up -= np.einsum("ij,ij->i", up, axis)[:, None] * axis
        up /= np.maximum(np.linalg.norm(up, axis=1), 1e-300)[:, None]
        return up, np.cross(axis, up)

    def _parts(self, bends, reach):
        """The places of these bends in parts, so that the ways of one part fit into memory."""
        if not len(bends):
            return []
        # The way goes across a long strip, not along it.
        face = self.first[bends] // 3
        longest = np.linalg.norm(self.triangles[face] - self.triangles[face][:, [1, 2, 0]], axis=2).max(axis=1)
        size = np.maximum(2.0 * self.area[face] / longest, 1e-300)
        rows = np.cumsum(np.minimum(4.0 + 4.0 * reach / size, _MOST_STEPS))
        return np.split(np.arange(len(bends)), np.flatnonzero(np.diff(rows // _AT_ONCE)) + 1)

    def _ways(self, bends, reach, turning, cancel_check, *, ends=None):
        """Follow the skin to both sides of these bends, square to their axes, as far as ``reach``.

        The way ends at bends that are ``ends``, those of the skin of one edge if not given. With
        ``turning`` it turns with the axis of the skin, as around a cone, where that has less than
        this radius, and it goes on over them, but not over a sharp bend inward. Without it the way goes
        on over such a bend if the skin behind it runs along the axis as well, as at the foot of a step.
        """
        ends = self.ends if ends is None else ends
        found, first_axis, middle = [], self.axis[bends], self.middle[bends]
        up, onward = self._around(bends)
        around = lambda some, normal: np.arctan2(np.einsum("ij,ij->i", normal, onward[some]),
                                                 np.einsum("ij,ij->i", normal, up[some]))
        for past, entered in enumerate((self.first[bends], self.second[bends])):
            way = 1.0 if past else -1.0
            axis = first_axis.copy()
            some, side = np.arange(len(bends)), entered
            point, start = middle.copy(), np.zeros(len(bends))
            corner = side % 3
            above = np.einsum("ij,ij->i", self.triangles[side // 3, corner] - middle, axis) >= 0.0
            enter = around(some, 0.5 * (self.corner_normals[side // 3, corner]
                                        + self.corner_normals[side // 3, (corner + 1) % 3]))
            for _ in range(_MOST_STEPS):
                if not len(some):
                    break
                _stop_if(cancel_check)
                face, corner = side // 3, side % 3
                spot = self.triangles[face]
                height = np.einsum("ijk,ik->ij", spot - (middle[some] if turning is None else point)[:, None],
                                   axis[some])
                row = np.arange(len(some))
                # Of the other two sides, the one with an end on either side of the plane. What was on
                # one side of the way stays there, or it could go back around a corner that it meets.
                leaves = (corner + np.where(above[some] == (height[row, (corner + 2) % 3] >= 0.0), 1, 2)) % 3
                then = (leaves + 1) % 3
                low, high = height[row, leaves], height[row, then]
                part = np.clip(low / np.where(low == high, 1.0, low - high), 0.0, 1.0)[:, None]
                out = (1.0 - part) * spot[row, leaves] + part * spot[row, then]
                stop = start + np.linalg.norm(out - point, axis=1)
                flat = around(some, self.normals[face])
                leave = around(some, (1.0 - part) * self.corner_normals[face, leaves]
                               + part * self.corner_normals[face, then])
                crossed = 3 * face + leaves
                following, number = self.across[crossed], self._piece(self.number[crossed], out)
                goes_on = following >= 0
                sharp = goes_on & self.sharp[number]
                along = np.abs(np.einsum("ij,ij->i", self.side[number], axis[some]))
                goes_on &= ~(sharp & (along < _ACROSS))
                inward = sharp & (self.turn[number] < 0.0)
                if turning is None:
                    inward &= ~self._runs_along(following // 3, axis[some])
                    goes_on &= ~ends[number]
                goes_on &= ~inward
                one, two = (normal - np.einsum("ij,ij->i", normal, axis[some])[:, None] * axis[some]
                            for normal in (self.normals[face], self.normals[following // 3]))
                turn = np.where(goes_on, way * np.arctan2(np.einsum(
                    "ij,ij->i", np.cross(one, two), axis[some]), np.einsum("ij,ij->i", one, two)), 0.0)
                found.append((some, np.full(len(some), past), face, start, stop, out,
                              flat, enter, leave, crossed, np.where(goes_on, number, -1), turn))
                on = goes_on & (stop < reach[some])
                if turning is not None:
                    along = np.einsum("ij,ij->i", self.axis[number], axis[some])
                    turns = on & (np.abs(along) > _ACROSS) & (self.radius[number] < turning[some])
                    axis[some[turns]] = self.axis[number[turns]] * np.sign(along[turns])[:, None]
                some, side, point, start = some[on], following[on], out[on], stop[on]
                corner = side % 3
                share = part[on]
                # The next triangle has the same side, the other way around.
                enter = around(some, share * self.corner_normals[side // 3, corner]
                               + (1.0 - share) * self.corner_normals[side // 3, (corner + 1) % 3])
        return _Way(*(np.concatenate(column) for column in zip(*found)))

    def _runs_along(self, faces, axis):
        return np.abs(np.einsum("ij,ij->i", self.normals[faces], axis)) < _BESIDE_IT

    def _ends_flat(self, bends, cancel_check):
        """Which of these bends belong to a rounding between flat skins, 1, or to a body, 0; and beside which
        of them something stands on the skin or is cut into it."""
        if not len(bends):
            return np.zeros(0), np.zeros(0, bool)
        radius = np.maximum(self.radius[bends], 5.0 * self.finest)
        octave = np.floor(np.log2(radius))
        # A piece has the weight of the whole side.
        speaker, spoken_for = self._cells(bends, 2.0 ** octave / 2.0, octave,
                                          self.turn[bends] * self.pieces[self.of[bends]])
        bends, radii = bends[speaker], radius[speaker]
        share, cut, beside_it = np.ones(len(bends)), *np.zeros((2, len(bends)), bool)
        steps = int(2 * _BESIDE)
        for part in self._parts(bends, _BESIDE * radii):
            some, radius = bends[part], radii[part]
            whole = np.abs(self.turn[some])
            even, largest = whole.copy(), np.zeros(len(some))
            way = self._ways(some, _BESIDE * radius, 2.0 * radius, cancel_check)
            for past in (0, 1):
                row = np.flatnonzero(way.past == past)
                bend, turn = way.bend[row], way.turn[row]
                beside_it[part[bend[turn < -math.radians(_LEAST_BEND[1])]]] = True
                place = 2.0 * way.stop[row] / radius[bend]          # in half radii
                bent = np.bincount((bend * (steps + 1) + np.minimum(place, steps).astype(int)), turn,
                                   len(some) * (steps + 1)).reshape(-1, steps + 1)[:, :steps]
                # Behind another surface that ends the way, the skin is taken to go on bending.
                end = np.full(len(some), math.inf)
                end[bend[way.side[row] < 0]] = place[way.side[row] < 0]
                behind = np.where(np.arange(1, steps + 1) > end[:, None], 0.5, 0.0)
                bent += behind
                passed = _spread(self.turn[some], bend, place, turn, steps)
                stretch = np.abs(passed[:, 2:] - passed[:, :-2] + behind[:, 1:] + behind[:, :-1])
                least = stretch.min(axis=1)
                beside = _within(least, *_FLAT)
                share[part] *= beside
                cut[part] |= np.isfinite(end) & (beside < 1.0)
                flat = np.argmax(stretch <= np.maximum(least, _FLAT[0])[:, None], axis=1)
                whole += np.where(np.arange(steps) < flat[:, None], bent, 0.0).sum(axis=1)
                inside, sharp = place < flat[bend], (way.side[row] >= 0) & self.sharp[way.side[row]]
                even += np.bincount(bend, np.where(inside & ~sharp, turn, 0.0), len(some))
                np.maximum.at(largest, bend[inside & sharp], turn[inside & sharp])
            share[part] *= ((1.0 - _within(np.degrees(whole), *_LEAST_BEND))
                            * (1.0 - _within(even / np.maximum(largest, 1e-9), *_EVEN)))
        # Near the end of a wing the way runs off it before the skin is flat. The rounding is what it is
        # a little further along.
        ends_there, cut, seen = cut, np.flatnonzero(cut), np.flatnonzero(~cut)
        if len(cut) and len(seen):
            from scipy.spatial import cKDTree

            up, axis = self._around(bends)[0], self.axis[bends]
            far, near = cKDTree(self.middle[bends[seen]]).query(
                self.middle[bends[cut]], _NEAREST, distance_upper_bound=_BESIDE * radii[cut].max())
            near = seen[np.minimum(near, len(seen) - 1)]
            like = ((far <= _BESIDE * radii[cut, None])
                    & (np.abs(np.log2(radii[near] / radii[cut, None])) <= 2.0)
                    & (np.abs(np.einsum("nki,ni->nk", axis[near], axis[cut])) > _ALIKE_AXIS)
                    & (np.einsum("nki,ni->nk", up[near], up[cut]) > _ALIKE_UP))
            share[cut] = np.where(like.any(axis=1), share[near[np.arange(len(cut)), like.argmax(axis=1)]],
                                  share[cut])
        return share[spoken_for], (beside_it | ends_there)[spoken_for]

    def _pieces_flat(self, bends, cancel_check):
        """``_ends_flat`` of the pieces of long sides as well.

        The middle of a side speaks for all of it, as such a side of a cone has only one radius. A piece with
        something beside it counts no more than that. If something stands beside the middle itself, or another
        solid covers it, the nearest piece without speaks instead, and no piece counts more than it would alone.
        """
        middle = (self.begins + self.pieces // 2)[self.of]
        kept, beside = np.zeros(len(self.turn)), np.zeros(len(self.turn), bool)
        some = bends[middle[bends] == bends]
        beside[np.setdiff1d(middle[bends], some)] = True
        # None of an even number of pieces lies at the middle of the side.
        centers, self.middle = self.middle, self.halfway
        try:
            kept[some], beside[some] = self._ends_flat(some, cancel_check)
        finally:
            self.middle = centers
        some = bends[(self.pieces[self.of[bends]] > 1) & (beside | (kept > 0.0))[middle[bends]]]
        if len(some):
            own, near = self._ends_flat(some, cancel_check)
            order = np.lexsort([np.abs(some - middle[some]), near, self.of[some]])
            some, own, near = some[order], own[order], near[order]
            begins = np.diff(self.of[some], prepend=-1) != 0
            blocked = beside[middle[some]]
            speaker = np.where(blocked, own[begins][np.cumsum(begins) - 1], kept[middle[some]])
            kept[some] = np.where(blocked | near, np.minimum(own, speaker), speaker)
        return kept[bends]

    def _cells(self, bends, size, kind, weight):
        """One bend of each cell of this size speaks for those of its kind that bend the same way.

        Returns the speakers, those with the most weight times length, and which of them is that
        of each bend. A fine mesh has far more bends than needed.
        """
        up, axis = self._around(bends)[0], self.axis[bends]
        key = np.column_stack([np.floor(self.middle[bends] / np.broadcast_to(size, len(bends))[:, None]),
                               np.round(2.0 * up), np.round(3.0 * axis * _upright(axis)[:, None]), kind])
        same = _alike(key)
        order = np.lexsort([np.abs(weight) * self.length[bends], same])
        return order[np.append(np.flatnonzero(np.diff(same[order])), len(order) - 1)], same

    def _between_walls(self, bends, lengths, cancel_check):
        """Which of these sharp bends lie between walls, 1, or around a tip or a bar, 0, (bend, length)."""
        bent = np.repeat(self.turn[bends][:, None], len(lengths), axis=1)
        reach = JOINED * lengths
        for part in self._parts(bends, reach.max()):
            way = self._ways(bends[part], np.full(len(part), reach.max()), None, cancel_check)
            for column, far in enumerate(reach):
                bent[part, column] += np.bincount(
                    way.bend, np.where(way.stop <= far, way.turn, 0.0), len(part))
        return _within(np.degrees(bent), *_AROUND)

    def _steps(self, bends, way, reach):
        """The places in ``way`` where the skin bends back behind a step beside one of these bends.

        Returns them with how much each counts there, and how far the bend stands out over the skin
        behind it. Bends that go both ways are those of an uneven mesh.
        """
        near = way.stop <= reach
        part = way.bend + len(bends) * way.past
        of_edge = (way.side >= 0) & self.drawn[way.side]
        turn = np.where(near & ~of_edge, way.turn, 0.0)
        whole = np.bincount(part, turn, 2 * len(bends))
        inward = np.bincount(part, np.minimum(turn, 0.0), 2 * len(bends))
        counts = (1.0 - _within(np.degrees(-whole), *_LEAST_BEND)) * whole / np.minimum(inward, -1e-12)
        back = np.flatnonzero((turn < 0.0) & (counts[part] > 0.0))
        behind, own = self.across[way.crossed[back]] // 3, bends[way.bend[back]]
        some = self._runs_along(behind, self.axis[own])
        back, behind, own = back[some], behind[some], own[some]
        rise = np.einsum("ij,ij->i", self.middle[own] - way.point[back], self.normals[behind])
        return back, counts[part[back]], np.maximum(rise, 0.0)

    def _left_of(self, drawn, lengths, cancel_check):
        """How much of these drawn edges is left where the skin bends back beside them, and how high the
        steps are that take the rest away, both (edge, length).

        A step, a rib or a gap much lower than the wavelength is no edge, however it is drawn: the skin
        goes on behind it as before. Every inward bend takes its angle from the outward ones in reach.
        """
        reach = 0.5 * JOINED * lengths
        left, height = np.ones((len(drawn), len(lengths))), np.zeros((len(drawn), len(lengths)))
        for part in self._parts(drawn, reach.max()):
            way = self._ways(drawn[part], np.full(len(part), reach.max()), None, cancel_check, ends=self.border)
            for column, far in enumerate(reach):
                back, counts, rise = self._steps(drawn[part], way, far)
                if not len(back):
                    continue
                inward, which = np.unique(way.side[back], return_inverse=True)
                there = self._ways(inward, np.full(len(inward), far), None, cancel_check, ends=self.border)
                outward = np.bincount(there.bend, np.where(
                    there.stop <= far, np.maximum(there.turn, 0.0), 0.0), len(inward))
                edge = part[way.bend[back]]
                left[:, column] += np.bincount(edge, counts * way.turn[back] / np.maximum(
                    outward[which], self.turn[drawn[edge]]), len(drawn))
                np.maximum.at(height[:, column], edge, rise)
        return np.maximum(left, 0.0), height

    def _met(self, bends, counts, reach, cancel_check):
        """How much the outward bend counts that counts most within ``reach`` of these bends."""
        most = np.zeros(len(bends))
        for part in self._parts(bends, reach):
            way = self._ways(bends[part], np.full(len(part), reach), None, cancel_check)
            near = np.flatnonzero((way.turn > 0.0) & (way.stop <= reach))
            np.maximum.at(most, part[way.bend[near]], counts[way.side[near]])
        return most

    def _within_roundings(self, counts):
        """Which bends belong to a rounding, and which sides lie in one, those without a bend as well.

        The walls beside one bend a little too, by much less.
        """
        turn = np.where(counts > 0.0, np.abs(self.turn * np.einsum("ij,ij->i", self.side, self.axis)), 0.0)
        ends = np.stack([self.point[self.first],
                         self.point[self.first - self.first % 3 + (self.first + 1) % 3]])
        most, near = np.zeros((2, self.point.max() + 1))
        drawn = self.sharp & ~self.single & (turn > 0.0)
        for end in ends:
            np.maximum.at(most, end, np.where(drawn, 0.0, turn))
        np.maximum.at(near, self.point, np.repeat(most[self.point].reshape(-1, 3).max(axis=1), 3))
        largest = near[ends].max(axis=0)
        if drawn.any():
            # An edge by itself says nothing of bends about another axis, such as the end of a wing
            # of the rounded front beside it.
            drawn = np.flatnonzero(drawn)
            row, side = self._beside(ends, drawn)
            alike = np.abs(np.einsum("ij,ij->i", self.axis[drawn[row]], self.axis[side])) > _ALIKE_AXIS
            np.maximum.at(largest, side[alike], turn[drawn[row[alike]]])
        bends = (turn > 0.0) & (turn >= _WALL_BENDS * largest)
        rounded = np.zeros(len(near), bool)
        rounded[ends[:, bends]] = True
        return bends, bends | rounded[ends].all(axis=0)

    def _beside(self, ends, bends):
        """All sides that share a triangle's corner with an end of these bends: which bend, which side."""
        from scipy.sparse import csr_matrix

        points, count = len(self.point), self.point.max() + 1
        corners = csr_matrix((np.ones(points), (self.point, np.arange(points) // 3)), (count, points // 3))
        number = np.arange(ends.shape[1])
        sides = csr_matrix((np.ones(ends.size), (ends.ravel(), np.tile(number, 2))), (count, len(number)))
        return (sides[:, bends].T @ corners @ corners.T @ sides).nonzero()

    def _on_the_skin(self, side, point, axis):
        """These points of triangle sides, on the skin that bends along ``axis`` and that they cut."""
        face, corner = side // 3, side % 3
        start, then = self.triangles[face, corner], self.triangles[face, (corner + 1) % 3]
        along = then - start
        square = np.maximum(np.einsum("...j,...j->...", along, along), 1e-300)
        part = np.clip(np.einsum("...j,...j->...", point - start, along) / square, 0.0, 1.0)
        turn = np.einsum("...j,...j->...", along, axis) * np.einsum(
            "...j,...j->...", self.corner_normals[face, (corner + 1) % 3]
            - self.corner_normals[face, corner], axis)
        return point + (0.5 * part * (1.0 - part) * turn)[..., None] * self.normals[face]

    @staticmethod
    def _slope(near, far, up, onward, past=np.array([[0], [1]])):
        """The direction of the skin from ``near`` a bend to ``far`` from it, as an angle around its axis."""
        on = np.where(past == 0, -1.0, 1.0)[..., None] * (far - near)
        return np.arctan2(-np.einsum("...j,...j->...", up, on), np.einsum("...j,...j->...", onward, on))

    def joined(self, wavelengths, cancel_check=None):
        """The edges for these wavelengths (m), how much of every sharp bend is left to itself, (bend, rung),
        the steps that are none, and how much each rung counts, (rung, wavelength).

        The rungs are the wavelengths that all of this is found for. There are few of them, however
        many wavelengths are asked for.
        """
        lengths, shares = rungs_of(wavelengths)
        single_rung = np.eye(len(lengths))
        # Whole octaves of radius, so that one wavelength does not change what another one gets.
        largest = 2.0 ** math.ceil(math.log2(LARGE_RADIUS * lengths.max()))
        self._bent(2.0 * largest)

        plane = np.abs(self.turn) <= 1e-6
        flat = np.flatnonzero(~self.sharp & ~self.border & plane)
        single = np.flatnonzero(self.single & (self.turn > 0.0))
        level = np.abs(self.turn) <= math.radians(_LEVEL)
        level = self.first[level] // 3, self.second[level] // 3
        bends = np.flatnonzero(~self.sharp & ~self.border & ~plane & (self.radius < largest)
                               & (self.ball < _BALL[1]))
        kept = np.zeros(len(self.turn))
        kept[bends] = _within(self.ball[bends], *_BALL) * self._pieces_flat(bends, cancel_check)
        sharp = np.flatnonzero(self.sharp & ~self.single & ~self.ends)
        between = self._between_walls(sharp, lengths, cancel_check)
        alone = np.ones((len(self.turn), len(lengths)))
        drawn = np.flatnonzero(self.drawn & ~self.border)
        left, height = self._left_of(drawn, lengths, cancel_check)
        alone[drawn] = left
        steps = [[(height[:, rung], self.length[drawn] * (1.0 - left[:, rung]))] for rung in range(len(lengths))]
        found = []
        for rung, length in enumerate(lengths):
            counts = kept * _within(self.radius / length, SMALL_RADIUS, LARGE_RADIUS)
            counts[sharp] = between[:, rung]
            most = np.zeros(len(self.triangles))
            for side in (self.first, self.second):
                np.maximum.at(most, side // 3, np.where(self.turn >= 0.0, counts, 0.0))
            # A single bend is part of the rounding that a facet beside it belongs to, and so on.
            reached = most.copy()
            for _ in range(_FEW):
                facet = reached.copy()
                for one, other in (level, level[::-1]):
                    np.maximum.at(facet, one, reached[other])
                counts[single] = np.maximum(facet[self.first[single] // 3], facet[self.second[single] // 3])
                for side in (self.first, self.second):
                    np.maximum.at(reached, side[single] // 3, counts[single])
            # Where the facets of a rounding are several triangles wide, the way over them tells.
            some = single[counts[single] < most.max()]
            counts[some] = np.maximum(counts[some], self._met(
                some, counts, 0.5 * JOINED * length, cancel_check))
            # Two triangles in one plane belong to the rounding that goes on beside them.
            counts[flat] = np.minimum(most[self.first[flat] // 3], most[self.second[flat] // 3])
            counted = np.flatnonzero((counts > 0.0) & (self.turn > 1e-6))
            if not len(counted):
                continue
            rounds, inside = self._within_roundings(counts)

            weight = counts[counted] * self.turn[counted] * np.abs(np.einsum(
                "ij,ij->i", self.side[counted], self.axis[counted]))
            speaker, spoken_for = self._cells(
                counted, _CELL * length, np.where(self.sharp[counted], counted, -1), weight)
            strength = np.bincount(spoken_for, weight * self.length[counted]) / self.length[counted[speaker]]
            some, edges = counted[speaker], []
            reach = 0.5 * JOINED * length
            for part in self._parts(some, reach):
                steps[rung].append(self._join(
                    some[part], strength[part], counts, rounds, inside, reach, single_rung[rung], alone, edges,
                    cancel_check))
            if edges:
                found.append(_merged(JoinedEdges(
                    *(np.concatenate(column) for column in zip(*edges))), _CELL * length))
        low = LowSteps.of([step_height(*(np.concatenate(column) for column in zip(*some)), length)
                           for some, length in zip(steps, lengths)])
        if not found:
            empty = np.zeros((0, 3))
            return JoinedEdges(empty, empty, np.zeros(0), np.zeros((0, 2, 3)), np.zeros((0, 2)),
                               np.zeros((0, 2)), np.zeros(0), np.zeros((0, 2), int),
                               np.zeros((0, len(lengths))), np.zeros((0, 2), bool)), alone, low, shares
        return JoinedEdges(*(np.concatenate(column) for column in zip(*found))), alone, low, shares

    def _join(self, bends, strength, counts, rounds, inside, reach, share, alone, found, cancel_check):
        """The edges that join the skin within ``reach`` of these outward bends, for one wavelength.

        ``strength`` is what each has of the bend, with those that it speaks for, ``counts`` tells how
        much every bend counts, ``rounds`` which ones are not those of a wall, and ``inside`` which
        sides are not in one. Returns how high the steps beside each bend are, and how long.
        """
        many = len(bends)
        way = self._ways(bends, np.full(many, reach), None, cancel_check)
        own = counts[bends] * self.turn[bends] * np.abs(np.einsum(
            "ij,ij->i", self.side[bends], self.axis[bends]))
        near = np.flatnonzero((way.side >= 0) & (way.stop <= reach) & (counts[way.side] > 0.0))
        weight = counts[way.side[near]] * way.turn[near]
        at = way.bend[near]
        total = own + np.bincount(at, weight, many)
        weight = np.maximum(weight, 0.0)
        outward = own + np.bincount(at, weight, many)
        others = np.bincount(at, np.abs(counts[way.side[near]] * way.turn[near]), many)
        joins = (own > 0.0) & ~(self.sharp[bends] & (others < math.radians(0.5)))
        # A sharp bend that is joined is no edge by itself, also where the skin bends back beside it and
        # none is left.
        sharp = bends[joins & self.sharp[bends]]
        alone[sharp] -= counts[sharp, None] * share
        chosen = joins & (total > math.radians(0.5))
        back, _, rise = self._steps(bends, way, reach)
        height = np.zeros(many)
        np.maximum.at(height, way.bend[back], np.where(joins[way.bend[back]], rise, 0.0))
        steps = height, self.length[bends] * strength / np.maximum(outward, 1e-300)
        if not chosen.any():
            return steps
        # Where the skin that is joined ends, and its direction there.
        reached = np.flatnonzero(way.start <= reach)
        last = np.zeros((2, many), int)
        last[way.past[reached], way.bend[reached]] = reached
        part = np.clip((reach - way.start[last]) / np.maximum(way.stop[last] - way.start[last], 1e-300),
                       0.0, 1.0)
        ends = way.flat[last] + _wrapped((1.0 - part) * _wrapped(way.enter[last] - way.flat[last])
                                         + part * _wrapped(way.leave[last] - way.flat[last]))
        lean = np.abs(_wrapped(ends - way.flat[last]))
        # Where the rounding has ended, the skin is a wall from its last bend on, or from the foot of the
        # step beside it. The triangles of a wall lean a little from it, and the way as a whole does not.
        # A wall can end at the foot of another step.
        foot = self.sharp[way.side[last]] & (self.turn[way.side[last]] < 0.0)
        over = (way.side[last] < 0) | ~inside[way.side[last]] | foot
        entered, passed = np.stack([self.first[bends], self.second[bends]]), np.zeros((2, many))
        begins = self._on_the_skin(entered, np.stack([self.middle[bends]] * 2), self.axis[bends])
        end = np.union1d(near[rounds[way.side[near]]], back)            # the farthest one is kept
        place = way.past[end], way.bend[end]
        entered[place], passed[place] = self.across[way.crossed[end]], way.stop[end]
        begins[place] = self._on_the_skin(way.crossed[end], way.point[end], self.axis[bends[way.bend[end]]])
        up, onward = self._around(bends)
        far = self._on_the_skin(way.crossed[last], way.point[last], self.axis[bends])
        flat = self.normals[entered // 3]
        flat = np.arctan2(np.einsum("ij,pij->pi", onward, flat), np.einsum("ij,pij->pi", up, flat))
        beside = self._slope(begins, far, up, onward)
        # Among irregular triangles the last bend of the rounding can seem to be one of the wall, which
        # then begins too low. Its first half tells: the wall runs from the point that is farthest out.
        half = 0.5 * (passed + way.stop[last])
        row = np.flatnonzero((way.stop > passed[way.past, way.bend]) & (way.stop <= half[way.past, way.bend]))
        past, bend = way.past[row], way.bend[row]
        slope = self._slope(self._on_the_skin(way.crossed[row], way.point[row], self.axis[bends[bend]]),
                            far[past, bend], up[bend], onward[bend], past)
        np.maximum.at(beside[1], bend[past == 1], slope[past == 1])
        np.minimum.at(beside[0], bend[past == 0], slope[past == 0])
        slope = np.maximum(np.abs(_wrapped(beside - flat)), _LEAST_LEAN)
        ends, lean = np.where(over, beside, ends), np.where(over, slope, lean)
        # Bends that count in part make the edge weaker. A few that do not count change nothing.
        among = (way.side >= 0) & (way.stop <= passed[way.past, way.bend])
        every = np.maximum(self.turn[bends], 0.0) + np.bincount(
            way.bend[among], np.maximum(way.turn[among], 0.0), many)
        ends *= np.minimum(outward / np.maximum(_MOST * every, 1e-300), 1.0)
        ends = ends[:, chosen]
        bend = np.clip(ends[1] - ends[0], 0.0, math.pi)
        some = np.flatnonzero(chosen)
        axis, up, onward = self.axis[bends[some]], up[some], onward[some]
        toward = lambda angle: np.cos(angle)[:, None] * up + np.sin(angle)[:, None] * onward
        normals = np.stack([toward(ends[0]), toward(ends[1])], axis=1)
        out = toward(0.5 * (ends[0] + ends[1]))
        # The edge lies in the middle of the bends, out at the tip of the rounding.
        spot = np.full(many, -1)
        spot[some] = np.arange(len(some))
        use = spot[at] >= 0
        row, weight, points = spot[at[use]], weight[use], way.point[near[use]]
        start = self.middle[bends[some]]
        points = points - start[row]
        middle = np.stack([np.bincount(row, weight * part, len(some)) for part in points.T],
                          axis=1) / outward[some, None]
        tip = np.zeros(len(some))
        np.maximum.at(tip, row, np.einsum("ij,ij->i", points, out[row]))
        middle += (tip - np.einsum("ij,ij->i", middle, out))[:, None] * out
        # How far the skin on each side stands out over that place.
        clear = np.stack([-np.einsum("ij,ij->i", middle, normals[:, k]) for k in (0, 1)], axis=1)
        # All of the skin that is joined, as strips too narrow to have a direction do not bend.
        passing = np.flatnonzero((way.stop <= reach) & (spot[way.bend] >= 0))
        row = spot[way.bend[passing]]
        points = way.point[passing] - start[row]
        for k in (0, 1):
            np.maximum.at(clear[:, k], row, np.einsum("ij,ij->i", points - middle[row], normals[row, k]))
        # The skin bulges along the edge as well, most over the wide triangles of a wall. Twice that is safe.
        faces = np.stack([self.first[bends[some]] // 3, *way.face[last[:, some]]])
        ahead = np.roll(self.triangles[faces], -1, axis=2) - self.triangles[faces]
        turned = np.roll(self.corner_normals[faces], -1, axis=2) - self.corner_normals[faces]
        rise = np.maximum(np.einsum("fecj,ej->fec", ahead, axis) * np.einsum(
            "fecj,ej->fec", turned, axis), 0.0).max(axis=2) / 8.0
        clear = np.maximum(clear, 0.0) + 2.0 * np.maximum(rise[0], rise[1:]).T
        length = self.length[bends[some]] * np.abs(np.einsum("ij,ij->i", self.side[bends[some]], axis))
        strength = strength[some] / outward[some]
        found.append(JoinedEdges(
            start + middle, axis, length, normals, lean[:, some].T, clear, math.pi + bend,
            way.face[last[:, some]].T, strength[:, None] * share, over[:, some].T))
        return steps


def step_height(height, length, wavelength):
    """The height of the steps that are a wavelength long together, with all higher ones; else 0."""
    order = np.argsort(-height, kind="stable")
    enough = np.cumsum(length[order]) >= wavelength
    return height[order[np.argmax(enough)]] if enough.any() else 0.0


def _spread(own, way, stop, turn, steps):
    """How much the skin has bent at 0, 1, ... ``steps`` along each way, (way, step).

    ``own`` is the bend where each way starts, and ``stop`` where it leaves a triangle and bends by
    ``turn``. Such a bend stands for what the skin does from the middle of the facet before it to the
    middle of the next one, so that a skin in few large facets bends as evenly as in many small ones.
    """
    order = np.argsort(way, kind="stable")          # each way is in order already
    way, stop, turn = way[order], stop[order], turn[order]
    # Triangles in one plane are one facet.
    some = (np.abs(turn) > 1e-6) | np.append(way[1:] != way[:-1], True)
    way, stop, turn = way[some], stop[some], turn[some]
    ends = np.append(way[1:] != way[:-1], True)
    begins = np.append(True, ends[:-1])
    start = np.where(begins, 0.0, np.append(0.0, stop[:-1]))
    before = np.cumsum(turn) - turn
    before -= before[np.maximum.accumulate(np.where(begins, np.arange(len(way)), 0))]
    # Where the sum is known: at the start, in the middle of each facet, and past the last one.
    place = np.concatenate([start[begins], 0.5 * (start + stop), (1.5 * stop - 0.5 * start)[ends]])
    bent = np.concatenate([-0.5 * own[way[begins]], before, (before + turn)[ends]])
    way = np.concatenate([way[begins], way, way[ends]])
    order = np.lexsort([np.arange(len(way)), place, way])
    place, bent, way = place[order], bent[order], way[order]
    far = 2.0 * steps
    at = np.arange(steps + 1)
    behind = np.searchsorted(way * 2.0 * far + np.minimum(place, far),
                             (np.arange(len(own))[:, None] * 2.0 * far + at).ravel(), side="right") - 1
    ahead = np.minimum(behind + 1, len(way) - 1)
    ahead = np.where(way[ahead] == way[behind], ahead, behind)
    part = (np.tile(at, len(own)) - place[behind]) / np.maximum(place[ahead] - place[behind], 1e-300)
    return (bent[behind] + np.minimum(part, 1.0) * (bent[ahead] - bent[behind])).reshape(-1, steps + 1)


def _merged(edges, size):
    """One edge for all those in a cell of this size that have the same skin beside them.

    Every bend of a rounding has its share of the same edge, so there are far more than needed.
    Those that end in a wall stay by themselves: with others among them the wall would seem to lean,
    and a look along it would miss the edge.
    """
    turned = _upright(edges.along) < 0.0
    edges.along[turned] *= -1.0
    for both in (edges.normals, edges.lean, edges.clear, edges.faces, edges.walls):
        both[turned] = both[turned, ::-1]
    weight = np.maximum(np.abs(edges.share).sum(axis=1), 1e-12) * edges.length
    same = _alike(np.concatenate([np.floor(edges.middle / size), np.round(edges.along * _ALIKE),
                                  np.round(edges.normals.reshape(-1, 6) * _ALIKE), edges.walls], axis=1))
    count = same.max() + 1
    whole = np.bincount(same, weight, count)
    mean = lambda values: (np.stack([np.bincount(same, weight * part, count) for part in
                                     values.reshape(len(values), -1).T], axis=1) / whole[:, None]
                           ).reshape(count, *values.shape[1:])
    most = lambda values: np.stack([np.maximum.reduceat(part[order], start) for part in values.T], axis=1)
    order = np.argsort(same, kind="stable")
    start = np.searchsorted(same[order], np.arange(count))
    along = _unit(mean(edges.along))
    normals = mean(edges.normals)
    normals = _unit(normals - np.einsum("eki,ei->ek", normals, along)[..., None] * along[:, None])
    length = most(edges.length[:, None])[:, 0]
    share = np.stack([np.bincount(same, edges.length * part, count) for part in edges.share.T], axis=1)
    # On a curve their middle lies below them.
    middle = mean(edges.middle)
    clear = edges.clear + np.maximum(np.einsum(
        "ej,ekj->ek", edges.middle - middle[same], normals[same]), 0.0)
    return JoinedEdges(middle, along, length, normals, most(edges.lean), most(clear),
                       mean(edges.angle), edges.faces[order[start]], share / length[:, None],
                       edges.walls[order[start]])


def _alike(key):
    """Number the rows of whole numbers, equal ones alike."""
    mix = np.random.default_rng(1).integers(1, 2 ** 62, key.shape[1])
    return np.unique((key.astype(np.int64) * mix).sum(axis=1), return_inverse=True)[1].ravel()


def _upright(directions):
    """1 or -1, so that a direction and its opposite become the same."""
    return np.where(directions @ [0.83, 0.47, 0.29] < 0.0, -1.0, 1.0)


def _unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-300)
