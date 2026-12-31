"""Small-matrix solver comparisons with a shared, locked discretization.

Construction and scoring of the test matrix are outside the timed interval.
Hierarchical and flat formats include their compression time. These use SVD
as a rank oracle. Memory includes the common dense input.
"""
import argparse
from time import perf_counter

import numpy as np
import scipy.linalg as la
from scipy.sparse.linalg import LinearOperator, gmres
from .metrics import score, report
from .reference import C, matrix, incidence, incident
from orchestration.checks.full_wave import bodies


def generate():
    t = bodies.ball_mesh(.1, 2)
    ghz = 1.
    k = 2*np.pi*1e9*ghz/C
    a = incidence(t)
    # Recursive geometric bisection of edge supports
    p = abs(a.T) @ np.repeat(t.mean(1), 3, axis=0)/2
    def split(indices):
        if len(indices) <= 30:
            return indices
        axis = np.ptp(p[indices], axis=0).argmax()
        sub = indices[np.argsort(p[indices, axis])]
        return np.r_[split(sub[:len(sub)//2]), split(sub[len(sub)//2:])]
    order = split(np.arange(len(p)))
    z = matrix(t, k, order=7)[np.ix_(order, order)]
    r, v, h = bodies.looks_of(np.arange(360.), np.zeros(360))
    b = (a.T @ incident(t, k, np.repeat(r, 2, axis=0),
                        np.stack([v, h], axis=1).reshape(-1, 3)))[order]
    f = -1j*k/(4*np.pi)*np.sum(b*la.solve(z, b), axis=0)
    np.savez('scratch/algebra.npz', z=z, b=b, f=f, k=k, ghz=ghz)


def svd(a, tol):
    u, s, v = la.svd(a, full_matrices=False)
    rank = int((s>tol*s[0]).sum())
    return u[:, :rank]*s[:rank], v[:rank].copy()


def hodlr(a, tol):
    """Direct HODLR via two-child Woodbury recursion."""
    n = len(a)
    if n <= 60:
        lu = la.lu_factor(a)
        return lambda b: la.lu_solve(lu, b), a.size
    m = n//2
    l, lc = hodlr(a[:m, :m], tol)
    r, rc = hodlr(a[m:, m:], tol)
    u, v = svd(a[:m, m:], tol)
    w, y = l(u), r(v.T)
    eye = np.eye(u.shape[1])
    core = la.lu_factor(np.block([[eye, v@y], [u.T@w, eye]]))
    def solve(b):
        x, z = l(b[:m]), r(b[m:])
        h, j = np.split(la.lu_solve(core, np.vstack([v@z, u.T@x])), 2)
        return np.vstack([x-w@h, z-y@j])
    return solve, lc+rc+2*(u.size+v.size)+core[0].size


def blr(a, tol, block=80):
    """Symmetric block elimination with spectral compression of panel solves."""
    diagonal, factors = [], {}
    n = len(a)//block
    part = [slice(i*block, (i+1)*block) for i in range(n)]
    used = 0
    for j in range(n):
        for i in range(j, n):
            z = a[part[i], part[j]].copy()
            for k in range(j):
                u, v = factors[i, k]
                w, y = factors[j, k]
                z -= u @ (v @ la.lu_solve(diagonal[k], y.T)) @ w.T
            if j == i:
                diagonal.append(la.lu_factor(z))
                used += z.size
            else:
                u, v = factors[i, j] = svd(z, tol)
                used += u.size+v.size
    def solve(b):
        x = b.copy()
        for j in range(n):
            x[part[j]] = la.lu_solve(diagonal[j], x[part[j]])
            for i in range(j+1, n):
                u, v = factors[i, j]
                x[part[i]] -= u @ (v @ x[part[j]])
        for j in reversed(range(n)):
            h = np.zeros_like(x[part[j]])
            for i in range(j+1, n):
                u, v = factors[i, j]
                h += v.T @ (u.T @ x[part[i]])
            x[part[j]] -= la.lu_solve(diagonal[j], h)
        return x
    return solve, used


def iterate(z, tol):
    diag = [(slice(i, i+60), la.lu_factor(z[i:i+60, i:i+60])) for i in range(0, len(z), 60)]
    def apply(b):
        return np.concatenate([la.lu_solve(lu, b[s]) for s, lu in diag])
    m = LinearOperator(z.shape, matvec=apply, dtype=z.dtype)
    def solve(b):
        x = []
        for col in b.T:
            y, info = gmres(z, col, M=m, rtol=tol, restart=120, maxiter=8)
            if info:
                raise ValueError(f'GMRES failed {info}')
            x.append(y)
        return np.column_stack(x)
    return solve, z.size+sum(lu[0].size for _, lu in diag)


def test(method, looks, tol):
    with np.load('scratch/algebra.npz') as data:
        z, k, ghz = data['z'], float(data['k']), float(data['ghz'])
        index = np.arange(2*looks)
        b, ref = data['b'][:, index], data['f'][index]
    rank = 2*looks
    start = perf_counter()
    if method == 'blr':
        solve, count = blr(z, tol)
    elif method == 'hodlr':
        solve, count = hodlr(z, tol)
    elif method == 'gmres':
        solve, count = iterate(z, tol)
    elif method == 'sytrf':
        factor, sub = la.get_lapack_funcs(('sytrf', 'sytrs'), (z,))
        lu, piv, info = factor(z)
        if info:
            raise ValueError(info)
        def solve(rhs):
            x, info = sub(lu, piv, rhs)
            if info:
                raise ValueError(info)
            return x
        count = z.size
    elif method in ('single', 'refine'):
        lu = la.lu_factor(z.astype('F'))
        def solve(rhs):
            x = la.lu_solve(lu, rhs.astype('F')).astype(complex)
            if method == 'refine':
                x += la.lu_solve(lu, (rhs-z@x).astype('F'))
            return x
        count = z.size/2
    else:
        lu = la.lu_factor(z)
        def solve(rhs):
            return la.lu_solve(lu, rhs)
        count = z.size
    middle = perf_counter()
    if method == 'svd':
        u, v = svd(b, tol)
        x = solve(u)@v
        rank = v.shape[0]
    elif method == 'fft':
        modes = np.fft.fft(b.reshape(len(z), -1, 2), axis=1)
        ids = np.max(abs(modes), axis=(0, 2)) > tol*np.max(abs(modes))
        rank = int(ids.sum())*2
        modes[:, ~ids] = 0
        modes[:, ids] = solve(modes[:, ids].reshape(len(z), -1)).reshape(len(z), -1, 2)
        x = np.fft.ifft(modes, axis=1).reshape(len(z), -1)
    else:
        x = solve(b)
    f = -1j*k/(4*np.pi)*np.sum(b*x, axis=0)
    end = perf_counter()
    report(method, start, tol=tol, prep_s=middle-start, solve_s=end-middle,
           columns=rank, factor_fraction=count/z.size,
           vs_series=score(f, bodies.ball_field(.1, ghz)), **score(f, ref))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('method', choices=['generate','lu','sytrf','blr','hodlr','gmres','refine','single','svd','fft'])
    p.add_argument('looks', type=int, default=360, nargs='?')
    p.add_argument('tol', type=float, default=1.e-5, nargs='?')
    args = p.parse_args()
    if args.method == 'generate':
        generate()
    else:
        test(**vars(args))
