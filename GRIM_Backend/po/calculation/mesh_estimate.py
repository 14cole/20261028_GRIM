"""Estimate a metal body's response, bare or coated, from its surface mesh.

Each triangle returns its physical-optics field, integrated exactly over the
triangle, where the radar sees it. Every sharp outer edge adds the part of edge
diffraction that physical optics leaves out (Ufimtsev's fringe field of the
wedge), and so does a rounding much smaller than the wavelength, however finely it
is drawn. What bounces from face to face, as in corners and ducts, is followed by
ray tubes. A coating on the skin, on a part of it, or one for each block of the
mesh, is described by its surface impedance. Waves that travel along or creep around the body are left out,
unless the body is solved in full wave instead (full_wave.py). See GRIM_Backend/docs/PO_SOLVER_METHOD.md.

The result is an ordinary radar-frame body file, marked as an estimate.
"""
import json
import math
import os
from pathlib import Path
import tempfile
import time
from typing import NamedTuple

import numpy as np

from GRIM_Backend.geometry.frames import UNIT_SCALE, to_axis_frame
from GRIM_Backend.geometry.orientation import (
    drawn_once, facing_alike, neighbors, outside, same_corners, shared_faces, welded,
)
from GRIM_Backend.po.calculation import coated_skin, estimate_advice as advice
from GRIM_Backend.po.calculation.look_workers import share, stop_if as _stop_if
from GRIM_Backend.po.calculation.joints import Joints, in_part_alone, met, with_own_corners
from GRIM_Backend.po.calculation.small_roundings import Roundings, rungs_of
from ghost_backend.assembly.line_expansion import C0, _pol_unit_vectors
from ghost_backend.twod.assembly.native import phase as native_phase

SCHEMA = "ghost.assembly.mesh-estimate.v1"
# One of the keys every GRIM writer keeps, so the assembled vehicle carries it too.
RECORD_KEY = "component_provenance_json"
# The azimuth is phi of the mesh's own axes, from CAD +x toward +y, as in other solvers that are
# run on the same mesh. The nose, CAD +y, is then at 90.
NOSE_AZIMUTH_DEG = 90.0

# The names that a result keeps for the units. The PO Solver and Assembly tabs know no others.
_UNIT_NAMES = {"m": "meters", "mm": "millimeters", "in": "inches", "inch": "inches", "ft": "feet"}

# Said wherever an estimate is shown.
LIMITS = ("Near the nose and tail of a pointed body the real return can be 5 to 10 dB higher, "
          "and far higher where both ends are pointed.")
# With GHOST's solution of the round body.
LIMITS_WITH_GHOST = ("GHOST solves the round body, and physical optics what the fins and wings add. "
                     "Single looks near the nose can still be about 5 dB off.")
# In full wave.
LIMITS_FULL_WAVE = ("On rockets with wings and fins 99 of 100 looks came out within 3 dB of other full-wave "
                    "solutions.")
# And of a body that is coated in part.
LIMITS_IN_PART = ("Within 10 degrees of a coated nose with bare metal behind it, the real return can "
                  "be up to 10 dB lower.")

# Neighbors that turn by more than this meet in an edge. From the smaller angle on they
# do where the skin beside them does not keep turning; else they stand for a curve.
SHARP_EDGE_DEG = 30.0
CREASE_DEG = 10.0
# Up to this turn from facet to facet a round body may be meant, drawn with few sides.
_ROUND_DEG = 50.0
# A mesh is fine enough up to the frequency at which its flats lie this many wavelengths below the round
# skin, on all but this share of it. What lies nearer than the last number, per body size, is no round skin.
_BELOW_ROUND, _COARSE_SHARE, _HARDLY_ROUND = 0.004, 0.01, 1e-7
# A strip of the skin narrower than this share of the body size takes the direction of
# the skin beside it. CAD exports write triangles with next to no height, whose own
# direction is rounding noise, and a rounding this small is a sharp edge to the radar.
_NARROW_STRIP = 1e-4
# How far, per body size, the mesh of a coated area may lie off the skin of the body.
_ON_THE_SKIN = 1e-3
# Points that tell where the border of that area crosses triangles of the body, about.
_BORDER_POINTS = 200_000
# A look along a face counts the edge at the far end of that face half, the mean of a look from
# just above the face and one from below. From one to the other the edge fades in, within this many
# radians of the face, and within this share of the angle by which a flat triangle leans from the
# curved skin that it stands for: so far the direction of that skin is in doubt.
_ALONG_A_FACE, _IN_DOUBT = 1e-4, 1.0 / 3.0
# A row of edges is the rim of a curved skin if it bends by more than this in all.
_ROUNDING_DEG = 18.0
# Pieces the skin is cut into where another part of the body may hide it, per
# body size, and how many of them are traced.
_PIECES_ACROSS = 80
_MAX_PIECES = 120_000
_MAX_TRACED = 20_000
_LOOKS_PER_TASK = 4
# Reflections followed at most, the first one included. Without a number chosen, rays are
# followed until they leave the body. The few that do not, deep in a duct, end here.
MAX_BOUNCES = 50
# A result says so when more than this share of what the radar lights is not followed on.
_LEFT_OVER = 0.01
# Pieces of skin that send ray tubes on: per body size, about how many are aimed at
# (never fewer than the mesh has triangles), and how much smaller they are where
# another surface rises from them.
_TUBES_ACROSS = 40
_MAX_TUBES = 40_000
_FINER_AT_JOINTS = 4
# A tube is split, this often at most, while its phase bends by more than this many
# radians from one end of a side to the other, or the slope at which it lands varies
# by more than this fraction. For some frequencies it is split at half of that bend.
_MAX_BEND = 2.0
_MAX_FAN = 0.5
_HALVINGS = 3
# On a coated skin every tube carries a field for each frequency. So many of them at
# most are followed at once by each worker, which keeps it to about 100 MB.
_MAX_CARRIED = 100_000
# So many frequencies of a coated body are computed at once. The tables of its edges take 0.2 MB for each.
_FREQUENCIES_AT_ONCE = 500


def _above(turn, limit_deg):
    """Whether turns exceed a limit. Rounding must not decide for a turn right at it."""
    return turn > math.radians(limit_deg) + 1e-5


def _single_bends(turn, along, corners, face, other, least_deg, most_deg, drawn=None):
    """Sides that turn by ``least_deg`` to ``most_deg`` with skin beside them that does not.

    A crease is one; the sides of a curve drawn with flat triangles are not: there the turn
    goes on, by a quarter as much or more about the same direction, at the next line of
    sides. ``turn``, unit direction ``along`` and vertex numbers ``corners`` belong to the
    sides between ``face`` and ``other``. Turns above ``most_deg`` end the skin.
    ``drawn``, the triangles and the point where each side begins, tells flat faces of the body
    from steps of a curve as well. A curve then has three such lines or more, each turning by a
    third as much as the next one at least, and no stretch of it is ten times as wide as the
    next. A single triangle can lie unevenly on a curve, so one of the two at a crease has several.
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    def groups(one, two, size):
        links = coo_matrix((np.ones(len(one)), (one, two)), shape=(size, size))
        return connected_components(links, directed=False)[1]

    found = _above(turn, least_deg) & ~_above(turn, most_deg)
    if not found.any():
        return found
    flat = turn < math.radians(0.1 * least_deg)
    patch = groups(face[flat], other[flat], int(max(face.max(), other.max())) + 1)
    # The bent sides around each flat patch, one patch after the other.
    bent = np.flatnonzero(~flat & ~_above(turn, most_deg))
    side = np.concatenate([bent, bent])
    owner = np.concatenate([patch[face[bent]], patch[other[bent]]])
    order = np.argsort(owner, kind="stable")
    side, owner = side[order], owner[order]
    # Where the same side stands for the patch on its other side.
    partner = np.argsort(order)[(order + len(bent)) % len(order)]
    # Sides that follow each other around the patch without a corner are one line.
    entry = np.tile(np.arange(len(side)), 2)
    vertex = corners[side].T.ravel()
    leaving = np.concatenate([along[side], -along[side]])
    order = np.lexsort((vertex, owner[entry]))
    one, two = order[:-1], order[1:]
    follows = ((owner[entry[one]] == owner[entry[two]]) & (vertex[one] == vertex[two])
               & (np.einsum("ij,ij->i", leaving[one], leaving[two]) < -0.85))
    one, two = entry[one], entry[two]
    line = groups(one[follows], two[follows], len(side))
    fits, much = np.ones(len(side), bool), 0.25
    if drawn is not None:
        triangles, start = drawn
        holds = np.bincount(patch)
        found &= (holds[patch[face]] > 1) | (holds[patch[other]] > 1)
        # How wide the patch is across each of its lines.
        one = np.unique(line, return_index=True)[1]
        size = holds[owner[one]]
        begin = np.cumsum(size) - size
        inside = np.argsort(patch, kind="stable")[
            np.arange(size.sum()) + np.repeat((np.cumsum(holds) - holds)[owner[one]] - begin, size)]
        way = triangles[inside] - np.repeat(start[side[one]], size, axis=0)[:, None]
        off = np.linalg.norm(np.cross(way, np.repeat(along[side[one]], size, axis=0)[:, None]), axis=2)
        wide = np.maximum.reduceat(off.max(axis=1), begin)[line]
        fits, much = wide <= 10.0 * wide[partner], 1.0 / 3.0
    order = np.lexsort((line, owner))
    side, owner, line, fits = side[order], owner[order], line[order], fits[order]
    begin = np.flatnonzero(np.diff(line, prepend=-1))
    count = np.diff(begin, append=len(line))
    # Of a long line, a hundred sides or so speak for all.
    rank = np.arange(len(line)) - np.repeat(begin, count)
    speaks = np.flatnonzero(rank % (np.repeat(count, count) // 100 + 1) == 0)
    begin = np.flatnonzero(np.diff(owner[speaks], prepend=-1))
    count = np.diff(begin, append=len(speaks))
    spot = np.zeros(len(patch), int)
    spot[owner[speaks[begin]]] = np.arange(len(begin))
    # Compare each side with those of the other lines around the same patch.
    own = np.flatnonzero(found[side]) if drawn is None else np.arange(len(side))
    many = count[spot[owner[own]]]
    parts = np.split(np.arange(len(own)), np.flatnonzero(np.diff(np.cumsum(many) // 1_000_000)) + 1)

    def going_on():
        """Sides, each with one of another line around the same patch at which the turn goes on."""
        for some in parts:
            size = many[some]
            mine = np.repeat(own[some], size)
            near = speaks[np.arange(size.sum()) - np.repeat(np.cumsum(size) - size, size)
                          + np.repeat(begin[spot[owner[own[some]]]], size)]
            alike = np.abs(np.einsum("ij,ij->i", along[side[mine]], along[side[near]]))
            on = ((line[mine] != line[near]) & fits[mine] & fits[near]
                  & (turn[side[near]] * alike > much * turn[side[mine]]))
            yield mine[on], near[on]

    if drawn is None:
        for mine, _near in going_on():
            found[side[mine]] = False
        return found
    ends = np.ones(len(side), bool)
    for mine, _near in going_on():
        ends[mine] = False
    # The turn goes on both ways from these, so a line at which it goes on with one of them is of a curve.
    inner = np.bincount(side, ends, len(turn)) == 0
    for mine, near in going_on():
        found[side[mine[inner[side[mine]] | inner[side[near]]]]] = False
    return found


def _between_faces(turn, corners, face, other):
    """Sides between two flat faces that the body really has.

    The corners of a mesh lie on the skin, so none lies inside a flat that stands for a round one. Where all
    triangles around a corner lie in one plane, that face is flat.
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    flat = turn < math.radians(0.1)
    if flat.all():
        return np.zeros(len(turn), bool)
    count = int(max(face.max(), other.max())) + 1
    links = coo_matrix((np.ones(flat.sum()), (face[flat], other[flat])), shape=(count, count))
    patches = connected_components(links, directed=False)[1][np.stack([face, other])]
    least, most = np.full(corners.max() + 1, count), np.full(corners.max() + 1, -1)
    for end in corners.T:
        for patch in patches:
            np.minimum.at(least, end, patch)
            np.maximum.at(most, end, patch)
    real = np.zeros(count, bool)
    real[least[least == most]] = True
    return real[patches].all(axis=0)


