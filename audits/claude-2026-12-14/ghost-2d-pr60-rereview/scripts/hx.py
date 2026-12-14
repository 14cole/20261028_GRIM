"""Review harness for the H-matrix experiments: one solve (or one audit) per fresh process.
usage: hx.py ROOT GEO FREQ_GHZ UNITS METHOD OUT.json [key=value ...]
 METHOD: compressed | dense | audit      (audit = compressed + dense on the same mesh, all-row checks, operator error)
 keys: exp=standard|contact|weighted|both  threads=1 degree=1 step=5 (monostatic angle step)  bistatic=STEP  ppw=N
       save=fields.npz  ref=fields.npz  opcheck=1 (audit: entrywise operator error)  strict=0
       contact=min,reach,count,frac   (in-memory re-implementation of the contact rule with other thresholds)
       weight=pre,power,cap           (in-memory replacement of the fit multiplier: clip(pre*(M/s)**power, 1, cap))
       spike=value,seed               (fault injection: add `value` to one far coefficient outside the sample rows)
"""
import json, os, sys, time, resource, warnings
import numpy as np
root, geo, freq, units, method, out = sys.argv[1:7]
kw = dict(a.split('=', 1) for a in sys.argv[7:])
os.environ['GHOST_2D_MIRROR_LU'] = '0'
if 'exp' in kw: os.environ['GHOST_HMATRIX_EXPERIMENT'] = kw['exp']
if 'pair' in kw: os.environ['GHOST_HMATRIX_SHEET_PAIR'] = kw['pair']
if 'env' in kw:
    for item in kw['env'].split(';'): os.environ[item.split(':', 1)[0]] = item.split(':', 1)[1]
sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_bistatic_rcs_2d
from ghost_backend.linalg import sweep
import ghost_backend.linalg.hierarchical as hf
import ghost_backend.compressed.hmatrix as hm

if 'tol' in kw: hm.TOLERANCE = float(kw['tol'])   # in-memory change of the fit tolerance (diagnostic only)
events = []
def counted(function):
    def wrapper(xy, ids, axis, span, mid):
        before = ids.copy(); out = function(xy, ids, axis, span, mid)
        kind = 'none' if np.array_equal(out, before) else ('middle' if not np.array_equal(np.sort(out[:mid]), np.sort(before[:mid])) else 'strip')
        events.append((int(len(before)), kind)); return out
    return wrapper
if hasattr(hf, '_contact_order'): hf._contact_order = counted(hf._contact_order)
if 'contact' in kw:
    # parametrised copy of the rule: min cluster, reach fraction, count, fraction[, continuous span in reaches (0 = rule of 8c9a819)[, veto 1/0]]
    _p = [float(v) for v in kw["contact"].split(",")]; _p += [10., 1.][len(_p)-4:]; MINN, REACH, COUNT, FRAC, SPAN, VETO = _p
    tie = hf._order_split_tie
    from scipy.spatial import cKDTree
    def extended(xy, ids, axis, values, cut, reach, minimum):
        if values[cut] - values[cut-1] >= reach: return None
        start = np.searchsorted(values, values[cut] - reach); stop = np.searchsorted(values, values[cut-1] + reach, side='right')
        if min(cut - start, stop - cut) < minimum: return None
        left, right = xy[ids[start:cut]], xy[ids[cut:stop]]
        for source, queries in ((left, right), (right, left)):
            d, _ = cKDTree(source).query(queries, distance_upper_bound=reach); matched = np.isfinite(d)
            if np.count_nonzero(matched) < minimum: return None
            if SPAN > 0:
                along = np.sort(queries[matched, 1-axis]); breaks = np.flatnonzero(np.diff(along) > reach)
                lengths = along[np.r_[breaks, len(along)-1]] - along[np.r_[0, breaks+1]]
                if np.max(lengths) < SPAN*reach: return None
        return start, stop
    def contact_order(xy, ids, axis, span, mid):
        reach = REACH*min(span); values = xy[ids, axis]; minimum = max(COUNT, FRAC*len(ids))
        bounds = extended(xy, ids, axis, values, mid, reach, minimum)
        if bounds is None: return ids
        start, stop = bounds; lo = (len(ids) - mid)//2; hi = lo + mid
        if start >= lo and stop <= hi:
            trial = ids.copy()
            for cut in (lo, hi): tie(xy, trial, axis, cut)
            if VETO:
                for cut in (lo, hi):
                    if extended(xy, trial, axis, values, cut, reach, minimum) is not None: return ids
            return np.r_[trial[lo:hi], trial[:lo], trial[hi:]]
        strip = ids[start:stop]; ids[start:stop] = strip[np.argsort(xy[strip, 1-axis], kind='stable')]
        return ids
    def spatial_order(coordinates, ids, leaf=128, *, contact=False):
        if len(ids) <= leaf: return ids
        span = np.ptp(coordinates[ids], axis=0); axis = int(np.argmax(span))
        ids = ids[np.argsort(coordinates[ids, axis], kind='mergesort')]; mid = len(ids)//2
        if coordinates.shape[1] == 2:
            tie(coordinates, ids, axis, mid)
            if contact and len(ids) >= MINN: ids = counted(contact_order)(coordinates, ids, axis, span, mid)
        return np.r_[spatial_order(coordinates, ids[:mid], leaf, contact=contact), spatial_order(coordinates, ids[mid:], leaf, contact=contact)]
    hf.spatial_order = hm.spatial_order = spatial_order
if 'cut' in kw:
    # Review prototype (not product code): at every split of a large cluster compare the two axis-aligned median cuts and take the
    # one with the fewest closely spaced point pairs across it; the longest axis wins unless the other cut has under half its pairs.
    CMIN, CREACH = (float(v) for v in kw['cut'].split(','))
    tie = hf._order_split_tie
    from scipy.spatial import cKDTree
    def crossing(xy, ids, axis, reach):
        ids = ids[np.argsort(xy[ids, axis], kind='mergesort')]; mid = len(ids)//2; v = xy[ids, axis]
        a = ids[np.searchsorted(v, v[mid] - reach):mid]; b = ids[mid:np.searchsorted(v, v[mid-1] + reach, side='right')]
        return (cKDTree(xy[a]).count_neighbors(cKDTree(xy[b]), reach) if len(a) and len(b) else 0), ids
    def spatial_order(coordinates, ids, leaf=128, *, contact=False):
        if len(ids) <= leaf: return ids
        span = np.ptp(coordinates[ids], axis=0); axis = int(np.argmax(span))
        if coordinates.shape[1] == 2 and len(ids) >= CMIN and span.min() > 0:
            reach = CREACH*span.min(); n0, first = crossing(coordinates, ids, axis, reach); n1, second = crossing(coordinates, ids, 1-axis, reach)
            if 2*n1 < n0: axis, first = 1-axis, second; events.append((int(len(ids)), 'middle'))
            ids = first
        else: ids = ids[np.argsort(coordinates[ids, axis], kind='mergesort')]
        mid = len(ids)//2
        if coordinates.shape[1] == 2: tie(coordinates, ids, axis, mid)
        return np.r_[spatial_order(coordinates, ids[:mid], leaf), spatial_order(coordinates, ids[mid:], leaf)]
    hf.spatial_order = hm.spatial_order = spatial_order
if 'weight' in kw:
    PRE, POWER, CAP = (float(v) for v in kw['weight'].split(','))
    def fit_multiplier(peaks):
        largest = float(peaks.max())
        if largest == 0.: return np.ones_like(peaks)
        floor = max(largest*1e-12, np.finfo(float).tiny)
        return np.clip(PRE*(largest/np.maximum(peaks, floor))**POWER, 1., CAP)
    hm._fit_multiplier = fit_multiplier
spike_info = {}
if 'spike' in kw:
    # corrupt the coefficients the assembly reads for one far interaction, away from the calibration sample rows
    value, seed = kw['spike'].split(','); value = float(value); rng = np.random.default_rng(int(seed))
    original_sample = hm._sample
    def sample(oracle, targets, count, *, validation=False):
        result = original_sample(oracle, targets, count, validation=validation)
        if not validation and 'row' not in spike_info:
            t = targets[0]; tree = t.tree; far, _ = tree.partition(t.eta)
            ks = [k for k in far if tree.leaf(k) or True]; k = ks[rng.integers(len(ks))]; c = far[k][rng.integers(len(far[k]))]
            rows = np.setdiff1d(np.arange(tree.start[k], tree.stop[k]), t.sample_rows)
            spike_info.update(row=int(rows[rng.integers(len(rows))]), col=int(rng.integers(tree.start[c], tree.stop[c])), value=value, armed=True)
            spike_info['row_id'] = int(t.order[spike_info['row']]); spike_info['col_id'] = int(t.order[spike_info['col']])
        return result
    hm._sample = sample
    original_call = hm._Fetcher.__call__
    def call(self, rows, cols):
        values = original_call(self, rows, cols)
        if spike_info.get('armed'):
            r = np.flatnonzero(np.asarray(rows) == spike_info['row']); c = np.flatnonzero(np.asarray(cols) == spike_info['col'])
            if len(r) and len(c):
                for v in values: v[r[0], c[0]] += spike_info['value']
                spike_info['hits'] = spike_info.get('hits', 0) + 1
        return values
    hm._Fetcher.__call__ = call

