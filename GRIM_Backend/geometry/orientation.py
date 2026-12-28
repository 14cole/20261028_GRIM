"""Which side of a triangle mesh is out.

CAD exports can hold pieces that face inward, such as a mirrored wing. A closed piece says
itself which side is out. An open one only has the way its triangles are drawn.
"""
from __future__ import annotations

from typing import NamedTuple

import numpy as np


def welded(triangles, extent):
    """Vertex number of every corner, with vertices closer than 1e-6 extents joined."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree

    # As np.unique does with axis=0, which would keep a window from redrawing meanwhile.
    points = triangles.reshape(-1, 3)
    order = np.lexsort(points.T[::-1])
    points = points[order]
    first = np.ones(len(points), bool)
    first[1:] = np.any(points[1:] != points[:-1], axis=1)
    corner = np.empty(len(points), int)
    corner[order], points = np.cumsum(first) - 1, points[first]
    pairs = cKDTree(points).query_pairs(1e-6 * extent, output_type="ndarray")
    if len(pairs):
        links = coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(points),) * 2)
        corner = connected_components(links, directed=False)[1][corner.ravel()]
    return corner.reshape(-1, 3)


def same_corners(corner):
    """A number for each set of three corners, and which way around a triangle takes them."""
    low, count = np.sort(corner, axis=1), int(corner.max(initial=0)) + 1
    pair = np.unique(low[:, 0] * count + low[:, 1], return_inverse=True)[1].ravel()
    number = np.unique(pair * count + low[:, 2], return_inverse=True)[1].ravel()
    return number, np.count_nonzero(corner < corner[:, [1, 2, 0]], axis=1) == 2


def drawn_once(corner):
    """The first of all triangles with the same corners and the same outer side."""
    number, way = same_corners(corner)
    first = np.zeros(len(corner), bool)
    first[np.unique(2 * number + way, return_index=True)[1]] = True
    return first


def neighbors(corner):
    """Triangle sides that meet in pairs, and those that meet nothing.

    A side is numbered 3 * triangle + its first corner. Where a sheet is drawn with both
    of its sides, four meet, and each side of the sheet goes on in itself.
    """
    begin, end = corner.ravel(), corner[:, [1, 2, 0]].ravel()
    low, high = np.minimum(begin, end), np.maximum(begin, end)
    order = np.lexsort((high, low))
    start = np.flatnonzero(np.diff(low[order], prepend=-1) | np.diff(high[order], prepend=-1))
    count = np.diff(start, append=len(order))
    pair = start[count == 2]
    first, second = order[pair], order[pair + 1]
    four = order[start[count == 4][:, None] + np.arange(4)]
    if len(four):
        number = same_corners(corner)[0][four // 3]
        by = np.lexsort((begin[four], number), axis=1)
        four, number = (np.take_along_axis(value, by, axis=1) for value in (four, number))
        ways = begin[four]
        four = four[(number[:, 0] == number[:, 1]) & (number[:, 2] == number[:, 3])
                    & (ways[:, 0] != ways[:, 1]) & (ways[:, 2] != ways[:, 3])]
        first = np.concatenate([first, four[:, 0], four[:, 1]])
        second = np.concatenate([second, four[:, 3], four[:, 2]])
    return first, second, begin[first] != begin[second], order[start[count == 1]]


def shared_faces(triangles, corner):
    """Faces inside a body, which two closed solids that touch there both draw.

    Without them the two are one closed solid. At every side where such a face ends, the
    skins of both solids go on, and it has solid on both sides. A sheet across a duct ends
    in the same way, but it can be seen, so it is none of them.
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    number = same_corners(corner)[0]
    twice = np.bincount(number)[number] == 2
    if not twice.any() or twice.all():
        return np.zeros(len(corner), bool)
    begin, end = corner.ravel(), corner[:, [1, 2, 0]].ravel()
    side = np.unique(np.minimum(begin, end) * (int(corner.max()) + 1) + np.maximum(begin, end),
                     return_inverse=True)[1].ravel()
    owner = np.repeat(np.arange(len(corner)), 3)
    skins = np.bincount(side, ~twice[owner])
    # Sides of the shared faces, each face once, and the patches that they form.
    at, face = np.unique(np.stack([side, number[owner]], axis=1)[twice[owner]], axis=0).T
    joined = np.flatnonzero(at[1:] == at[:-1])
    size = number.max() + 1
    patch = connected_components(coo_matrix(
        (np.ones(len(joined)), (face[joined], face[joined + 1])), shape=(size, size)),
        directed=False)[1]
    rim = np.bincount(at, minlength=len(skins))[at] == 1
    loose = np.bincount(patch[face[rim]], skins[at[rim]] != 2, minlength=size) > 0
    held = np.bincount(patch[face[rim]], minlength=size) > 0
    found = twice & (held & ~loose)[patch[number]]
    if found.any():
        rest = np.flatnonzero(~found)
        try:
            known = outside(triangles[rest], corner[rest])
        except ValueError:          # the rest alone has no clear outside
            return np.zeros(len(corner), bool)
        skin = triangles[rest]
        skin[known.turn] = skin[known.turn][:, ::-1]
        for one in np.unique(patch[number[found]]):
            mine = np.flatnonzero(found & (patch[number] == one))
            touched = np.isin(corner[rest], corner[mine]).any(axis=1)
            if (known.open[known.part[touched]].any()
                    or _surrounded(triangles[mine[0]].mean(axis=0), skin) < 0.5):
                found[mine] = False
    return found


