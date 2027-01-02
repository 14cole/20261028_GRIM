"""The currents that ring inside a closed body of bare metal, and how much of them belongs to each look.

At certain frequencies the inside of the body holds a field of its own, as a cavity does, and the larger it
is in wavelengths, the closer they lie. Near one of them the electric field equation hardly tells how much of the
current of that field there is. Solved exactly that would not matter, as such a current sends nothing
outside. On triangles it does send a little, and there is a lot of it.

The magnetic field equation can tell. It is the less accurate one, so it only serves for that. See "False
resonances" in GRIM_Backend/docs/FULL_WAVE.md.
"""
from __future__ import annotations

import math

import numpy as np

# So many currents at least, and those that ring within this share of the frequency, about.
_LEAST, _NEAR = 16, 0.002
# Rows of the magnetic equation for each of them, and how much more a row of the electric one counts.
_ROWS, _WEIGHT = 16, 3.0
# No row is taken beside an edge that turns by more than this: there the magnetic equation is 20 to 40% off.
_EDGE_DEG = 30.0
_AT_ONCE = 512


class Ringing:
    """What takes the ringing currents out of the solutions of a ``System`` with its factors."""

    def __init__(self, system):
        self.system = system
        self.numbers = _some_currents(system, _ROWS * min(_how_many(system), system.size // _ROWS))
        many = max(1, len(self.numbers) // _ROWS)
        self.v, self.zv = _nearly_nothing(system.solved, system.size, many, system.metal)
        self.seen, self.back = [], 0.0
        for first in range(0, len(self.numbers), _AT_ONCE):
            rows = system.rows(self.numbers[first:first + _AT_ONCE], turned=True)
            self.seen.append(rows @ self.v)
            self.back = self.back + self.seen[-1].conj().T @ rows
        self.seen = np.concatenate(self.seen).astype(complex)

    def cleared(self, current, wave, looks):
        """The currents (unknowns, 2 looks) with the right amount of those that ring, and what the electric equation
        is then violated by, (2, looks, unknowns). ``wave`` is its right side, and ``looks`` are as for
        ``System.waves``."""
        magnetic = self.system.waves(*looks, numbers=self.numbers).reshape(-1, len(self.numbers)).T
        one, other = (np.mean(np.abs(each) ** 2) for each in (magnetic, wave))
        # Least squares: both equations are to be violated as little as can be.
        both = self.seen.conj().T @ self.seen / one + _WEIGHT ** 2 * (self.zv.conj().T @ self.zv) / other
        amount = np.linalg.solve(both, (self.seen.conj().T @ magnetic - self.back @ current) / one).astype(np.complex64)
        return current + self.v @ amount, (self.zv @ amount).T.reshape(wave.shape)


def _how_many(system):
    """Those of the space inside by its volume, and those of thin parts, with the field across them, by their skin."""
    corner, k = system.corners, system.k
    up = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
    volume, skin = abs(np.einsum("ti,ti->", corner[:, 0], up)) / 6.0, np.linalg.norm(up, axis=1).sum() / 2.0
    return max(_LEAST, round(2.0 * _NEAR * (volume * k ** 3 / math.pi ** 2 + skin * k ** 2 / (4.0 * math.pi))))


def _some_currents(system, many):
    """Numbers of currents on bare metal, spread over the skin, and none beside a sharp edge unless there are
    too few others."""
    corner, faces, side = system.corners, system.skin.faces, np.abs(system.electric) - 1
    normal = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    both = np.zeros((system.metal, 3))
    np.add.at(both, side, normal[:, None])
    sharp = np.linalg.norm(both, axis=1)[side] < 2.0 * math.cos(math.radians(0.5 * _EDGE_DEG))
    edge = np.zeros(len(system.skin.points), bool)
    edge[np.roll(faces, 1, axis=1)[sharp]] = edge[np.roll(faces, -1, axis=1)[sharp]] = True
    there, away = (np.setdiff1d(side, side[~some]) for some in (system.bare, system.bare & ~edge[faces].any(axis=1)))
    there = away if len(away) > many // 4 else there
    return np.sort(np.random.default_rng(2).choice(there, min(many, len(there)), replace=False))


def _nearly_nothing(solved, size, many, metal):
    """V (size, many), the currents at right angles that the matrix turns into next to nothing, and what it
    turns them into. A solution blows them up more than all others, so a few solutions bring them out."""
    random = np.random.default_rng(1)
    q = (random.standard_normal((size, many), np.float32) + 1j * random.standard_normal((size, many), np.float32))
    for last in (False, False, True):               # with the matrix, with its conjugate, and with it again
        v, r = np.linalg.qr(solved(np.array(q, np.complex64, order="F")))
        if not last:
            q = v.conj()
            q[metal:] *= -1.0                       # the matrix is its own transpose but for the sign of these
    zv = np.linalg.solve(r.T, q.T).T.astype(np.complex64)
    zv[metal:] *= -1.0
    return v, zv
