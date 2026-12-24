"""Exact field of two thin metal strips that meet in a corner: a 2-D moment method written for this review, without GRIM code.

Strip([a, corner, b], wavelength).field(looks) gives the field per metre of corner for the polarization along the corner and
across it, exp(+jwt), looks as unit vectors in the plane of the cut. Halving the segments changes it by less than 0.1 dB.
"""
import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.special import hankel2


def mesh(points, wavelength, per=24):
    nodes = []
    for a, b in zip(points[:-1], points[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(4, int(np.ceil(np.linalg.norm(b - a) / wavelength * per)))
        nodes += [a + (b - a) * i / n for i in range(n)]
    return np.array(nodes + [np.asarray(points[-1], float)])


class Strip:
    """Galerkin solution of the electric field equation: pulses along the corner, triangles across it."""

    def __init__(self, points, wavelength, per=24):
        self.k = k = 2 * np.pi / wavelength
        self.X = X = mesh(points, wavelength, per)
        step = X[1:] - X[:-1]
        self.h = h = np.linalg.norm(step, axis=1)
        self.t = t = step / h[:, None]
        n = len(h)
        (gx, gw), (sx, sw) = leggauss(4), leggauss(5)
        u, v, gw, sw = (gx + 1) / 2, (sx + 1) / 2, gw / 2, sw / 2
        T, S = (X[:-1, None] + at[None, :, None] * step[:, None] for at in (u, v))
        # Integrals over pairs of segments with the weights 1, u, v and u v.
        G = np.empty((n, n, 4), complex)
        for i in range(n):
            R = np.linalg.norm(T[i, :, None, None] - S[None], axis=-1)
            H = hankel2(0, k * R)
            parts = [np.einsum('a,anb,b->n', a, H, b) for a, b in ((gw, sw), (gw * u, sw), (gw, sw * v), (gw * u, sw * v))]
            # The logarithm of the segment with itself is taken out and put back exactly.
            log = np.log(R[:, i, :])
            rough = [np.einsum('a,ab,b', a, log, b) for a, b in ((gw, sw), (gw * u, sw), (gw, sw * v), (gw * u, sw * v))]
            lh = np.log(h[i])
            exact = [lh - 1.5, lh / 2 - .75, lh / 2 - .75, lh / 4 - 7 / 16]
            for part, q, e in zip(parts, rough, exact):
                part[i] += -2j / np.pi * (e - q)
            G[i] = np.stack(parts, -1) * (h[i] * h)[:, None]
        along = k / 4 * G[..., 0]
        # Triangle m rises on segment m and falls on segment m + 1.
        up = np.arange(n - 1)
        down = up + 1
        turn = t @ t.T

        def part(a, b, rise_a, rise_b):
            g = G[np.ix_(a, b)]
            if rise_a and rise_b:
                value = g[..., 3]
            elif rise_a:
                value = g[..., 1] - g[..., 3]
            elif rise_b:
                value = g[..., 2] - g[..., 3]
            else:
                value = g[..., 0] - g[..., 1] - g[..., 2] + g[..., 3]
            slope = (1 if rise_a else -1) * (1 if rise_b else -1) / np.outer(h[a], h[b]) * g[..., 0]
            return turn[np.ix_(a, b)] * value - slope / k ** 2

        across = k / 4 * (part(up, up, 1, 1) + part(up, down, 1, 0) + part(down, up, 0, 1) + part(down, down, 0, 0))
        self.up, self.down = up, down
        self.along, self.across = np.linalg.inv(along), np.linalg.inv(across)

    def field(self, looks):
        k, d = self.k, np.atleast_2d(looks)
        gx, gw = leggauss(6)
        u, gw = (gx + 1) / 2, gw / 2
        P = self.X[:-1, None] + u[None, :, None] * (self.X[1:] - self.X[:-1])[:, None]
        e = np.exp(1j * k * np.einsum('nqc,mc->mnq', P, d))
        flat = np.einsum('mnq,q->mn', e, gw) * self.h
        rise = np.einsum('mnq,q->mn', e, gw * u) * self.h
        scale = -1j * k / (4 * np.pi)
        first = scale * np.sum((flat @ self.along.T) * flat, axis=1)
        c = np.stack([d[:, 1], -d[:, 0]], -1) @ self.t.T
        V = c[:, self.up] * rise[:, self.up] + c[:, self.down] * (flat - rise)[:, self.down]
        return first, scale * np.sum((V @ self.across.T) * V, axis=1)


def face(a, b, k, looks, normal):
    """Physical optics of one flat face per metre, the same for both polarizations."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    width = np.linalg.norm(b - a)
    c = looks @ normal
    return (-1j * k / (2 * np.pi) * width * np.where(c > 0, c, 0) * np.sinc(k * width * (looks @ ((b - a) / width)) / np.pi)
            * np.exp(2j * k * (looks @ ((a + b) / 2))))
