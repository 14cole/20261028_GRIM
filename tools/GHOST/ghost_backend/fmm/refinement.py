"""Solutions for many angles, corrected against the operator until their backward error is small.

The direct inverse is accurate to about 1e-10. ``refined`` corrects each solution with its
residual, and needs no more memory than that. Only columns that contract slowly go to GMRES.
"""
from dataclasses import dataclass, field

import numpy as np
import scipy.linalg as la


@dataclass
class Report:
    products: int = 0                 # operator applications counted per column
    passes: int = 0                   # tree traversals, whatever their width
    iterations: list = field(default_factory=list)
    vectors: int = 0                  # most vectors alive beyond the right-hand sides and solutions
    converged: bool = True
    gmres_columns: int = 0
    residual: object = None


def _norms(x):
    return np.sqrt(np.einsum('ij,ij->j', x.real, x.real)+np.einsum('ij,ij->j', x.imag, x.imag))


def gmres(a, b, precondition, tolerance, steps=200, restart=60):
    """Independent GMRES recurrences whose products share each FMM traversal.

    Columns leave the batch as soon as they converge. The basis is private to each angle, so
    memory is (iterations x angles) long vectors.
    """
    n, m = b.shape
    report = Report(iterations=[0]*m)
    x = np.zeros((n, m), complex)
    scale = np.maximum(_norms(b), 1e-300)
    residual = b.copy()
    active = np.flatnonzero(_norms(residual) > tolerance*scale)
    previous = np.full(m, np.inf)
    count = 0
    while len(active) and count < steps:
        beta = _norms(residual[:, active])
        width, limit = len(active), min(restart, steps-count)
        # Untouched pages of the basis cost no memory; ``vectors`` counts used ones.
        basis = np.empty((width, limit+1, n), complex)
        basis[:, 0] = (residual[:, active]/beta).T
        h = np.zeros((width, limit+1, limit), complex)
        cosine, sine = np.zeros((limit, width)), np.zeros((limit, width), complex)
        g = np.zeros((limit+1, width), complex); g[0] = beta
        used = np.zeros(width, int)
        columns = np.arange(width)
        filled = width
        for j in range(limit):
            w = (a @ precondition(basis[columns, j].T)).T
            report.products += len(columns); report.passes += 1
            for i, c in enumerate(columns):
                v, before = basis[c, :j+1], np.linalg.norm(w[i])
                for _ in range(2):
                    # conj(V) w without copying the basis.
                    coefficient = (v @ w[i].conj()).conj()
                    h[c, :j+1, j] += coefficient
                    w[i] -= coefficient @ v
                    after = np.linalg.norm(w[i])
                    if after > .7*before:
                        break
                    before = after
                h[c, j+1, j] = after
                basis[c, j+1] = w[i]/max(after, 1e-300)
            filled += len(columns)
            column = h[columns, :, j]
            for i in range(j):
                ci, si = cosine[i, columns], sine[i, columns]
                t = ci*column[:, i]+si*column[:, i+1]
                column[:, i+1] = -si.conj()*column[:, i]+ci*column[:, i+1]
                column[:, i] = t
            top, low = column[:, j].copy(), column[:, j+1].real.copy()
            size = np.hypot(abs(top), low)
            size[size == 0] = 1.
            phase = np.where(abs(top) > 0, top/np.maximum(abs(top), 1e-300), 1.)
            cosine[j, columns], sine[j, columns] = abs(top)/size, phase*low/size
            column[:, j], column[:, j+1] = phase*size, 0.
            h[columns, :, j] = column
            g[j+1, columns] = -sine[j, columns].conj()*g[j, columns]
            g[j, columns] = cosine[j, columns]*g[j, columns]
            used[columns] = j+1
            for c in columns:
                report.iterations[active[c]] += 1
            columns = columns[abs(g[j+1, columns]) > .5*tolerance*scale[active[columns]]]
            if not len(columns):
                break
        count += j+1
        report.vectors = max(report.vectors, filled)
        update = np.empty((n, width), complex)
        for c in range(width):
            k = used[c]
            update[:, c] = la.solve_triangular(h[c, :k, :k], g[:k, c], check_finite=False) @ basis[c, :k]
        del basis
        x[:, active] += precondition(update)
        residual[:, active] = b[:, active]-a @ x[:, active]
        report.products += width; report.passes += 1
        now = _norms(residual)/scale
        stalled = now > .5*previous
        previous = now
        active = np.flatnonzero((now > tolerance) & ~stalled)
    report.converged = bool(np.all(_norms(residual) <= 1.01*tolerance*scale))
    return x, report


def refined(a, b, precondition, tolerance, measure, adjoint=False, floor=0., steps=12):
    """Solutions of A x = b, or of its adjoint, whose errors by ``measure(x, residual, columns)`` stay below ``tolerance``.

    With a good approximate inverse this needs no Krylov basis at all: memory is B, X and one
    residual however many steps are taken. ``report.residual`` is B - A X of the returned
    solution, so callers need no extra product. A column that stops improving below ``floor``
    has reached rounding level and is accepted.
    """
    product = a.adjoint if adjoint else a.__matmul__
    inverse = precondition.adjoint if adjoint else precondition
    m = b.shape[1]
    report = Report(iterations=[1]*m, vectors=m)
    x = inverse(b)
    residual = product(x)
    np.subtract(b, residual, out=residual)
    report.products += m; report.passes += 1
    error = measure(x, residual, np.arange(m))
    active, slow = np.flatnonzero(~(error <= tolerance)), []
    error = error[active]
    for _ in range(steps):
        if not len(active):
            break
        every = slice(None) if len(active) == m else active     # a slice needs no copies
        trial = inverse(residual[:, every])
        trial += x[:, every]
        now = product(trial)
        np.subtract(b[:, every], now, out=now)
        report.products += len(active); report.passes += 1
        size = measure(trial, now, active)
        better = size < error
        if better.all() and len(active) == m:
            x, residual = trial, now
        else:
            x[:, active[better]] = trial[:, better]
            residual[:, active[better]] = now[:, better]
        for c in active:
            report.iterations[c] += 1
        done = better & (size <= tolerance)
        stuck = ~done & ~(size < .3*error)
        rounded = stuck & (np.minimum(size, error) <= floor)
        done, stuck = done | rounded, stuck & ~rounded
        slow += list(active[stuck])
        keep = ~done & ~stuck
        active, error = active[keep], size[keep]
        del trial, now
    slow = np.array(sorted(slow+list(active)), int)
    if len(slow):
        if adjoint:
            raise np.linalg.LinAlgError('The adjoint refinement did not contract.')
        # GMRES sees relative 2-norm targets equivalent to the caller's measure.
        size = measure(x[:, slow], residual[:, slow], slow)
        target = float(np.min(.3*tolerance/np.maximum(size, 1e-300)))
        delta, one = gmres(a, residual[:, slow], precondition, max(min(target, .1), 1e-13))
        x[:, slow] += delta
        residual[:, slow] = b[:, slow]-a @ x[:, slow]
        report.products += one.products+len(slow); report.passes += one.passes+1
        for c, i in zip(slow, one.iterations):
            report.iterations[c] += i
        report.vectors += one.vectors
        report.converged = bool(np.all(measure(x[:, slow], residual[:, slow], slow) <= tolerance))
        report.gmres_columns = len(slow)
    report.residual = residual
    return x, report
