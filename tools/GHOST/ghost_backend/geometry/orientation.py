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

    points, corner = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    pairs = cKDTree(points).query_pairs(1e-6 * extent, output_type="ndarray")
    if len(pairs):
        links = coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(points),) * 2)
        corner = connected_components(links, directed=False)[1][corner.ravel()]
    return corner.reshape(-1, 3)


def same_corners(corner):
    """A number for each set of three corners, and which way round a triangle takes them."""
    number = np.unique(np.sort(corner, axis=1), axis=0, return_inverse=True)[1].ravel()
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


def facing_alike(corner):
    """Which triangles to turn so that neighbors face the same side, and the part of each."""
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
    # Keep the way most triangles of a part are drawn.
    most = np.bincount(part, np.where(turn, 1.0, -1.0)) > 0.0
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

    Neighbors are made to face the same side, as most of their piece does. A closed piece
    is then turned outward by its volume. ``flip_open`` turns the open pieces, which cannot
    tell. ValueError where the skin leads from its outside to its inside.
    """
    turn, part = facing_alike(corner)
    turn = turn ^ bool(flip_open)
    spread = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    spread *= np.where(turn, -1.0, 1.0)[:, None]
    size = np.linalg.norm(spread, axis=1)
    weight = np.maximum(np.bincount(part, size), 1e-300)
    center = np.stack([np.bincount(part, size * triangles.mean(axis=1)[:, axis]) / weight
                       for axis in range(3)], axis=1)
    volume = np.bincount(part, np.einsum(
        "ij,ij->i", triangles[:, 0] - center[part], spread)) / 6.0
    rest = np.linalg.norm([np.bincount(part, spread[:, axis]) for axis in range(3)], axis=0)
    loose = rest > 1e-6 * weight
    loose[part[neighbors(corner)[3] // 3]] = True
    inward = (volume < 0.0) & ~loose
    return Outside(turn ^ inward[part], part, loose, np.where(inward, -volume, volume), 0.5 * weight)
