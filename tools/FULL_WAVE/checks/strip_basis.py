"""Candidates for compression of individual physical strips.

Every acceptance checks the full rectangle in its original precision.
The proxy chooses a range. Its eigenvalues or its own residual alone
never declare an approximation accurate.
"""
from functools import partial
from time import perf_counter

import numpy as np
from scipy.linalg import blas, eigh, qr

from fullwave.interpolation import _sample, interpolate
from fullwave.lowrank import approximate, block_norm, project
from fullwave.topology import check

METHODS = ('current', 'id', 'gram', 'sample', 'hash', 'finish', 'wide')


def leading(b, tol, limit, cancel):
    """Best left range on a short training matrix. Form the smaller metric."""
    h, w = b.shape
    k = min(h, w)
    g = np.zeros((k, k), complex, order='F')
    if w >= h:
        for j in range(0, w, 2048):
            check(cancel)
            v = np.asfortranarray(b[:, j:j+2048], dtype=complex)
            g = blas.zherk(1., v, lower=1, beta=1., c=g, overwrite_c=True)
            del v
    else:
        check(cancel)
        x = np.asfortranarray(b, dtype=complex)
        g = blas.zherk(1., x, trans=2, lower=1, c=g, overwrite_c=True)
    check(cancel)
    values, modes = eigh(g, overwrite_a=True, check_finite=False, driver='evd')
    if not values[-1] > 0.:
        return None
    check(cancel)
    tail = np.cumsum(np.maximum(values, 0.))
    drop = int(np.searchsorted(tail, tol**2*tail[-1]))
    rank = k-drop
    if rank > limit or not rank:
        return None
    if w >= h:
        q = modes[:, drop:]
    else:
        q = blas.zgemm(1., x, modes[:, drop:])
        q = qr(q, mode='economic', overwrite_a=True, check_finite=False)[0]
    return np.asfortranarray(q[:, ::-1], dtype=b.dtype)


def hashed(b, tol, limit, cancel):
    """Build a short left range with the same blocked finder as the full solve."""
    ans = approximate(b, tol, limit, cancel, batch=64)
    if ans is None:
        return None
    q = np.asfortranarray(ans[0])
    return qr(q, mode='economic', overwrite_a=True, check_finite=False)[0]


def proxy(a, tol, limit, cancel, rec, name):
    t = perf_counter()
    m, n = a.shape
    if name == 'gram':
        q = leading(a, tol*.91, limit, cancel)
        width = n
    else:
        width = min(n, 768, max(96, m*5//8))
        if name == 'wide':
            width = min(n, 1280, max(128, m))
        sketch = _sample(a, width).T if width < n else a
        cap = min(limit, 3*width//4)
        if name == 'hash':
            q = hashed(sketch, tol*.65, cap, cancel)
        else:
            q = leading(sketch, tol*.62, cap, cancel)
        del sketch
    rec.update(training_s=perf_counter()-t, width=width)
    if q is None:
        rec.update(status='range')
        return None
    rec['initial'] = q.shape[1]
    start = perf_counter()
    work = np.array(a, order='F', copy=True)
    original = block_norm(work)
    v, remainder = project(work, q, cancel)
    error = remainder/max(original, 1.e-150)
    rec.update(initial_error=error, project_s=perf_counter()-start)
    if error <= tol:
        rec.update(status='direct')
        return q, v, float(error)
    if name == 'finish' and len(v)+16 < limit and np.isfinite(error):
        start = perf_counter()
        extra = approximate(work, tol/error*.94, limit-len(v), cancel, batch=32, consume=True)
        rec.update(augment_s=perf_counter()-start)
        if extra is not None:
            u2, v2, res = extra
            rec.update(status='extended')
            return np.hstack([q, u2]), np.vstack([v, v2]), float(res*error)
    rec.update(status='residual')
    return None


def row_id(data, tol, limit, cancel, rec):
    tic = perf_counter()
    result = interpolate(data, tol, limit, cancel)
    rec.update(id_s=perf_counter()-tic, status='direct' if result is not None else 'decline')
    return result


def method(name):
    if name == 'id':
        return row_id
    if name not in METHODS[2:]:
        raise ValueError('Unknown strip compression method')
    return partial(proxy, name=name)
