"""Standalone checks. All distances in wavelengths, except final cross section."""

import ctypes as ct
import numpy as np
import scipy.linalg as la
from scipy.spatial import ConvexHull
from scipy.special import spherical_jn as jn, spherical_yn as yn
from pathlib import Path
from time import perf_counter

pi = np.pi
k = 2 * pi
eta = 376.730313668
c0 = 299792458.0


def mie(r, z=0, nmax=36):
    x = k * r
    n = np.arange(1, nmax + 1)

    def radial(f):
        return f(n, x), f(n, x, True) + f(n, x) / x

    j, d = radial(jn)
    y, b = radial(yn)
    h, p = j + 1j * y, d + 1j * b
    te = (j - 1j * z * d) / (h - 1j * z * p)
    tm = (d + 1j * z * j) / (p + 1j * z * h)
    return abs(np.sum((-1.0) ** n * (2 * n + 1) * (te - tm))) ** 2 / (4 * pi)


def orient(t):
    t = t.copy()
    flip = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])) < 0
    t[flip] = t[flip, ::-1]
    return t


def sphere(r, m):
    # Geodesic sphere based on a subdivided icosahedron
    a = (1 + np.sqrt(5)) / 2
    v = np.array(
        [np.roll([0, s, t * a], i) for s in (-1, 1) for t in (-1, 1) for i in range(3)]
    )
    faces = v[ConvexHull(v).simplices]
    xy = np.array([(i, j) for i in range(m + 1) for j in range(m + 1 - i)])
    p = (
        faces[:, 0, None]
        + xy[:, 0, None] / m * (faces[:, 1, None] - faces[:, 0, None])
        + xy[:, 1, None] / m * (faces[:, 2, None] - faces[:, 0, None])
    )
    p = np.unique(np.round(p.reshape(-1, 3), 12), axis=0)
    p *= r / np.linalg.norm(p, axis=1)[:, None]
    return orient(p[ConvexHull(p).simplices])


def angles(az, el=0):
    a, b = np.broadcast_arrays(np.radians(az), np.radians(el))
    s = np.array([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)]).T
    h = np.array([-np.sin(a), np.cos(a), 0 * a]).T
    return s, h, np.cross(s, h)


def rule(t):
    w = [0.225]
    b = [[1 / 3] * 3]
    for x, y in [
        (0.059715871789770, 0.132394152788506),
        (0.797426985353087, 0.125939180544827),
    ]:
        for i in range(3):
            b.append(np.roll([x, (1 - x) / 2, (1 - x) / 2], i))
            w.append(y)
    return np.einsum("qa,tai->tqi", b, t), np.array(w)


