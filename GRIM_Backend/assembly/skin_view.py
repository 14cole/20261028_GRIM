"""Meshes as the 3-D view draws them: few triangles without gaps, with their outside out.

For the picture only; nothing here takes part in the RCS.
"""
from __future__ import annotations

from hashlib import blake2b
import math
from threading import Lock

import numpy as np

SHOWN = 28_000          # triangles of a mesh in the 3-D view at most; it takes 30,000
_PARTS_ACROSS = 16      # into which the body is split there at least
_KEPT = 32              # meshes whose drawing is kept
_CLOSED, _FLIPS, _TURNED_OVER = 1, 2, 4         # what is known of a triangle, beside 8 times its part
_drawings, _turn = {}, Lock()


def solid_skin(triangles, most=SHOWN):
    """``for_the_view`` for a mesh of one part: its triangles, which belong to a closed piece, and their normals.

    The last ones are kept, as a vehicle is drawn anew after every change to any of its parts.
    """
    triangles = np.ascontiguousarray(triangles, dtype=float)
    key = blake2b(triangles, digest_size=16).digest(), most
    with _turn:
        drawing = _drawings.pop(key, None)
    if drawing is None:
        drawing, = for_the_view(triangles, np.zeros(len(triangles), dtype=int), 1, most)
        for part in drawing:
            part.setflags(write=False)
    with _turn:
        _drawings[key] = drawing
        while len(_drawings) > _KEPT:           # the one that was asked for the longest ago
            del _drawings[next(iter(_drawings))]
    return drawing


def normal_arrows(triangles, normal, count=140):
    """Up to ``count`` places spread evenly over drawn triangles, with the unit normal at each, whether
    Flip mesh normals turns it, and a length for the arrows that leaves room between them.
    """
    spread = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    size = np.linalg.norm(spread, axis=1)
    spread *= (np.sign(normal) / np.maximum(size, 1e-300))[:, None]
    # Of the triangles in one cell of a grid the largest has the arrow, for each side that they face.
    middle, apart = triangles.mean(axis=1), math.sqrt(0.5 * size.sum() / count)
    across = 0.5 * apart
    main = np.argmax(np.abs(spread), axis=1)
    facing = 2 * main + (spread[np.arange(len(spread)), main] > 0.0)
    order = np.argsort(-size, kind="stable")
    while True:
        cell = np.floor((middle - middle.min(axis=0)) / max(across, 1e-300))
        first = np.unique(np.column_stack((cell, facing))[order], axis=0, return_index=True)[1]
        if len(first) <= count:
            chosen = order[np.sort(first)]
            chosen = chosen[size[chosen] > 0.0]
            return middle[chosen], spread[chosen], np.abs(normal[chosen]) == 2, 0.8 * apart
        across *= 1.1


