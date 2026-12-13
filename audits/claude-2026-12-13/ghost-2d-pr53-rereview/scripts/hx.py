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
sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_bistatic_rcs_2d
from ghost_backend.linalg import sweep
import ghost_backend.linalg.hierarchical as hf
import ghost_backend.compressed.hmatrix as hm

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

threads = int(kw.get('threads', 1)); degree = int(kw.get('degree', 1))
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw: snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
angles = np.arange(0., 360., float(kw.get('step', 5.))).tolist(); freqs = [float(f) for f in freq.split(',')]
def solve(how):
    options = dict(basis_order=degree, mesh_strategy='global', factorization=how, assembly_threads=threads, blas_threads=threads,
                   angle_batch_size=int(kw.get('batch', 48)), rhs_compression='auto', dense_residual_storage='memory')
    t0 = time.perf_counter()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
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
    m = r['metadata']; rep = dict(seconds=seconds, dofs=m.get('dense_largest_system'), backend=m.get('linear_backend'), gate=(m.get('quality_gate') or {}).get('passed'),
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
    return rep
rep = dict(root=root, geo=os.path.basename(geo), freq=freqs, method=method, kw=kw, error=None)
try:
    if method != 'audit':
        r, sec, warns = solve(method); rep.update(describe(r, sec, warns, method)); f, pol = fields_of(r)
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
                item['operator'] = mats[-1]
            checks.append(item); return exact
        sweep.solve = capture; r, sec, warns = solve('compressed'); rep.update(describe(r, sec, warns, 'compressed')); f, pol = fields_of(r)
        if 'save' in kw: np.savez(kw['save'], fields=f, pol=pol)
        sweep.solve = verify; r2, sec2, _ = solve('dense'); g, _ = fields_of(r2)
        rep.update(checks=checks, field_error=peak_err(f, g, pol), dense_seconds=sec2, dense_condition=r2['metadata'].get('condition_est_max'))
        for key in ('normwise', 'componentwise', 'codex_physical', 'codex_equilibrated'):
            rep['max_' + key] = max((c.get(key, 0.) for c in checks), default=None)
        if mats: rep['operator_worst_relative_row_error'] = max(m_['worst_relative_row_error'] for m_ in mats); rep['operator_global_row_error'] = max(m_['global_row_error'] for m_ in mats)
except Exception as exc:
    rep['error'] = '{}: {}'.format(type(exc).__name__, str(exc)[:400])
rep['contact_events'] = {k: sorted({n for n, kind in events if kind == k}, reverse=True)[:12] for k in ('middle', 'strip')}; rep['contact_calls'] = len(events); import collections as _c; rep['contact_counts'] = sorted(_c.Counter(n for n, kind in events if kind != 'none').items(), reverse=True)[:40]; rep['contact_none_large'] = sorted({n for n, kind in events if kind == 'none'}, reverse=True)[:12]
if spike_info: rep['spike'] = {k: v for k, v in spike_info.items()}
rep['peak_mib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
open(out, 'w').write(json.dumps(rep, default=str))
print(json.dumps({k: rep.get(k) for k in ('error', 'dofs', 'backend', 'experiment', 'seconds', 'peak_mib', 'inverse_max_rank', 'far_max_rank', 'operator_bytes', 'inverse_bytes', 'field_error',
      'max_normwise', 'max_componentwise', 'max_codex_physical', 'max_codex_equilibrated', 'operator_worst_relative_row_error', 'operator_global_row_error', 'spike')}, default=str))