def _sag(area, turn, length, sides, creases):
    """How far flat facets stray from the curved skin that they may stand for.

    ``sides`` are the arguments of ``_single_bends``, and ``creases`` those that the body really has.
    A facet much wider than the next one is a wall beside a rounding.
    """
    face, other = sides[-2:]
    sag = np.zeros(len(area))
    curved = ~_above(turn, _ROUND_DEG) & ~creases
    width = 2.0 * area[np.stack([face, other])] / length
    narrow = width.min(axis=0)
    for side, wide in zip((face, other), width):
        part = curved & (wide <= 3.0 * narrow)
        np.maximum.at(sag, side[part], (narrow * turn / 8.0)[part])
    return sag


def _corner_normals(corner, triangles, normals, area, smooth):
    """Normal of the skin at every triangle corner, smooth across all but sharp sides.

    Goes with the number of the point that each corner is, on each skin that meets there.
    ``smooth`` holds the pairs of triangle sides (numbered as in ``_neighbors``)
    that the skin crosses without an edge. Flat stretches weigh by their size, so
    that a wall keeps its direction where a rounding begins.
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    def grouped(first, second, count):
        links = coo_matrix((np.ones(len(first)), (first, second)), shape=(count, count))
        return connected_components(links, directed=False)[1]

    first, second = smooth
    face, other = first // 3, second // 3
    # Corners of neighbors that are the same point of the skin.
    following = lambda side: 3 * (side // 3) + (side % 3 + 1) % 3
    point = grouped(np.concatenate([first, following(first)]),
                    np.concatenate([following(second), second]), corner.size)
    flat = np.einsum("ij,ij->i", normals[face], normals[other]) > 1.0 - 1e-9
    stretch = grouped(face[flat], other[flat], len(corner))
    size = np.bincount(stretch, area)[stretch]
    ahead = np.roll(triangles, -1, axis=1) - triangles
    back = np.roll(triangles, 1, axis=1) - triangles
    angle = np.arctan2(np.linalg.norm(np.cross(ahead, back), axis=2),
                       np.einsum("ijk,ijk->ij", ahead, back))
    weight = (angle * size[:, None]).ravel()
    total = np.stack([np.bincount(point, weight * np.repeat(normals[:, axis], 3))
                      for axis in range(3)], axis=1)
    total /= np.maximum(np.linalg.norm(total, axis=1), 1e-300)[:, None]
    return total[point].reshape(-1, 3, 3), point


def _beside_edges(sides, triangles, normals, skin, point, level):
    """The skin beside each edge: its direction, how the triangle leans from it, how far it rises.

    A flat triangle at the rim of a curved skin leans from it, by a degree or two in a mesh of
    irregular triangles: its corner off the rim lies on the skin, and the middle of a straight
    edge lies under it. How the rim turns from one edge to the next tells how far. ``sides``
    holds the two triangle sides (numbered as in ``_neighbors``) at each edge, ``skin`` the number
    of each triangle's skin, and ``point`` is from ``_corner_normals``. ``level`` tells which
    triangles have another one in their plane beside them. Directions are square to the edge.
    The lean is in radians, and the rise that of the skin over the middle of the edge.
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    dot = lambda a, b: np.einsum("ij,ij->i", a, b)
    face, side = sides.ravel() // 3, sides.ravel() % 3
    start, end, top = (triangles[face, (side + step) % 3] for step in range(3))
    along, inward, normal = end - start, top - 0.5 * (start + end), normals[face]
    length = np.linalg.norm(along, axis=1)
    along /= length[:, None]

    # The edges of one skin follow each other around it, the next from where this one ends.
    ends = 3 * face + (side + np.arange(2)[:, None]) % 3
    ends = np.unique(point[ends] * (skin.max() + 1) + skin[face], return_inverse=True)[1]
    ends = ends.reshape(2, -1)
    leaves = np.full(ends.size, -1)
    leaves[ends[0]] = np.arange(len(face))
    before, after = np.arange(len(face)), leaves[ends[1]]
    # A side much longer than the next one is a wall beside a rounding, as in ``_sag``.
    goes_on = ((after >= 0) & (dot(along, along[after]) > 0.85)
               & (np.maximum(length, length[after]) <= 3.0 * np.minimum(length, length[after])))
    before, after = before[goes_on], after[goes_on]
    # Only a rounding goes on bending. The faces of a fin and the panels of a wing bend a little.
    row = connected_components(coo_matrix(
        (np.ones(len(before)), (before, after)), shape=2 * (len(face),)), directed=False)[1]
    bend = np.abs(dot(along[before] - along[after], 0.5 * (normal[before] + normal[after])))
    rounded = np.bincount(row[before], bend, len(face))[row[before]] > math.radians(_ROUNDING_DEG)
    before, after = before[rounded], after[rounded]
    turn = 2.0 * (along[before] - along[after]) / (length[before] + length[after])[:, None]
    both = np.concatenate([before, after])
    curve = (np.bincount(both, dot(np.concatenate([turn, turn]), normal[both]), len(face))
             / np.maximum(np.bincount(both, minlength=len(face)), 1))

    across = dot(inward, along)
    inward -= across[:, None] * along
    height = np.maximum(np.linalg.norm(inward, axis=1), 1e-300)
    inward /= height[:, None]
    # A tube or a wing is straight in one direction, and its rim may cut it at a slant: the skin
    # then turns away from the edge too, ``slant`` times as much as along it. How the directions
    # turn along the rim tells it. They depend on the lean and the lean on the slant, and every
    # round leaves about a third of the error. A triangle with another one in its plane lies in
    # the skin, as in the strips of a tube or a wing.
    first, last, flat = np.arange(len(face)), np.arange(len(face)), normal
    last[before], first[after] = after, before
    for _ in range(4):
        change = normal[last] - normal[first]
        bent = dot(change, along)
        slant = np.clip(dot(change, inward) / np.where(np.abs(bent) > 1e-9, bent, np.inf), -2.0, 2.0)
        beyond = (across + slant * height) / (0.5 * length)         # the ends of the edge are at 1
        lean = np.where(level[face], 0.0, curve * length ** 2 / (8.0 * height)
                        * np.maximum(1.0 - beyond ** 2, -3.0))
        normal = flat + lean[:, None] * inward
        normal /= np.linalg.norm(normal, axis=1)[:, None]
    return (normal.reshape(-1, 2, 3), np.abs(lean).reshape(-1, 2),
            np.maximum(curve * length ** 2 / 8.0, 0.0).reshape(-1, 2))


def _spread(triangles):
    """Points spread evenly over each triangle, the triangle of each, and how many it has."""
    cuts = int(np.clip(math.sqrt(_BORDER_POINTS / max(len(triangles), 1)), 1, 8))
    row, column = np.divmod(np.arange(cuts * cuts), cuts)
    share = np.stack([row, column], axis=1) + 1.0 / 3.0
    over = row + column >= cuts         # these lie in the other half of the square
    share[over] = cuts - share[over]
    share = np.column_stack([share, cuts - share.sum(axis=1)]) / cuts
    return (np.einsum("pc,tcj->tpj", share, triangles).reshape(-1, 3),
            np.repeat(np.arange(len(triangles)), cuts * cuts), cuts * cuts)