# ---- PR 60 review: staged fault injection into retained far lists (in-memory only; product files untouched) ----
inj = {}; rejections = []
_rej_init = hm.HMatrixRejected.__init__
def _rej(self, *a, **k):
    rejections.append(str(a[0])[:120] if a else ''); _rej_init(self, *a, **k)
hm.HMatrixRejected.__init__ = _rej
integrity = []
try:
    import ghost_backend.execution.errors as _gerr
    if hasattr(_gerr, 'OperatorIntegrityError'):
        _oie_init = _gerr.OperatorIntegrityError.__init__
        def _oie(self, *a, **k):
            integrity.append(str(a[0])[:140] if a else ''); _oie_init(self, *a, **k)
        _gerr.OperatorIntegrityError.__init__ = _oie
except ImportError: pass
if 'inj' in kw:
    # inj=STAGE,KIND,MAG,SEED   STAGE: recompress|blockrow|store|index|validate|postasm|postfactor
    #  KIND: entry|pair|multi|row|col|rank1|bitflip|scale|nan|near|densefar ; MAG relative to the list's RMS coefficient
    _st, _kind, _mag, _seed = kw['inj'].split(','); _mag = float(_mag); _rng = np.random.default_rng(int(_seed))
    inj.update(stage=_st, kind=_kind, mag=_mag, seed=int(_seed), applied=0, pol=int(kw.get('injpol', 0)))
    def _rms(row):
        # RMS coefficient of the list from 32 of its rows
        ids = _rng.choice(len(row.u), min(32, len(row.u)), replace=False)
        blockv = row.u[ids] @ row.v if row.v is not None else row.u[ids]
        return float(np.sqrt(np.mean(abs(blockv)**2))) if blockv.size else 0.
    def _append(row, a, b):
        row.u = np.ascontiguousarray(np.column_stack((row.u, a))); row.v = np.ascontiguousarray(np.vstack((row.v, b)))
    def corrupt(row, protect=()):
        """Change one retained list. `protect`: local rows not to touch (rows of the acceptance samples)."""
        m = len(row.u); w = row.v.shape[1] if row.v is not None else row.u.shape[1]
        rms = _rms(row); d = _mag*rms
        free = np.setdiff1d(np.arange(m), np.asarray(protect, int)) if kw.get('injavoid', '1') == '1' else np.arange(m)
        if not len(free): free = np.arange(m)
        i = int(free[_rng.integers(len(free))]); j = int(_rng.integers(w)); phase = np.exp(2j*np.pi*_rng.random())
        info = dict(k=int(row.row), m=m, w=w, rank=row.rank, rms=rms, delta=d, i=i, j=j, protected=int(len(protect)))
        before_u, before_v = row.u, row.v
        if _kind in ('near', 'densefar'):
            row.u[i, j] += d*phase
        elif _kind == 'entry':
            a = np.zeros(m, complex); b = np.zeros(w, complex); a[i] = d*phase; b[j] = 1.; _append(row, a, b)
        elif _kind == 'pair':      # equal and opposite errors in two rows of one column
            i2 = int(free[_rng.integers(len(free))]) if len(free) > 1 else (i+1) % m
            while i2 == i and len(free) > 1: i2 = int(free[_rng.integers(len(free))])
            a = np.zeros(m, complex); b = np.zeros(w, complex); a[i] = d*phase; a[i2] = -d*phase; b[j] = 1.; _append(row, a, b); info['i2'] = i2
        elif _kind == 'multi':     # eight scattered single-coefficient errors
            for _ in range(8):
                a = np.zeros(m, complex); b = np.zeros(w, complex); a[int(free[_rng.integers(len(free))])] = d*np.exp(2j*np.pi*_rng.random()); b[int(_rng.integers(w))] = 1.; _append(row, a, b)
        elif _kind == 'row':       # one whole row of the list
            a = np.zeros(m, complex); a[i] = d; b = np.exp(2j*np.pi*_rng.random(w)); _append(row, a, b)
        elif _kind == 'col':       # one whole column of the list
            a = d*np.exp(2j*np.pi*_rng.random(m)); a[np.asarray(protect, int)] = 0. if kw.get('injavoid', '1') == '1' else a[np.asarray(protect, int)]
            b = np.zeros(w, complex); b[j] = 1.; _append(row, a, b)
        elif _kind == 'rank1':     # dense rank-one error
            a = d*np.exp(2j*np.pi*_rng.random(m)); b = np.exp(2j*np.pi*_rng.random(w))
            if kw.get('injavoid', '1') == '1': a[np.asarray(protect, int)] = 0.
            _append(row, a, b)
        elif _kind == 'bitflip':   # one bit of one stored double (MAG = bit index 0..63)
            which = row.u if (row.rank == 0 or _rng.random() < .5) is False and row.v.size else row.u
            if not which.size: return None
            flat = which.view(np.uint64).reshape(-1); p = int(_rng.integers(flat.size)); old = which.reshape(-1).view(np.float64)[p]
            flat[p] ^= np.uint64(1) << np.uint64(int(_mag)); info.update(position=p, old=float(old), new=float(which.reshape(-1).view(np.float64)[p]))
        elif _kind == 'scale':     # whole list scaled by 1+MAG
            row.u = np.ascontiguousarray(row.u*(1.+_mag))
        elif _kind == 'nan':
            if not row.u.size: return None
            row.u[i, int(_rng.integers(row.u.shape[1]))] = np.nan
        else: raise SystemExit('unknown injection kind')
        return info
    def _pick(h, group='far'):
        rows = getattr(h, group)
        if not rows: return None
        if kw.get('injquiet') == '1' and 'k' not in inj:
            # only blocks whose rows contain none of the acceptance sample rows; the smallest such blocks first
            sr = np.asarray(getattr(h, 'sample_rows', []), int); quiet = [r for r in rows if not np.any((sr >= r.start) & (sr < r.stop))]
            quiet.sort(key=lambda r: (r.stop - r.start)*len(r.columns)); inj['quiet_candidates'] = len(quiet)
            if quiet: inj['k'] = int(quiet[min(len(quiet)-1, int(_rng.integers(max(1, len(quiet)//3))))].row); inj['quiet_rows'] = [int(x.stop-x.start) for x in quiet if x.row == inj['k']]
        if 'k' not in inj: inj['k'] = int(rows[int(_rng.integers(len(rows)))].row)
        hit = [r for r in rows if r.row == inj['k']]
        return hit[0] if hit else None
    def _protect(h, row):
        rows = np.asarray(getattr(h, 'sample_rows', []), int); return rows[(rows >= row.start) & (rows < row.stop)] - row.start
    def _apply(h, stage):
        if (inj['applied'] and kw.get('injrepeat') != '1') or getattr(h, '_inj_done', False): return
        if kw.get('injrepeat') == '1': h._inj_done = True; inj.pop('k', None)
        group = 'near' if _kind == 'near' else 'dense_far' if _kind == 'densefar' else 'far'
        row = _pick(h, group)
        if row is None: return
        if not isinstance(row.u, np.ndarray): inj['note'] = 'target stored on disk'; return
        info = corrupt(row, _protect(h, row))
        if info: inj.update(applied=inj['applied']+1, where=stage, **info)
    # which operator: polarization index among the operators assembled (0 = first)
    _ops = []
    def _mine(h):
        if not any(h is o for o in _ops): _ops.append(h)
        return [h is o for o in _ops].index(True) == inj['pol']
    if _st == 'recompress':
        # output of the QR/SVD recompression (scaled, transposed fit) of the N-th list, N = seed mod 16
        _n = {'count': 0, 'at': int(_seed) % 16}; _orig_re = hm.recompress; _orig_ex = hm._compress_exact_list
        class _Tmp:  # adapter so `corrupt` can act on a bare factor pair
            def __init__(s, u, v): s.u, s.v, s.row = u, v, -1
            rank = property(lambda s: s.u.shape[1])
        def _do(u, v, name, transposed):
            if v is None or inj['applied']: return u, v
            _n['count'] += 1
            if _n['count'] - 1 != _n['at']: return u, v
            t = _Tmp(v.T.copy(), u.T.copy()) if transposed else _Tmp(u, v)
            info = corrupt(t)
            if info: inj.update(applied=1, where=name, **info)
            return (np.ascontiguousarray(t.v.T), np.ascontiguousarray(t.u.T)) if transposed else (t.u, t.v)
        hm.recompress = lambda u, v, tolerance: _do(*_orig_re(u, v, tolerance), 'recompress', True)
        hm._compress_exact_list = lambda value, rows, columns, tail: _do(*_orig_ex(value, rows, columns, tail), 'direct_svd', False)
    elif _st == 'blockrow':
        _n = {'count': 0, 'at': int(_seed) % 16}; _orig_init = hm.BlockRow.__init__
        def _init(block, *a, **k):
            _orig_init(block, *a, **k)
            if block.v is not None and not inj['applied']:
                _n['count'] += 1
                if _n['count'] - 1 == _n['at']:
                    info = corrupt(block)
                    if info: inj.update(applied=1, where='blockrow', **info)
        hm.BlockRow.__init__ = _init
    elif _st == 'store':
        # after the worker returned its verified list, before the operator retains it
        _n = {'count': 0, 'at': int(_seed) % 16}; _orig_run = hm._run
        def _run(tasks, consume, checkpoint):
            def taken(index, result):
                if isinstance(result, tuple) and isinstance(result[0], list) and result[0] and isinstance(result[0][0], hm.BlockRow) and not inj['applied']:
                    row = result[0][min(inj['pol'], len(result[0])-1)]
                    if _kind in ('near', 'densefar'):
                        cand = [x for x in result[0] if isinstance(x, hm.BlockRow) and x.v is None and isinstance(x.u, np.ndarray) and x.u.size]
                        row = cand[min(inj['pol'], len(cand)-1)] if cand else row
                    if (row.v is None) == (_kind in ('near', 'densefar')) and isinstance(row.u, np.ndarray):
                        _n['count'] += 1
                        if _n['count'] - 1 == _n['at']:
                            info = corrupt(row)
                            if info: inj.update(applied=1, where='store', **info)
                consume(index, result)
            return _orig_run(tasks, taken, checkpoint)
        hm._run = _run
    elif _st == 'index':
        _orig_index = hm.HMatrixOperator._index
        def _index(h):
            if _mine(h): _apply(h, 'index')
            return _orig_index(h)
        hm.HMatrixOperator._index = _index
    elif _st == 'validate':
        _orig_val = hm.HMatrixOperator._validate
        def _validate(h):
            result = _orig_val(h)
            if _mine(h): _apply(h, 'after_first_validation')
            return result
        hm.HMatrixOperator._validate = _validate
    elif _st == 'postasm':
        _orig_asm = hm._assemble
        def _assemble(oracle, targets):
            result = _orig_asm(oracle, targets)
            if len(targets) > inj['pol'] or True:
                h = targets[min(inj['pol'], len(targets)-1)]
                if _mine(h) or len(targets) > 1: _apply(h, 'after_assembly')
            return result
        hm._assemble = _assemble
    elif _st == 'postfactor':
        import ghost_backend.compressed.hmatrix_factor as _hfac
        _orig_build = _hfac.HMatrixFactor._build
        def _build(self, tolerance):
            result = _orig_build(self, tolerance)
            if _mine(self.a): _apply(self.a, 'after_factorization')
            return result
        _hfac.HMatrixFactor._build = _build
    elif _st in ('beforesolve', 'solvecall', 'relerr', 'matmul', 'release', 'inverse', 'layout'):
        # Re-review stages (new head): boundaries between factorization, solve batches, residual, release.
        import ghost_backend.compressed.hmatrix_factor as _hfac
        _at = int(kw.get('injat', 0)); _cnt = {'n': 0, 'armed': kw.get('injarm', 'build') != 'build', 'log': []}; inj['at'] = _at
        _F = _hfac.HMatrixFactor
        if _st in ('beforesolve', 'solvecall'):
            _o = _F.solve
            def _solve(self, rhs):
                mine = _mine(self.a); k = _cnt['n']
                if mine: _cnt['n'] += 1
                if mine and _st == 'beforesolve' and k == _at: _apply(self.a, 'before_solve_call_%d' % k)
                result = _o(self, rhs)
                if mine and _st == 'solvecall' and k == _at: _apply(self.a, 'after_solve_call_%d' % k)
                return result
            _F.solve = _solve
        elif _st == 'relerr':
            _o = _F.relative_errors
            def _rel(self, *a, **k):
                if _mine(self.a):
                    if _cnt['n'] == _at: _apply(self.a, 'after_last_residual_of_solve_%d' % _cnt['n'])
                    _cnt['n'] += 1
                return _o(self, *a, **k)
            _F.relative_errors = _rel
        elif _st == 'release':
            _o = _F.verify_release
            def _vr(self):
                result = _o(self)
                if _mine(self.a):
                    if _cnt['n'] == _at: _apply(self.a, 'after_release_check_%d' % _cnt['n'])
                    _cnt['n'] += 1
                return result
            _F.verify_release = _vr
        elif _st == 'matmul':
            _ob = _F._build; _om = hm.HMatrixOperator.matmul_positions
            def _b(self, tolerance):
                result = _ob(self, tolerance)
                if _mine(self.a): _cnt['armed'] = True
                return result
            def _mm(h, x, trans=0):
                if _cnt['armed'] and _mine(h):
                    if _cnt['n'] == _at: _apply(h, 'before_product_%d' % _cnt['n'])
                    _cnt['n'] += 1
                return _om(h, x, trans)
            _F._build = _b; hm.HMatrixOperator.matmul_positions = _mm
        elif _st == 'inverse':
            # damage only the inverse (preconditioner); the operator stays intact
            _ob = _F._build
            def _arrays(node, out):
                if getattr(node, 'lu', None) is not None: out.append(('lu', node.lu[0]))
                if not node.leaf:
                    for name in ('e1', 'e2', 'v12', 'v21'):
                        a = getattr(node, name, None)
                        if isinstance(a, np.ndarray) and a.size: out.append((name, a))
                    _arrays(node.left, out); _arrays(node.right, out)
                return out
            def _b(self, tolerance):
                result = _ob(self, tolerance)
                if _mine(self.a) and (kw.get('injevery', '1') == '1' or not inj['applied']):
                    arrs = _arrays(self.factor.root, []); want = kw.get('invpart')
                    pool = [x for x in arrs if want in (None, x[0])] or arrs
                    name, a = pool[int(_rng.integers(len(pool)))]
                    if not a.flags.writeable: inj['note'] = 'read-only inverse array'; return result
                    flat = a.reshape(-1) if a.flags.c_contiguous else a.T.reshape(-1); rms = float(np.sqrt(np.mean(np.abs(flat)**2)))
                    if _kind == 'entry': flat[int(_rng.integers(flat.size))] += _mag*rms
                    elif _kind == 'scale': flat *= (1.+_mag)
                    elif _kind == 'zero': flat[:] = 0.
                    elif _kind == 'nan': flat[int(_rng.integers(flat.size))] = np.nan
                    elif _kind == 'noise': flat += _mag*rms*(_rng.standard_normal(flat.size) + 1j*_rng.standard_normal(flat.size)).astype(flat.dtype) if np.iscomplexobj(flat) else _mag*rms*_rng.standard_normal(flat.size)
                    else: raise SystemExit('unknown inverse kind')
                    inj['applied'] += 1; inj.update(where='inverse_' + name, size=int(flat.size), rms=rms, arrays=len(arrs), tolerance=float(tolerance))
                    inj.setdefault('builds', []).append(float(tolerance))
                return result
            _F._build = _b
        elif _st == 'layout':
            # structural damage after assembly: list order/membership, column indices, offsets, placement, product groups, permutation
            _orig_asm = hm._assemble
            def _lay(h):
                row = _pick(h, 'far'); k = _kind; info = dict(k=int(row.row), m=len(row.u), rank=row.rank)
                def groups_of(r): return [(key, g) for key, g in h.groups.items() if any(x is r for x in g)]
                if k == 'swap':
                    i = [x is row for x in h.far].index(True); j = (i+1) % len(h.far); h.far[i], h.far[j] = h.far[j], h.far[i]
                elif k == 'drop':
                    h.far[:] = [x for x in h.far if x is not row]
                    for key, g in groups_of(row): h.groups[key] = [x for x in g if x is not row]
                elif k == 'groupdrop':
                    gs = groups_of(row); info['groups'] = len(gs)
                    for key, g in gs: h.groups[key] = [x for x in g if x is not row]
                elif k == 'groupdup':
                    gs = groups_of(row); info['groups'] = len(gs)
                    for key, g in gs[:1]: h.groups[key] = list(g) + [row]
                elif k == 'columns':
                    j = int(_rng.integers(len(row.columns))); old = int(row.columns[j]); row.columns[j] = (old + 1 + int(_rng.integers(h.n-1))) % h.n; info.update(j=j, old=old, new=int(row.columns[j]))
                elif k == 'offsets':
                    row.offsets[min(1, len(row.offsets)-1)] += 1
                elif k == 'start':
                    s = 1 if row.stop < h.n else -1; row.start += s; row.stop += s; info['shift'] = s
                elif k == 'order':
                    i, j = (int(v) for v in _rng.choice(h.n, 2, replace=False)); h.order[[i, j]] = h.order[[j, i]]; info.update(i=i, j=j)
                elif k == 'orderdup':
                    i, j = (int(v) for v in _rng.choice(h.n, 2, replace=False)); h.order[i] = h.order[j]; info.update(i=i, j=j)
                elif k == 'position':
                    i, j = (int(v) for v in _rng.choice(h.n, 2, replace=False)); h.position[[i, j]] = h.position[[j, i]]; info.update(i=i, j=j)
                elif k == 'samplevalues':
                    sv = h.sample_values
                    if sv is None: return None
                    sv[int(_rng.integers(sv.shape[0])), int(_rng.integers(sv.shape[1]))] += _mag*float(np.sqrt(np.mean(np.abs(sv)**2)))
                else: raise SystemExit('unknown layout kind')
                return info
            def _assemble(oracle, targets):
                result = _orig_asm(oracle, targets)
                h = targets[min(inj['pol'], len(targets)-1)]
                if not inj['applied'] and (_mine(h) or len(targets) > 1):
                    info = _lay(h)
                    if info: inj.update(applied=1, where='after_assembly_layout', **info)
                return result
            if kw.get('layoutat') == 'postfactor':
                _ob = _F._build
                def _b(self, tolerance):
                    result = _ob(self, tolerance)
                    if not inj['applied'] and _mine(self.a):
                        info = _lay(self.a)
                        if info: inj.update(applied=1, where='after_factorization_layout', **info)
                    return result
                _F._build = _b
            else: hm._assemble = _assemble
    elif _st == 'tile':
        # tiled (non-hierarchical) operator: change one retained tile before the N-th solve batch
        import ghost_backend.compressed.factor as _cft2
        _os = _cft2.CompressedFactor.solve; _tc = {'n': 0}; _at = int(kw.get('injat', 0))
        def _tsolve2(self, rhs, *a, **k):
            tiles = getattr(self.a, 'tiles', None)
            if tiles is not None and (not inj['applied']) and _mine(self.a):
                if _tc['n'] == _at:
                    keys = [key for key, (left, right) in tiles.items() if key[0] != key[1] and isinstance(left, np.ndarray) and left.size and ((right is None) == (_kind == 'near'))] or [key for key in tiles if key[0] != key[1]]
                    key = keys[int(_rng.integers(len(keys)))]; left, right = tiles[key]
                    if isinstance(left, np.ndarray) and left.flags.writeable:
                        rms = float(np.sqrt(np.mean(np.abs(left)**2))); left[int(_rng.integers(left.shape[0])), int(_rng.integers(left.shape[1]))] += _mag*max(rms, 1e-300)
                        inj.update(applied=1, where='tile_before_solve_%d' % _tc['n'], tile=[int(key[0]), int(key[1])], low_rank=right is not None, tiles=len(tiles))
                    else: inj['note'] = 'tile not writable or not resident (%s)' % type(left).__name__
                _tc['n'] += 1
            return _os(self, rhs, *a, **k)
        _cft2.CompressedFactor.solve = _tsolve2
    else: raise SystemExit('unknown injection stage')

projtrace = []
if kw.get('projtrace') == '1' and hasattr(hm, '_verify_list_action'):
    # record every projection comparison: sizes, measured difference, truncation allowance, roundoff allowance
    _orig_verify = hm._verify_list_action
    def _traced(row, vector, expected, scales, limit):
        rows_, cols_ = scales; left = vector*rows_[row.start:row.stop]; action = ((left @ row.u) @ row.v)*cols_[row.columns]
        rnd = 32*np.finfo(float).eps*max(len(left), row.rank, 1)*float(np.linalg.norm(expected))
        # cancellation measure: sum over retained terms of |left@u_k| * ||v_k*cols|| against the norm of the result
        terms = float(np.sum(np.abs(left @ row.u)*np.linalg.norm(row.v*cols_[row.columns][None, :], axis=1))) if row.rank else 0.
        projtrace.append((int(len(left)), int(len(expected)), int(row.rank), float(np.linalg.norm(action-expected)), float(limit), rnd, float(np.linalg.norm(expected)), terms))
        return _orig_verify(row, vector, expected, scales, limit)
    hm._verify_list_action = _traced

proto = {}
if kw.get('proto') == 'rowcrc':
    # Review prototype (not product code): record a CRC32 of every retained block when it is constructed, in the worker,
    # compare all of them when the assembly baseline is taken, and include near and dense far blocks in the later comparison.
    import zlib as _zlib
    _made = {}; proto.update(rows=0, bytes=0, seconds=0.)
    def _crc(row):
        t = time.perf_counter(); c = _zlib.crc32(row.u[:])
        if row.v is not None: c = _zlib.crc32(row.v[:], c)
        proto['seconds'] += time.perf_counter() - t; return c
    _init0 = hm.BlockRow.__init__
    def _init1(block, *a, **k):
        _init0(block, *a, **k); _made[id(block)] = (_crc(block), block); proto['rows'] += 1; proto['bytes'] += block.u.nbytes + (0 if block.v is None else block.v.nbytes)
    hm.BlockRow.__init__ = _init1
    def _all_checksum(h):
        first = not getattr(h, '_proto_baseline', False); c = 0
        for row in h.near + h.far + h.dense_far:
            h.checkpoint(); value = _crc(row); c = _zlib.crc32(value.to_bytes(4, 'little'), c)
            if first and id(row) in _made and _made[id(row)][1] is row and _made[id(row)][0] != value:
                raise hm.HMatrixRejected('Prototype: a retained block changed during assembly.')
        h._proto_baseline = True
        return c
    hm.HMatrixOperator._far_checksum = _all_checksum

if kw.get('proto') == 'endcrc':
    # Review prototype (not product code): compare the far-factor checksum again after every solve batch and fail loudly.
    import ghost_backend.compressed.hmatrix_factor as _hfe
    _solve0 = _hfe.HMatrixFactor.solve
    class IntegrityError(RuntimeError): pass
    def _solve1(self, rhs):
        result = _solve0(self, rhs)
        if self.a._far_checksum() != self.a.far_checksum: raise IntegrityError('Prototype: low-rank factors changed before the solution was accepted.')
        return result
    _hfe.HMatrixFactor.solve = _solve1

tilefault = {}
if 'tilefault' in kw:
    # raise from the tiled factor's solve (the Automatic replay path): integrity | memerr | reject | interrupt
    import ghost_backend.compressed.factor as _cft
    _ts = _cft.CompressedFactor.solve; tilefault.update(kind=kw['tilefault'], calls=0)
    def _tsolve(self, rhs, *a, **k):
        tilefault['calls'] += 1; kind = kw['tilefault']
        if kind == 'integrity': raise _gerr.OperatorIntegrityError('injected in tiled replay')
        if kind == 'memerr': raise MemoryError('injected in tiled replay')
        if kind == 'interrupt': raise KeyboardInterrupt('injected cancel in tiled replay')
        raise hm.HMatrixRejected('injected in tiled replay')
    _cft.CompressedFactor.solve = _tsolve
crcprobe = {}
if kw.get('crcprobe') == '1' and hasattr(hm.HMatrixOperator, 'verify_integrity'):
    # time and size of every integrity scan; transient copies (non-contiguous or spooled blocks are materialised by the scan)
    _vi = hm.HMatrixOperator.verify_integrity; _ck0 = hm.BlockRow._checksum; crcprobe.update(scans=[], worker_seconds=0., worker_calls=0)
    import threading as _th
    _lock = _th.Lock(); _tls = _th.local()
    def _ck(row):
        t = time.perf_counter(); out = _ck0(row); dt = time.perf_counter() - t
        if not getattr(_tls, 'scan', False):
            with _lock: crcprobe['worker_seconds'] += dt; crcprobe['worker_calls'] += 1
        return out
    def _scan(h, stage):
        rows = list(h.near) + list(h.dense_far) + list(h.far); nb = 0; nc = 0; ncmax = 0; sp = 0; spmax = 0
        for r in rows:
            for a in (r.u, r.v):
                if a is None: continue
                nb += a.nbytes
                if not isinstance(a, np.ndarray): sp += 1; spmax = max(spmax, a.nbytes)
                elif not a.flags.c_contiguous: nc += 1; ncmax = max(ncmax, a.nbytes)
        _tls.scan = True; t = time.perf_counter(); c0 = time.thread_time()
        try: return _vi(h, stage)
        finally:
            _tls.scan = False
            crcprobe['scans'].append(dict(stage=stage, seconds=time.perf_counter() - t, cpu=time.thread_time() - c0, blocks=len(rows), bytes=nb, noncontiguous=nc, noncontiguous_max_bytes=ncmax, spooled=sp, spooled_max_bytes=spmax, n=h.n))
    hm.HMatrixOperator.verify_integrity = _scan; hm.BlockRow._checksum = _ck
projfault = {}
if 'projfault' in kw and hasattr(hm, '_verify_list_action'):
    # raise inside the N-th projection comparison: interrupt | memerr | reject
    _pk, _pn = kw['projfault'].split(','); _pv = hm._verify_list_action; projfault.update(kind=_pk, at=int(_pn), calls=0, raised=0)
    def _pf(*a, **k):
        projfault['calls'] += 1
        if projfault['calls'] == projfault['at'] or (kw.get('projfaultall') == '1' and projfault['calls'] >= projfault['at']):
            projfault['raised'] += 1
            if _pk == 'interrupt': raise KeyboardInterrupt()
            if _pk == 'memerr': raise MemoryError('injected during projection')
            raise hm.HMatrixRejected('Far-list projection differs from the pre-compression fit.')
        return _pv(*a, **k)
    hm._verify_list_action = _pf

pre_x = []
fault = {}
if 'sheetfault' in kw:
    # In-memory probes of the sheet correction: record = keep the solution before the correction; nan / nocorr / wrongsign = break the
    # correction; reject / interrupt / memerr = raise from the check. faultcall=N fires on the Nth call only, faultpol=TE|TM on one
    # polarization, faultall=1 also breaks the tiled factor (second failure during recovery).
    import ghost_backend.compressed.hmatrix_factor as hfac
    import ghost_backend.compressed.factor as cfac
    _mode = kw['sheetfault']; fault.update(calls=0, fired=0, log=[]); _only = int(kw['faultcall']) if 'faultcall' in kw else None
    def _make(_refine, tag):
        def refine(self, x, b, residual):
            pre_x.append(x.copy()); fault['calls'] += 1; pol = getattr(getattr(self.a, 'oracle', None), 'pol', None)
            active = (_only is None or fault['calls'] == _only) and kw.get('faultpol') in (None, pol) and _mode != 'record'
            if _mode == 'extra':
                # diagnostic: the product's single correction followed by further corrections on the same operator
                out = _refine(self, x, b, residual)
                for _ in range(int(kw.get('extra', 2))):
                    x -= self.factor.apply(residual, solve=True, trans=0); np.subtract(self.a.matmul(x), b, out=residual)
                fault['log'].append([tag, pol, 'extra', float(np.max(self._sheet_errors(x, b, residual)))]); return out
            fault['log'].append([tag, pol, int(x.shape[1]), bool(active)])
            if not active: return _refine(self, x, b, residual)
            fault['fired'] += 1
            if _mode == 'reject': raise getattr(self, '_sheet_correction_rejection', self._sheet_rejection)('Sheet correction failed its backward error checks. (injected)')
            if _mode == 'interrupt': raise KeyboardInterrupt('injected cancel')
            if _mode == 'memerr': raise MemoryError('injected allocation failure')
            if _mode in ('nocorr', 'wrongsign'):
                apply = self.factor.apply
                self.factor.apply = (lambda *a, **k: 0*apply(*a, **k)) if _mode == 'nocorr' else (lambda *a, **k: -apply(*a, **k))
                try: return _refine(self, x, b, residual)
                finally: self.factor.apply = apply
            if _mode == 'nan':
                keep = cfac.equilibrated_backward_errors if hasattr(cfac, 'equilibrated_backward_errors') else None
                mods = [m_ for m_ in (cfac, hfac) if hasattr(m_, 'equilibrated_backward_errors')]; olds = [m_.equilibrated_backward_errors for m_ in mods]
                for m_ in mods: m_.equilibrated_backward_errors = lambda *a, **k: np.full(a[0].shape[1], np.nan)
                try: return _refine(self, x, b, residual)
                finally:
                    for m_, o_ in zip(mods, olds): m_.equilibrated_backward_errors = o_
            return _refine(self, x, b, residual)
        return refine
    _base = hfac.HMatrixFactor._sheet_refine
    hfac.HMatrixFactor._sheet_refine = _make(_base, 'hmatrix')
    if kw.get('faultall') == '1' and '_sheet_refine' in vars(cfac.CompressedFactor): cfac.CompressedFactor._sheet_refine = _make(vars(cfac.CompressedFactor)['_sheet_refine'], 'tiled')
rsstrace = {}
if 'rsstrace' in kw:
    # RSS timeline with marks at the spool write/read and factor stages (diagnostic only).
    import threading
    rsstrace.update(samples=[], marks=[], stop=False); _t0 = time.perf_counter(); _page = os.sysconf('SC_PAGE_SIZE')
    def _rss(): return int(open('/proc/self/statm').read().split()[1])*_page/2**20
    def _sample():
        while not rsstrace['stop']:
            rsstrace['samples'].append((round(time.perf_counter()-_t0, 2), round(_rss(), 1))); time.sleep(.05)
    threading.Thread(target=_sample, daemon=True).start()
    def _mark(owner, name, label):
        f = getattr(owner, name)
        def g(*a, **k):
            rsstrace['marks'].append((round(time.perf_counter()-_t0, 2), label + ':begin', round(_rss(), 1)))
            try: return f(*a, **k)
            finally: rsstrace['marks'].append((round(time.perf_counter()-_t0, 2), label + ':end', round(_rss(), 1)))
        setattr(owner, name, g)
    import ghost_backend.compressed.hmatrix as _hm, ghost_backend.compressed.hmatrix_factor as _hf, ghost_backend.compressed.runtime as _rt
    _mark(_rt, 'hierarchical', 'assembly'); _mark(_hf.HMatrixFactor, 'solve', 'solve')
    for _n in ('factorize', '_factor', 'build'):
        if hasattr(_hf.HMatrixFactor, _n): _mark(_hf.HMatrixFactor, _n, 'factor'); break
    try:
        import ghost_backend.compressed.sheet_spool as _sp2
        _mark(_sp2.SheetSpool, 'finish', 'spool_write'); _mark(_sp2.SheetSpool, 'load', 'spool_read')
    except ImportError: pass
xtrace = []
if 'xtrace' in kw:
    # Diagnostic: time, shape and RSS around every large cross approximation and exact-list compression (attribution of memory spikes).
    import threading as _th
    _pg = os.sysconf('SC_PAGE_SIZE'); _x0 = time.perf_counter()
    def _r(): 
        with open('/proc/self/statm') as fh: return int(fh.read().split()[1])*_pg/2**20
    _ca = hm.cross_approximation
    def _cross(rows, columns, shape, tolerance, start_rank, rng, max_rank=None, **k):
        t0 = time.perf_counter() - _x0; r0 = _r(); out = _ca(rows, columns, shape, tolerance, start_rank, rng, max_rank, **k)
        if shape[0]*shape[1] >= int(kw['xtrace']): xtrace.append(['cross', round(t0, 2), round(time.perf_counter() - _x0, 2), list(shape), len(tolerance), [int(f[0].shape[0]) for f in out[0]], round(r0), round(_r())])
        return out
    hm.cross_approximation = _cross
    _ce = hm._compress_exact_list
    def _exact(value, rows, columns, tail_limit):
        t0 = time.perf_counter() - _x0; r0 = _r(); out = _ce(value, rows, columns, tail_limit)
        if value.size >= int(kw['xtrace']): xtrace.append(['exact', round(t0, 2), round(time.perf_counter() - _x0, 2), list(value.shape), 1, [], round(r0), round(_r())])
        return out
    hm._compress_exact_list = _exact
if 'forcetiled' in kw:
    # Emulate a hierarchical rejection for the named polarization(s) so the tiled back end is exercised.
    import ghost_backend.compressed.runtime as _rtf
    _hier = _rtf.hierarchical; _which = kw['forcetiled'].upper()
    def hierarchical(oracle, xy):
        if getattr(oracle, 'oracles', None) is None and (_which == 'BOTH' or getattr(oracle, 'pol', '') == _which) and _rtf.hierarchical_selected(oracle.n):
            oracle.hmatrix_rejected = 'HMatrixRejected: forced by audit harness'; return None, oracle.hmatrix_rejected
        return _hier(oracle, xy)
    _rtf.hierarchical = hierarchical
spoolinfo = {}
if 'spoolfault' in kw:
    # In-memory fault injection for the PR 55 scratch file; product files are untouched.
    import ghost_backend.compressed.sheet_spool as _sp
    _sf = kw['spoolfault']; spoolinfo.update(mode=_sf, fired=0)
    _finish = _sp.SheetSpool.finish; _load = _sp.SheetSpool.load; _init = _sp._StoredBlock.__init__
    if _sf in ('corrupt', 'truncate'):
        def finish(self, operator):
            out = _finish(self, operator)
            if _sf == 'corrupt':
                self.file.seek(self.size//2); c = self.file.read(1); self.file.seek(self.size//2); self.file.write(bytes([c[0] ^ 0x40])); self.file.flush()
            else:
                self.file.truncate(self.size//2)
            spoolinfo['fired'] += 1; return out
        _sp.SheetSpool.finish = finish
    elif _sf == 'prewrite':
        # change a block between the worker's checksum and the scratch write (SHA-256 then covers the damaged data)
        def init(self, file, lock, value):
            spoolinfo['fired'] += 1
            if spoolinfo['fired'] == int(kw.get('spoolafter', 5)) and isinstance(value, np.ndarray) and value.size:
                value = np.array(value, copy=True); value.reshape(-1)[value.size//2] += 1e-2*float(np.sqrt(np.mean(np.abs(value)**2))); spoolinfo['applied'] = 1
            return _init(self, file, lock, value)
        _sp._StoredBlock.__init__ = init
    elif _sf in ('postload', 'postloadsample'):
        # change a reloaded TM block (or the reloaded sample values) after its SHA-256 passed
        def load(self):
            out = _load(self); h = self.operator; spoolinfo['fired'] += 1
            if _sf == 'postloadsample': a = h.sample_values
            else:
                rows = [r for r in (h.far if kw.get('spoolgroup', 'far') == 'far' else h.near) if isinstance(r.u, np.ndarray) and r.u.size]; a = rows[len(rows)//2].u
            a.reshape(-1)[a.size//2] += 1e-2*float(np.sqrt(np.mean(np.abs(a)**2))); spoolinfo['applied'] = 1
            return out
        _sp.SheetSpool.load = load
    elif _sf == 'writefail':
        def init(self, file, lock, value):
            spoolinfo['fired'] += 1
            if spoolinfo['fired'] > int(kw.get('spoolafter', 50)): raise OSError(28, 'No space left on device (injected)')
            return _init(self, file, lock, value)
        _sp._StoredBlock.__init__ = init
    elif _sf == 'loadmem':
        def load(self):
            spoolinfo['fired'] += 1; self.close(); raise MemoryError('injected reload refusal')
        _sp.SheetSpool.load = load
    elif _sf == 'nospace':
        import ghost_backend.linalg.residual_spool as _rs
        def nospace(required, directory=None):
            spoolinfo['fired'] += 1; raise OSError(28, 'No space left on device (injected)')
        _rs.require_spool_space = nospace
    elif _sf == 'interrupt':
        def init(self, file, lock, value):
            spoolinfo['fired'] += 1
            if spoolinfo['fired'] > int(kw.get('spoolafter', 50)): raise KeyboardInterrupt('injected cancel')
            return _init(self, file, lock, value)
        _sp._StoredBlock.__init__ = init
    _open_files = []
    _ctor = _sp.SheetSpool.__init__
    def ctor(self):
        _ctor(self); _open_files.append(self.file); spoolinfo['spools'] = len(_open_files)
    _sp.SheetSpool.__init__ = ctor
paircheck = {}
if 'paircheck' in kw:
    # PR 55 probe: every paired coefficient query is repeated on the two oracles separately (no shared cache) and compared;
    # the first query also issues shuffled rectangular queries of my own choosing.
    import ghost_backend.compressed.coefficients as _co
    _get = _co.PairedNativeOracle.get_with_error; _rng = np.random.default_rng(55); paircheck.update(queries=0, entries=0, max_abs=0., max_rel=0., shuffled=0, shuffled_max_abs=0.)
    def _cmp(self, rows, cols, tag):
        pair = _get(self, rows, cols)
        for o, (value, err) in zip(self.oracles, pair):
            assert o.query_cache is None
            alone = o.get_with_error(rows, cols)[0]; d = float(np.max(np.abs(alone - value))) if value.size else 0.; scale = float(np.max(np.abs(alone))) if value.size else 0.
            if tag: paircheck['shuffled_max_abs'] = max(paircheck['shuffled_max_abs'], d)
            paircheck['max_abs'] = max(paircheck['max_abs'], d); paircheck['max_rel'] = max(paircheck['max_rel'], d/scale if scale else 0.); paircheck['entries'] += value.size
        return pair
    def get(self, rows, cols):
        if not paircheck['shuffled']:
            for _ in range(int(kw['paircheck'])):
                r = _rng.permutation(self.n)[:int(_rng.integers(1, 300))]; c = _rng.permutation(self.n)[:int(_rng.integers(1, 200))]; _cmp(self, r, c, True); paircheck['shuffled'] += 1
        paircheck['queries'] += 1
        return _cmp(self, rows, cols, False) if paircheck['queries'] <= int(kw.get('pairqueries', 400)) else _get(self, rows, cols)
    _co.PairedNativeOracle.get_with_error = get
threads = int(kw.get('threads', 1)); degree = int(kw.get('degree', 1))
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw: snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
if kw.get('distort') == 'trap':
    # the smooth nonlinear map of Codex's distorted benchmark cases, applied to every endpoint
    for segment in snapshot['segments']:
        for pair in segment['point_pairs']:
            for index in ('1', '2'):
                x, y = pair['x'+index], pair['y'+index]
                pair['x'+index] = .96*x + .15*y - 2.1*x*y; pair['y'+index] = y + .08*x + .86*x*y
if kw.get('distort') == 'coat':
    # Codex's exact distorted-coating recipe: properties[1] = '48' and the map below from the ORIGINAL x, y
    for segment in snapshot['segments']:
        segment['properties'][1] = '48'
        for pair in segment['point_pairs']:
            for index in ('1', '2'):
                x, y = pair['x'+index], pair['y'+index]
                pair['x'+index] = .96*x + .12*y + .45*x*y; pair['y'+index] = .02*x + y + .90*x*y
angles = np.arange(0., 360., float(kw.get('step', 5.))).tolist(); freqs = [float(f) for f in freq.split(',')]
def solve(how):
    options = dict(basis_order=degree, mesh_strategy='global', factorization=how, assembly_threads=threads, blas_threads=threads,
                   angle_batch_size=int(kw.get('batch', 48)), rhs_compression='auto', dense_residual_storage='memory')
    if 'tmpdir' in kw: options['temporary_directory'] = kw['tmpdir']
    if 'ram' in kw: options['ram_budget_gib'] = float(kw['ram'])
    if kw.get('profile') == '1' and how == 'auto':
        # The shipped Automatic profile (efficient defaults), optionally with a per-solve RAM budget.
        from ghost_backend.execution.options import automatic_options
        options = dict(automatic_options(float(kw['ram']) if 'ram' in kw else None))
        if 'tmpdir' in kw: options['temporary_directory'] = kw['tmpdir']
        if 'keepmesh' in kw: options['mesh_strategy'] = 'global'; options['basis_order'] = degree
        if 'athreads' in kw: options['assembly_threads'] = int(kw['athreads'])
        if 'batch' in kw: options['angle_batch_size'] = int(kw['batch'])
        rep['profile_options'] = {k: options.get(k) for k in ('assembly_threads', 'blas_threads', 'angle_batch_size', 'mesh_strategy', 'basis_order', 'factorization', 'ram_budget_gib', 'rhs_compression')}
    t0 = time.perf_counter()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always'); globals()['_lastw'] = w
        with execution_scope(options, limit_blas=True), compact_samples():
            common = dict(material_base_dir=directory, geometry_units=units, compute_condition_number=True, strict_quality_gate=kw.get('strict', '0') == '1')
            if 'bistatic' in kw: r = solve_bistatic_rcs_2d(snapshot, freqs, angles, np.arange(0., 360., float(kw['bistatic'])).tolist(), **common)
            else: r = solve_monostatic_rcs_2d(snapshot, freqs, angles, **common)
    return r, time.perf_counter() - t0, [str(x.message)[:200] for x in w]
def fields_of(r):
    s = r['samples']; f = np.array([complex(x['rcs_amp_real'], x['rcs_amp_imag']) for x in s]); pol = np.array([x['polarization'] for x in s])
    return f, pol
def peak_err(f, g, pol): return {p: float(np.max(abs(f[pol == p]-g[pol == p]))/max(np.max(abs(g[pol == p])), 1e-300)) for p in sorted(set(pol))}
def describe(r, seconds, warns, how):
    m = r['metadata']; _bs = m.get('backend_selection') or {}
    rep = dict(selection={k: _bs.get(k) for k in ('requested', 'selected', 'initial_selection', 'retry_order', 'failed_attempts', 'sheet_tile_retry', 'reason')}, seconds=seconds, dofs=m.get('dense_largest_system'), backend=m.get('linear_backend'), gate=(m.get('quality_gate') or {}).get('passed'),
        condition=m.get('condition_est_max'), residual=m.get('residual_norm_max'), stages=(m.get('runtime_profile') or {}).get('stage_seconds'), warnings=warns, panels=m.get('panel_count'))
    try:
        me = m['experimental_cpu']['memory_estimates'][0]; rep['forecast_peak_mib'] = me['peak_bytes']/2**20
    except Exception: pass
    cf = m.get('compressed_factors') or []
    if cf:
        c = [f.get('compressed') or {} for f in cf]; pre = [f.get('preconditioners') or [] for f in cf]
        rep.update(experiment=c[0].get('experiment'), inverse_max_rank=max([p.get('max_rank', 0) for q in pre for p in q] or [0]),
            operator_bytes=sum(x.get('retained_bytes', 0) for x in c), near_bytes=sum(x.get('near_bytes', 0) for x in c), far_bytes=sum(x.get('far_bytes', 0) for x in c),
            inverse_bytes=sum(q[-1].get('bytes', 0) for q in pre if q), factorizations=[len(q) for q in pre], inverse_tolerances=[[p.get('tolerance') for p in q] for q in pre],
            far_max_rank=max(x.get('max_rank', 0) for x in c), far_mean_rank=[x.get('mean_rank') for x in c], coefficients=sum(x.get('geometry_coefficients', 0) for x in c)/max(1, len(c)),
            coefficient_fraction=[x.get('coefficient_fraction') for x in c], lists=[x.get('interaction_lists') for x in c], dense_lists=[x.get('dense_interaction_lists') for x in c],
            direct_svd_lists=[x.get('direct_svd_lists') for x in c], sampled_backward_error=max(f.get('max_sampled_backward_error') or 0 for f in cf),
            scaled_sampled_row_error=[x.get('scaled_sampled_row_error') for x in c], dense_fallbacks=[[p.get('dense_fallbacks') for p in q] for q in pre],
            refinements=[f.get('max_refinements') for f in cf], gmres=[f.get('gmres_columns') for f in cf], keys=sorted(cf[0].keys()))
        rep.update(paired_density=[x.get('paired_density_sampling') for x in c], queries=[x.get('geometry_queries') for x in c], operators=[x.get('operator') for x in c], fallback=[(x.get('hmatrix_fallback') or '')[:120] or None for x in c], streamed_far_bytes=sum(x.get('streamed_far_bytes', 0) for x in c))
        rep.update(coefficients_total=sum(x.get('geometry_coefficients', 0) for x in c), sheet_pair=[x.get('sheet_partner_storage') for x in c], spooled_bytes=sum(x.get('spooled_bytes', 0) for x in c),
            streamed_near_bytes=sum(x.get('streamed_near_bytes', 0) for x in c), sheet_before=[f.get('sheet_before') for f in cf], sheet_checked=[f.get('sheet_checked_error') for f in cf],
            sheet_corrected_columns=[f.get('sheet_corrected_columns', 0) for f in cf], sheet_corrected_batches=[f.get('sheet_corrected_batches', 0) for f in cf],
            upgrade=[f.get('preconditioner_upgrade') for f in cf], coarse_rejection=[f.get('coarse_rejection') for f in cf],
            max_backward_error=[f.get('max_backward_error') for f in cf], tolerances=[x.get('tolerance') for x in c], rhs_batches=[f.get('rhs_batches') for f in cf])
    return rep
rep = dict(root=root, geo=os.path.basename(geo), freq=freqs, method=method, kw=kw, error=None)
monitor = {}
if 'cachemon' in kw:
    import threading
    def _meminfo():
        d = {}
        for line in open('/proc/meminfo'):
            k, v = line.split(':'); d[k] = int(v.split()[0])
        return d
    _m0 = _meminfo(); monitor.update(cached_growth_mib=0., dirty_peak_mib=0., stop=False)
    def _watch():
        while not monitor['stop']:
            m = _meminfo(); monitor['cached_growth_mib'] = max(monitor['cached_growth_mib'], (m['Cached'] - _m0['Cached'])/1024); monitor['dirty_peak_mib'] = max(monitor['dirty_peak_mib'], m['Dirty']/1024); time.sleep(.1)
    threading.Thread(target=_watch, daemon=True).start()

try:
    if method != 'audit':
        rowinfo = []; rowtime = []
        if 'rows' in kw:
            original = sweep.solve; rng = np.random.default_rng(int(kw.get('rowseed', 20261213)))
            def rowcheck(factor, rhs, *a, **k):
                x = original(factor, rhs, *a, **k); t_row = time.perf_counter(); op = factor.a; n = len(x); ids = np.sort(rng.choice(n, min(n, int(kw['rows'])), replace=False)); worst = 0.; step = max(1, (8*1024**2)//(16*n))
                xm = np.max(np.abs(x), axis=0)
                for s0 in range(0, len(ids), step):
                    part = ids[s0:s0+step]; exact = op.oracle.get_with_error(part, np.arange(n))[0]
                    res = np.abs(exact @ x - rhs[part]); den = np.abs(exact).sum(axis=1)[:, None]*xm[None, :] + np.abs(rhs[part])
                    worst = max(worst, float(np.max(res/np.maximum(den, 1e-300))))
                rowinfo.append(worst); rowtime.append(time.perf_counter() - t_row); return x
            sweep.solve = rowcheck
        r, sec, warns = solve(method); rep.update(describe(r, sec, warns, method)); f, pol = fields_of(r)
        if rowinfo: rep['exact_row_backward_error'] = max(rowinfo); rep['exact_rows_per_batch'] = int(kw['rows']); rep['rowcheck_seconds'] = sum(rowtime); rep['seconds_net'] = rep['seconds'] - sum(rowtime)
        if 'save' in kw: np.savez(kw['save'], fields=f, pol=pol)
        if 'ref' in kw:
            z = np.load(kw['ref']); rep['field_error'] = peak_err(f, z['fields'], pol)
    else:
        original = sweep.solve; batches = []; ops = []; checks = []; mats = []; done = set()
        def capture(factor, rhs, *a, **k):
            x = original(factor, rhs, *a, **k)
            if not any(o is factor.a for o in ops): ops.append(factor.a)
            batches.append((rhs.copy(), np.array(x, copy=True), [o is factor.a for o in ops].index(True)))
            return x
        def verify(factor, rhs, *a, **k):
            b, x, which = batches[len(checks)]; A = factor.a
            assert np.allclose(b, rhs, rtol=1e-12, atol=0.), 'right-hand sides differ'
            res = rhs - A @ x; absA = np.abs(A); ax = absA @ np.abs(x) + np.abs(rhs)
            item = dict(normwise=float(np.max(np.max(np.abs(res), axis=0)/(np.abs(A).sum(axis=1).max()*np.max(np.abs(x), axis=0) + np.max(np.abs(rhs), axis=0)))),
                        componentwise=float(np.max(np.abs(res)/np.maximum(ax, 1e-8*ax.max(axis=0)))))
            try:
                ph, sc = factor.backward_errors_by_column(x, rhs, res); item.update(codex_physical=float(np.max(ph)), codex_equilibrated=float(np.max(sc)))
            except Exception as exc: item['codex_error'] = str(exc)[:80]
            if len(pre_x) == len(batches) and pre_x[len(checks)].shape == x.shape:
                x0 = pre_x[len(checks)]; r0 = rhs - A @ x0
                try:
                    _, s0 = factor.backward_errors_by_column(x0, rhs, r0); _, s1 = factor.backward_errors_by_column(x, rhs, res); s0 = np.asarray(s0); s1 = np.asarray(s1)
                    ok = s0 <= 1e-12
                    item.update(pre_equilibrated_max=float(s0.max()), pre_columns_over=int((~ok).sum()), post_columns_over=int((s1 > 1e-12).sum()), columns=int(len(s0)),
                                acceptable_columns_made_worse=int(np.sum(ok & (s1 > s0))), worst_growth_on_acceptable=float(np.max(s1[ok]/np.maximum(s0[ok], 1e-300))) if ok.any() else None,
                                post_max_on_acceptable=float(s1[ok].max()) if ok.any() else None)
                except Exception as exc: item['pre_error'] = str(exc)[:80]
            exact = original(factor, rhs, *a, **k); item['solution_rel_l2'] = float(np.linalg.norm(x-exact)/np.linalg.norm(exact))
            item['worst_row'] = int(np.argmax(np.max(np.abs(res)/np.maximum(ax, 1e-300), axis=1)))
            if kw.get('opcheck', '1') == '1' and which not in done:
                done.add(which); op = ops[which]; n = len(A); step = max(1, (8*1024**2)//(16*n)); rowsum = absA.sum(axis=1); e1 = np.empty(n); emax = np.empty(n)
                for s in range(0, n, step):
                    ids = np.arange(s, min(n, s+step)); d = np.abs(op.get(ids, np.arange(n)) - A[ids]); e1[ids] = d.sum(axis=1); emax[ids] = d.max(axis=1)
                rel = e1/np.maximum(rowsum, 1e-300); cols = getattr(op, 'compression_columns', None); rows_s = getattr(op, 'compression_rows', None)
                mats.append(dict(global_row_error=float(e1.max()/rowsum.max()), worst_relative_row_error=float(rel.max()), worst_relative_row=int(np.argmax(rel)),
                                 row_norm_ratio_of_worst=float(rowsum[np.argmax(rel)]/rowsum.max()), median_relative_row_error=float(np.median(rel)), max_entry_error=float(emax.max()),
                                 row_norm_dynamic_range=float(rowsum.max()/max(rowsum.min(), 1e-300)), rows_above_1e_11=int(np.count_nonzero(rel > 1e-11))))
                ev = getattr(op, 'evidence', None) or {}; sr = ev.get('sampled_relative_row_errors')
                if sr:
                    # F9 check: the reported per-row diagnostics against my own dense rows (original numbering)
                    sid = np.array([int(v) for v in sr]); theirs = np.array([float(sr[v]) for v in sr]); mine = rel[sid]
                    json.dumps(ev['sampled_relative_row_errors'])
                    mats[-1]['f9'] = dict(rows=int(len(sid)), reported_max=ev.get('max_sampled_relative_row_error'), reported_exceedances=ev.get('sampled_relative_row_exceedances'),
                        recomputed_max_at_sampled_rows=float(mine.max()), recomputed_exceedances_at_sampled_rows=int(np.count_nonzero(mine > 1e-11)),
                        ratio_reported_over_recomputed=[float(np.min(theirs/np.maximum(mine, 1e-300))), float(np.median(theirs/np.maximum(mine, 1e-300))), float(np.max(theirs/np.maximum(mine, 1e-300)))],
                        max_abs_difference=float(np.max(np.abs(theirs-mine))), zero_norm_rows=int(np.count_nonzero(rowsum[sid] == 0)), all_rows=int(n), all_row_exceedances=int(np.count_nonzero(rel > 1e-11)),
                        all_row_max=float(rel.max()), sampled_fraction_exceeding=float(np.mean(mine > 1e-11)), all_fraction_exceeding=float(np.mean(rel > 1e-11)), block_integrity=ev.get('block_integrity'))
                item['operator'] = mats[-1]
            checks.append(item); return exact
        sweep.solve = capture; r, sec, warns = solve('compressed'); rep.update(describe(r, sec, warns, 'compressed')); f, pol = fields_of(r)
        if 'save' in kw: np.savez(kw['save'], fields=f, pol=pol)
        sweep.solve = verify; r2, sec2, _ = solve('dense'); g, _ = fields_of(r2)
        rep.update(checks=checks, field_error=peak_err(f, g, pol), dense_seconds=sec2, dense_condition=r2['metadata'].get('condition_est_max'))
        for key in ('normwise', 'componentwise', 'codex_physical', 'codex_equilibrated'):
            rep['max_' + key] = max((c.get(key, 0.) for c in checks), default=None)
        if mats: rep['operator_worst_relative_row_error'] = max(m_['worst_relative_row_error'] for m_ in mats); rep['operator_global_row_error'] = max(m_['global_row_error'] for m_ in mats)
except (Exception, KeyboardInterrupt) as exc:
    rep['error'] = '{}: {}'.format(type(exc).__name__, str(exc)[:400]); rep['error_class_chain'] = [c.__name__ for c in type(exc).__mro__[:5]]; rep['warnings'] = [str(x.message)[:200] for x in globals().get('_lastw', [])]
rep['contact_events'] = {k: sorted({n for n, kind in events if kind == k}, reverse=True)[:12] for k in ('middle', 'strip')}; rep['contact_calls'] = len(events); import collections as _c; rep['contact_counts'] = sorted(_c.Counter(n for n, kind in events if kind != 'none').items(), reverse=True)[:40]; rep['contact_none_large'] = sorted({n for n, kind in events if kind == 'none'}, reverse=True)[:12]
if monitor: monitor['stop'] = True; rep['page_cache_growth_mib'] = monitor['cached_growth_mib']; rep['dirty_peak_mib'] = monitor['dirty_peak_mib']
if spoolinfo:
    spoolinfo['files_closed'] = [bool(f.closed) for f in _open_files]
    if 'tmpdir' in kw and os.path.isdir(kw['tmpdir']): spoolinfo['left_in_tmpdir'] = sorted(os.listdir(kw['tmpdir']))
    rep['spoolfault'] = spoolinfo
if rsstrace:
    rsstrace['stop'] = True; sm = rsstrace['samples']; pk = max(sm, key=lambda v: v[1]) if sm else None
    rep['rsstrace'] = dict(marks=rsstrace['marks'], peak=pk, samples=sm[::max(1, len(sm)//400)])
if xtrace: rep['xtrace'] = sorted(xtrace, key=lambda v: -v[3][0]*v[3][1])[:60]
if paircheck: rep['paircheck'] = paircheck
if fault: rep['fault'] = fault
if 'tmpdir' in kw and os.path.isdir(kw['tmpdir']): rep['left_in_tmpdir'] = sorted(os.listdir(kw['tmpdir']))
rep['rejections'] = rejections; rep['integrity'] = integrity; rep['crcprobe'] = crcprobe; rep['tilefault'] = tilefault
if projfault: rep['projfault'] = projfault
if proto: rep['proto'] = proto
if projtrace:
    _p = np.array(projtrace); _ratio = _p[:, 3]/(_p[:, 4]+_p[:, 5]); _i = int(np.argmax(_ratio))
    rep['projtrace'] = dict(checks=len(_p), max_ratio=float(_ratio.max()), median_ratio=float(np.median(_ratio)), worst=[float(v) for v in _p[_i]],
        max_error_over_limit=float(np.max(_p[:, 3]/_p[:, 4])), max_round_over_limit=float(np.max(_p[:, 5]/_p[:, 4])), max_cancellation=float(np.max(_p[:, 7]/np.maximum(_p[:, 6], 1e-300))),
        max_m=int(_p[:, 0].max()), zero_rank=int(np.sum(_p[:, 2] == 0)), ratio_times_sqrt_m_median=float(np.median(_ratio*np.sqrt(_p[:, 0]))), ratio_times_sqrt_m_max=float(np.max(_ratio*np.sqrt(_p[:, 0]))), error_sqrt_m_over_limit_max=float(np.max(_p[:, 3]*np.sqrt(_p[:, 0])/_p[:, 4])))
if inj: rep['inj'] = inj
if spike_info: rep['spike'] = {k: v for k, v in spike_info.items()}
rep['peak_mib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
_ru = resource.getrusage(resource.RUSAGE_SELF); rep['cpu_seconds'] = _ru.ru_utime + _ru.ru_stime
open(out, 'w').write(json.dumps(rep, default=str))
print(json.dumps({k: rep.get(k) for k in ('error', 'dofs', 'backend', 'experiment', 'seconds', 'peak_mib', 'inverse_max_rank', 'far_max_rank', 'operator_bytes', 'inverse_bytes', 'field_error',
      'max_normwise', 'max_componentwise', 'max_codex_physical', 'max_codex_equilibrated', 'operator_worst_relative_row_error', 'operator_global_row_error', 'spike', 'sheet_pair', 'spooled_bytes', 'sheet_before', 'sheet_checked', 'sheet_corrected_columns', 'coefficients_total', 'exact_row_backward_error', 'warnings')}, default=str))