class Mesh:
    def __init__(self, t):
        self.t = t = np.ascontiguousarray(t, float)
        v, ind = np.unique(t.round(11).reshape(-1, 3), axis=0, return_inverse=True)
        u = ind.reshape(-1, 3)
        l, r = np.roll(u, 1, axis=1), np.roll(u, 2, axis=1)
        edges, first, inv, cnt = np.unique(
            np.sort(np.stack([l, r], axis=2).reshape(-1, 2)),
            axis=0,
            return_index=True,
            return_inverse=True,
            return_counts=True,
        )
        assert np.all(cnt == 2)
        idx = np.argsort(first).argsort()[inv.ravel()].reshape(-1, 3)
        self.idx = idx.astype(np.int32)
        self.n = len(edges)
        self.v = v
        self.edges = edges[np.argsort(first)]
        self.L = np.linalg.norm(v[l] - v[r], axis=2)
        normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        self.area = np.linalg.norm(normal, axis=1) / 2
        self.normal = normal / (2 * self.area[:, None])
        self.sc = self.L * np.sign(l - r) / (2 * self.area[:, None])
        assert np.allclose(
            np.bincount(idx.ravel(), weights=(self.sc * self.area[:, None]).ravel()), 0
        )
        self.x, self.w = rule(t)
        self.f = (self.x[:, :, None] - t[:, None]) * self.sc[:, None, :, None]
        self.mass = self.area[:, None, None] * np.einsum(
            "tqai,tqbi,q->tab", self.f, self.f, self.w
        )
        self.gram = None

    def weighted(self, val):
        mat = np.zeros((self.n, self.n), val.dtype)
        np.add.at(
            mat,
            (self.idx[:, :, None], self.idx[:, None]),
            self.mass * val[:, None, None],
        )
        return mat

    def operators(self, acc=0):
        lib = ct.CDLL(str(Path(__file__).with_name("kernel.so").resolve()))
        p = lambda a: ct.c_void_p(a.ctypes.data)
        lib.assemble.restype = None
        self.T, self.K, self.H = out = [
            np.zeros((self.n, self.n), complex) for _ in range(3)
        ]
        lib.assemble(
            len(self.t), p(self.t), p(self.idx), p(self.sc), self.n, acc, *map(p, out)
        )
        self.gram = self.weighted(np.ones(len(self.t)))
        self.H += 0.5 * self.gram
        # Average reciprocal element pairs to reduce integration noise.
        for a in (self.T, self.K):
            a[:] = (a + a.T) / 2
        return self

    def incident(self, az, el=0, R=None):
        s, h, v = angles(az, el)
        if R is not None:
            s, h, v = s @ R, h @ R, v @ R
        self.s = s = np.repeat(s, 2, axis=0)
        self.e = e = np.stack([h, v], axis=1).reshape(-1, 3)
        self.b = b = np.cross(-s, e)
        self.B, self.D, self.F = out = [
            np.zeros((self.n, len(s)), complex) for _ in range(3)
        ]
        for lo in range(0, len(s), 48):
            j = slice(lo, lo + 48)
            phase = (
                np.exp(-1j * k * (self.x @ s[j].T))
                * self.w[None, :, None]
                * self.area[:, None, None]
            )
            for a, f, pol in zip(
                out,
                [self.f, self.f, np.cross(self.f, self.normal[:, None, None])],
                [e, b, b],
            ):
                y = np.einsum("tqai,tql,li->tal", f, phase, pol[j], optimize=True)
                np.add.at(a[:, j], self.idx, y)
        return self

    def system(self, z=None, alpha=0):
        if z is None:
            return (1 - alpha) * self.T + alpha * self.H, (
                1 - alpha
            ) * self.B + alpha * self.F
        z = np.broadcast_to(np.asarray(z, complex), (len(self.t),))
        m = np.bincount(self.idx.ravel(), weights=np.repeat(z != 0, 3)) == 2
        iz = np.divide(1, z, out=np.zeros_like(z), where=z != 0)
        A = self.T + 0.5 * self.weighted(z)
        D = self.T + 0.5 * self.weighted(iz)
        return np.block([[A, self.K[:, m]], [-self.K[m], D[m][:, m]]]), np.vstack(
            [self.B, self.D[m]]
        )

    def field(self, x, z=None):
        y = np.sum(self.B * x[: self.n], axis=0)
        if z is not None:
            m = (
                np.bincount(
                    self.idx.ravel(),
                    weights=np.repeat(np.broadcast_to(z, (len(self.t),)) != 0, 3),
                )
                == 2
            )
            y -= np.sum(self.D[m] * x[self.n :], axis=0)
        return 4 * pi * abs(y * 0.5) ** 2

    def solve(self, z=None, alpha=0, single=False):
        A, B = self.system(z, alpha)
        x = solve(A, B, single)
        return self.field(x, z)


def solve(A, B, single=False):
    tp = np.complex64 if single else complex
    lu = la.lu_factor(np.asfortranarray(A, tp), overwrite_a=True, check_finite=False)
    return la.lu_solve(
        lu, np.asfortranarray(B, tp), overwrite_b=False, check_finite=False
    )


def db(sig):
    return 10 * np.log10(sig)


if __name__ == "__main__":
    for m in (2, 3, 4, 5, 6):
        t0 = perf_counter()
        r = 0.44
        g = Mesh(sphere(r, m)).operators().incident([0, 15, 30])
        print(g.n, g.L.max(), perf_counter() - t0)
        for z in (None, 0.2, 0.5j, 2 + 1j):
            print(z, db(mie(r, z or 0)), db(g.solve(z)))
        print("MFIE", db(g.solve(alpha=1)))
