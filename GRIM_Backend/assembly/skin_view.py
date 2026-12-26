"""Meshes as the 3-D view draws them: few triangles without gaps, with their outside out.

For the picture only; nothing here takes part in the RCS.
"""
from __future__ import annotations

from hashlib import blake2b
import math
from threading import Lock

import numpy as np

from GRIM_Backend.integrations.ghost import load_ghost_module

SHOWN = 28_000          # triangles of a mesh in the 3-D view at most; it takes 30,000
_PARTS_ACROSS = 16      # into which the body is split there at least
_KEPT = 32              # meshes whose drawing is kept
_drawings, _turn = {}, Lock()


def solid_skin(triangles, most=SHOWN, beside=0.0):
    """``for_the_view`` for a mesh of one part: its triangles, and which belong to a closed piece.

    ``beside`` is the extent of what is drawn with it: a wing is split no finer than its body.
    The last ones are kept, as a vehicle is drawn anew after every change to any of its parts.
    """
    triangles = np.ascontiguousarray(triangles, dtype=float)
    whole = max(np.ptp(triangles.reshape(-1, 3), axis=0).max(), beside) if len(triangles) else 0.0
    key = blake2b(triangles, digest_size=16).digest(), most, whole
    with _turn:
        drawing = _drawings.pop(key, None)
    if drawing is None:
        drawing, = for_the_view(triangles, np.zeros(len(triangles), dtype=int), 1, most, whole)
        for part in drawing:
            part.setflags(write=False)
    with _turn:
        _drawings[key] = drawing
        while len(_drawings) > _KEPT:           # the one that was asked for the longest ago
            del _drawings[next(iter(_drawings))]
    return drawing


def for_the_view(triangles, part, parts, most=SHOWN, whole=0.0):
    """At most ``most`` of these triangles without gaps between them, for each of the ``parts``
    that ``part`` numbers: with their outside out, and whether each belongs to a closed piece.
    """
    skin = load_ghost_module("ghost_backend.geometry.orientation")
    extent = np.ptp(triangles.reshape(-1, 3), axis=0).max()
    corner = skin.welded(triangles, extent)
    kept = (corner != corner[:, [1, 2, 0]]).all(axis=1) & skin.drawn_once(corner)
    triangles, corner, label = triangles[kept], corner[kept], 2 * part[kept]
    if len(triangles):
        try:
            # As the solver does, but a face that two solids share stays for when one is hidden.
            rest = np.flatnonzero(~skin.shared_faces(triangles, corner))
            found = skin.outside(triangles[rest], corner[rest])
            turn = rest[found.turn]
            triangles[turn], corner[turn] = triangles[turn][:, ::-1], corner[turn][:, ::-1]
            label[rest] += ~found.open[found.part]
        except ValueError:                      # its outside is unclear
            pass
    if len(triangles) > most:
        aim, shown = most, (triangles, label)
        while len(shown[0]) > most:             # many small parts take more than their share
            shown = _with_fewer_corners(triangles, corner, label, aim)
            aim *= 0.95 * most / max(len(shown[0]), 1)
        triangles, label = shown
    triangles, label = _without_long_sides(triangles, label, max(extent, whole) / _PARTS_ACROSS, most)
    return [(triangles[label // 2 == number], label[label // 2 == number] % 2 == 1)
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
    kept = kept[load_ghost_module("ghost_backend.geometry.orientation").drawn_once(corner[kept])]
    triangles, label = middle[corner[kept]], label[kept]
    # One that was turned over by this is drawn from both sides, or it would leave a hole.
    turned = np.einsum("ij,ij->i", spread[kept], np.cross(
        triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])) <= 0.0
    return triangles, label - (label % 2) * turned
