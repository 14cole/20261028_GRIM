"""Independent RWG comparator. Reflection signs differ for J and M."""

import ctypes as ct
from pathlib import Path
from time import perf_counter

import numpy as np

from check import Mesh, solve
from coupled import az, level, path, rss, z
from quarter import groups
from shapes import build


def project(A, rows, P):
    a = np.empty((len(rows), P.shape[1]), complex)
    for i in range(0, len(rows), 96):
        j = slice(i, i + 96)
        a[j] = (P.T @ A[rows[j]].T).T
    return a


def block(g):
    nr = int(g.idx[: len(g.t) // 4].max() + 1)
    T, K, H = [np.zeros((nr, g.n), complex) for _ in range(3)]
    lib = ct.CDLL(str(Path(__file__).with_name("paired.so").resolve()))
    p = lambda a: ct.c_void_p(a.ctypes.data)
    lib.paired.restype = None
    lib.paired(len(g.t), p(g.t), p(g.idx), p(g.sc), g.n, nr, p(T), p(K), p(H))
    del H
    gram = np.zeros((nr, g.n))
    for i in range(3):
        yes = g.idx[:, i] < nr
        for j in range(3):
            np.add.at(gram, (g.idx[yes, i], g.idx[yes, j]), g.mass[yes, i, j])
    parity = list(groups(g))
    amp = 0
    for (e, P), (m, Q) in zip(parity, parity[::-1]):
        ne = len(e)
        A = np.empty((ne + len(m), ne + len(m)), complex, order="F")
        A[:ne, :ne] = project(T, e, P) + 0.5 * z * project(gram, e, P)
        A[ne:, ne:] = project(T, m, Q) + (0.5 / z) * project(gram, m, Q)
        A[:ne, ne:] = project(K, e, Q)
        A[ne:, :ne] = -project(K, m, P)
        b = P.T @ g.B
        d = Q.T @ g.D
        X = solve(
            A,
            np.vstack([b / np.diff(P.indptr)[:, None], d / np.diff(Q.indptr)[:, None]]),
        )
        amp += np.sum(b * X[:ne], axis=0) - np.sum(d * X[ne:], axis=0)
        del A, X
    return 0.5j * amp


def case(step, check=False):
    t0 = perf_counter()
    t = build("rocket", 1.5, step)
    a = np.radians(12)
    R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    g = Mesh(t).incident(az if not check else [0, 13, 45, 90, 124, 180], 0, R)
    del g.F
    amp = block(g)
    print(step, len(t), g.L.max(), perf_counter() - t0, rss(), flush=True)
    if check:
        # Same quadrature as the reflected solve, including no transpose averaging.
        lib = ct.CDLL(str(Path(__file__).with_name("paired.so").resolve()))
        lib.paired.restype = None
        p = lambda a: ct.c_void_p(a.ctypes.data)
        g.T, g.K, g.H = [np.zeros((g.n, g.n), complex) for _ in range(3)]
        lib.paired(
            len(g.t), p(g.t), p(g.idx), p(g.sc), g.n, g.n, p(g.T), p(g.K), p(g.H)
        )
        A, B = g.system(z)
        X = solve(A, B)
        direct = 0.5j * np.sum(g.B * X[: g.n] - g.D * X[g.n :], axis=0)
        error = np.max(abs(amp - direct))
        print("full comparison maximum amplitude difference", error, flush=True)
        assert error < 1.0e-7
        np.savetxt(
            path / "rwg_check.txt",
            np.c_[level(amp), level(direct), abs(amp - direct)],
            header="Two reflections dBsm, full RWG dBsm, absolute complex difference in wavelengths",
        )
        return
    np.savetxt(path / f"rwg{step}.txt", level(amp))


if __name__ == "__main__":
    import sys

    for step in sys.argv[1:]:
        case(float(step), float(step) > 0.31)
