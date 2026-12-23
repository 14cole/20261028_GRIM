"""Optional fused construction kernels. None asks for the reference path."""
import ctypes as ct
from functools import lru_cache

import numpy as np
from . import near


@lru_cache(None)
def _bind(name, signature):
    fn = getattr(near._dll(), name, None)
    if fn is not None:
        fn.argtypes = [{'i': ct.c_int, 'd': ct.c_double, 'p': ct.c_void_p}[s] for s in signature]
        fn.restype = ct.c_int
    return fn


def _valid(array, shape, dtype=float):
    return (array.shape == shape and array.dtype == np.dtype(dtype)
            and array.flags.c_contiguous and array.flags.aligned)


def shared(k, obs, shared_ends, t, w, do, ds, normal, scale):
    if not near.ENABLED:
        return None
    fn = _bind('ghost_poly_shared', 'iiddiiippppppp')
    n, order = len(scale), len(t)
    if not (fn and 0 < n <= 65536 and 2 <= order <= 64 and
            _valid(t, (order,)) and _valid(w, (order,)) and _valid(scale, (n,)) and
            all(_valid(v, (n, 2)) for v in (do, ds, normal))):
        return None
    out = np.empty((n, 2, 4, 4), complex)
    status = fn(n, order, k.real, k.imag, int(obs), not shared_ends[0], not shared_ends[1],
                *(v.ctypes.data for v in (t, w, do, ds, normal, scale, out)))
    return out if status == 0 else None


def recurrence(q, m, top):
    if (not near.available() or not 1 <= m < top <= 65535 or
            not 1 <= q.size < 2**31 or not _valid(q, (q.size,), complex)):
        return None
    fn = _bind('ghost_wave_recur', 'iiiippppi')
    if fn is None:
        return None
    after, now = np.zeros_like(q), np.ones_like(q)
    out = np.empty((m+1, q.size), complex)
    while top:
        lo = max(1, (top // 64)*64)
        if fn(q.size, m, top, lo, q.ctypes.data, after.ctypes.data, now.ctypes.data,
              out.ctypes.data, near._mode()):
            return None
        if (top-lo+1) % 2:
            after, now = now, after
        if lo % 64 == 0:
            scale = 1/np.maximum(np.abs(now), 1e-300)
            after *= scale
            now *= scale
            if lo-1 <= m:
                out[lo-1:] *= scale
        top = lo-1
    return out


def moments(z, y, inverse, weight, orders):
    n = len(inverse)
    if (not near.available() or not 1 <= n < 2**31 or not 1 <= orders < 65536 or
            not 8 <= z.size < 2**31 or z.size % 8 or not _valid(z, (z.size,), complex) or
            not _valid(y, (len(y), z.size), complex) or len(y) < orders or
            not _valid(inverse, (n,), np.int64) or not _valid(weight, (n, 8))):
        return None
    fn = _bind('ghost_wave_moments', 'iiippppppi')
    if fn is None:
        return None
    gp = np.empty((n, orders), complex)
    gm = np.empty_like(gp)
    if fn(z.size//8, n, orders, z.ctypes.data, y.ctypes.data, inverse.ctypes.data,
          weight.ctypes.data, gp.ctypes.data, gm.ctypes.data, near._mode()):
        return None
    return gp, gm
