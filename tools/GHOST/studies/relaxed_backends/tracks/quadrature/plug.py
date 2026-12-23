"""Accuracy knobs of the 2D assembly, patched from outside the package.

--param names (all optional, strings):
  near_rtol   adaptive close-pair target (production 1e-9)
  adapt_order tensor order of the adaptive boxes (production 16)
  touch       radial/angular order of the touching rule (production 20)
  acute       angular points per piece of acute touching pairs (production 12)
  nearfix     fixed near tensor order: an integer, or gT for the graded table at 10^-T
  far         far order: an integer cap, or gT for the graded table at 10^-T
  wfar        W far order: an integer, or gT, or 'same' (follow `far`)
  far_ratio   near/far switch in panel lengths (production 3)
  atten       far attenuation cut (production 40)
  table       kernel table 'degree,tolerance' (production 12,2e-13)
  tile        element tile edge (production automatic)
  noise       relative entrywise complex Gaussian perturbation of the dense matrix
  noise_seed  its seed
  c64         1: round the assembled matrix to complex64 and back
"""
import math
import time
import numpy as np

STATS = dict(ops_cpu=0., ops_wall=0., far_orders={}, near={}, noise={})
_depth = [0]


def _order_table(tol_exponent, kind):
    """Return f(kl, ratio, attenuating) from the calibrated tables in tables.py."""
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location('qtables', Path(__file__).with_name('tables.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.lookup(kind, tol_exponent)


def install(a):
    from ghost_backend.twod import operators as ops
    from ghost_backend.twod.assembly import kernels
    p = a.param

    # --- accounting
    original = ops._assemble_multi
    if 'far_ratio' in p:
        value = float(p['far_ratio'])
        names = original.__code__.co_varnames[:original.__code__.co_argcount]
        d = list(original.__defaults__)
        d[names.index('far_ratio') - (len(names) - len(d))] = value
        original.__defaults__ = tuple(d)
        real = original

        def original(*args, **kw):
            kw['far_ratio'] = value
            return real(*args, **kw)

    def measured(*args, **kw):
        _depth[0] += 1
        c, w = time.process_time(), time.perf_counter()
        try:
            return original(*args, **kw)
        finally:
            _depth[0] -= 1
            if not _depth[0]:
                STATS['ops_cpu'] += time.process_time() - c
                STATS['ops_wall'] += time.perf_counter() - w
    ops._assemble_multi = measured

    if 'near_rtol' in p:
        rtol = float(p['near_rtol'])
        ops.NEAR_PAIR_QUADRATURE_RTOL = rtol
        for f in (ops._integrate_linear_pairs_adaptive_sk_batched, ops._integrate_linear_pair_adaptive_sk):
            f.__defaults__ = tuple(rtol if v == 1.0e-9 else v for v in f.__defaults__)
    adaptive = ops._integrate_linear_pairs_adaptive_sk_batched
    limit = int(p.get('adapt_order', 64))

    def adaptive_order(obs, src, k0, nd, order, *args, **kw):
        STATS['near']['adaptive'] = STATS['near'].get('adaptive', 0) + len(obs)
        return adaptive(obs, src, k0, nd, min(int(order), limit), *args, **kw)
    ops._integrate_linear_pairs_adaptive_sk_batched = adaptive_order

    if 'touch' in p:
        touch = int(p['touch'])
        ops._TOUCHING_RADIAL_ORDER = touch
        ops._touching_order = lambda order: touch
    if 'acute' in p:
        points = int(p['acute'])
        ops._ACUTE_TOUCHING_POINTS = points
        f = ops._acute_touching_rule
        f.__defaults__ = (points,)
        ops._graded_angular_rule.__defaults__ = (points,)
    touching = ops._integrate_linear_touching_pairs_sk_batched

    def touching_count(pairs, shared, *args, **kw):
        STATS['near']['touching'] = STATS['near'].get('touching', 0) + len(shared)
        return touching(pairs, shared, *args, **kw)
    ops._integrate_linear_touching_pairs_sk_batched = touching_count
    thin = ops._thin_gap_linear_blocks

    def thin_count(obs, *args, **kw):
        STATS['near']['thin'] = STATS['near'].get('thin', 0) + len(obs)
        return thin(obs, *args, **kw)
    ops._thin_gap_linear_blocks = thin_count

    fixed = ops._near_fixed_order_positions
    rule = p.get('nearfix')
    table = _order_table(int(rule[1:]), 'near') if rule and rule[0] == 'g' else None
    wave = [0j]
    pair_blocks = ops._near_pair_blocks

    def near_pair_blocks(elements, obs_idx, src_idx, k0, *args, **kw):
        wave[0] = complex(k0)
        return pair_blocks(elements, obs_idx, src_idx, k0, *args, **kw)
    ops._near_pair_blocks = near_pair_blocks

    def fixed_positions(panel_index, obs_idx, src_idx, p0, p1, centers, lengths, *args, **kw):
        buckets = fixed(panel_index, obs_idx, src_idx, p0, p1, centers, lengths, *args, **kw)
        if rule:
            members = np.sort(np.concatenate(list(buckets.values()))) if buckets else np.empty(0, int)
            if table is None:
                buckets = {int(rule): members} if len(members) else {}
            elif len(members):
                o, s = obs_idx[members], src_idx[members]
                scale = np.maximum(lengths[o], lengths[s])
                ratio = np.linalg.norm(centers[o] - centers[s], axis=1) / scale
                order = table(abs(wave[0]) * scale, ratio)
                buckets = {int(v): members[order == v] for v in np.unique(order)}
        for order, m in buckets.items():
            key = 'fixed%d' % order
            STATS['near'][key] = STATS['near'].get(key, 0) + len(m)
        return buckets
    ops._near_fixed_order_positions = fixed_positions

    far = p.get('far')
    if far:
        ftable = _order_table(int(far[1:]), 'far') if far[0] == 'g' else None
        graded = ops._graded_far_order

        def far_order(kl_max, ratio_min, cap, degree=1, attenuating=False):
            order = (int(far) if ftable is None else int(ftable(np.array([kl_max]), np.array([ratio_min]))[0]))
            return min(order, graded(kl_max, ratio_min, cap, degree, attenuating)) if ftable is None else order
        ops._graded_far_order = far_order
    if 'wfar' in p:
        w = p['wfar']
        wtable = _order_table(int(w[1:]), 'wfar') if w[0] == 'g' else None

        def w_order(floor, kl_max, ratio_min, degree):
            if w == 'same':
                return 0
            return int(w) if wtable is None else int(wtable(np.array([kl_max]), np.array([ratio_min]))[0])
        ops._graded_w_far_order = w_order

    from ghost_backend.twod.assembly.native import far as native_far
    block = native_far.far_block

    def far_block(tab, k, obs_pts, src_pts, weights, phi, on, sn, mask, *args, **kw):
        q = len(weights)
        STATS['far_orders'][q] = STATS['far_orders'].get(q, 0) + int(np.count_nonzero(mask))
        return block(tab, k, obs_pts, src_pts, weights, phi, on, sn, mask, *args, **kw)
    native_far.far_block = far_block

    if 'atten' in p:
        ops.FAR_ATTENUATION_CUT = float(p['atten'])
    if 'table' in p:
        degree, tol = p['table'].split(',')
        kernels.KernelTable.__init__.__defaults__ = (int(degree), float(tol))
    if 'tile' in p:
        ops._ASSEMBLY_TILE = int(p['tile'])
        size = ops._assembly_tile_size
        ops._assembly_tile_size = lambda n, *args, **kw: max(1, min(int(n), int(p['tile'])))

    if 'noise' in p or 'c64' in p or 'save_matrix' in p:
        from ghost_backend.linalg import dense
        init = dense.DenseFactor.__init__
        count = [0]
        rng = np.random.default_rng(int(p.get('noise_seed', 1)))

        def noisy(self, matrix, *args, **kw):
            if matrix.flags.writeable is False:
                matrix = matrix.copy(order='F')
            if 'noise' in p:
                level = float(p['noise'])
                for j in range(matrix.shape[1]):
                    z = rng.standard_normal(2 * len(matrix)).view(complex) * math.sqrt(.5)
                    matrix[:, j] *= 1. + level * z
            if p.get('c64') == '1':
                for j in range(matrix.shape[1]):
                    matrix[:, j] = matrix[:, j].astype(np.complex64)
            if 'save_matrix' in p:
                np.save('%s.%d.npy' % (p['save_matrix'], count[0]), matrix)
            count[0] += 1
            return init(self, matrix, *args, **kw)
        dense.DenseFactor.__init__ = noisy
