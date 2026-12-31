"""How the skin around a point bends, for parts that were solved in a flat skin.

What counts for a look low above the skin is the ground that its wave comes in over: the skin on the
radar's side of the point, up to a distance that grows with the radius and with the wavelength. So the bend is
measured there, in all directions, and an edge or a corner of the body on the way counts as well. A skin
that rises toward the radar counts as flat. See ``ghost_backend.assembly.curved_skin``.
"""
import math

import numpy as np

from ghost_backend.assembly.curved_skin import settling_way

from GRIM_Backend.assembly.line_points import Skin

DIRECTIONS = 16
_NEAREST, _STEP = 0.05, 1.4         # wavelengths, and the factor from one distance to the next
_ROUND = math.cos(math.radians(20.0))       # between two triangles that stand for a round surface
_FALLEN = 0.7                       # of the radius across the way, up to where the turn of the skin ahead counts
_DIGITS = 0.02                      # copies along a tube get the same bends, not almost the same


def measured_bends(skin: Skin, places, outward, roll, wavenumbers):
    """For each of the points an array for ``curved_skin.bends_at``, all in the axes of ``skin``.

    Its last column holds the angle in degrees of the first direction from the part's x, and the bluntness of each.

    ``outward`` and ``roll`` are the directions of the part's z and x. The bends reach as far as the lowest
    of the wavenumbers needs.
    """
    places, outward, roll = (np.atleast_2d(np.asarray(each, float)) for each in (places, outward, roll))
    shortest, longest = 2.0 * math.pi / max(wavenumbers), 2.0 * math.pi / min(wavenumbers)
    feet = skin.nearest(places, outward)[0]
    # The triangles only touch the round surface that they stand for: along the mean slope, not along one of them.
    tips = skin.at_tips(feet, limit=1e-3 * shortest)
    up = np.where(np.isnan(tips), skin.outward(feet, outward, limit=math.inf), tips)
    first = roll - np.einsum("ij,ij->i", roll, outward)[:, None] * outward
    first /= np.linalg.norm(first, axis=1)[:, None]
    turn = 2.0 * math.pi * np.arange(DIRECTIONS) / DIRECTIONS

    def around(start):
        """The unit vectors along the skin in all directions, the first one this far from the part's x."""
        turned = start[:, None] + turn
        ways = np.cos(turned)[..., None] * first[:, None] + np.sin(turned)[..., None] * np.cross(outward, first)[:, None]
        ways -= np.einsum("ijk,ik->ij", ways, up)[..., None] * up[:, None]
        return (ways / np.linalg.norm(ways, axis=2)[..., None]).reshape(-1, 3)

    toward = around(np.zeros(len(places)))
    count = 1 + math.ceil(math.log(max(skin.size, longest) / (_NEAREST * shortest), _STEP))
    distances = _NEAREST * shortest * _STEP ** np.arange(count)
    point, way = np.divmod(np.arange(len(places) * DIRECTIONS), DIRECTIONS)

    def fall(rays, distance):
        """The bend of the circle that goes through the skin at this distance, and whether the skin turns there gently."""
        start = feet[point[rays]] + distance[:, None] * toward[rays]
        found, facing = skin.nearest(start, up[point[rays]] + 0.1 * toward[rays])
        gap = start - found
        depth = np.linalg.norm(gap, axis=1)
        off = np.einsum("ij,ij->i", gap, facing)
        bend = 2.0 * depth / np.maximum(distance ** 2 - depth ** 2, 1e-6 * distance ** 2)
        # Past the end of a panel the nearest place is its edge, which is not straight below.
        gentle = (np.einsum("ij,ij->i", facing, up[point[rays]]) > _ROUND) & (off >= _ROUND * depth - 1e-9 * distance)
        return np.where(off > -1e-3 * depth, bend, 0.0), gentle

    # Closer than one flat piece of a round skin its triangles say nothing. Beside an edge they are meant as they are.
    everything = np.arange(len(point))
    piece = skin.piece_widths(feet, up)[point]
    near = np.maximum(piece, distances[0])
    # The first direction is the one along which the skin bends least, such as the length of a tube, however the part is turned.
    there = fall(everything, near)[0].reshape(-1, DIRECTIONS)
    swing = there @ np.exp(2j * turn) * 2.0 / DIRECTIONS
    start = np.where(np.abs(swing) > 0.05 * there.mean(axis=1), np.round(0.5 * np.degrees(np.angle(-swing)), 1), 0.0)
    toward = around(np.radians(start))
    there, smooth = fall(everything, near)
    bends = np.zeros((len(point), count))
    left = everything
    for step, distance in enumerate(distances):
        inside = smooth[left] & (distance < piece[left])
        bends[left[inside], step] = there[left[inside]]
        left_out = left[~inside]
        if len(left_out):
            bends[left_out, step] = fall(left_out, np.full(len(left_out), distance))[0]
        bend = bends[left, step]
        on = distance < settling_way(bend, 2.0 * math.pi / longest)
        bends[left[~on], step:] = bend[~on, None]
        left = left[on]
        if not len(left):
            break
    found = bends > 0.0
    bends[found] = np.exp(np.round(np.log(bends[found]) / _DIGITS) * _DIGITS)
    bends = bends.reshape(len(places), DIRECTIONS, count)
    blunt = _bluntness(skin, feet, up, toward, there, distances)
    return np.concatenate([np.concatenate([np.broadcast_to(distances, (len(places), 1, count)), bends], axis=1),
                           np.concatenate([start[:, None, None], blunt], axis=1)], axis=2)


def _bluntness(skin, feet, up, toward, there, distances):
    """For each direction the turn of the skin ahead (radians) over its bend across the way: how blunt a round body is there.

    A slim nose of bare metal lets go of the wave less than its bend alone would: the field closes in around it from the sides.
    """
    there = there.reshape(-1, DIRECTIONS)
    beside = 0.5 * (np.roll(there, DIRECTIONS // 4, axis=1) + np.roll(there, -DIRECTIONS // 4, axis=1)).ravel()
    turned, rays = np.zeros(len(beside)), np.flatnonzero(beside > 0.0)
    point = rays // DIRECTIONS
    for distance in distances:
        start = feet[point] + distance * toward[rays]
        gap = start - skin.nearest(start, up[point] + 0.1 * toward[rays])[0]
        depth = np.linalg.norm(gap, axis=1)
        turn = np.arccos(np.clip(np.einsum("ij,ij->i", gap, up[point]) / np.maximum(depth, 1e-300), 0.0, 1.0))
        takes = (depth > 1e-3 * distance) & ((depth * beside[rays] <= _FALLEN) | (turned[rays] == 0.0))
        turned[rays[takes]] = turn[takes]
    blunt = np.full(len(beside), 1e6)
    blunt[rays] = np.round(turned[rays], 2) / np.exp(np.round(np.log(beside[rays]) / _DIGITS) * _DIGITS)
    return blunt.reshape(-1, DIRECTIONS, 1)
