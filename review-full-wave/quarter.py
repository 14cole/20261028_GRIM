"""Reflection reduction for the three PEC comparison geometries."""

from shapes import *
from scipy.sparse import coo_matrix


def groups(g):
    n = len(g.t) // 4
    idx = g.idx[:n]
    nr = idx.max() + 1
    assert set(idx.ravel()) == set(range(nr))
    # Mirror reverses triangle orientation. Recover the RWG sign from the support triangle.
    for a, b in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
        rows = []
        cols = []
        data = []
        for j, parity in enumerate([1, a, b, a * b]):
            s = slice(n * j, n * (j + 1))
            step = -1 if j in (1, 2) else 1
            other = g.idx[s, ::step]
            ratio = np.sign(g.sc[:n] * g.sc[s, ::step])
            rows.extend(other.ravel())
            cols.extend(idx.ravel())
            data.extend((parity * ratio).ravel())
        P = coo_matrix((data, (rows, cols)), shape=(g.n, nr)).tocsc()
        P.eliminate_zeros()
        P.data = np.sign(P.data)
        keep = np.where(np.diff(P.indptr))[0]
        assert np.all(P[keep, keep] == 1)
        yield keep, P[:, keep]


def matrix(g, nr, alpha):
    lib = ct.CDLL(str(Path(__file__).with_name("kernel.so").resolve()))
    lib.partial.restype = None
    p = lambda a: ct.c_void_p(a.ctypes.data)
    A = np.zeros((nr, g.n), complex)
    lib.partial(len(g.t), p(g.t), p(g.idx), p(g.sc), g.n, nr, p(A), ct.c_double(alpha))
    for m in range(3):
        w = g.idx[:, m] < nr
        for j in range(3):
            np.add.at(A, (g.idx[w, m], g.idx[w, j]), alpha * 0.5 * g.mass[w, m, j])
    return A


def field(g, alpha=0.05, single=False):
    nr = g.idx[: len(g.t) // 4].max() + 1
    A = matrix(g, int(nr), alpha)
    amp = 0
    size = 0
    for keep, P in groups(g):
        size += len(keep)
        C = P.T @ g.B
        rhs = ((1 - alpha) * C + alpha * (P.T @ g.F)) / np.diff(P.indptr)[:, None]
        # Form each parity block without duplicating the unreduced matrix.
        D = np.empty((len(keep), len(keep)), complex)
        for lo in range(0, len(keep), 96):
            j = slice(lo, lo + 96)
            D[j] = (P.T @ A[keep[j]].T).T
        amp += np.einsum("ij,ij->j", C, solve(D, rhs, single))
    assert size == g.n
    return pi * abs(amp) ** 2


if __name__ == "__main__":
    g = Mesh(build("canards", 0.75, 0.3)).incident([0, 26, 54, 91, 167], 10)
    a = field(g)
    M = matrix(g, g.n, 0.05)
    b = g.field(solve(M, 0.95 * g.B + 0.05 * g.F))
    print("max absolute RCS difference", np.max(abs(a - b)))
    assert np.allclose(a, b, rtol=1e-7)
