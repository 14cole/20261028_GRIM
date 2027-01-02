"""wave_along.py CHECKOUT EXACT_CHECKOUT: the sums between triangles that lie apart, for a wave that runs along the skin.

Two flat patches, 2 by 2 wavelengths, 8 wavelengths apart, in triangles of equal sides. On each one a current that runs along
the line between them with the speed of light and fades out toward the rim. What one sends to the other is summed up by the
product's own points (``System.rows``), and held against EXACT_CHECKOUT, a checkout with seven points in every triangle
(``#define NEAR 1e9`` in native/full_wave.c, library built again). Takes half a minute for each.
"""
import os
import subprocess
import sys

import numpy as np


def patch(side, size, turn):
    """Triangles of the given side that fill a square of the given size, their rows turned by so many degrees."""
    n = int(size / side) + 2
    i, j = np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1), indexing="ij")
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    points = np.stack([(i + 0.5 * j) * side, j * side * np.sqrt(3) / 2], -1).reshape(-1, 2) @ np.array([[c, s], [-s, c]])
    w = 2 * n + 1
    a, b = (each.ravel() for each in np.meshgrid(np.arange(w - 1), np.arange(w - 1), indexing="ij"))
    faces = np.concatenate([np.stack([a * w + b, (a + 1) * w + b, a * w + b + 1], -1),
                            np.stack([(a + 1) * w + b, (a + 1) * w + b + 1, a * w + b + 1], -1)])
    return points, faces[(np.abs(points[faces].mean(1)) < size / 2).all(1)]


def sent(fw, side, turn, size=2.0, distance=8.0):
    """Lengths in wavelengths, at 3 GHz."""
    wave, k = fw.C0 / 3e9, 2.0 * np.pi
    points, faces = patch(side, size, turn)
    edges, number = np.unique(np.sort(faces[:, [[1, 2], [2, 0], [0, 1]]], -1).reshape(-1, 2), axis=0, return_inverse=True)
    number, used = number.reshape(-1, 3), np.bincount(number.ravel())
    take = np.where(used == 2, np.cumsum(used == 2), 0)         # the currents, from 1
    a, b = points[edges[:, 0]], points[edges[:, 1]]
    across = np.stack([(b - a)[:, 1], -(b - a)[:, 0]], -1)
    electric = np.zeros((len(faces), 3), np.int32)
    for t in range(3):
        out = (a + b)[number[:, t]] / 2 - points[faces[:, t]]
        electric[:, t] = take[number[:, t]] * np.sign((out * across[number[:, t]]).sum(-1)).astype(int)

    def through(way):
        """The current through each side, a wave along x."""
        found = 0.0
        for share, weight in ((0.0, 1 / 6), (0.5, 2 / 3), (1.0, 1 / 6)):
            p = a + share * (b - a)
            fades = np.prod(np.where(np.abs(p) < size / 2, np.cos(np.pi * p / size) ** 2, 0.0), -1)
            found = found + weight * fades * np.exp(-1j * way * k * p[:, 0]) * across[:, 0]
        return found[used == 2]

    own, flat = int(take.max()), np.pad(points[faces], ((0, 0), (0, 0), (0, 1)))
    system = fw.System.__new__(fw.System)
    system.corners = np.ascontiguousarray(np.concatenate([flat, flat + [distance, 0, 0]]) * wave)
    system.electric = np.concatenate([electric, np.where(electric, electric + np.sign(electric) * own, 0)]).astype(np.int32)
    system.k, system.size, system.magnetic, system.coat = k / wave, 2 * own, None, None
    total = 0.0
    for first in range(len(faces), 2 * len(faces), 48):
        rows, found = system.rows(np.arange(first, min(first + 48, 2 * len(faces))))
        total += (through(-1)[rows - own] @ found[:, :own]) @ through(1)
    return complex(total)


SIDES, TURNS = (0.22, 0.18, 0.11), (0, 15, 30)
if sys.argv[1] == "one":
    sys.path[:0] = [sys.argv[2], os.path.join(sys.argv[2], "tools", "GHOST")]
    from GRIM_Backend.po.calculation import full_wave
    print(repr([[sent(full_wave, side, turn) for turn in TURNS] for side in SIDES]))
else:
    found, exact = (np.array(eval(subprocess.run([sys.executable, __file__, "one", os.path.abspath(each)], capture_output=True, text=True,
                                                 check=True).stdout.splitlines()[-1])) for each in sys.argv[1:3])
    for side, off in zip(SIDES, np.abs(found - exact) / np.abs(exact)):
        print(f"sides of {side} wavelengths: " + ", ".join(f"{100 * each:.3f}%" for each in off) + f" off with the rows of triangles turned by {TURNS} degrees")