def _surrounded(point, skin):
    """How often a closed skin goes around a point: 1 inside the solid and 0 outside."""
    a, b, c = np.moveaxis(skin - point, 1, 0)
    la, lb, lc = (np.linalg.norm(side, axis=1) for side in (a, b, c))
    volume = np.einsum("ij,ij->i", a, np.cross(b, c))
    rest = (la * lb * lc + np.einsum("ij,ij->i", a, b) * lc
            + np.einsum("ij,ij->i", b, c) * la + np.einsum("ij,ij->i", c, a) * lb)
    return float(np.arctan2(volume, rest).sum() / (2.0 * np.pi))


def is_sheet(triangles, looks=24):
    """Whether an open piece is a sheet, such as a fin without thickness, so that both its sides are out.

    Seen from right behind its triangles, a sheet fills about half of all directions. The skin of a
    body with a hole fills nearly all of them, or nearly none if it is drawn inside out.
    """
    chosen = triangles[np.linspace(0, len(triangles) - 1, min(looks, len(triangles))).astype(int)]
    spread = np.cross(chosen[:, 1] - chosen[:, 0], chosen[:, 2] - chosen[:, 0])
    size = np.linalg.norm(spread, axis=1)[:, None]
    behind = chosen.mean(axis=1) - 1e-6 * spread / np.sqrt(np.maximum(size, 1e-300))
    filled = np.average([_surrounded(point, triangles) for point in behind], weights=size[:, 0])
    return bool(abs(filled - 0.5) < 0.2)


def facing_alike(corner, area):
    """Which triangles to turn so that neighbors face the same side, and the part of each.

    The side that the larger ``area`` of a part is drawn from stays.
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    count = len(corner)
    first, second, alike, _open = neighbors(corner)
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
    # Keep the way that most of a part's area is drawn.
    most = np.bincount(part, np.where(turn, area, -area)) > 0.0
    return turn ^ most[part], part


class Outside(NamedTuple):
    """Which triangles to turn, and what is known of the pieces of the mesh."""

    turn: np.ndarray        # per triangle
    part: np.ndarray        # the piece of each triangle
    open: np.ndarray        # per piece, whether it has holes or sides that meet nothing
    volume: np.ndarray      # per piece, after turning; without a meaning for an open one
    area: np.ndarray        # per piece


def outside(triangles, corner, *, flip_open=False):
    """How to turn ``triangles``, with these vertex numbers, so that their outside is out.

    Neighbors are made to face the same side, as most of their piece's area does. A closed piece
    is then turned outward by its volume. ``flip_open`` turns the open pieces, which cannot
    tell. ValueError where the skin leads from its outside to its inside.
    """
    spread = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    size = np.linalg.norm(spread, axis=1)
    turn, part = facing_alike(corner, size)
    turn = turn ^ bool(flip_open)
    spread *= np.where(turn, -1.0, 1.0)[:, None]
    weight = np.maximum(np.bincount(part, size), 1e-300)
    center = np.stack([np.bincount(part, size * triangles.mean(axis=1)[:, axis]) / weight
                       for axis in range(3)], axis=1)
    volume = np.bincount(part, np.einsum(
        "ij,ij->i", triangles[:, 0] - center[part], spread)) / 6.0
    rest = np.linalg.norm([np.bincount(part, spread[:, axis]) for axis in range(3)], axis=0)
    loose = rest > 1e-6 * weight
    loose[part[neighbors(corner)[3] // 3]] = True
    # A sheet drawn from both sides holds nothing: its volume is rounding.
    inward = (volume < -1e-9 * weight ** 1.5) & ~loose
    return Outside(turn ^ inward[part], part, loose, np.where(inward, -volume, volume), 0.5 * weight)