def for_the_view(triangles, part, parts, most=SHOWN):
    """At most ``most`` of these triangles without gaps between them, for each of the ``parts``
    that ``part`` numbers: with their outside out, whether each belongs to a closed piece, and
    whether its normal is on the side that it is drawn from (> 0) or on the other one (< 0).
    That is 2 or -2 for the triangles that Flip mesh normals turns, and else 1 or -1.
    """
    from GRIM_Backend.geometry import orientation as skin

    extent = np.ptp(triangles.reshape(-1, 3), axis=0).max()
    corner = skin.welded(triangles, extent)
    kept = (corner != corner[:, [1, 2, 0]]).all(axis=1)
    triangles, corner, label = triangles[kept], corner[kept], 8 * part[kept] + _FLIPS
    if len(triangles):
        # As the solver does, but a face that two solids share stays for when one is hidden.
        # Copies go after that: such a face can be drawn the same way by both.
        shared, once = skin.shared_faces(triangles, corner), skin.drawn_once(corner)
        triangles, corner, label, shared = triangles[once], corner[once], label[once], shared[once]
        try:
            rest = np.flatnonzero(~shared)
            found = skin.outside(triangles[rest], corner[rest])
            turn = rest[found.turn]
            triangles[turn], corner[turn] = triangles[turn][:, ::-1], corner[turn][:, ::-1]
            label[shared] -= _FLIPS
            label[rest] += np.where(found.open[found.part], 0, _CLOSED - _FLIPS)
        except ValueError:                      # its outside is unclear
            pass
    if len(triangles) > most:
        aim, shown = most, (triangles, label)
        while len(shown[0]) > most:             # many small parts take more than their share
            shown = _with_fewer_corners(triangles, corner, label, aim)
            aim *= 0.95 * most / max(len(shown[0]), 1)
        triangles, label = shown
    triangles, label = _without_long_sides(triangles, label, extent / _PARTS_ACROSS, most)
    normal = np.where(label & _FLIPS, 2, 1) * np.where(label & _TURNED_OVER, -1, 1)
    return [tuple(each[label // 8 == number] for each in (triangles, (label & _CLOSED) != 0, normal))
            for number in range(parts)]


def _without_long_sides(triangles, label, across, most):
    """Long triangles are split, as the view sorts all of them by their depth."""
    while True:
        long = np.linalg.norm(triangles - triangles[:, [1, 2, 0]], axis=2).max(axis=1) > across
        if not long.any() or len(triangles) + 3 * long.sum() > most:
            return triangles, label
        a, b, c = np.moveaxis(triangles[long], 1, 0)
        ab, bc, ca = (a + b) / 2.0, (b + c) / 2.0, (c + a) / 2.0
        triangles = np.concatenate([triangles[~long], *(
            np.stack(part, 1) for part in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)))])
        label = np.concatenate([label[~long], np.tile(label[long], 4)])


def _with_fewer_corners(triangles, corner, label, most):
    """Corners that lie close to each other become one, which would change a result.

    The two sides of a thin part stay apart, or it would lose one of them.
    """
    from GRIM_Backend.geometry.orientation import drawn_once

    spread = 0.5 * np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    points = np.empty((corner.max() + 1, 3))
    points[corner] = triangles
    # A slanted skin goes through more cells than a level one of the same area.
    size = max(math.sqrt(2.0 * np.abs(spread).sum() / most), 1e-6 * np.ptp(points, axis=0).max())
    cell = np.floor((points - points.min(axis=0)) / size).astype(np.int64)
    _, wide, high = cell.max(axis=0) + 1
    _, cell = np.unique((cell[:, 0] * wide + cell[:, 1]) * high + cell[:, 2], return_inverse=True)
    # The direction of the skin at each corner, and the main one of all corners in a cell.
    outward = np.stack([np.bincount(corner.ravel(), np.repeat(spread[:, axis], 3), len(points))
                        for axis in range(3)], axis=1)
    main = np.zeros((cell.max() + 1, 3, 3))
    np.add.at(main, cell, outward[:, :, None] * outward[:, None])
    along = np.einsum("ij,ij->i", outward, np.linalg.eigh(main)[1][cell, :, 2])
    along /= np.maximum(np.linalg.norm(outward, axis=1), 1e-300)
    along *= np.where(np.bincount(cell, along) < 0.0, -1.0, 1.0)[cell]
    _, group = np.unique(2 * cell + (along < -0.3), return_inverse=True)
    middle = np.stack([np.bincount(group, points[:, axis]) for axis in range(3)], axis=1)
    middle /= np.bincount(group)[:, None]
    corner = group[corner]
    kept = np.flatnonzero((corner != corner[:, [1, 2, 0]]).all(axis=1))
    kept = kept[drawn_once(corner[kept])]
    triangles, label = middle[corner[kept]], label[kept]
    # One that was turned over by this is drawn from both sides, or it would leave a hole.
    turned = np.einsum("ij,ij->i", spread[kept], np.cross(
        triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])) <= 0.0
    return triangles, np.where(turned, label & ~_CLOSED | _TURNED_OVER, label)
