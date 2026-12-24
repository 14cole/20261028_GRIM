"""Ways to solve many incident angles with an operator that only multiplies.

Every routine solves ``A X = B`` with right preconditioning, stops each column
on its true relative residual, and reports what an angular sweep pays for:
operator columns, iterations, and the largest set of long vectors kept alive.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import numpy as np
import scipy.linalg as la

from ghost_backend.execution.options import single_thread_blas


@dataclass
class Report:
    products: int = 0                 # operator applications counted per column
    passes: int = 0                   # tree traversals, whatever their width
    iterations: list = field(default_factory=list)
    vectors: int = 0                  # peak n-vectors alive beyond B and X
    converged: bool = True
    gmres_columns: int = 0
    residual: object = None

    def merge(self, other, concurrent=False):
        self.products += other.products
        self.passes += other.passes
        self.iterations += other.iterations
        self.vectors = self.vectors+other.vectors if concurrent else max(self.vectors, other.vectors)
        self.converged &= other.converged
        self.gmres_columns += other.gmres_columns

    def summary(self):
        it = self.iterations or [0]
        return dict(products=self.products, passes=self.passes, iterations_median=float(np.median(it)),
                    iterations_max=int(max(it)), krylov_vectors=int(self.vectors), converged=bool(self.converged))


def identity(x):
    return x


def _norms(x):
    return np.sqrt(np.einsum('ij,ij->j', x.real, x.real)+np.einsum('ij,ij->j', x.imag, x.imag))


def lockstep_gmres(a, b, precondition=identity, tolerance=1e-10, steps=200, restart=60, flexible=None):
    """Independent GMRES recurrences whose products share each FMM traversal.

    Columns leave the batch as soon as they converge. The basis is private to
    each angle, so memory is (iterations x angles) long vectors. Each angle's
    basis is contiguous, which keeps orthogonalization at BLAS-2 speed.
    """
    n, m = b.shape
    # A single-precision preconditioner is not exactly linear: keep its images.
    flexible = getattr(precondition, 'dtype', None) == np.complex64 if flexible is None else flexible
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
        # Untouched pages of these arrays cost no memory; ``vectors`` counts used ones.
        basis = np.empty((width, limit+1, n), complex)
        images = np.empty((width, limit, n), complex) if flexible else None
        basis[:, 0] = (residual[:, active]/beta).T
        h = np.zeros((width, limit+1, limit), complex)
        cosine, sine = np.zeros((limit, width)), np.zeros((limit, width), complex)
        g = np.zeros((limit+1, width), complex); g[0] = beta
        used = np.zeros(width, int)
        columns = np.arange(width)
        filled = width
        for j in range(limit):
            z = precondition(basis[columns, j].T)
            w = (a @ z).T
            report.products += len(columns); report.passes += 1
            if flexible:
                images[columns, j] = z.T
                filled += len(columns)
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
            y = la.solve_triangular(h[c, :k, :k], g[:k, c], check_finite=False)
            update[:, c] = y @ (images if flexible else basis)[c, :k]
        del basis, images
        x[:, active] += update if flexible else precondition(update)
        residual[:, active] = b[:, active]-a @ x[:, active]
        report.products += width; report.passes += 1
        now = _norms(residual)/scale
        stalled = now > .5*previous
        previous = now
        active = np.flatnonzero((now > tolerance) & ~stalled)
    report.converged = bool(np.all(_norms(residual) <= 1.01*tolerance*scale))
    return x, report


def refined(a, b, precondition, tolerance=1e-10, steps=12, measure=None, adjoint=False, floor=None, **options):
    """Fixed-point refinement; only columns that contract slowly use GMRES.

    With a good approximate inverse this needs no Krylov basis at all: memory
    is B, X and one residual however many steps are taken. ``report.residual``
    is B - A X of the returned solution, so callers need no extra product.
    A column that stops improving below ``floor`` has reached rounding level
    and is accepted.
    """
    product = a.adjoint if adjoint else a.__matmul__
    inverse = precondition.adjoint if adjoint else precondition
    scale = np.maximum(_norms(b), 1e-300)
    measure = measure or (lambda x, r, ids: _norms(r)/scale[ids])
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
        if floor is not None:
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
        delta, one = lockstep_gmres(a, residual[:, slow], precondition, max(min(target, .1), 1e-13), **options)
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


def block_gmres(a, b, precondition=identity, tolerance=1e-10, steps=60):
    """All columns share one block Krylov space (no restart).

    Assumes the columns are independent enough for a QR start; angular sweeps
    guarantee that by passing an orthonormal basis of the incident fields.
    """
    n, m = b.shape
    report = Report()
    scale = np.maximum(_norms(b), 1e-300)
    q, r = la.qr(b, mode='economic', check_finite=False)
    basis, blocks = [q], []
    x = None
    for j in range(steps):
        w = a @ precondition(basis[j])
        report.products += m; report.passes += 1
        column = [np.zeros((m, m), complex) for _ in basis]
        for _ in range(2):
            for i, v in enumerate(basis):
                c = v.conj().T @ w
                column[i] += c
                w -= v @ c
        q, low = la.qr(w, mode='economic', overwrite_a=True, check_finite=False)
        column.append(low); blocks.append(column); basis.append(q)
        size = (j+1)*m
        h = np.zeros((size+m, size), complex)
        for c, col in enumerate(blocks):
            for i, value in enumerate(col):
                h[i*m:(i+1)*m, c*m:(c+1)*m] = value
        rhs = np.zeros((size+m, m), complex); rhs[:m] = r
        y, *_ = la.lstsq(h, rhs, lapack_driver='gelsy', check_finite=False)
        error = np.linalg.norm(rhs-h @ y, axis=0)/scale
        if error.max() <= .5*tolerance or j == steps-1:
            break
    report.vectors = len(basis)*m
    update = sum(basis[i] @ y[i*m:(i+1)*m] for i in range(j+1))
    x = precondition(update)
    residual = _norms(b-a @ x)/scale
    report.products += m; report.passes += 1
    report.iterations = [j+1]*m
    report.converged = bool(residual.max() <= 1.01*max(tolerance, 0.))
    return x, report


def lockstep_bicgstab(a, b, precondition=identity, tolerance=1e-10, steps=400):
    """Short-recurrence alternative: eight long vectors per angle, however many steps."""
    n, m = b.shape
    report = Report(iterations=[0]*m, vectors=8*m)
    x = np.zeros((n, m), complex)
    r = b.copy(); shadow = r.copy()
    rho = alpha = omega = np.ones(m, complex)
    v = np.zeros((n, m), complex); p = np.zeros((n, m), complex)
    scale = np.maximum(_norms(b), 1e-300)
    active = np.arange(m)
    dot = lambda s, t: np.einsum('ij,ij->j', s.conj(), t)
    safe = lambda z: np.where(abs(z) > 1e-290, z, 1e-290)
    rr, sh, vv, pp, xx = r, shadow, v, p, x
    for step in range(steps):
        new = dot(sh, rr)
        beta = new/safe(rho)*alpha/safe(omega)
        pp = rr+beta*(pp-omega*vv)
        ph = precondition(pp)
        vv = a @ ph
        alpha = new/safe(dot(sh, vv))
        s = rr-alpha*vv
        sp = precondition(s)
        t = a @ sp
        omega = dot(t, s)/safe(dot(t, t))
        xx = xx+alpha*ph+omega*sp
        rr = s-omega*t
        rho = new
        report.products += 2*len(active); report.passes += 2
        for c in active:
            report.iterations[c] += 2
        size = _norms(rr)/scale[active]
        done = ~(size > .5*tolerance)
        if np.any(done):
            x[:, active[done]] = xx[:, done]
            keep = ~done
            active = active[keep]
            rr, sh, vv, pp, xx = (z[:, keep] for z in (rr, sh, vv, pp, xx))
            rho, alpha, omega = rho[keep], alpha[keep], omega[keep]
            if not len(active):
                break
    if len(active):
        x[:, active] = xx
    residual = _norms(b-a @ x)/scale
    report.products += m; report.passes += 1
    report.converged = bool(np.nanmax(residual) <= 1.01*tolerance and np.all(np.isfinite(residual)))
    return x, report


# -- angular sweeps -------------------------------------------------------------

def one_at_a_time(a, b, precondition=identity, tolerance=1e-10, **options):
    report, x = Report(), np.empty_like(b)
    for c in range(b.shape[1]):
        x[:, c:c+1], one = lockstep_gmres(a, b[:, c:c+1], precondition, tolerance, **options)
        report.merge(one)
    return x, report


def one_per_thread(a, b, precondition=identity, tolerance=1e-10, threads=4, **options):
    """Embarrassingly parallel angles: private vectors, shared read-only operator."""
    report, x = Report(), np.empty_like(b)
    a @ b[:, :1]        # build shared product tables before the threads race for them

    def work(c):
        x[:, c:c+1], one = lockstep_gmres(a, b[:, c:c+1], precondition, tolerance, **options)
        return one
    # Changing the BLAS thread count while another angle is inside BLAS is unsafe.
    with single_thread_blas(), ThreadPoolExecutor(threads) as pool:
        for one in pool.map(work, range(b.shape[1])):
            report.merge(one)
    report.vectors *= threads
    return x, report


def in_batches(method, a, b, precondition=identity, tolerance=1e-10, width=64, **options):
    report, x = Report(), np.empty_like(b)
    for start in range(0, b.shape[1], width):
        part = slice(start, start+width)
        x[:, part], one = method(a, b[:, part], precondition, tolerance, **options)
        report.merge(one)
    return x, report


def bisection_order(count):
    """Coarse-to-fine angles, so early solutions already span the whole sweep."""
    order, seen, step = [], np.zeros(count, bool), 1
    while step < count:
        step *= 2
    while step >= 1:
        for i in range(0, count, step):
            if not seen[i]:
                seen[i] = True; order.append(i)
        step //= 2
    return np.array(order)


def recycled(a, b, precondition=identity, tolerance=1e-10, width=32, capacity=None, **options):
    """Batches in coarse-to-fine angle order, each started from all earlier solutions.

    Keeps U and C = A U (C orthonormal): once U spans the angular dependence,
    the remaining angles need no products beyond their residual check.
    """
    n, m = b.shape
    report, x = Report(), np.empty_like(b)
    u, c = np.empty((n, 0), complex), np.empty((n, 0), complex)
    order = bisection_order(m)
    scale = np.maximum(_norms(b), 1e-300)
    for start in range(0, m, width):
        ids = order[start:start+width]
        guess = np.zeros((n, len(ids)), complex)
        rest = b[:, ids]
        if u.shape[1]:
            for _ in range(2):
                y = c.conj().T @ rest
                guess += u @ y
                rest = rest-c @ y
        todo = np.flatnonzero(_norms(rest) > .5*tolerance*scale[ids])
        if len(todo):
            # The correction needs only the accuracy the projection left open.
            target = rest[:, todo]
            size = _norms(target)
            relative = max(1e-14, float(np.min(.5*tolerance*scale[ids][todo]/size)))
            delta, one = lockstep_gmres(a, target, precondition, relative, **options)
            image = a @ delta
            one.products += len(todo); one.passes += 1
            report.merge(one)
            guess[:, todo] += delta
            if capacity is None or u.shape[1] < capacity:
                new = image-c @ (c.conj().T @ image)
                shift = c.conj().T @ image
                q, r, piv = la.qr(new/size, mode='economic', pivoting=True, check_finite=False)
                keep = int(np.count_nonzero(abs(np.diag(r)) > 1e-10))
                solve = la.solve_triangular(r[:keep, :keep], np.eye(keep), check_finite=False)
                source = ((delta-u @ shift)/size)[:, piv[:keep]] @ solve
                u, c = np.column_stack((u, source)), np.column_stack((c, q[:, :keep]))
        else:
            report.iterations += [0]*len(ids)
        x[:, ids] = guess
    report.vectors += 2*u.shape[1]
    residual = np.concatenate([_norms(b[:, s:s+128]-a @ x[:, s:s+128]) for s in range(0, m, 128)])/scale
    report.products += m; report.passes += (m+127)//128
    report.converged = bool(residual.max() <= 1.5*tolerance)
    return x, report


def angular_basis(b, tolerance=1e-12):
    """b = q @ c with orthonormal q: the incident fields' numerical rank."""
    scale = np.maximum(np.max(abs(b), axis=1), 1e-300)
    q, r, piv = la.qr(b/scale[:, None], mode='economic', pivoting=True, check_finite=False)
    tail = np.sqrt(np.cumsum((abs(r)**2).sum(1)[::-1])[::-1])
    rank = max(1, int(np.count_nonzero(tail > tolerance*tail[0])))
    c = np.empty((rank, b.shape[1]), complex)
    c[:, piv] = r[:rank]
    # Equal weight for every angle: the basis columns are scaled combinations.
    return q[:, :rank]*scale[:, None], c


def reduced(method, a, b, precondition=identity, tolerance=1e-10, basis_tolerance=None, **options):
    """Solve only the independent incident fields, then combine every angle."""
    q, c = angular_basis(b, tolerance*1e-2 if basis_tolerance is None else basis_tolerance)
    x, report = method(a, q, precondition, tolerance, **options)
    return x @ c, report, q.shape[1]