class _CoatedArea:
    """The mesh of a coated part of the skin, in patches that end at its sharp edges."""

    def __init__(self, triangles, extent):
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components

        if (triangles.ndim != 3 or triangles.shape[1:] != (3, 3)
                or not np.all(np.isfinite(triangles))):
            raise ValueError("The mesh of the coated area holds no triangles that can be read.")
        across = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        size = 0.5 * np.linalg.norm(across, axis=1)
        kept = np.flatnonzero(size > 0.0)
        kept = kept[drawn_once(welded(triangles[kept], extent))]
        if not len(kept):
            raise ValueError("The mesh of the coated area holds no triangles.")
        self.triangles, self.size = triangles[kept], size[kept]
        corner = welded(self.triangles, extent)
        turned, self._part = facing_alike(corner, self.size)
        self.normals = across[kept] / (2.0 * self.size * np.where(turned, -1.0, 1.0))[:, None]
        first, second, _alike, alone = neighbors(corner)
        self._open = np.zeros(self._part.max() + 1, bool)
        self._open[self._part[alone // 3]] = True

        face, other = first // 3, second // 3
        along = self.triangles[face, (first % 3 + 1) % 3] - self.triangles[face, first % 3]
        length = np.maximum(np.linalg.norm(along, axis=1), 1e-300)
        turn = np.arccos(np.clip(np.einsum(
            "ij,ij->i", self.normals[face], self.normals[other]), -1.0, 1.0))
        sides = (turn, along / length[:, None],
                 np.stack([corner[face, first % 3], corner[face, (first % 3 + 1) % 3]], axis=1),
                 face, other)
        self.sag = _sag(self.size, turn, length, sides, _single_bends(*sides, 1.0, _ROUND_DEG))
        smooth = ~_above(turn, SHARP_EDGE_DEG)
        self.patch = connected_components(coo_matrix(
            (np.ones(smooth.sum()), (face[smooth], other[smooth])), shape=(len(kept),) * 2),
            directed=False)[1]

    def near_corners(self):
        """Points next to the corners of the triangles, and the triangle of each."""
        step = min(3, 3 * len(self.size) // _BORDER_POINTS + 1)
        points = 0.97 * self.triangles + 0.01 * self.triangles.sum(axis=1)[:, None]
        return (points.reshape(-1, 3)[::step],
                np.repeat(np.arange(len(self.size)), 3)[::step])

    def face(self, face, away, extent):
        """Turn each patch to the side of the body that it lies on.

        ``away`` is how far the points on these triangles are from skin that faces like the
        patch, and from skin that faces the other way. Those that lie closest tell, as flat
        triangles cut the curve between their corners and may come near the back of a wall.
        """
        patch, nearest, count = self.patch[face], away.min(axis=0), self.patch.max() + 1
        closest = np.full(count, np.inf)
        np.minimum.at(closest, patch, nearest)
        tells = nearest <= closest[patch] + 0.1 * _ON_THE_SKIN * extent
        same = 2e-6 * extent                # both sides of a sheet, which lie at one place
        votes = self.size[face] * tells * (
            1.0 * (away[0] < away[1] - same) - 1.0 * (away[1] < away[0] - same))
        votes = np.bincount(patch, votes, count)
        # Where both sides are as near, the patch is drawn like the others.
        turned = np.where(votes == 0.0, votes.sum() < 0.0, votes < 0.0)
        self.normals[turned[self.patch]] *= -1.0

    def should_lie_on(self, face, drawn):
        """Which points belong on the skin: of a solid only its side there does."""
        touches = np.bincount(self._part[face], drawn) > 0
        return (self._open | ~touches)[self._part[face]]

    def square_meters(self, face, which):
        return float(self.size[face[which]].sum())


def _refuse_two_skins(corner, skin, blocks):
    """A surface that two blocks hold has no one material. Their order would decide."""
    number, way = same_corners(corner)
    side = 2 * number + way
    order = np.lexsort((skin, side))
    twice = np.flatnonzero((side[order[1:]] == side[order[:-1]]) & (skin[order[1:]] != skin[order[:-1]]))
    if len(twice):
        block, names = blocks
        first, second = (names[block[order[twice[0] + step]]] for step in (0, 1))
        raise ValueError(
            f"The blocks {first} and {second} hold the same surface, and have different materials. "
            "Take it out of one of them, or give both the same material.")


class MeshShape:
    """Outward triangles, sharp outer edges and what may hide them, in meters.

    ``skin`` numbers what covers each triangle: 0 is bare metal, 1 the first coating.
    ``blocks`` goes with it: the block of each triangle, and their names.
    ``coated_area`` holds the triangles of the skin that one coating covers. Without
    either, that coating covers all. Where the skin changes there is an edge as well,
    however smooth the surface.
    """

    def __init__(self, triangles, *, flip_normals=False, coated_area=None, skin=None,
                 blocks=None, cancel_check=None):
        triangles = np.asarray(triangles, float)
        if triangles.ndim != 3 or triangles.shape[1:] != (3, 3) or not len(triangles):
            raise ValueError("The mesh holds no triangles.")
        if not np.all(np.isfinite(triangles)):
            raise ValueError("The mesh holds coordinates that are not numbers.")
        self.extent = float(np.ptp(triangles.reshape(-1, 3), axis=0).max())
        if self.extent <= 0.0:
            raise ValueError("The mesh has no size.")
        corner = welded(triangles, self.extent)
        keep = ((corner[:, 0] != corner[:, 1]) & (corner[:, 1] != corner[:, 2])
                & (corner[:, 2] != corner[:, 0]))
        shared = shared_faces(triangles[keep], corner[keep])
        if shared.any():
            shared &= ~in_part_alone(triangles[keep], corner[keep], shared)
        keep[keep] = ~shared
        corner[keep] = with_own_corners(triangles[keep], corner[keep])
        if blocks is not None:
            block, names = blocks
            _refuse_two_skins(corner[keep], np.asarray(skin)[keep], (block[keep], names))
        keep &= drawn_once(corner)
        if not keep.any():
            raise ValueError("The mesh holds no triangles.")
        triangles, corner = triangles[keep], corner[keep]
        skin = np.ones(len(triangles), int) if skin is None else np.asarray(skin, int)[keep]

        _stop_if(cancel_check)
        found = outside(triangles, corner, flip_open=flip_normals)
        triangles[found.turn] = triangles[found.turn][:, ::-1]
        corner[found.turn] = corner[found.turn][:, ::-1]
        # A closed part says itself which side is out. An open one is only reported.
        self.part_count, self.open_part_count = len(found.open), int(found.open.sum())
        self.inward_open_parts = int(np.count_nonzero(
            found.open & (found.volume < -0.01 * found.area ** 1.5)))
        # A closed skin drawn once from each side has become two alike.
        if blocks is not None:
            _refuse_two_skins(corner, skin, (block[keep], names))
        keep = drawn_once(corner)
        triangles, corner = triangles[keep], corner[keep]
        self.triangles, self.skin = triangles, skin[keep]
        self.part, self.closed = found.part[keep], ~found.open[found.part[keep]]
        self.area_normals = 0.5 * np.cross(
            triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        self.area = np.linalg.norm(self.area_normals, axis=1)
        # Of the flat triangles themselves; narrow strips get other ones in ``normals``.
        self.plane_normals = self.area_normals / np.maximum(self.area, 1e-300)[:, None]
        self.normals = self.plane_normals.copy()
        # Square meters of that area on the skin; coated outside it, left bare within it, and
        # drawn where there is no skin.
        self.coated_area_drawn = float(self.area.sum())
        self.coated_beyond = self.left_bare = self.off_the_skin = 0.0

        _stop_if(cancel_check)
        # Turn of the skin across every shared side, and whether it bulges out there.
        first, second, alike, _alone = neighbors(corner)
        face, other = first // 3, second // 3
        head, tail = triangles[face, first % 3], triangles[face, (first % 3 + 1) % 3]
        length = np.linalg.norm(tail - head, axis=1)
        self._straighten(face, other, length)
        turn = np.arccos(np.clip(np.einsum(
            "ij,ij->i", self.normals[face], self.normals[other]), -1.0, 1.0))
        # At the rim of a sheet drawn from both sides the normals are opposite, and rounding
        # decides the sign of their product.
        inner = np.einsum("ij,ij->i", np.cross(
            self.normals[face], self.normals[other]), tail - head) < -1e-3 * length
        sides = (turn, (tail - head) / length[:, None],
                 np.stack([corner[face, first % 3], corner[face, (first % 3 + 1) % 3]], axis=1),
                 face, other)
        sharp = _above(turn, SHARP_EDGE_DEG)
        shallow = _single_bends(*sides, 1.0, SHARP_EDGE_DEG, (triangles, head))
        single = _single_bends(*sides, CREASE_DEG, SHARP_EDGE_DEG) & ~sharp
        sharp |= single
        smooth = ~sharp
        creases = _single_bends(*sides, 1.0, _ROUND_DEG)
        self.sag = _sag(self.area, turn, length, sides, creases)
        # Joints and shadows go by that one. How fine the mesh is takes more of the creases out.
        creases |= _single_bends(*sides, 1.0, _ROUND_DEG, (triangles, head)) | _between_faces(turn, *sides[2:])
        self._below_round = _sag(self.area, turn, length, sides, creases)
        bends = first, second, np.where(inner, -turn, turn), sharp, single, alike
        if coated_area is not None:
            self._coat(_CoatedArea(np.asarray(coated_area, float), self.extent), cancel_check)
        _stop_if(cancel_check)
        outer = sharp & ~inner | smooth & (self.skin[face] != self.skin[other])
        ends, sides = (np.stack(both, axis=1)[outer] for both in ((head, tail), (first, second)))
        # The face with the higher number comes first, so bare metal comes last.
        swap = self.skin[sides[:, 0] // 3] < self.skin[sides[:, 1] // 3]
        ends[swap], sides[swap] = ends[swap, ::-1], sides[swap, ::-1]
        self.edges, self.edge_faces = ends, sides // 3
        joined = smooth & alike
        self.corner_normals, point = _corner_normals(
            corner, triangles, self.normals, self.area, (first[joined], second[joined]))
        # To a ray that bounces, a flat face beside a shallow crease is flat, and no part of a curve.
        joined &= ~shallow
        self.bounce_normals = _corner_normals(
            corner, triangles, self.normals, self.area, (first[joined], second[joined]))[0]
        level = np.zeros(len(triangles), bool)
        in_plane = joined & (np.einsum(
            "ij,ij->i", self.normals[face], self.normals[other]) > 1.0 - 1e-9)
        level[face[in_plane]] = level[other[in_plane]] = True
        self.edge_normals, self.edge_lean, self.edge_rise = _beside_edges(
            sides, triangles, self.normals, self.skin, point, level)
        # Outside the wedge. Where a coating ends on smooth skin, it is flat there.
        self.edge_angle = math.pi + np.where(sharp[outer], np.arccos(np.clip(
            np.einsum("ei,ei->e", *self.edge_normals.swapaxes(0, 1)), -1.0, 1.0)), 0.0)

        _stop_if(cancel_check)
        self.free = self._never_hidden(np.unique(corner, return_index=True)[1])
        self.roundings = Roundings(self.triangles, point, self.normals, self.area, self.corner_normals,
                                   _NARROW_STRIP * self.extent, *bends, self.skin[face] != self.skin[other],
                                   self.extent / _PIECES_ACROSS)
        self.edge_bends = np.flatnonzero(outer)

    def __getstate__(self):
        """For another process, which gets the edges with its looks."""
        return {name: value for name, value in vars(self).items() if name != "roundings"}

    def _coat(self, area, cancel_check=None):
        """Find the triangles that lie in ``area``, a mesh of a part of the skin.

        Its triangles may be others than those of the body, and drawn from either side. The
        body's triangle belongs to it when a short line through its middle, square to it,
        meets a patch of the area that lies on this side of the body.
        """
        from ghost_backend.geometry.occlusion import Occluder

        body, skin = Occluder(self.triangles), Occluder(area.triangles)
        reach, own = _ON_THE_SKIN * self.extent + 2.0 * self.sag, 2.0 * area.sag
        off = _ON_THE_SKIN * self.extent + own

        def on_body(points, face):
            return met(points, area.normals[face], off[face], body, self.normals,
                        2.0 * self.sag, cancel_check)

        def on_area(points, normals, limit):
            return met(points, normals, limit, skin, area.normals, own, cancel_check)

        points, face = area.near_corners()
        away, _ = on_body(points, face)
        area.face(face, np.abs(away), self.extent)
        away, _ = on_area(self.triangles.mean(axis=1), self.normals, reach)
        coated = np.isfinite(away[0])
        self.skin = coated.astype(int)

        points, face, each = _spread(area.triangles)
        away, under = (found[0] for found in on_body(points, face))
        drawn = np.isfinite(away)
        if not drawn.any():
            raise ValueError(
                "The coated area does not lie on the skin of the body. Export both meshes in "
                "the same units and at the same place.")
        self.off_the_skin = area.square_meters(face, ~drawn & area.should_lie_on(face, drawn)) / each
        # Of two layers, such as both sides of a thin solid, the one next to the skin counts.
        some = np.flatnonzero(drawn)
        _, first = on_area(points[some] + away[some, None] * area.normals[face[some]],
                           area.normals[face[some]], off[face[some]])
        drawn[some] = area.patch[first[0]] == area.patch[face[some]]
        self.coated_area_drawn = area.square_meters(face, drawn) / each
        self.left_bare = area.square_meters(face, drawn & ~coated[under]) / each
        coated = np.flatnonzero(coated)
        if not len(coated):
            raise ValueError(
                "The coated area lies within single triangles of the body mesh, and only whole "
                "triangles can be coated. " + _SPLIT_THE_SKIN)
        points, face, each = _spread(self.triangles[coated])
        face = coated[face]
        away, _ = on_area(points, self.normals[face], reach[face])
        self.coated_beyond = float(self.area[face[~np.isfinite(away[0])]].sum()) / each

    def _never_hidden(self, vertices):
        """Which triangles have the whole body, its different corners, behind their plane."""
        from scipy.spatial import ConvexHull, QhullError, cKDTree

        corners = self.triangles.reshape(-1, 3)[vertices]
        middle = 0.5 * (corners.min(axis=0) + corners.max(axis=0))
        corners = corners - middle
        limit = 1e-5 * self.extent + np.einsum(
            "ij,ij->i", self.normals, self.triangles[:, 0] - middle)
        free = np.zeros(len(limit), bool)
        try:
            hull = ConvexHull(corners)
            corners = corners[hull.vertices]
            # The face of the hull that looks most alike bounds the body for most of them.
            faces, face = np.unique(
                np.round(hull.equations[:, :3], 7), axis=0, return_inverse=True)
            height = np.full(len(faces), -np.inf)
            np.maximum.at(height, face.ravel(), -hull.equations[:, 3])
            tilt, face = cKDTree(faces).query(self.normals)
            free = tilt * self.extent + height[face] <= limit
        except QhullError:                              # a flat sheet has no hull
            pass
        # A few outer points rule out most others. The rest are tried with all.
        left = np.flatnonzero(~free)
        for points in (corners[::len(corners) // 200 + 1], corners):
            ahead = [(self.normals[some] @ points.T).max(axis=1)
                     for some in np.split(left, range(2048, len(left), 2048))]
            left = left[np.concatenate(ahead) <= limit[left]]
        free[left] = True
        return free

    def _straighten(self, face, other, length):
        """Give narrow strips of the skin the normal of the skin beside them.

        ``face`` and ``other`` share sides of these lengths. The normal comes across a
        long side of the triangle, never across the narrow end of the strip, and from no
        farther than the width of such a strip.
        """
        longest = np.linalg.norm(
            self.triangles - self.triangles[:, [1, 2, 0]], axis=2).max(axis=1)
        height, limit = 2.0 * self.area / longest, _NARROW_STRIP * self.extent
        open_ = height < limit
        mine, theirs = np.concatenate([face, other]), np.concatenate([other, face])
        length = np.tile(length, 2)
        across = np.flatnonzero(open_[mine] & (length > 0.3 * longest[mine]))
        # The longest side has the last word.
        across = across[np.argsort(length[across], kind="stable")]
        mine, theirs = mine[across], theirs[across]
        # How far across the strip each normal has come; two triangles make up its width. Where there
        # is room for one of them only, neither is taken, or their short sides would be creases.
        self.strayed, half = np.zeros(len(height)), np.zeros(len(height), bool)
        while True:
            reached = self.strayed[theirs] + 0.5 * height[mine]
            taken = open_[mine] & ~open_[theirs] & (
                reached + np.where(half[theirs], 0.0, 0.5 * height[mine]) <= limit)
            if not taken.any():
                return
            strip = mine[taken]
            self.normals[strip] = self.normals[theirs[taken]]
            self.strayed[strip], half[strip] = reached[taken], ~half[theirs[taken]]
            open_[strip] = False

    def coarse_above_ghz(self):
        """Frequency above which the flats of too much round skin lie too far below it, or infinite without
        round skin."""
        curved = self._below_round > _HARDLY_ROUND * self.extent
        if not curved.any():
            return math.inf
        below, area = self._below_round[curved], self.area[curved]
        order = np.argsort(below)[::-1]
        reached = np.searchsorted(np.cumsum(area[order]), _COARSE_SHARE * area.sum())
        return _BELOW_ROUND * C0 / float(below[order[min(reached, len(order) - 1)]]) / 1e9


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


def _phase_sums(corners, k, weight, cancel_check, order=None, first=None, last=None):
    """For each wave number, the sum over triangles of ``weight`` times the mean of exp(j*k*path).

    ``corners`` (3, triangle) is the path at their corners, and ``weight`` is (triangle, 1 or
    frequency, ...). Triangle i counts for the frequencies ``order[first[i]:last[i]]``, or for all.
    """
    if order is None:
        order = np.arange(len(k))
    if native_phase.available():
        return native_phase.sums(corners, k, weight, order, first, last, cancel_check)
    found = np.zeros((len(k), *weight.shape[2:]), complex)
    for number, column in enumerate(order):
        _stop_if(cancel_check)
        on = slice(None) if first is None else np.flatnonzero((first <= number) & (number < last))
        found[column] = np.tensordot(_phase_integral(*(k[column] * corners[:, on])),
                                     weight[on, column if weight.shape[1] > 1 else 0], axes=1)
    return found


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


class _Tubes(NamedTuple):
    """Ray tubes where they arrive on the skin; one row each."""

    face: np.ndarray        # triangle they arrive on
    point: np.ndarray       # middle of the tube
    steps: np.ndarray       # two sides of its triangular footprint
    ray: np.ndarray         # direction of travel
    turns: np.ndarray       # change of that direction along both sides
    carried: np.ndarray     # field sent as V and as H; on a coated skin, per frequency
    path: np.ndarray        # distance traveled
    leg: np.ndarray         # and since the last reflection
    start: np.ndarray       # cross-section at the start
    focus: np.ndarray       # foci passed
    halvings: np.ndarray    # how often it may still be split
    first: np.ndarray       # the frequencies that it counts for, from the lowest one: from this number
    last: np.ndarray        # up to the one before this number

    def take(self, which):
        return _Tubes(*(part[which] for part in self))

    def split(self):
        """Every tube as four, each with half the sides."""
        parts = []
        for one, two, scale in (
                (-1.0 / 6.0, -1.0 / 6.0, 0.5), (1.0 / 3.0, -1.0 / 6.0, 0.5),
                (-1.0 / 6.0, 1.0 / 3.0, 0.5), (0.0, 0.0, -0.5)):
            move = one * self.steps[:, 0] + two * self.steps[:, 1]
            turn = one * self.turns[:, 0] + two * self.turns[:, 1]
            ray = self.ray + turn
            parts.append(self._replace(
                point=self.point + move, ray=ray / np.linalg.norm(ray, axis=1)[:, None],
                steps=scale * self.steps, turns=scale * self.turns, start=0.25 * self.start,
                path=self.path + np.einsum("ij,ij->i", self.ray + 0.5 * turn, move),
                halvings=self.halvings - 1))
        return _joined(parts)


def _joined(parts):
    return _Tubes(*(np.concatenate(column) for column in zip(*parts)))


class _Bounces:
    """What reaches the radar after two or more reflections.

    Every lit piece of the skin sends a tube of rays on. Where the tube lands, the
    current that it excites radiates to the radar, and the tube goes on from there.
    """

    def __init__(self, shape, occluder, lift, limit, cancel_check=None):
        self.shape, self.occluder, self.lift, self.limit = shape, occluder, lift, limit
        self._skin_of = shape.skin
        rest = np.flatnonzero(~shape.free & (shape.area > 0.0))
        longest = max(shape.extent / _TUBES_ACROSS,
                      math.sqrt(4.0 * shape.area[rest].sum() / _MAX_TUBES))
        corners, owner = _split(shape.triangles[rest], rest, longest)
        joint = self._at_joint(corners, shape.normals[owner], cancel_check)
        fine, fine_owner = _split(corners[joint], owner[joint], longest / _FINER_AT_JOINTS)
        self.corners = np.concatenate([corners[~joint], fine])
        self.owner = np.concatenate([owner[~joint], fine_owner])
        self.middle = self.corners.mean(axis=1)
        self.spread = np.cross(self.corners[:, 1] - self.corners[:, 0],
                               self.corners[:, 2] - self.corners[:, 0])
        # Barycentric coordinates have these gradients on each triangle.
        triangles = shape.triangles
        self.gradient = np.cross(
            shape.normals[:, None],
            np.roll(triangles, 1, axis=1) - np.roll(triangles, -1, axis=1)
        ) / np.where(shape.area > 0.0, 2.0 * shape.area, np.inf)[:, None, None]

    def _at_joint(self, corners, normals, cancel_check):
        """Which pieces another surface rises from, or cuts through."""
        from GRIM_Backend.geometry.surface import TriangleSurface

        triangles, middle = self.shape.triangles, corners.mean(axis=1)
        # Often a face touches the piece at its farthest corner only. Rounding must not decide then.
        radius = (1.0 + 1e-9) * np.linalg.norm(corners - middle[:, None], axis=2).max(axis=1)
        found = np.zeros(len(corners), bool)
        for piece, face in self.occluder.triangles_near(middle, radius, cancel_check):
            height = np.einsum("nij,nj->ni", triangles[face] - middle[piece, None], normals[piece])
            rises = height.max(axis=1) > 0.25 * radius[piece]
            piece, face = piece[rises], face[rises]
            away, _ = TriangleSurface._closest_on_triangles(middle[piece], triangles[face])
            found[piece[away <= radius[piece] ** 2]] = True
        return found

    def _skin(self, face, point, steps):
        """Unit normal of the smooth skin, and its change along both ``steps``."""
        gradient, normals = self.gradient[face], self.shape.bounce_normals[face]
        share = np.clip(1.0 / 3.0 + np.einsum(
            "nij,nj->ni", gradient, point - self.shape.triangles[face].mean(axis=1)), 0.0, 1.0)
        normal = np.einsum("ni,nij->nj", share, normals)
        size = np.maximum(np.linalg.norm(normal, axis=1), 1e-300)[:, None]
        normal /= size
        change = np.einsum("nsi,nij->nsj", np.einsum("nij,nsj->nsi", gradient, steps),
                           normals) / size[:, None]
        change -= np.einsum("nsj,nj->ns", change, normal)[:, :, None] * normal[:, None]
        return normal, change

    def field(self, look, k, vertical, horizontal, cancel_check, impedance=None):
        """(received V, H; sent V, H) field of one look for every wavenumber, how many bounces
        were followed, and twice the cross-section of what goes on after the last of them."""
        field, most, left = np.zeros((len(k), 2, 2), complex), 1, np.zeros(len(k))
        pieces = np.flatnonzero(self.shape.normals[self.owner] @ look > 1e-6)
        at_once = max(1, len(pieces) if impedance is None else _MAX_CARRIED // len(k))
        for at in range(0, len(pieces), at_once):
            count, rest = self._follow(field, pieces[at:at + at_once], look, k, vertical,
                                       horizontal, cancel_check, impedance)
            most, left = max(most, count), left + rest
        return field, most, left.max(initial=0.0)

    def _follow(self, field, pieces, look, k, vertical, horizontal, cancel_check, impedance):
        """Add what the tubes from these pieces return to ``field``.

        Returns the most bounces of a tube, and twice the cross-section of those that go on, for every
        wavenumber from the smallest one. Each is followed as if it were the only one.
        """
        order, rising = np.argsort(k, kind="stable"), np.sort(k)
        corners, point, count = self.corners[pieces], self.middle[pieces], len(pieces)
        steps = corners[:, 1:] - corners[:, :1]
        sent = np.stack([vertical, horizontal])
        tubes = _Tubes(
            self.owner[pieces], point, steps, np.broadcast_to(-look, point.shape),
            np.zeros_like(steps),
            np.broadcast_to(sent, (count, 2, 3) if impedance is None else (count, len(k), 2, 3)),
            -(point @ look), np.zeros(count), np.abs(self.spread[pieces] @ look), np.zeros(count),
            np.full(count, _HALVINGS), np.zeros(count, int), np.full(count, len(k)))
        for bounce in range(self.limit):
            landed, waiting = [], tubes
            while len(waiting.face):
                source, tubes, size, bend, fan = self._next(waiting, look, impedance, cancel_check)
                if bounce == 0 and not landed:
                    # The radar must light the start. Checked for the few that land.
                    lit = self._clear(waiting.point[source], waiting.face[source], look, cancel_check)
                    source, tubes, size, bend, fan = (
                        source[lit], tubes.take(lit), size[lit], bend[lit], fan[lit])
                # Where a tube lands on too much of a curve for a frequency, smaller ones go on for that one.
                # All wavenumbers from one power of 2 to the next do so together, and share their tubes.
                most = 2.0 ** np.floor(np.log2(_MAX_BEND / np.maximum(bend, 1e-300)))
                small = np.searchsorted(rising, most, side="right")
                small = np.where(tubes.halvings > 0, np.where(fan > _MAX_FAN, 0, small), len(k))
                small = np.clip(small, tubes.first, tubes.last)
                split, tubes = np.flatnonzero(small < tubes.last), tubes._replace(last=small)
                seen = np.flatnonzero((small > tubes.first) & (self.shape.normals[tubes.face] @ look > 1e-6))
                seen = seen[self._clear(tubes.point[seen], tubes.face[seen], look, cancel_check)]
                if len(seen):
                    self._radiate(field, look, k, order, sent, impedance,
                                  tubes.take(seen), size[seen], cancel_check)
                landed.append(tubes.take(small > tubes.first))
                waiting = waiting.take(source[split])._replace(first=small[split]).split()
                if bounce > 0 and len(waiting.face):
                    waiting = self._put_back(waiting, cancel_check)
            tubes = _joined(landed) if landed else tubes
            if not len(tubes.face):
                return bounce + 1, 0.0
        source = self._next(tubes, look, impedance, cancel_check)[0]
        on, off = (np.bincount(at[source], tubes.start[source], len(k) + 1) for at in (tubes.first, tubes.last))
        return self.limit + 1, np.cumsum(on - off)[:-1]

    def _put_back(self, parts, cancel_check):
        """Parts of split tubes, each at the place where it lands itself.

        They come from a flat footprint. On a curved skin that leaves them off the skin, on a hollow
        one behind it. So each is followed again from halfway along its last leg.
        """
        dot = lambda a, b: np.einsum("ij,ij->i", a, b)
        back = 0.5 * parts.leg
        face, reach = self.occluder.nearest(
            parts.point - back[:, None] * parts.ray, parts.ray, self.occluder.bias, cancel_check)
        kept = np.flatnonzero((face >= 0) & (dot(parts.ray, self.shape.normals[face]) < -1e-6))
        parts, face, on = parts.take(kept), face[kept], (reach - back)[kept]
        ray, plane = parts.ray, self.shape.normals[face]
        steps = parts.steps + on[:, None, None] * parts.turns
        off = np.einsum("nsj,nj->ns", steps, plane) / dot(ray, plane)[:, None]
        return parts._replace(
            face=face, point=parts.point + on[:, None] * ray, steps=steps - off[:, :, None] * ray[:, None],
            path=parts.path + on, leg=parts.leg + on)

    def _clear(self, point, face, look, cancel_check):
        """Whether the radar sees these points of the skin."""
        return self.occluder._rays_clear(
            point + self.lift * self.shape.normals[face],
            np.broadcast_to(look, point.shape), self.occluder.bias, cancel_check)

    def _next(self, tubes, look, impedance, cancel_check):
        """Reflect tubes and follow them to where they land.

        Returns which tubes land, the tubes there, their cross-section, how far the
        phase front and the skin bend away from a plane within them, and how much
        the slope at which their rays land varies, relative to that slope.
        """
        dot = lambda a, b: np.einsum("ij,ij->i", a, b)
        face, normals = tubes.face, self.shape.normals
        normal, change = self._skin(face, tubes.point, tubes.steps)
        along = dot(tubes.ray, normal)
        turns = tubes.turns - 2.0 * (
            (np.einsum("nsj,nj->ns", tubes.turns, normal)
             + np.einsum("nsj,nj->ns", change, tubes.ray))[:, :, None] * normal[:, None]
            + along[:, None, None] * change)
        ray = tubes.ray - 2.0 * along[:, None] * normal
        on = np.flatnonzero(dot(ray, normals[face]) > 1e-6)
        hit, reach = self.occluder.nearest(
            tubes.point[on] + self.lift * normals[face[on]], ray[on],
            self.occluder.bias, cancel_check)
        # Skin that is met from inside stops the tube.
        kept = np.flatnonzero((hit >= 0) & (dot(ray[on], normals[hit]) < -1e-6))
        on, face, reach = on[kept], hit[kept], reach[kept]
        tubes, came, ray, turns, normal, plane = (
            tubes.take(on), tubes.ray[on], ray[on], turns[on], normal[on], normals[face])
        point = tubes.point + reach[:, None] * ray
        # How often the tube crosses itself on the way: each focus turns the phase.
        first, second = tubes.steps[:, 0], tubes.steps[:, 1]
        c0 = dot(np.cross(first, second), ray)
        c1 = dot(np.cross(first, turns[:, 1]) + np.cross(turns[:, 0], second), ray)
        c2 = dot(np.cross(turns[:, 0], turns[:, 1]), ray)
        steps = tubes.steps + reach[:, None, None] * turns
        facing = dot(ray, plane)[:, None]
        steps = steps - (np.einsum("nsj,nj->ns", steps, plane) / facing)[:, :, None] * ray[:, None]
        change = self._skin(face, point, steps)[1]
        bend = 0.5 * np.abs(
            np.einsum("nsj,nsj->ns", steps, turns)
            + np.einsum("nsj,nsj->ns", steps, change) * dot(plane, look - ray)[:, None])
        if impedance is None:
            carried = -tubes.carried + 2.0 * np.einsum(
                "npj,nj->np", tubes.carried, normal)[:, :, None] * normal[:, None]
        else:
            carried = coated_skin.reflect(
                tubes.carried, came, normal, impedance[self._skin_of[tubes.face]])
        return on, tubes._replace(
            face=face, point=point, steps=steps, ray=ray, turns=turns, carried=carried,
            path=tubes.path + reach, leg=reach, focus=tubes.focus + _roots_within(c0, c1, c2, reach),
        ), np.abs(c0 + reach * (c1 + reach * c2)), bend.max(axis=1), np.abs(
            np.einsum("nsj,nj->ns", turns, plane) / facing).max(axis=1)

    def _radiate(self, field, look, k, order, receive, impedance, tubes, size, cancel_check):
        """Physical-optics field of the currents that the tubes excite where they land."""
        plane, ray, carried = self.shape.normals[tubes.face], tubes.ray, tubes.carried
        facing = np.einsum("ij,ij->i", ray, plane)
        # A tube that has spread to a larger cross-section carries a weaker field.
        area = np.sqrt(tubes.start * size) / -facing
        if impedance is None:
            toward = np.einsum("npj,nj->np", carried, plane)
            weight = np.stack([(ray @ unit)[:, None] * toward - facing[:, None] * (carried @ unit)
                               for unit in receive], axis=1)[:, None]
        else:
            weight = coated_skin.current_field(
                carried, ray, plane, impedance[self._skin_of[tubes.face]], look, receive)
        weight = weight * (0.5 * area * 1j ** tubes.focus)[:, None, None, None]
        # Phase at the footprint's corners: on the way there, and back to the radar.
        slope = np.einsum("nsj,nj->ns", tubes.steps, look - ray)
        first = tubes.point @ look - tubes.path - slope.sum(axis=1) / 3.0
        ends = np.stack([first, first + slope[:, 0], first + slope[:, 1]])
        field += (-0.5j / math.pi * k)[:, None, None] * _phase_sums(
            ends, k, weight, cancel_check, order, tubes.first, tubes.last)


def _roots_within(c0, c1, c2, limit):
    """How many roots of c0 + c1*t + c2*t**2 lie between 0 and ``limit``."""
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        # The roots are real. Rounding must not lose two foci that lie at one place.
        root = np.sqrt(np.maximum(c1 * c1 - 4.0 * c2 * c0, 0.0))
        half = -0.5 * (c1 + np.copysign(root, c1))
        found = np.stack([half / c2, c0 / half])
        return ((found > 0.0) & (found < limit)).sum(axis=0).astype(float)


class _Looks(NamedTuple):
    """What it takes to compute some of the looks, here or in another process."""

    body: "MeshBody"
    looks: np.ndarray
    vertical: np.ndarray
    horizontal: np.ndarray
    k: np.ndarray
    coated: object
    at_once: int
    edges: "_Edges"

    def __call__(self, at, cancel_check):
        _stop_if(cancel_check)
        part = slice(at, at + self.at_once)
        return self.body._some(self.looks[part], self.k, self.vertical[part], self.horizontal[part],
                               self.coated, self.edges, cancel_check)


class _Edges(NamedTuple):
    """Straight pieces of edge, one row for each."""

    middle: np.ndarray
    length: np.ndarray
    along: np.ndarray           # unit direction
    faces: np.ndarray           # direction of the skin on both sides, (edge, 2, 3)
    angle: np.ndarray           # open angle outside
    doubt: np.ndarray           # how far a look along each side fades in, (edge, 2)
    skins: np.ndarray           # what covers both sides, the higher number first
    free: np.ndarray            # nothing can hide it
    seen_from: np.ndarray
    clear: np.ndarray           # so far the skin on each side rises over it, (edge, 2)
    share: np.ndarray           # of its strength that counts, (edge, rung)
    face: np.ndarray            # a triangle of the skin on each side, (edge, 2)
    part: np.ndarray            # the solid that it belongs to
    # Of all edges together: the LowSteps, which hide none, and how much each rung counts,
    # (rung, frequency).
    low: object = None
    rungs: np.ndarray = None


class MeshBody:
    """The estimate of one mesh over a fixed set of looks."""

    def __init__(self, shape, occluder=None, *, bounces=None, part_of=None, cancel_check=None):
        """``bounces`` is how many are followed; None follows every ray until it leaves.

        If the triangles are some of those of another body, ``part_of``, rays start where they do there.
        """
        from ghost_backend.geometry.occlusion import Occluder

        self.shape = shape
        # Of the last call of ``fields``: the most bounces at each look, and what share of the
        # cross-section that the radar lights goes on after them. One bounce does not tell.
        self.most_bounces, self.left_over = np.zeros(0, int), np.zeros(0)
        self._occluder = Occluder(shape.triangles) if occluder is None else occluder
        free = np.flatnonzero(shape.free)
        rest = np.flatnonzero(~shape.free)
        self._longest = longest = part_of._longest if part_of else max(
            shape.extent / _PIECES_ACROSS, math.sqrt(4.0 * shape.area[rest].sum() / _MAX_PIECES))
        cut, owner = _split(shape.triangles[rest], rest, longest)
        self._corners = np.concatenate([shape.triangles[free], cut])
        owner = np.concatenate([free, owner])
        self._normals = 0.5 * np.cross(self._corners[:, 1] - self._corners[:, 0],
                                       self._corners[:, 2] - self._corners[:, 0])
        self._size = np.maximum(np.linalg.norm(self._normals, axis=1), 1e-300)
        self._skin = shape.skin[owner]
        # Out by a hair, so that a piece is not hidden by its own triangle.
        self._lift = max(10.0 * self._occluder.bias, 1e-7 * shape.extent)
        middle = cut.mean(axis=1)
        self._cells = part_of._cells if part_of else self._cells_for(
            middle, shape.normals[owner[len(free):]], 0.125 * longest)
        self._chosen, group = self._grouped(middle, shape.normals[owner[len(free):]], self._cells)
        self._group = np.concatenate([np.full(len(free), -1), group])
        self._traced = middle[self._chosen] + self._lift * shape.normals[
            owner[len(free):]][self._chosen]

        bounces = MAX_BOUNCES if bounces is None else bounces
        self._bounces = _Bounces(
            shape, self._occluder, self._lift, bounces - 1, cancel_check) if bounces > 1 else None
        self._occluder.prepare_acceleration(cancel_check)
        self._joints = Joints(shape, self._occluder, self._lift, (CREASE_DEG, SHARP_EDGE_DEG))
        shape.roundings.end_at(self._joints.hidden_bends())

    def _pieces(self, middle, length, along, normals, angle, lean, clear, faces, out, free, pieces, share):
        """Edges cut into ``pieces`` that are seen or hidden as one. ``out`` points away from the body, and
        ``share`` has a row for each piece."""
        shape = self.shape
        edge = np.repeat(np.arange(len(length)), pieces)
        step = np.arange(len(edge)) - np.repeat(np.cumsum(pieces) - pieces, pieces)
        length = length[edge] / pieces[edge]
        middle = middle[edge] + ((step + 0.5 - 0.5 * pieces[edge]) * length)[:, None] * along[edge]
        # Clear of a rounding too small to matter, which would hide its own edge.
        lift = self._lift + 2.0 * shape.strayed[faces[edge]].max(axis=1)
        return _Edges(middle, length, along[edge], normals[edge], angle[edge],
                      _ALONG_A_FACE + _IN_DOUBT * lean[edge], shape.skin[faces[edge]], free[edge],
                      middle + lift[:, None] * out[edge], clear[edge], share, faces[edge],
                      shape.part[faces[edge, 0]])

    def edges_at(self, frequencies_ghz, cancel_check=None):
        """The edges at these frequencies: sharp ones, and those that small roundings are there."""
        shape, wavelengths = self.shape, C0 / (np.asarray(frequencies_ghz, float) * 1e9)
        joined, alone, low, rungs = shape.roundings.joined(wavelengths, cancel_check)
        side = shape.edges[:, 1] - shape.edges[:, 0]
        length = np.linalg.norm(side, axis=1)
        out = shape.edge_normals.sum(axis=1)
        # An edge that nothing can hide is one piece if all of it counts alike.
        bends = shape.roundings
        first = bends.begins[shape.edge_bends]
        differ = np.bincount(bends.of, (alone != alone[bends.begins[bends.of]]).any(axis=1))
        free = shape.free[shape.edge_faces].all(axis=1) & (differ[shape.edge_bends] == 0)
        pieces = np.where(free, 1, bends.pieces[shape.edge_bends])
        # Where bare metal comes last, an edge can run the other way than its pieces.
        turned = np.einsum("ij,ij->i", side, bends.side[first]) < 0.0
        place = np.arange(pieces.sum()) - np.repeat(np.cumsum(pieces) - pieces, pieces)
        place = np.where(np.repeat(turned, pieces), np.repeat(pieces, pieces) - 1 - place, place)
        # A straight edge cuts through the curve that it stands for. The skin ahead rises over it,
        # and would hide it. Twice that is safe.
        sharp = self._pieces(
            shape.edges.mean(axis=1), length, side / np.maximum(length, 1e-300)[:, None],
            shape.edge_normals, shape.edge_angle, shape.edge_lean, 2.0 * shape.edge_rise,
            shape.edge_faces, out / np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None],
            free, pieces, alone[np.repeat(first, pieces) + place])
        # Bare metal comes last, as at the sharp edges.
        swap = shape.skin[joined.faces[:, 0]] < shape.skin[joined.faces[:, 1]]
        joined.along[swap] *= -1.0
        for both in (joined.normals, joined.lean, joined.clear, joined.faces):
            both[swap] = both[swap, ::-1]
        half, first = 0.5 * (joined.angle - math.pi)[:, None], joined.normals[:, 0]
        pieces = np.maximum(1, np.ceil(joined.length / self._longest)).astype(int)
        small = self._pieces(
            joined.middle, joined.length, joined.along, joined.normals, joined.angle, joined.lean,
            joined.clear, joined.faces,
            np.cos(half) * first + np.sin(half) * np.cross(joined.along, first),
            np.zeros(len(joined.length), bool), pieces, np.repeat(joined.share, pieces, axis=0))
        edges = _Edges(*(np.concatenate([one, two])[np.concatenate(
            [sharp.share, small.share]).any(axis=1)] for one, two in zip(sharp[:-2], small[:-2])))
        edges, steps = self._joints.as_one(edges, rungs_of(wavelengths)[0], _ALONG_A_FACE)
        return edges._replace(low=low.with_others(steps), rungs=rungs)

    @staticmethod
    def _grouped(middle, normals, cells):
        """The traced points, and which one speaks for each piece: itself, or a near one like it."""
        if cells is None:
            return np.arange(len(middle)), np.arange(len(middle))
        start, size = cells
        facing = np.argmax(np.concatenate([normals, -normals], axis=1), axis=1)
        cell = np.floor((middle - start) / size).astype(np.int64)
        keys = np.ravel_multi_index((*cell.T, facing), (*(cell.max(axis=0) + 1), 6))
        _, chosen, group = np.unique(keys, return_index=True, return_inverse=True)
        return chosen, group.ravel()

    def _cells_for(self, middle, normals, size):
        """The smallest cells from this size on, begin and size, that leave no more points than may be
        traced; None if all of them may."""
        if len(middle) <= _MAX_TRACED:
            return None
        while True:
            cells = middle.min(axis=0), size
            count = len(self._grouped(middle, normals, cells)[0])
            if count <= _MAX_TRACED:
                return cells
            size *= max(1.02, math.sqrt(count / _MAX_TRACED))

    def fields(self, directions, frequencies_ghz, *, impedance=None, edges=None, cancel_check=None,
               report=None, workers=None, looks_at_once=_LOOKS_PER_TASK):
        """Axis-frame (F_vv, F_hh, F_vh) as an array (look, frequency, 3).

        ``impedance`` is that of the coated skin at each frequency, over that of free space,
        or that of each coating, (coating, frequency). None is bare metal all over.
        ``edges`` are those of ``edges_at`` for these frequencies, if they are known.
        """
        from ghost_backend.execution.options import fresh_cpu_budget

        looks, frequencies = np.asarray(directions, float), np.asarray(frequencies_ghz, float)
        k = 2.0 * math.pi * frequencies * 1e9 / C0
        result = np.zeros((len(looks), len(k), 3), complex)
        self.most_bounces, self.left_over = np.ones(len(looks), int), np.zeros(len(looks))
        vertical, horizontal = _pol_unit_vectors(looks)
        edges = self.edges_at(frequencies, cancel_check) if edges is None else edges
        coated = None
        if impedance is not None:
            coatings = np.atleast_2d(np.broadcast_to(
                impedance, np.shape(impedance)[:-1] + k.shape))
            parts = [slice(at, at + _FREQUENCIES_AT_ONCE) for at in range(0, len(k), _FREQUENCIES_AT_ONCE)]
            if len(parts) > 1:
                for number, part in enumerate(parts):
                    result[:, part] = self.fields(
                        looks, frequencies[part], impedance=coatings[:, part], cancel_check=cancel_check,
                        edges=edges._replace(rungs=edges.rungs[:, part]), workers=workers,
                        looks_at_once=looks_at_once,
                        report=None if report is None else (
                            lambda done, total, before=number: report(before * total + done, len(parts) * total)))
                return result
            # Bare metal is number 0.
            impedance = np.concatenate([
                np.zeros((1, len(k)), complex), coated_skin.bounded(coatings)])
            coated = impedance, {(one, two): coated_skin.CoatedEdges(
                edges.angle[(edges.skins == (one, two)).all(axis=1)],
                impedance[[one, two]], cancel_check)
                for one, two in np.unique(edges.skins, axis=0).tolist() if one}
        starts = range(0, len(looks), looks_at_once)
        kept = []

        def keep(at, found):
            part = slice(at, at + looks_at_once)
            result[part], self.most_bounces[part], self.left_over[part] = found
            kept.append(at)
            if report is not None:
                report(len(kept), len(starts))

        share(_Looks(self, looks, vertical, horizontal, k, coated, looks_at_once, edges), starts,
              fresh_cpu_budget(interactive=True) if workers is None else int(workers),
              keep, cancel_check)
        return result

    def _some(self, looks, k, vertical, horizontal, coated, edges, cancel_check):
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

        # Into the first face, away from the edge.
        up = edges.faces[:, 0]
        into = np.cross(up, edges.along)
        # Angle of each look around each edge, from its first face. Less than none is behind that face.
        across = np.mod(np.arctan2(looks @ up.T, looks @ into.T), 2 * math.pi)
        across = np.where(across > math.pi + 0.5 * edges.angle, across - 2 * math.pi, across)
        above = np.stack([across, edges.angle - across])           # each of its two faces
        counted = np.clip(0.5 + 0.5 * above / edges.doubt.T[:, None], 0.0, 1.0).prod(axis=0)
        across = np.clip(across, 0.0, edges.angle)
        rows, columns = np.nonzero((counted > 0.0) & ~edges.free)
        nearer = above[:, rows, columns]
        side = np.argmin(nearer, axis=0)
        # In the plane of a wing both faces beside its front edge are equally near, from the front and, as 0 and 360
        # degrees, from behind. Each of them counts half there, the mean of a look from just above the plane and one
        # from below. Else rounding would choose, piece by piece.
        even = np.abs(nearer[0] - nearer[1])
        even = np.flatnonzero((even < _ALONG_A_FACE) | (even > 2.0 * math.pi - _ALONG_A_FACE))
        way, side = np.append(np.arange(len(rows)), even), np.append(side, 1 - side[even])
        edge, near, face = columns[way], nearer[side, way], edges.faces[columns[way], side]
        near = np.minimum(near, 2.0 * math.pi - near)
        # The ray to the radar goes out over the nearer face, or along it at least.
        start = edges.seen_from[edge] + edges.clear[edge, side, None] * face
        toward = looks[rows[way]] + np.maximum(2.0 * _ALONG_A_FACE - near, 0.0)[:, None] * face
        # A step that is too low at a frequency hides no edge there. So a hidden one is looked at from the height
        # of each such step as well. ``sees`` tells which ways see the radar, from the skin and from these heights.
        sees = np.zeros((len(way), 1 + len(edges.low.height)))
        sees[:, 0] = self._occluder._rays_clear(start, toward, self._occluder.bias, cancel_check)
        hidden = np.flatnonzero(sees[:, 0] == 0.0)
        for number, height in enumerate(edges.low.height if len(hidden) else (), 1):
            sees[hidden, number] = self._occluder._rays_clear(
                start[hidden] + 1.01 * height * face[hidden], toward[hidden], self._occluder.bias, cancel_check)
        sees[even] = 0.5 * (sees[even] + sees[len(rows):])
        # ``passed`` is how much counts for each set of ways that see the radar; number 0 sees it from the skin.
        some = np.flatnonzero(sees[:len(rows), 0] < 1.0)
        sets, which = np.unique(sees[some], axis=0, return_inverse=True)
        behind = np.zeros(counted.shape, int)
        behind[rows[some], columns[some]] = which.ravel() + 1
        passed = np.concatenate([np.ones((1, len(k))), sets[:, :1] + sets[:, 1:] @ edges.low.share @ edges.rungs])
        counted[rows, columns] *= sees[:len(rows)].any(axis=1)
        reach = counted > 0.0
        counted *= edges.length

        field = np.zeros((count, len(k), 3), complex)
        most, left = np.ones(count, int), np.zeros(count)
        for row, look in enumerate(looks):
            pieces = np.flatnonzero(lit[row])
            path = 2.0 * (self._corners[pieces] @ look)
            weight = faced[row, pieces]
            seen = np.flatnonzero(reach[row])
            along_v = edges.along[seen] @ vertical[row]
            along_h = edges.along[seen] @ horizontal[row]
            slant = edges.along[seen] @ look
            transverse = np.maximum(1.0 - slant * slant, 1e-9)
            electric, magnetic = _fringe(edges.angle[seen], across[row, seen])
            strength = np.stack([
                electric * along_v ** 2 - magnetic * along_h ** 2,
                electric * along_h ** 2 - magnetic * along_v ** 2,
                (electric + magnetic) * along_v * along_h,
            ]) * counted[row, seen] / transverse
            impedance = None
            if coated is not None:
                impedance, tables = coated
                skin = self._skin[pieces]
                cosine = weight / self._size[pieces]
                sides = coated_skin.plane_of_incidence(
                    self._normals[pieces], look, vertical[row], horizontal[row])
                every = np.repeat(strength.T[:, None], len(k), axis=1).astype(complex)
                for pair, table in tables.items():
                    some = np.flatnonzero((edges.skins[seen] == pair).all(axis=1))
                    at = seen[some]
                    every[some] = np.where(table.metal[:, None], every[some], table.strength(
                        edges.angle[at], across[row, at], slant[some], edges.faces[at],
                        edges.along[at], look, vertical[row], horizontal[row]
                    ) * counted[row, at, None, None])
            edge_path, parts = 2.0 * (edges.middle[seen] @ look), edges.share[seen]
            scale = -0.5j / math.pi * k
            if coated is None:
                field[row, :, :2] = (scale * _phase_sums(path.T, k, weight[:, None], cancel_check))[:, None]
            for column, wavenumber in enumerate(k):
                _stop_if(cancel_check)
                if coated is not None:
                    strength = every[:, column].T
                    returned = weight[:, None] * np.stack(
                        coated_skin.facet_return(impedance[skin, column], cosine, *sides), axis=1)
                    field[row, column] = scale[column] * _phase_sums(
                        path.T, k[column:column + 1], returned[:, None], cancel_check)[0]
                part = parts @ edges.rungs[:, column] * passed[behind[row, seen], column]
                some = part != 0.0
                phase = (np.exp(1j * wavenumber * edge_path[some]) * part[some]
                         * np.sinc(wavenumber * slant[some] * edges.length[seen[some]] / math.pi))
                field[row, column] += strength[:, some] @ phase / (2.0 * math.pi)
            if self._bounces is not None:
                more, most[row], rest = self._bounces.field(
                    look, k, vertical[row], horizontal[row], cancel_check, impedance)
                left[row] = rest / (2.0 * weight.sum()) if len(pieces) else 0.0
                field[row, :, 0] += more[:, 0, 0]
                field[row, :, 1] += more[:, 1, 1]
                field[row, :, 2] += 0.5 * (more[:, 0, 1] + more[:, 1, 0])
        return field, most, left


def two_digits(ghz):
    """A frequency up to which a mesh is fine enough, as it is shown: rounded down, so that what is shown
    holds."""
    if not 0.0 < ghz < math.inf:
        return ghz
    digit = 10.0 ** (math.floor(math.log10(ghz)) - 1)
    return float(f"{math.floor(ghz / digit * (1.0 + 1e-9)) * digit:.3g}")


def _shape_warnings(shape, frequencies_ghz, full_wave=False):
    """What makes this mesh or band a poor match for the estimate."""
    low, high = float(np.min(frequencies_ghz)), float(np.max(frequencies_ghz))
    found = []
    across = shape.extent * low * 1e9 / C0
    if across < 5.0 and not full_wave:
        found.append(
            f"The body is only {across:.2g} wavelengths long at {low:g} GHz. The estimate suits "
            "bodies of many wavelengths, and can be far off here.")
    limit = two_digits(shape.coarse_above_ghz())
    if high > limit:
        found.append(
            f"Where the flat triangles stand for a round shape, the mesh is too coarse for "
            f"{high:g} GHz: it is good to {limit:g} GHz, and needs a finer tolerance. "
            "Facets that the body really has need none.")
    if shape.inward_open_parts:
        found.append(
            "The mesh has holes and its triangles seem to face inward, so the wrong side would "
            "return. Turn on Flip mesh normals, or use a closed mesh.")
    elif shape.open_part_count:
        found.append(
            "The mesh has holes. Only the outer side of its triangles returns anything, and the "
            "radar can see through the holes. A closed mesh is safer.")
    return found


_SPLIT_THE_SKIN = "Split the skin along the border of the area in CAD, then export both meshes again."


def _area_warning(shape):
    """What to say when the border of the coated area crosses triangles of the body."""
    drawn, over, under = shape.coated_area_drawn, shape.coated_beyond, shape.left_bare
    said = []
    if shape.off_the_skin > 0.02 * drawn:
        said.append(f"{shape.off_the_skin:.2g} m\u00b2 of the coated area do not lie on the skin of "
                    "the body and stay bare. Export both meshes at the same place.")
    if over + under <= 0.05 * drawn:
        return said
    return said + ["The border of the coated area crosses triangles of the body mesh, and only whole "
            f"triangles are coated: {over:.2g} m\u00b2 too much and {under:.2g} m\u00b2 too little, for an "
            f"area of {drawn:.2g} m\u00b2. {_SPLIT_THE_SKIN}"]


def _coated_share(shape):
    return float(shape.area[shape.skin > 0].sum() / shape.area.sum())


def _block_materials(path, names, materials):
    """Check the coating of each block; return the files in use and the number of each."""
    if names == ("",):
        raise ValueError(f"The mesh {Path(path).name} holds no blocks. Give one coating for all of it.")
    unknown = [name for name in materials if name not in names]
    missing = [name for name in names if name not in materials]
    if unknown or missing:
        wrong = (f"has no block {', '.join(unknown)}" if unknown
                 else f"has a block without a material: {', '.join(missing)}")
        raise ValueError(f"The mesh {Path(path).name} {wrong}. Its blocks are {', '.join(names)}.")
    files = list(dict.fromkeys(str(materials[name]) for name in names if materials[name]))
    return files, [files.index(str(materials[name])) + 1 if materials[name] else 0 for name in names]


def coated_share(mesh, coated_area, units="m", *, cancel_check=None):
    """Which share of the skin of ``mesh`` the mesh of a coated area covers, how many square
    meters that is, what to say about it, and the triangles of the skin with a 1 for each one
    that is coated, all from their files."""
    from GRIM_Backend.geometry.surface import read_surface_mesh
    scale = UNIT_SCALE[str(units).strip().lower()]
    shape = MeshShape(read_surface_mesh(str(mesh)) * scale,
                      coated_area=read_surface_mesh(str(coated_area)) * scale,
                      cancel_check=cancel_check)
    share = _coated_share(shape)
    return (share, share * float(shape.area.sum()), _area_warning(shape),
            shape.triangles / scale, shape.skin)


# Each look costs working memory, and each look x frequency x channel is one stored sample.
MAX_AXIS_SAMPLES = 100_000
MAX_LOOKS = 4_000_000
MAX_OUTPUT_SAMPLES = 64_000_000


def _check_grid_size(azimuths, elevations, frequencies, channels=3):
    """Refuse a radar grid that is too large, before any array is built."""

    for label, axis in (("azimuths", azimuths), ("elevations", elevations),
                        ("frequencies", frequencies)):
        if len(axis) > MAX_AXIS_SAMPLES:
            raise ValueError(
                f"The radar grid is too large: {len(axis):,} {label} "
                f"(limit {MAX_AXIS_SAMPLES:,} samples per axis)."
            )
    looks = len(azimuths) * len(elevations)
    samples = looks * len(frequencies) * channels
    if looks > MAX_LOOKS or samples > MAX_OUTPUT_SAMPLES:
        raise ValueError(
            f"The radar grid is too large: {len(azimuths):,} azimuths x "
            f"{len(elevations):,} elevations = {looks:,} looks, and "
            f"{samples:,} complex samples over {len(frequencies):,} "
            f"frequencies and {channels} channels. The limits are "
            f"{MAX_LOOKS:,} looks and {MAX_OUTPUT_SAMPLES:,} samples; use a "
            "coarser grid or split the run."
        )


def check_estimate_grid(frequencies_ghz, azimuths_deg, elevations_deg):
    """The three axes as arrays; ValueError says what is wrong with them."""
    from ghost_backend.assembly.fields import validate_radar_grid

    frequencies = np.asarray(frequencies_ghz, float).ravel()
    if (not len(frequencies) or not np.all(np.isfinite(frequencies)) or frequencies.min() <= 0.0
            or np.any(np.diff(frequencies) <= 0.0)):
        raise ValueError("Enter frequencies above 0 GHz, from low to high.")
    azimuths, elevations = validate_radar_grid(azimuths_deg, elevations_deg)
    _check_grid_size(azimuths, elevations, frequencies)
    return frequencies, azimuths, elevations


def check_bounces(bounces):
    """How many bounces to follow: a whole number, or None for as many as there are."""
    if bounces is None:
        return None
    if isinstance(bounces, bool) or int(bounces) != bounces or not 1 <= bounces <= MAX_BOUNCES:
        raise ValueError(f"The number of bounces must be a whole number from 1 to {MAX_BOUNCES}.")
    return int(bounces)


def _count_bounces(counted, body, chosen):
    """Note in the record how many bounces were followed, and warn of what goes on after them."""
    most, left = int(body.most_bounces.max(initial=1)), float(body.left_over.max(initial=0.0))
    counted.update(bounces=most if chosen is None else chosen,
                   all_bounces=chosen is None and left <= _LEFT_OVER)
    if left <= _LEFT_OVER:
        return []
    return [f"After {counted['bounces']} bounces, up to {100.0 * left:.0f}% of what the radar lights at "
            "a look goes on to bounce again, and is left out." + (
                "" if chosen is None else " Automatic bounces follow it.")]


def _check_place(destination):
    """Say now, and not after the run, that no file can be saved there."""
    folder = os.path.dirname(destination)
    if os.path.isdir(destination):
        raise ValueError(f"{destination} is a folder. Choose a file for the result.")
    try:
        handle, tried = tempfile.mkstemp(prefix=".grim.tmp.", dir=folder)
        os.close(handle)
        os.unlink(tried)
    except OSError as exc:
        raise ValueError(f"No file can be saved in {folder} ({exc.strerror or exc}). Choose another "
                         "place for the result.") from exc


def _save_result(payload, destination, last_check, may_write=None):
    """Save a finished run. Return its path and, if that is not ``destination``, why.

    It is written beside the file that it replaces, or among the temporary files where that
    fails, and stays under a name of its own when it cannot take that file's place, or may not.
    """
    from ghost_backend.io.grim import _save_grim_npz

    name, why = os.path.basename(destination)[:-len(".grim")], ""
    for folder in (os.path.dirname(destination), tempfile.gettempdir()):
        staged = None
        try:
            handle, staged = tempfile.mkstemp(prefix=f".{name}.tmp.", suffix=".grim", dir=folder)
            os.close(handle)
            _save_grim_npz(payload, staged)
            last_check()
            if not why and may_write is not None and not may_write(destination):
                why = f"{os.path.basename(destination)} was saved by another program meanwhile, and is kept."
            if not why:
                try:
                    os.replace(staged, destination)
                    return destination, ""
                except OSError as exc:
                    why = f"{os.path.basename(destination)} could not be replaced ({exc.strerror or exc})."
            number = 2
            while os.path.exists(kept := os.path.join(folder, f"{name}_{number}.grim")) or (
                    may_write is not None and not may_write(kept)):
                number += 1
            os.rename(staged, kept)
            return kept, why
        except InterruptedError:
            raise
        except OSError as exc:
            why = why or f"The result could not be saved in {folder} ({exc.strerror or exc})."
        finally:
            if staged is not None and os.path.exists(staged):
                os.unlink(staged)
    raise OSError(why)


# Of the skin of the round body, how much may have another material than its outline has there.
_MIXED = 0.03


class _Clock:
    """How far a run is, by the time that its parts take.

    The parts are the looks of the mesh and, with a round body, those of that body and GHOST's
    solution of it, which takes ``ghost`` seconds.
    """

    def __init__(self, report, ghost=None):
        self._report, self._begun, self._percent = report, time.monotonic(), 5.0
        self._ghost, self._part, self._first = ghost, 0, []

    def begin(self):
        self._part, self._part_begun = self._part + 1, time.monotonic()

    def tell(self, done, total):
        """So many of the looks of this part are done."""
        spent, share = time.monotonic() - self._part_begun, done / total
        if self._part == 1:
            left = spent * (1.0 - share) / share
            self._first.append((share, spent))
            if self._ghost is not None:         # the looks of the body alone take about as long
                left += spent + left + self._ghost
        else:                                   # and the same ones of them longer than others
            before = np.interp(share, *zip(*self._first))
            left = (self._first[-1][1] - before) * (spent + 1.0) / (before + 1.0) + self._ghost
        self.left(left)

    def left(self, seconds):
        spent = time.monotonic() - self._begun
        # A run that turns out slower waits at the percent that was told.
        self._percent = max(self._percent, 5.0 + 90.0 * spent / max(spent + seconds, 1e-9))
        self._report(self._percent, "Solving" + (
            f", {advice.in_words(seconds)} left" if spent > 5.0 else ""))


def _round_body_of(shape, units, cancel_check):
    """The round body of this mesh, one skin all the way around; ValueError without one."""
    from GRIM_Backend.po.calculation.round_body import PartsApart, find_round_body

    try:
        body = find_round_body(shape.triangles, shape.skin, cancel_check=cancel_check)
    except PartsApart as apart:
        raise ValueError("GHOST solves one round body. " + apart.told(units, UNIT_SCALE[units])) from None
    if body is None:
        raise ValueError("GHOST solves a round body, and this mesh has none: most of its skin must lie "
                         "around one straight axis.")
    if body.mixed > _MIXED:
        raise ValueError("GHOST solves the round body only with materials that go all the way around it.")
    return body


# An edge of a round body runs around its axis: the cosine to that direction is this or more.
_AROUND_THE_AXIS = 0.95


def _real_edges(edges, body, triangles):
    """The edges without those that only irregular triangles make on the skin of the round body.

    ``triangles`` are those that the edges are of. Some sides between irregular ones take the whole turn of
    the round skin, and the sides beside them next to none, which looks like a crease.
    """
    from GRIM_Backend.po.calculation.round_body import pieces_of

    away = np.cross(body.axis, edges.middle - body.foot)
    around = np.abs(np.einsum("ij,ij->i", edges.along, away)) >= _AROUND_THE_AXIS * np.linalg.norm(away, axis=1)
    border = edges.skins[:, 0] != edges.skins[:, 1]
    real = around | border | ~pieces_of(body, triangles[edges.face]).all(axis=1)
    return _Edges(*(each[real] for each in edges[:-2]), *edges[-2:])


def _round_body_change(body, whole, low, looks, frequencies, impedance, bounces, clock, cancel_check):
    """GHOST's field of the round body in the whole one, less what the estimate says for the same body.

    ``low`` are the steps of the whole one that hide no edge.
    """
    from GRIM_Backend.po.calculation import round_body

    several = len(body.drawn) > 0
    if several:
        triangles, skin = whole.shape.triangles[body.drawn], whole.shape.skin[body.drawn]
    else:
        triangles, skin = round_body.mesh_of(body, round_body.NEAR * C0 / (frequencies.max() * 1e9))
    clock.begin()
    alone = MeshShape(triangles, skin=skin, cancel_check=cancel_check)
    if several:
        # The estimate takes the joint between two solids for an edge. For that to cancel, it must
        # look for what hides the skin here where it does so in the whole mesh.
        alone.free &= whole.shape.free[body.drawn]
    estimate = MeshBody(alone, bounces=bounces, part_of=whole if several else None, cancel_check=cancel_check)
    edges = _real_edges(estimate.edges_at(frequencies, cancel_check), body, alone.triangles)._replace(low=low)
    estimate = estimate.fields(looks, frequencies, impedance=impedance, edges=edges,
                               cancel_check=cancel_check, report=clock.tell)
    if impedance is not None:
        impedance = np.concatenate([np.zeros((1, len(frequencies)), complex), np.atleast_2d(impedance)])
    return round_body.solved_fields(body, looks, frequencies, impedance=impedance, cancel_check=cancel_check,
                                    report=clock.left) - estimate


def estimate_body_from_mesh(mesh, *, units, output_grim, frequencies_ghz, azimuths_deg,
                            elevations_deg, coating=None, coated_area=None, block_coatings=None,
                            bounces=None, flip_normals=False, round_body=False, full_wave=False,
                            may_write=None, cancel_check=None, progress_callback=None):
    """Write the estimated response of ``mesh`` as a body file.

    The mesh is in the CAD frame: +x right, +y nose, +z up. The azimuth counts from +x toward
    +y, and the elevation from the horizon toward +z. ``coating`` is the surface
    impedance of the skin over frequency, as FREDDY exports it for a stack on metal; the
    mesh is then the outer side of the coating. Without it the skin is bare metal.
    ``coated_area`` is a mesh of the skin that the coating covers, in the units and at the
    place of ``mesh``; without it the coating covers the whole body.
    ``block_coatings`` is for a mesh with blocks instead: {block name: such a coating, or
    None for bare metal}, with every block of the mesh.
    ``bounces`` is how many reflections are followed, the first included. None follows every
    ray until it leaves the body.
    ``round_body`` is for a round body with fins: GHOST solves the body alone, and takes the place
    of what the estimate says for it.
    ``full_wave`` solves the currents on the whole skin instead of the estimate. The mesh must be closed,
    and there are no bounces to choose.
    ``may_write(path)`` is asked right before the result is saved there: where it says no, the
    result gets another name. Without it a file at ``output_grim`` is replaced.
    Returns the written path, the warnings and the shape's facts. ``saved_elsewhere`` says why
    when that is not the path that was asked for; it is empty otherwise.
    """
    from GRIM_Backend.geometry.surface import read_surface_blocks, read_surface_mesh
    from ghost_backend.assembly.fields import (
        _record_metadata_advisory, assembly_response_physics_sha256, export_radar_grim,
        radar_frame_basis,
    )
    from ghost_backend.execution.provenance import sha256_file

    def report(done, message):
        _stop_if(cancel_check)
        if progress_callback is not None:
            progress_callback(int(done), 100, message)

    source = Path(mesh)
    if (key := str(units).strip().lower()) not in UNIT_SCALE:
        raise ValueError("Choose the units of the mesh.")
    key = _UNIT_NAMES.get(key, key)
    frequencies, azimuths, elevations = check_estimate_grid(
        frequencies_ghz, azimuths_deg, elevations_deg)
    bounces = check_bounces(bounces)
    destination = str(output_grim)
    if not destination.lower().endswith(".grim"):
        destination += ".grim"
    destination = os.path.abspath(destination)
    _check_place(destination)

    report(0, "Reading the mesh")
    if coated_area and not coating:
        raise ValueError("A coated area needs a coating.")
    if block_coatings and (coating or coated_area):
        raise ValueError("Give a coating for the body or one for each block, not both.")
    if full_wave and round_body:
        raise ValueError("Full wave solves the whole body, so there is no round body left for GHOST.")
    digest = sha256_file(str(source))
    triangles, block, names = read_surface_blocks(str(source))
    coatings, skin = [str(coating)] if coating else [], None
    if block_coatings:
        coatings, number = _block_materials(source, names, block_coatings)
        skin = np.array(number)[block]
    shape = MeshShape(
        to_axis_frame(triangles) * UNIT_SCALE[key], skin=skin, cancel_check=cancel_check,
        blocks=None if skin is None else (block, names),
        coated_area=to_axis_frame(read_surface_mesh(str(coated_area))) * UNIT_SCALE[key]
        if coated_area else None, flip_normals=flip_normals)
    warnings = _shape_warnings(shape, frequencies, full_wave)
    impedance, counted = None, {}
    if coatings:
        impedance = np.array([coated_skin.bounded(coated_skin.skin_impedance(file, frequencies))
                              for file in coatings])
    if coating:
        counted.update(coating=Path(coating).name, coating_sha256=sha256_file(str(coating)))
    if coated_area:
        counted.update(
            coated_area=Path(coated_area).name, coated_area_sha256=sha256_file(str(coated_area)),
            coated_share=round(_coated_share(shape), 6))
        warnings += _area_warning(shape)
    if block_coatings:
        hashes = {file: sha256_file(file) for file in coatings}
        counted["blocks"] = [
            {"name": name, "coating": Path(file).name if file else None,
             "coating_sha256": hashes.get(str(file))}
            for name in names for file in [block_coatings[name]]]
        counted["coated_share"] = round(_coated_share(shape), 6)
    report(3, "Making even triangles" if full_wave else "Finding which parts can hide others")
    directions, basis = radar_frame_basis(azimuths, elevations, NOSE_AZIMUTH_DEG)
    clock = _Clock(report)
    if full_wave:
        from GRIM_Backend.po.calculation.full_wave import solved_fields
        field, unknowns = solved_fields(
            shape, directions, frequencies, impedance=impedance, cancel_check=cancel_check,
            report=clock.left)
        counted.update(full_wave=True, unknowns=max(unknowns))
    else:
        if round_body:
            from GRIM_Backend.po.calculation.round_body import seconds_of
            round_ = _round_body_of(shape, key, cancel_check)
            clock = _Clock(report, seconds_of(round_, frequencies))
            counted["round_body"] = True
        body = MeshBody(shape, bounces=bounces, cancel_check=cancel_check)
        clock.begin()
        edges = body.edges_at(frequencies, cancel_check)
        if round_body:
            edges = _real_edges(edges, round_, shape.triangles)
        field = body.fields(directions, frequencies, impedance=impedance, edges=edges,
                            cancel_check=cancel_check, report=clock.tell)
        warnings += _count_bounces(counted, body, bounces)
        if round_body:
            field += _round_body_change(
                round_, body, edges.low, directions, frequencies, impedance, bounces, clock, cancel_check)
    scatter = np.empty(field.shape[:2] + (2, 2), complex)
    scatter[..., 0, 0], scatter[..., 1, 1] = field[..., 0], field[..., 1]
    scatter[..., 0, 1] = scatter[..., 1, 0] = field[..., 2]
    radar = np.einsum("nai,nfab,nbj->nfij", basis, scatter, basis)

    report(96, "Saving")
    _saved, payload = export_radar_grim(
        destination, bor_result=None, placements=[], frequencies_ghz=frequencies,
        azimuths_deg=azimuths, elevations_deg=elevations,
        axis_az_deg=NOSE_AZIMUTH_DEG, source_path=source.name,
        history=f"{'solved' if full_wave else 'estimate'} from the mesh {source.name}: {what_is_counted(counted)}",
        cancel_check=cancel_check, _return_payload=True, _save=False)
    amplitude = payload.pop("_amp")
    grid = amplitude.shape[:3]
    for channel, (row, column) in enumerate(((0, 0), (1, 1), (0, 1))):
        amplitude[..., channel] = radar[:, :, row, column].reshape(grid)
    payload["rcs_amp_real"], payload["rcs_amp_imag"] = amplitude.real, amplitude.imag
    payload["rcs_power"] = (4.0 * math.pi * np.abs(amplitude) ** 2).astype(np.float32)
    payload["rcs_phase"] = np.angle(amplitude).astype(np.float32)
    _record_metadata_advisory(payload, said_of(dict(counted, mesh=source.name)))
    payload[RECORD_KEY] = np.asarray(json.dumps({
        "schema": SCHEMA,
        "mesh": source.name,
        "mesh_sha256": digest,
        "mesh_units": key,
        "flip_normals": bool(flip_normals),
        "triangle_count": len(shape.triangles),
        "sharp_edge_count": int(np.count_nonzero(shape.edge_angle > math.pi)),
        "sharp_edge_deg": SHARP_EDGE_DEG,
        "crease_deg": CREASE_DEG,
        "nose_azimuth_deg": NOSE_AZIMUTH_DEG,
        "response_sha256": assembly_response_physics_sha256(
            dict(payload, _amp=amplitude), source.name),
        **counted,
        "model_scope": ("one surface impedance at every angle" if coatings else "bare metal")
                       + (", on the coated area only" if coated_area else
                          ", one coating for each block" if len(coatings) > 1 else "")
                       + ("; the currents on the whole skin at once" if full_wave else
                          "; bounces with shadowing; sharp outer edges; no creeping or traveling waves"
                          + (" but on the round body, which GHOST solves alone" if round_body else "")),
        "limits": LIMITS_FULL_WAVE if full_wave else LIMITS_WITH_GHOST if round_body
                  else f"{LIMITS} {LIMITS_IN_PART}" if 0 < _coated_share(shape) < 1 and coatings
                  else LIMITS,
        "warnings": warnings,
    }, sort_keys=True))
    output, elsewhere = _save_result(
        payload, destination, lambda: report(99, "Saving"), may_write)
    if progress_callback is not None:
        progress_callback(100, 100, "Saved")
    return {"output": output, "saved_elsewhere": elsewhere, "warnings": warnings,
            "triangle_count": len(shape.triangles), "sharp_edge_count": len(shape.edges)}


def _skin_of_blocks(blocks, share):
    """Which coating covers which blocks, in words."""
    on = {}
    for block in blocks:
        on.setdefault((block["coating"], block["coating_sha256"]), []).append(block["name"])
    bare = on.pop((None, None), [])
    if not on:
        return "bare metal"
    if not bare and len(on) == 1:
        return f"metal coated as in {next(iter(on))[0]}"
    places = " and ".join(
        f"as in {file} on {', '.join(names[:3])}" + (
            f" and {len(names) - 3} more" if len(names) > 3 else "")
        for (file, _digest), names in on.items())
    return ("bare metal, coated " if bare else "metal coated ") + places + (
        f" ({100.0 * share:.3g}% of the skin)" if bare and share else "")


def said_of(record):
    """What a body response from a mesh is, in a sentence."""
    if record.get("full_wave"):
        return f"The body response was solved from the mesh {record.get('mesh')}: {what_is_counted(record)}."
    return (f"The body response is a physical-optics estimate from the mesh {record.get('mesh')}, not a "
            f"full-wave result: {what_is_counted(record)}.")


def what_is_counted(record):
    """The skin of an estimate and its bounces, in words; the first ones counted one."""
    count, coating = record.get("bounces", 1), record.get("coating")
    skin = "bare metal"
    if record.get("coated_area"):
        share = record.get("coated_share")
        skin = f"bare metal, coated as in {coating} on the area of {record['coated_area']}" + (
            f" ({100.0 * share:.3g}% of the skin)" if share else "")
    elif record.get("blocks"):
        skin = _skin_of_blocks(record["blocks"], record.get("coated_share"))
    elif coating:
        skin = f"metal coated as in {coating}"
    if record.get("full_wave"):
        return skin + ", full wave"
    if record.get("round_body"):
        skin += ", the round body solved by GHOST"
    if record.get("all_bounces"):
        return skin + ", all bounces" + (f" (up to {count})" if count > 1 else "")
    return skin + (", one bounce" if count == 1 else f", up to {count} bounces")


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


def recorded_nose_azimuth(record):
    """The azimuth at which the radar saw the nose when the estimate was written.

    None when there is no record, or for a sum of estimates that differ in it.
    """
    nose = (record or {}).get("nose_azimuth_deg")
    return None if nose is None else float(nose)


def nose_azimuth_of(payload):
    """Where a body file of this solver has its nose, as far as it says so, else None.

    What moves the azimuths in Plotting may keep the record, but not the angle contract.
    Without the contract the record counts only for the looks as solved, such as after a shift
    there and back.
    """
    from ghost_backend.assembly.fields import ASSEMBLY_RADAR_ANGULAR_CONTRACT
    record = mesh_estimate_record(payload)
    nose = recorded_nose_azimuth(record)
    if nose is None or str(payload.get(
            "assembly_angular_coordinate_contract")) == ASSEMBLY_RADAR_ANGULAR_CONTRACT:
        return nose
    return nose if estimate_is_unchanged(payload, record) else None


def estimate_is_unchanged(payload, record, label="Body response"):
    """Whether the file still holds the looks as estimated, with the nose where the record says."""
    from ghost_backend.assembly.fields import assembly_response_physics_sha256
    try:
        return assembly_response_physics_sha256(payload, label) == record.get("response_sha256")
    except (TypeError, ValueError, KeyError):
        return False
