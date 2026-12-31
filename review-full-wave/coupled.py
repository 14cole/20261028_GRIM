"""A fully coupled, exterior-only 3D trial. Coordinates in wavelengths."""

import ctypes as ct
import resource
from pathlib import Path
from time import perf_counter

import numpy as np
import scipy.linalg as la

from check import angles, db, eta, k
from traces import Z0, az, wave

z = Z0 / eta
path = Path("data/coupled")
ex, ey, ez = np.eye(3)


def norm(v):
    return v / la.norm(v, axis=-1, keepdims=True)


def track(x, e, f, r, kind, m):
    return np.r_[x, e, f, r, kind, m]


def operator(test, sources, far=False, nq=16):
    test = np.ascontiguousarray(test, dtype=float)
    src = np.ascontiguousarray(sources, dtype=float)
    assert (
        test.shape[1] == 9
        and src.shape[1] == 12
        and np.all(src[:, 9] > 0)
        and np.all((src[:, 11] >= 0) & (src[:, 11] <= 32))
    )
    ncol = 2 * int(np.sum(1 + src[:, 11] * (1 + (src[:, 10] < 2).astype(int))))
    xi, wi = np.polynomial.legendre.leggauss(nq)
    xi = (xi + 1) / 2
    wi = wi / 2
    a = np.empty((len(test) * (1 if far else 2), ncol), complex)
    lib = ct.CDLL(str(Path(__file__).with_name("tracks.so").resolve()))
    lib.assemble3.restype = None
    p = lambda a: ct.c_void_p(a.ctypes.data)
    lib.assemble3(
        len(test),
        len(src),
        ncol,
        p(test),
        p(src),
        ct.c_double(z.real),
        ct.c_double(z.imag),
        nq,
        p(xi),
        p(wi),
        p(a),
        int(far),
    )
    return a


def fields(look=az, el=0):
    s, h, v = angles(look, el)
    s = np.repeat(s, 2, axis=0)
    e = np.stack([h, v], axis=1).reshape(-1, 3)
    b = np.cross(-s, e)
    return np.c_[s, e, b]


def rhs(test, illum):
    x, t, p = np.hsplit(test, 3)
    s, e, h = np.hsplit(illum, 3)
    phase = -np.exp(-1j * k * (x @ s.T))
    a = (t @ e.T + z * (p @ h.T)) * phase
    b = (p @ e.T - z * (t @ h.T)) * phase
    return np.stack([a, b], axis=1).reshape(2 * len(test), len(s))


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def solve(test, weight, source, look=az, el=0, tol=1e-10, nq=16, ridge=0):
    start = perf_counter()
    illum = fields(look, el)
    w = np.sqrt(weight.repeat(2))[:, None]
    B = rhs(test, illum) * w
    F = operator(illum, source, True, nq)
    D = operator(test, source, False, nq)
    D *= w
    print("assembled", D.shape, perf_counter() - start, rss(), flush=True)
    scale = np.sqrt(
        np.einsum("ij,ij->j", D.real, D.real) + np.einsum("ij,ij->j", D.imag, D.imag)
    )
    D /= scale
    assert D.shape[0] >= D.shape[1] and scale.min() > 0
    if ridge:
        # Hermitian normal equations with a small penalty on scaled source strengths.
        from scipy.linalg.blas import zherk

        C = zherk(1.0, D.T, trans=0, lower=1).conjugate()
        C.flat[:: len(C) + 1] += ridge**2
        rank = -1
        c = la.cho_factor(C, lower=True, overwrite_a=True, check_finite=False)
        del C
        Y = D.T @ B.conj()
        X = la.cho_solve(c, Y.conj(), check_finite=False)
        del c, Y
    else:
        X, _, rank, _ = la.lstsq(
            D, B, cond=tol, lapack_driver="gelsy", check_finite=False
        )
    X /= scale[:, None]
    out = np.einsum("ij,ji->i", F, X)
    D *= scale
    err = la.norm(D @ X - B, axis=0) / la.norm(B, axis=0)
    stats = (
        *D.shape,
        rank,
        float(err.max()),
        float(abs(X).max()),
        perf_counter() - start,
        rss(),
    )
    print("done", stats, flush=True)
    return out, X, stats


def level(f):
    return db(4 * np.pi * abs(f * wave) ** 2)
