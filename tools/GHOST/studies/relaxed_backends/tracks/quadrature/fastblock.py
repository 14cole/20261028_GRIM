"""Compiled replacement of `_assemble_multi` for prepared P1 coefficient queries at a relaxed tolerance.

Self pairs: the package's exact series (cached per wavenumber). Touching pairs: graded corner rule of
`touch` points. Other near pairs: `near` points per axis. Far pairs: `far` points per axis beyond
`ratio` panel lengths. Close (adaptive), thin-gap and acute touching pairs: the package's own routines.
"""
import ctypes as ct
import subprocess
import threading
from functools import lru_cache
from pathlib import Path
import numpy as np
import fastfar
HERE = Path(__file__).resolve().parent
SELF, TOUCH, FIXED, ADAPT, SKIP = 1, 2, 6, 7, 8
_buffers = threading.local()
COUNTS = {}

class Geom(ct.Structure):
    _fields_ = [(n, ct.c_void_p) for n in ('p0', 'seg', 'nrm', 'len', 'ids')]

@lru_cache(None)
def dll(flags=None):
    import os
    flags = flags or '-march=native -mprefer-vector-width=512 -DKEEP_AMP=%s' % os.environ.get('KEEP_AMP', '1')
    out = HERE/('libblock_%s.so' % ''.join(c for c in flags if c.isalnum()))
    if not out.exists() or out.stat().st_mtime < max((HERE/n).stat().st_mtime for n in ('fastfar.c', 'fastblock.c')):
        subprocess.run(['gcc', '-O3', '-std=gnu11', '-fno-math-errno', '-fno-trapping-math', '-ffp-contract=fast',
                        *flags.split(), '-shared', '-fPIC', str(HERE/'fastblock.c'), '-o', str(out), '-lm'], check=True)
    lib = ct.CDLL(str(out)); lib.block_far.restype = ct.c_int64
    return lib

def _ptr(a):
    return ct.c_void_p(a.ctypes.data)

def _plane(name, mb, nb):
    """A reused (4, mb, nb) complex buffer of this thread; contents are undefined."""
    size = 4*mb*nb
    store = _buffers.__dict__.setdefault('planes', {})
    if name not in store or store[name].size < size:
        store[name] = np.empty(int(size*1.25)+16, complex)
    return store[name][:size].reshape(4, mb, nb)

def _prepare(g):
    data = getattr(g, '_fastblock', None)
    if data is None:
        arrays = [np.ascontiguousarray(v, t) for v, t in ((g.p0, float), (g.segments, float), (g.normals, float),
                                                         (g.lengths, float), (g.node_ids, np.int64))]
        data = dict(arrays=arrays, struct=Geom(*(v.ctypes.data for v in arrays)), selfs={}, lock=threading.Lock())
        g._fastblock = data
    return data

def _self_blocks(data, g, k):
    with data['lock']:
        if k not in data['selfs']:
            from ghost_backend.twod import operators as ops
            blocks = ops._single_layer_self_blocks_exact_many(g.lengths, k)
            for i, b in enumerate(blocks):
                if b is None: blocks[i] = ops._single_layer_block_linear(g.elements[i], g.elements[i], k)
            data['selfs'][k] = np.array([(b[0, 0], b[0, 1]) for b in blocks])
        return data['selfs'][k]

@lru_cache(None)
def _rules(touch, near):
    from ghost_backend.twod.polynomial_quadrature import _nodes
    x, y, w = _nodes(touch, True)
    t, q = _gauss(near)
    return tuple(map(np.ascontiguousarray, (x, y, w))), (np.repeat(t, near), np.tile(t, near), np.outer(q, q).ravel())

@lru_cache(None)
def _gauss(n):
    x, w = np.polynomial.legendre.leggauss(n)
    return .5*(x+1.), .5*w

def far_order(kl, base):
    """Extra Gauss points for strongly varying kernels (|k| L of the longest panel); see cal/light.log."""
    return int(base + (kl > .6) + (kl > 1.2) + (kl > 2.))

def _threads():
    from ghost_backend.execution.options import effective_assembly_threads
    return int(effective_assembly_threads())

