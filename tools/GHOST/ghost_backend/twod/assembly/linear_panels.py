"""Bounded P1 quadrature. Return None for the original rule outside its domain.

Touching pairs use integrated radial moments. Separated pairs and subintervals
use the small-argument expansion at the original quadrature nodes. Each native
call writes private arrays and can decline the entire batch.
"""
import numpy as np

from .native import near


def _eligible(k, single, double):
    return (near.ENABLED and (single or double) and k.real > 0 and k.imag <= 0
            and 1e-30 <= abs(k) < 1e30 and near.panel_functions() is not None)


def _arrays(values, shapes):
    if len(values) != len(shapes):
        return None
    result = []
    for a, shape in zip(values, shapes):
        if not isinstance(a, np.ndarray) or a.dtype != np.float64 or a.shape != shape:
            return None
        result.append(np.require(a, requirements=('C', 'A')))
    return result


def interval(obs, src, k0, normal_obs, obs_range, src_range, obs_order, src_order,
             single, double, geometry):
    from .. import operators as op
    k = complex(k0)
    a, b = int(obs_order), int(src_order)
    if not _eligible(k, single, double) or min(a, b) < 2 or max(a, b) > 64:
        return None
    if geometry is None:
        p, u = obs.p0, obs.p1 - obs.p0
        q, v = src.p0, src.p1 - src.p0
        normal = (obs if normal_obs else src).normal
    else:
        p, u, _, q, v, _, normal = geometry
    g = np.asarray([k.real, k.imag, *obs_range, *src_range, obs.length, src.length,
                    *p, *u, *q, *v, *normal], dtype=np.float64)
    rules = (*op._get_quadrature(a), *op._get_quadrature(b))
    if g.shape != (18,) or any(t.shape != (size,) or t.dtype != np.float64
            or not t.flags.c_contiguous or not t.flags.aligned
            for size, t in zip((a, a, b, b), rules)):
        return None
    out = np.empty((2, 2, 2), dtype=np.complex128)
    status = near.panel_functions()[2](a, b, bool(normal_obs), bool(single), bool(double),
                                      g.ctypes.data, *(x.ctypes.data for x in rules), out.ctypes.data)
    return None if status else (out[0], out[1])


def separated(elements, obs, src, k0, normal_obs, order, single, double, geometry):
    from .. import operators as op
    k = complex(k0)
    if (order != 16 or geometry is None or not elements or len(elements[0].node_ids) != 2
            or not _eligible(k, single, double)):
        return None
    a, b = (np.asarray(x, dtype=np.int64).reshape(-1) for x in (obs, src))
    n = len(a)
    if not 0 < n <= 65536 or n != len(b):
        return None
    p, _, segment, length, normals = geometry
    t, w = op._get_quadrature(16)
    data = _arrays((t, w, p[a], segment[a], p[b], segment[b], normals[a if normal_obs else b],
                    length[a]*length[b]), [(16,)]*2 + [(n, 2)]*5 + [(n,)])
    if data is None:
        return None
    s = np.empty((n, 2, 2), dtype=np.complex128)
    d = np.empty_like(s)
    status = near.panel_functions()[1](n, k.real, k.imag, bool(normal_obs), bool(single),
                                      bool(double), *(x.ctypes.data for x in (*data, s, d)))
    if status or not (np.isfinite(s).all() and np.isfinite(d).all()):
        return None
    return s, d


def touching(pairs, shared, k0, normal_obs, order, single, double, table, geometry):
    from .. import operators as op
    k = complex(k0)
    if geometry is None or order > 64 or not _eligible(k, single, double):
        return None
    bits = np.ascontiguousarray(shared, dtype=np.bool_).reshape(-1, 2)
    n = len(bits)
    if not 0 < n <= 1000000:
        return None
    data = _arrays(geometry, [(n, 2)]*4 + [(n,)]*2 + [(n, 2)])
    if data is None:
        return None
    a, b, c, d, h, g, _ = data
    coincident = np.where(bits[:, :1], a, b) == np.where(bits[:, 1:], c, d)
    ok = coincident.all(axis=1) & (h > 0) & (g > 0) & (abs(k)*(h+g) <= 1.5)
    if ok.any():
        u = np.where(bits[:, :1], 1., -1.)*(b-a)
        v = np.where(bits[:, 1:], 1., -1.)*(d-c)
        ok &= ~op._touching_is_acute(u, v)
    if not ok.any():
        return None
    t, w = (np.require(z, dtype=np.float64, requirements=('C','A'))
            for z in op._get_quadrature(op._touching_order(order)))
    if not (t.ndim == 1 and t.shape == w.shape and 2 <= len(t) <= 64):
        return None
    s = np.zeros((n, 2, 2), dtype=np.complex128)
    deriv = np.zeros_like(s)
    status = near.panel_functions()[0](
        n, len(t), t.ctypes.data, w.ctypes.data, k.real, k.imag,
        *(x.ctypes.data for x in data), bits.ctypes.data, ok.ctypes.data,
        bool(normal_obs), bool(single), bool(double), s.ctypes.data, deriv.ctypes.data)
    if status or not (np.isfinite(s).all() and np.isfinite(deriv).all()):
        return None
    if not ok.all():
        # The original graded angular rule must handle the excluded pairs.
        rest = ~ok
        s[rest], deriv[rest] = op._touching_python(
            None, bits[rest], k0, normal_obs, order, single, double, table=table,
            geometry=tuple(x[rest] for x in data))
    return s, deriv
