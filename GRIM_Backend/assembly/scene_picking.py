"""Finds what the pointer is on in the 3-D view, and the outline of a surface.

Works on the drawn geometry only; nothing here takes part in the RCS.
"""
from __future__ import annotations

import numpy as np

# How far from a point or line, in screen pixels, a click still counts.
REACH = 8.0


def on_screen(axes, points) -> np.ndarray:
    """Pixel x, pixel y and depth of 3-D points; a larger depth is farther away."""

    from mpl_toolkits.mplot3d import proj3d

    points = np.asarray(points, dtype=float).reshape(-1, 3)
    x, y, depth = proj3d.proj_transform(*points.T, axes.get_proj())
    return np.column_stack((axes.transData.transform(np.column_stack((x, y))), depth))


def path_distance(pixels, pointer) -> float:
    """Distance in pixels from the pointer to a drawn path."""

    pixels = np.asarray(pixels, dtype=float)[:, :2]
    starts, edges = pixels[:-1], np.diff(pixels, axis=0)
    along = np.sum((pointer - starts) * edges, axis=1) / np.maximum(np.sum(edges**2, axis=1), 1e-20)
    nearest = starts + np.clip(along, 0.0, 1.0)[:, None] * edges
    return float(np.min(np.linalg.norm(nearest - pointer, axis=1)))


def surface_depth(pixels, pointer, gap: float = 0.0) -> float | None:
    """Depth of the front-most triangle under the pointer, or None beside the surface.

    A large mesh is drawn from a sample of its triangles. ``gap`` is how far, in
    pixels, a corner may be for the pointer to count as on such a surface.
    """

    corners = np.asarray(pixels, dtype=float).reshape(-1, 3, 3)
    a, b, c = corners[:, 0], corners[:, 1], corners[:, 2]

    def twice_area(p, q, r):
        return (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])

    whole = twice_area(a, b, c)
    solid = np.abs(whole) > 1e-9  # a triangle seen edge-on covers no pixel
    whole = np.where(solid, whole, 1.0)
    pointer = np.asarray(pointer, dtype=float)
    weights = np.stack((twice_area(pointer, b, c), twice_area(a, pointer, c), twice_area(a, b, pointer)), axis=1)
    weights /= whole[:, None]
    under = solid & np.all(weights >= -1e-9, axis=1)
    if np.any(under):
        return float(np.min(np.sum(weights[under] * corners[under, :, 2], axis=1)))
    if gap > 0.0:
        flat = corners.reshape(-1, 3)
        near = np.linalg.norm(flat[:, :2] - pointer, axis=1) <= gap
        if np.any(near):
            return float(np.min(flat[near, 2]))
    return None


def clicked_side(triangles, pixels, pointer) -> np.ndarray:
    """The left or right half that was clicked of a wing with a mirror image.

    A wing that reaches the center line, or stands on one side, is returned whole.
    """

    triangles = np.asarray(triangles, dtype=float).reshape(-1, 3, 3)
    pixels = np.asarray(pixels, dtype=float).reshape(-1, 3, 3)
    sides = [np.all(triangles[:, :, 0] < 0.0, axis=1), np.all(triangles[:, :, 0] > 0.0, axis=1)]
    if not np.all(sides[0] | sides[1]) or not all(map(np.any, sides)):
        return triangles
    depths = [surface_depth(pixels[side], pointer) for side in sides]
    found = [(depth, index) for index, depth in enumerate(depths) if depth is not None]
    return triangles[sides[min(found)[1]]] if found else triangles


def outline(triangles, angle_deg: float = 30.0) -> np.ndarray:
    """Open and sharp edges of a triangle surface, as (n, 2, 3) segments."""

    triangles = np.asarray(triangles, dtype=float).reshape(-1, 3, 3)
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    triangles = triangles[np.linalg.norm(normals, axis=1) > 0.0]
    if not len(triangles):
        return np.empty((0, 2, 3))
    vertices = triangles.reshape(-1, 3)
    size = float(np.max(np.ptp(vertices, axis=0)))
    _, corner = np.unique(np.round(vertices / (1e-6 * size)), axis=0, return_inverse=True)
    corner = corner.reshape(-1, 3)
    sides = ((0, 1, 2), (1, 2, 0), (2, 0, 1))  # the ends of an edge, and the corner across from it
    edges = np.sort(np.concatenate([corner[:, side[:2]] for side in sides]), axis=1)
    ends = np.concatenate([triangles[:, side[:2]] for side in sides])
    across = np.concatenate([triangles[:, side[2]] - triangles[:, side[0]] for side in sides])
    along = ends[:, 1] - ends[:, 0]
    along /= np.linalg.norm(along, axis=1)[:, None]
    across -= np.sum(across * along, axis=1)[:, None] * along
    across /= np.linalg.norm(across, axis=1)[:, None]

    order = np.lexsort((edges[:, 1], edges[:, 0]))
    edges, ends, across = edges[order], ends[order], across[order]
    first = np.flatnonzero(np.r_[True, np.any(edges[1:] != edges[:-1], axis=1)])
    keep = np.diff(np.r_[first, len(edges)]) != 2
    pair = first[~keep]
    # Two faces that continue each other leave their edge in opposite directions,
    # whichever way round their corners are listed.
    keep[~keep] = np.sum(across[pair] * across[pair + 1], axis=1) > -np.cos(np.radians(angle_deg))
    return ends[first[keep]]