def install(a):
    from ghost_backend.twod import operators as ops
    from ghost_backend.twod.assembly.scatter import scatter_target
    from ghost_backend.twod.assembly.compact import CompactOperator
    from ghost_backend.twod.assembly.geometry_plan import AssemblyGeometry
    p = a.param
    tol = float(p.get('fast', 1e-8)); touch, near_q, far_q = int(p.get('touch', 8)), int(p.get('nearfix', 6)), int(p.get('far', 3))
    ratio = float(p.get('far_ratio', 5.)); cut_ = float(p.get('atten', 40.)); graded = p.get('graded', '1') == '1'
    workers = int(p.get('workers', 0)); tile_r, tile_c = int(p.get('tile_r', 64)), int(p.get('tile_c', 256))
    lib = dll()
    original = ops._assemble_multi

    def tile(g, data, k, er, ec, jobs, lock):
        mb, nb = len(er), len(ec)
        geo = ct.byref(data['struct']); m = ct.byref(fastfar.get(k, tol))
        S, K, D = (_plane(n, mb, nb) for n in 'SKD')
        kl = abs(k)*max(g.lengths[er].max(), g.lengths[ec].max())
        fq = far_order(kl, far_q) if graded else far_q; nq = far_order(kl, near_q) if graded else near_q
        tq = touch + 2*(far_order(kl, 0) if graded else 0)
        codes = np.empty((mb, nb), np.uint8); t, w = _gauss(fq)
        found = lib.block_far(m, geo, ct.c_int64(mb), _ptr(er), ct.c_int64(nb), _ptr(ec), ct.c_double(ratio),
                              ct.c_double(cut_), fq, _ptr(t), _ptr(w), _ptr(codes), _ptr(S), _ptr(K), _ptr(D))
        if found < 0: raise MemoryError
        if codes.any():
            flat = np.flatnonzero(codes); I, J = np.divmod(flat, nb); c = codes.reshape(-1)[flat]
            corner, box = _rules(tq, nq)
            for pick, rule in (((c >= TOUCH) & (c < FIXED), corner), (c == FIXED, box)):
                i, j = I[pick], J[pick]
                if len(i):
                    lib.block_pairs(m, geo, ct.c_int64(len(i)), _ptr(i), _ptr(j), _ptr(er), _ptr(ec), _ptr(codes), ct.c_int64(mb),
                                    ct.c_int64(nb), len(rule[0]), *map(_ptr, rule), _ptr(S), _ptr(K), _ptr(D))
            pick = c == SELF
            if pick.any():
                v = _self_blocks(data, g, k)[er[I[pick]]]
                S[0, I[pick], J[pick]] = S[3, I[pick], J[pick]] = v[:, 0]; S[1, I[pick], J[pick]] = S[2, I[pick], J[pick]] = v[:, 1]
                K[:, I[pick], J[pick]] = D[:, I[pick], J[pick]] = 0.
            pick = c == ADAPT
            if pick.any():
                i, j = I[pick], J[pick]
                args = lambda a, b: (g.elements, a, b, k, True, 8, 8, True, True, g.p0, g.segments, g.centers, g.lengths, g.node_ids, None)
                prepared = dict(prepared_geometry=(g.p0, g.p1, g.segments, g.lengths, g.normals), panel_index=g.panel_index)
                sb, kb = ops._near_pair_blocks(*args(er[i], ec[j]), **prepared)
                _, db = ops._near_pair_blocks(*args(ec[j], er[i]), **prepared)
                S[:, i, j] = sb.reshape(-1, 4).T; K[:, i, j] = kb.reshape(-1, 4).T; D[:, i, j] = db.transpose(0, 2, 1).reshape(-1, 4).T
                with lock: COUNTS['adaptive'] = COUNTS.get('adaptive', 0)+len(i)
            pick = c == SKIP
            if pick.any():
                for plane in (S, K, D): plane[:, I[pick], J[pick]] = 0.
        planes = dict(S=S, K=K, D=D)
        if any(name == 'W' for outs, _, _ in jobs for name, _ in outs):
            planes['W'] = W = _plane('W', mb, nb)
            lib.block_maue(geo, ct.c_double(k.real), ct.c_double(k.imag), ct.c_int64(mb), _ptr(er), ct.c_int64(nb), _ptr(ec), _ptr(S), _ptr(W))
        with lock:
            COUNTS['orders'] = o = COUNTS.get('orders', {}); o[fq] = o.get(fq, 0)+mb*nb
            for outs, mask, coef in jobs:
                for name, out in outs:
                    M = out.matrix; rs, cs = (v//16 for v in M.strides)
                    for row_map, column_map, weight in out.routes:
                        row_map, column_map = np.ascontiguousarray(row_map, np.int64), np.ascontiguousarray(column_map, np.int64)
                        weight = None if weight is None else np.ascontiguousarray(weight, complex)
                        lib.block_scatter(geo, ct.c_int64(mb), _ptr(er), ct.c_int64(nb), _ptr(ec), _ptr(planes[name]), _ptr(row_map), _ptr(column_map),
                            *(ct.c_void_p(None if v is None else v.ctypes.data) for v in (weight, coef if name == 'S' else None)),
                            _ptr(mask), _ptr(M), ct.c_int64(rs), ct.c_int64(cs))

    def multi(mesh, k0, obs_normal_deriv, source_element_masks, obs_order=8, src_order=8, far_ratio=3.0,
              compute_single_layer=True, compute_double_layer=True, compute_double_layer_many=None,
              single_layer_observation_coefficients=None, single_layer_observation_coefficients_many=None,
              output_node_ids_many=None, double_layer_output_node_ids_many=None, operator_outputs=None,
              prepared_geometry=None, additional_operator_outputs=None, minimum_far_order=0):
        g = prepared_geometry
        if not mesh.elements or len(mesh.elements[0].node_ids) != 2 or output_node_ids_many is None:
            COUNTS['fallback'] = COUNTS.get('fallback', 0)+1
            return original(mesh, k0, obs_normal_deriv, source_element_masks, obs_order, src_order, far_ratio,
                compute_single_layer, compute_double_layer, compute_double_layer_many, single_layer_observation_coefficients,
                single_layer_observation_coefficients_many, output_node_ids_many, double_layer_output_node_ids_many,
                operator_outputs, prepared_geometry, additional_operator_outputs, minimum_far_order)
        if g is None:
            g = getattr(mesh, '_fastblock_geometry', None)
            if g is None or len(g.elements) != len(mesh.elements): g = mesh._fastblock_geometry = AssemblyGeometry(mesh)
        k = complex(k0); nn = len(mesh.nodes); count = len(source_element_masks)
        want_k = ([bool(compute_double_layer)]*count if compute_double_layer_many is None else list(map(bool, compute_double_layer_many)))
        if operator_outputs is not None:
            s_mats, k_mats = ([pair[i] for pair in operator_outputs] for i in (0, 1))
        else:
            s_mats = [CompactOperator(nn, r, c, compute_single_layer) for r, c in output_node_ids_many]
            k_ids = output_node_ids_many if double_layer_output_node_ids_many is None else double_layer_output_node_ids_many
            k_mats = [CompactOperator(nn, r, c, want_k[i]) for i, (r, c) in enumerate(k_ids)]
        result = list(zip(s_mats, k_mats))
        coefs = (single_layer_observation_coefficients_many if single_layer_observation_coefficients_many is not None
                 else [single_layer_observation_coefficients]*count)
        jobs, rows, cols = [], np.zeros(len(g.lengths), bool), np.zeros(len(g.lengths), bool)
        for i, mask in enumerate(source_element_masks):
            outs = [('S', s_mats[i] if compute_single_layer else None), ('K' if obs_normal_deriv else 'D', k_mats[i] if want_k[i] else None)]
            if additional_operator_outputs is not None:
                outs += [('D', additional_operator_outputs[i][0]), ('W', additional_operator_outputs[i][1])]
            outs = [(name, scatter_target(o, nn)) for name, o in outs if o is not None and (not hasattr(o, 'row_ids') or (len(o.row_ids) and len(o.column_ids)))]
            if not outs: continue
            r = g.elements_touching(*(o.row_ids for _, o in outs)); c = g.elements_touching(*(o.column_ids for _, o in outs))
            mask = np.ones(len(c), bool) if mask is None else np.asarray(mask, bool)
            c &= mask
            if not c.any() or not r.any(): continue
            rows |= r; cols |= c
            jobs.append((outs, np.ascontiguousarray(mask, np.uint8), None if coefs[i] is None else np.ascontiguousarray(coefs[i], complex)))
        if not jobs: return result
        er, ec = np.flatnonzero(rows), np.flatnonzero(cols); data = _prepare(g); lock = threading.Lock()
        tiles = [(er[i:i+tile_r], ec[j:j+tile_c]) for i in range(0, len(er), tile_r) for j in range(0, len(ec), tile_c)]
        if len(er)*len(ec) <= 4*tile_r*tile_c:           # one coefficient query: one tile
            tiles = [(er, ec)]
        n = min(workers or _threads(), len(tiles))
        if n <= 1:
            for t in tiles: tile(g, data, k, *t, jobs, lock)
        else:
            from concurrent.futures import ThreadPoolExecutor
            import contextvars
            with ThreadPoolExecutor(n) as pool:
                list(pool.map(lambda t: contextvars.copy_context().run(tile, g, data, k, *t, jobs, lock), tiles))
        return result
    ops._assemble_multi = multi
    return multi
