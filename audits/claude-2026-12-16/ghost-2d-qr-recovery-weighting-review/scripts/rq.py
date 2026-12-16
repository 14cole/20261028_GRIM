"""Angular-reconstruction audit: delivered solutions of a hierarchical (H-matrix) solve are checked on every row against the same-mesh dense operator.
usage: rq.py GHOST_ROOT GEO FREQ UNITS OUT.json [rhs=off|auto|on qr=base|support batch=256 nang=361 degree=1 ppw=N env=NAME:VAL;... dense=1]
qr=support replaces (in memory, in this process only) the QR helper by one that factors only the rows that are not exactly zero.
For each batch: r_A = b - A x (dense), r_H = b - H x (compressed operator), so (H - A) x = r_A - r_H."""
import json, os, sys, resource, time, warnings
from unittest.mock import patch
import numpy as np
root, geo, freq, units, out = sys.argv[1:6]; kw = dict(a.split('=', 1) for a in sys.argv[6:])
os.environ['GHOST_2D_MIRROR_LU'] = '0'
for item in filter(None, kw.get('env', '').split(';')): os.environ[item.split(':', 1)[0]] = item.split(':', 1)[1]
sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.linalg import sweep
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_bistatic_rcs_2d
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw: snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
nang = int(kw.get('nang', 361)); angles = np.linspace(0., 360., nang).tolist() if nang == 361 else np.arange(0., 360., 360./nang).tolist()
def null_grid(theta0=27.311329272204684):
    # observation grid of the bistatic null study: 1 degree steps plus geometric refinement around the two null directions
    shifts = np.r_[0., np.geomspace(1.e-7, .02, 34), -np.geomspace(1.e-7, .02, 34)]
    return np.unique(np.r_[np.arange(0., 360., 1.), theta0+shifts, 360.-theta0-shifts])
bistatic = 'bistatic' in kw
if bistatic: angles = null_grid().tolist() if kw['bistatic'] == 'null' else np.arange(0., 360., float(kw['bistatic'])).tolist()
batch = int(kw.get('batch', 256)); qrlog = []; caplog = []
from ghost_backend.compressed import hmatrix as _hm
_base_mult = _hm._fit_multiplier
def _mult(peaks):
    cap = float(kw.get('cap', 8)); peaks = np.asarray(peaks, float); largest = float(peaks.max()) if peaks.size else 0.
    if largest == 0.: return np.ones_like(peaks)
    floor = max(largest/(4*cap*cap), np.finfo(float).tiny); m = np.clip(.5*np.sqrt(largest/np.maximum(peaks, floor)), 1., cap)
    caplog.append(dict(n=int(peaks.size), at_8_or_more=int((m >= 8).sum()), at_cap=int((m >= cap).sum()), above_1=int((m > 1).sum()), peak_ratio=float(largest/max(peaks.min(), 1e-300)))); return m
_hm._fit_multiplier = _mult
# Research variants of the weighted fit, in memory only (my own implementation of the definitions in the kit's README):
#   R  the extra row multiplier (1..8) is squared (1..64); columns unchanged      M  the extra row multiplier to the power 1.5
#   U  paired-density sampling switched off                                       C  extra row AND column multipliers squared (my addition)
variant = kw.get('variant', ''); variant_log = []
if variant in ('R', 'M', 'C'):
    _fit_scales0 = _hm._fit_scales
    def _fit_scales(target):
        rows, cols = _fit_scales0(target); wr = rows/target.compression_rows; wc = cols/target.compression_columns
        variant_log.append([float(wr.min()), float(wr.max()), float(np.mean(wr >= 7.9999)), float(wc.max())])
        return rows*(wr if variant in ('R', 'C') else np.sqrt(wr)), cols*(wc if variant == 'C' else 1.)
    _hm._fit_scales = _fit_scales
elif variant == 'U': _hm._paired_densities = lambda targets: False
elif variant: raise SystemExit('unknown variant')
if 'seed' in kw:
    # fixed validation-row stream (harness only), so that paired runs draw the same sample rows
    import random as _random
    from types import SimpleNamespace as _NS
    _hm.secrets = _NS(randbits=_random.Random(int(kw['seed'])).getrandbits)
base_qr = sweep._qr_basis
def support_qr(value, threshold, max_rank=None):
    rows = np.any(value != 0, axis=1); qrlog.append((int(rows.sum()), len(rows), value.shape[1]))
    if rows.all(): return base_qr(value, threshold, max_rank)
    q, rec = base_qr(np.ascontiguousarray(value[rows]), threshold, max_rank)
    if q is None: return None, None
    full = np.zeros((len(value), q.shape[1]), complex); full[rows] = q; return full, rec
def logged_qr(value, threshold, max_rank=None):
    rows = np.any(value != 0, axis=1); qrlog.append((int(rows.sum()), len(rows), value.shape[1])); return base_qr(value, threshold, max_rank)
sweep._qr_basis = support_qr if kw.get('qr', 'base') == 'support' else logged_qr
if kw.get('supportall') == '1':
    # in memory only: let every factor class take the support-aware QR path of the research patch (tree must contain the patch)
    from ghost_backend.compressed.factor import CompressedFactor as _CF
    from ghost_backend.linalg.dense import DenseFactor as _DF
    _CF.support_qr = True; _DF.support_qr = True
eqlog = []
if 'eqall' in kw:
    # Research prototype: the tiled factor applies its existing sheet-only equilibrated check and correction to every geometry,
    # with up to eqall correction passes on the retained operator; nothing is raised, the history is recorded.
    from ghost_backend.compressed.factor import CompressedFactor as _CF
    _passes = int(kw['eqall']); _orig_solve = _CF.solve
    def _rec(self, x, b, residual): return np.maximum(self.physical_errors(x, b, residual), self._sheet_errors(x, b, residual)), None
    def _refine(self, x, b, residual):
        hist = [float(np.max(self._sheet_errors(x, b, residual)))]
        for _ in range(_passes):
            if hist[-1] <= 1e-12: break
            x -= self.factor.apply(residual, solve=True, trans=0); np.subtract(self.a.matmul(x), b, out=residual)
            hist.append(float(np.max(self._sheet_errors(x, b, residual))))
        eqlog.append(hist)
    def _solve(self, rhs):
        self.a.sheet_dielectric = True; return _orig_solve(self, rhs)
    _CF.reconstruction_errors = _rec; _CF._sheet_refine = _refine; _CF.solve = _solve
if 'tiletol' in kw:
    # Research prototype: the tiled operator is fitted to a different relative tolerance (product default 1e-14).
    from ghost_backend.compressed.operator import StreamedOperator as _CO
    _co_init = _CO.__init__
    def _init(self, *a, **k):
        if len(a) < 4: k['tolerance'] = float(kw['tiletol'])
        return _co_init(self, *a, **k)
    _CO.__init__ = _init
if 'fit' in kw:
    # Research prototype: hierarchical fit tolerance replaced in memory (the solve and validation limits are untouched).
    from ghost_backend.compressed import hmatrix as _hmf
    _hmf.fit_tolerance = lambda oracle: float(kw['fit'])
if kw.get('tileshare') == '1':
    # Research prototype: the tiled factor uses the support-aware proposal (patch 01) and the all-row equilibrated
    # check with one correction on the retained operator (patch 02's _checked_refine) for every geometry.
    from ghost_backend.compressed.factor import CompressedFactor as _CFs
    _CFs.support_qr = True; _share_solve = _CFs.solve
    def _share_refine(self, x, b, residual): self._checked_refine(x, b, residual, sheet=False)
    def _share(self, rhs):
        self.a.sheet_dielectric = True; return _share_solve(self, rhs)
    _CFs._sheet_refine = _share_refine; _CFs.solve = _share
tile_rows = []; tile_pass = [1]
if kw.get('tilerows') == '1':
    # Research prototype: tiles are compressed in row-equilibrated units.  Pass 1 builds the product operator and records
    # its row maxima; pass 2 rebuilds with compression row multipliers 1/row_max and unit column multipliers.
    # The pair assembly (polarization_cache.build_pair) constructs both operators and then calls tile_processes.prepare.
    from ghost_backend.compressed.operator import StreamedOperator as _SO
    from ghost_backend.compressed import tile_processes as _tp, polarization_cache as _pc
    _so_final = _SO.finalize; _tp_prepare = _tp.prepare; _pc_pilot = _pc.take_pilot; _so_count = [0]; tile_applied = []
    def _final(self, oracle):
        result = _so_final(self, oracle)
        if tile_pass[0] == 1: tile_rows.append(np.array(self.row_max, float))
        return result
    def _prepare(oracle, operators):
        if tile_pass[0] == 2:
            for op in operators:
                scale = tile_rows[_so_count[0]]; assert len(scale) == op.n
                op.compression_rows[:] = 1./np.where(scale > 0, scale, 1.); op.compression_columns[:] = 1.; _so_count[0] += 1
                tile_applied.append([float(op.compression_rows.min()), float(op.compression_rows.max())])
        return _tp_prepare(oracle, operators)
    _SO.finalize = _final; _tp.prepare = _prepare
    _pc.take_pilot = lambda op, i, j: None if tile_pass[0] == 2 else _pc_pilot(op, i, j)
defect_log = []
if 'tiledefect' in kw:
    # fault injection, in memory only, into the first tiled operator that has compressed tiles in memory:
    #   in:D / out:D   one compressed tile is multiplied by (1+D) with its checksum kept consistent and its recorded error unchanged;
    #                  "in" = its rows are among the rows the validation will choose, "out" = none of its rows are
    #   sample         one validation value is changed after sealing        samplecrc   same, and the seal is recomputed
    from ghost_backend.compressed import operator as _opm
    _SO2 = _opm.StreamedOperator; _fin2 = _SO2.finalize; _mode = kw['tiledefect'].split(':'); _done = [False]
    def _defect_final(self, oracle):
        usable = (not _done[0]) and self.compressed and all(p is not None and not isinstance(p, (bytes, str)) for p in self.tiles.values())
        if usable and _mode[0] in ('in', 'out'):
            score = self.row_error/np.maximum(self.row_max, 1e-300)
            count = min(_opm.validation_capacity(self.n), max(min(64, (self.n+31)//32), np.count_nonzero(score > 1e-12)))
            ids = set(np.argsort(-score, kind='stable')[:count].tolist()); best = None
            for (i, j), p in self.tiles.items():
                if i == j or p[1] is None or not p[0].shape[1]: continue
                hit = len(ids.intersection(self.groups[i].tolist()))
                key = (hit, np.linalg.norm(p[0]@p[1])) if _mode[0] == 'in' else (-hit, np.linalg.norm(p[0]@p[1]))
                if (_mode[0] == 'in' or hit == 0) and (best is None or key > best[0]): best = (key, i, j, hit)
            if best is not None:
                _, i, j, hit = best; p = self.tiles[i, j]; self.tiles[i, j] = (p[0]*(1+float(_mode[1])), p[1])
                if self._tile_checksums is not None: self._tile_checksums[i, j] = _opm._tile_crc(i, j, self.tiles[i, j])
                defect_log.append(dict(mode=_mode[0], tile=[int(i), int(j)], rows_in_validation=int(hit), validation_rows=int(count), tile_rows=int(len(self.groups[i])),
                    relative=float(_mode[1]), tile_norm=float(np.linalg.norm(p[0]@p[1])), unknowns=int(self.n))); _done[0] = True
        result = _fin2(self, oracle)
        if usable and _mode[0] in ('sample', 'samplecrc') and self.validation is not None:
            self.validation[1][0, 0] += 1.
            if _mode[0] == 'samplecrc': self._validation_crc = self._validation_signature()
            defect_log.append(dict(mode=_mode[0], unknowns=int(self.n))); _done[0] = True
        return result
    _SO2.finalize = _defect_final
sample_log = []
if kw.get('nosample') == '1':
    # measurement only: the new tiled sample check is evaluated and logged, but does not take part in acceptance
    from ghost_backend.compressed import factor as _cf2
    _tse = _cf2.CompressedFactor._tile_sampled_errors
    def _logged_tse(self, x, b):
        e = _tse(self, x, b)
        if e is not None: sample_log.append(float(np.max(e)))
        return None
    _cf2.CompressedFactor._tile_sampled_errors = _logged_tse
if kw.get('failcorr') == '1':
    # injection, in memory only: the retained correction of the hierarchical factor fails its check whenever it is needed
    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor as _HF
    from ghost_backend.compressed import factor as _cf
    _hf_refine = _HF._checked_refine; failcorr_log = []
    def _failing(self, x, b, residual, *, sheet):
        before = float(np.max(self._sheet_errors(x, b, residual)))
        if before > _cf.SOLVE_BACKWARD_ERROR_LIMIT and not sheet:
            failcorr_log.append(before); raise self._sheet_rejection('Retained correction failed its backward error checks. (injected)')
        return _hf_refine(self, x, b, residual, sheet=sheet)
    _HF._checked_refine = _failing
if kw.get('reject') == 'assembly':
    # in memory only: the hierarchical assembly rejects its first interaction list, so Automatic recovers with tiles
    def _rejecting(*a, **k): raise _hm.HMatrixRejected('forced rejection for the fallback study')
    _hm.cross_approximation = _rejecting
warned = []; cpu_seconds = {}
def run(method, rhs):
    options = dict(basis_order=int(kw.get('degree', 1)), mesh_strategy='global', factorization=method, assembly_threads=int(kw.get('threads', 1)), blas_threads=1,
                   angle_batch_size=batch, rhs_compression=rhs, dense_residual_storage='memory')
    t0 = time.perf_counter(); c0 = time.process_time()
    with warnings.catch_warnings(record=True) as _w:
        warnings.simplefilter('always')
        with execution_scope(options, limit_blas=True), compact_samples():
            common = dict(material_base_dir=directory, geometry_units=units, compute_condition_number=True, strict_quality_gate=False)
            r = solve_bistatic_rcs_2d(snapshot, [float(freq)], [float(kw.get('inc', 0.))], angles, **common) if bistatic else solve_monostatic_rcs_2d(snapshot, [float(freq)], angles, **common)
    warned.extend(sorted({str(x.message)[:160] for x in _w}))
    f = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['samples']])
    cpu_seconds[method] = time.process_time()-c0
    return r['metadata'], f, time.perf_counter()-t0
original = sweep.solve; batches, checks = [], []
def capture(factor, rhs, *a, **k):
    x = original(factor, rhs, *a, **k); hx = factor.a @ x; native = {}
    try:
        e, s = factor.reconstruction_errors(x, rhs, hx - rhs); native = dict(native=float(np.max(e)), sampled=float(np.max(s)) if s is not None else None,
            native_physical=float(np.max(factor.physical_errors(x, rhs, hx - rhs))))
    except Exception as exc: native = dict(native_error=str(exc)[:80])
    try:
        from ghost_backend.linalg.workspace import equilibrated_backward_errors as _eqr
        native['retained_equilibrated_by_operator_scaling'] = float(np.max(_eqr(x, rhs, hx - rhs, factor.a.equilibrate())))
    except Exception as exc: native['retained_eq_error'] = str(exc)[:80]
    try:
        rs, sden = factor._dimensionless_denominator(x, rhs); native['_scale'] = (np.array(rs), np.array(sden), np.array(factor.a.order[factor.a.sample_rows]))
    except Exception as exc: native['scale_error'] = str(exc)[:80]
    if 'resample' in kw:
        # sample-based decision rule, reseeded: the retained operator's own equilibration and tree, my seeds (1000, 1001, ...)
        try:
            mat = factor.a; cnt = len(mat.sample_rows); m = int(kw['resample'])
            tree_sets = np.stack([mat.order[_hm._validation_rows(mat.tree, cnt, np.random.default_rng(1000+q))] for q in range(m)])
            flat_sets = np.stack([np.random.default_rng(5000+q).choice(mat.n, cnt, replace=False) for q in range(m)])
            native['_resample'] = (tree_sets, flat_sets, *[np.array(v) for v in mat.equilibrate()])
        except Exception as exc: native['resample_error'] = str(exc)[:120]
    batches.append((rhs.copy(), x.copy(), hx, native)); return x
def oettli(A_abs, x, b, r, rows):
    d = A_abs[rows] @ abs(x) + abs(b[rows]); return float(np.max(abs(r[rows]) / np.maximum(d, 1e-300))) if rows.any() else 0.
absA = {}
def verify(factor, rhs, *a, **k):
    b, x, hx, native = batches[len(checks)]
    np.testing.assert_allclose(b, rhs, rtol=1e-13, atol=0.)
    A = np.asarray(factor.a); rA = rhs - A @ x; rH = rhs - hx; op = rA - rH
    physical, scaled = factor.backward_errors_by_column(x, rhs, rA)
    exact = original(factor, rhs, *a, **k)
    dp, ds = factor.backward_errors_by_column(exact, rhs, rhs - A @ exact)
    native = dict(native); sc = native.pop('_scale', None); extra = {}
    rsm = native.pop('_resample', None)
    if rsm is not None:
        tree_sets, flat_sets, er, ec, en = rsm
        den = en*np.sum(abs(x)*ec[:, None], axis=0) + np.sum(abs(rhs)/er[:, None], axis=0); point = abs(rA)/er[:, None]/den
        total = point.sum(axis=0); actual = scaled > 1e-12; res = dict(samples=int(tree_sets.shape[1]), selections=int(tree_sets.shape[0]), misses=int(actual.sum()), peak=float(scaled.max()), operator_metric_peak=float(total.max()))
        for nm, sets in (('tree', tree_sets), ('uniform', flat_sets)):
            est = np.stack([point[ix].sum(axis=0)*len(er)/len(ix) for ix in sets]); ratio = est.max(axis=1)/total.max()
            res[nm] = dict(peak_estimate_over_truth=[float(np.min(ratio)), float(np.median(ratio)), float(np.max(ratio))])
            for target in (1e-12, 8e-13, 5e-13, 2.5e-13):
                res[nm][str(target)] = dict(missed=np.sum((est <= target) & actual, axis=1).tolist(), extra=np.sum((est > target) & ~actual, axis=1).tolist(), would_trigger=np.any(est > target, axis=1).tolist())
        native['resample'] = res
    if sc is not None:
        rs, sden, samp = sc; v = abs(rA)*rs[:, None]/sden; extra = dict(native_metric_all_rows_dense=float(v.max()), native_metric_sample_rows_dense=float(v[samp].max()), sample_rows=len(samp),
            sample_rows_with_zero_rhs=int((~np.any(rhs != 0, axis=1))[samp].sum()))
    cs = getattr(factor, '_condition_scaling', None)
    if cs is not None:
        w = abs(rA)/np.asarray(cs[0])[:, None]; j = int(np.argmax(scaled)); z0 = ~np.any(rhs != 0, axis=1)
        extra.update(equilibrated_numerator_share_zero_rhs_rows=float(w[z0, j].sum()/max(w[:, j].sum(), 1e-300)), row_scale_range=[float(np.min(cs[0])), float(np.max(cs[0]))],
            row_scale_median_zero_rhs_rows=float(np.median(np.asarray(cs[0])[z0])) if z0.any() else None, row_scale_median_support_rows=float(np.median(np.asarray(cs[0])[~z0])))
    if cs is not None:
        from ghost_backend.linalg.workspace import equilibrated_backward_errors as _eq
        extra.update(equilibrated_of_retained_system_residual=float(np.max(_eq(x, rhs, rH, cs))), equilibrated_of_operator_term=float(np.max(_eq(x, rhs, op, cs))))
    AA = absA.setdefault(id(factor), (factor, abs(A)))[1]; zr = ~np.any(rhs != 0, axis=1)
    n = lambda v: float(np.linalg.norm(v)); bn = n(rhs)
    checks.append(dict(rows=rhs.shape[0], columns=rhs.shape[1], zero_rhs_rows=int(zr.sum()), physical=float(np.max(physical)), equilibrated=float(np.max(scaled)),
        columns_over_1e12=int(np.sum(np.maximum(physical, scaled) > 1e-12)), dense_physical=float(np.max(dp)), dense_equilibrated=float(np.max(ds)),
        rA=n(rA)/bn, rH=n(rH)/bn, operator_term=n(op)/bn, rA_zero_rows=n(rA[zr])/bn, rH_zero_rows=n(rH[zr])/bn, op_zero_rows=n(op[zr])/bn,
        componentwise_zero_rows=oettli(AA, x, rhs, rA, zr), componentwise_support_rows=oettli(AA, x, rhs, rA, ~zr),
        forward=n(x-exact)/n(exact), **native, **extra)); return exact
rep = dict(geo=os.path.basename(geo), freq=freq, kw=kw)
try:
    if kw.get('tilerows') == '1':
        run(kw.get('method', 'compressed'), kw.get('rhs', 'auto')); tile_pass[0] = 2; _so_count[0] = 0; warned.clear()
    if kw.get('bench') == '1': meta, fields, seconds = run(kw.get('method', 'compressed'), kw.get('rhs', 'auto'))   # timing run: no capture hook at all
    else:
        with patch.object(sweep, 'solve', capture): meta, fields, seconds = run(kw.get('method', 'compressed'), kw.get('rhs', 'auto'))
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    cf = meta.get('compressed_factors') or []; C = lambda k_: [(f.get('compressed') or {}).get(k_) for f in cf]
    rep.update(warnings=warned[:], fallback={k_: v for k_, v in meta.items() if 'fallback' in k_ or 'recover' in k_ or 'reject' in k_}, field_values=[[z.real, z.imag] for z in fields.tolist()], dofs=meta.get('dense_largest_system'), backend=meta.get('linear_backend'), gate=meta['quality_gate']['passed'], condition=meta.get('condition_est_max'),
        seconds=seconds, peak_mib=peak, operators=C('operator'), max_rank=C('max_rank'), retained_bytes=C('retained_bytes'), tolerance=C('tolerance'),
        sweep=[f.get('sweep_compression') for f in cf], sampled_backward_error=[f.get('max_sampled_backward_error') for f in cf], tightened=[f.get('tightened_operator_tolerance') for f in cf],
        stages=(meta.get('runtime_profile') or {}).get('stage_seconds'), qr_calls=qrlog[:], fit_weights=caplog[:], factors=[{k_: v for k_, v in f.items() if not isinstance(v, (dict, list))} for f in cf],
        forecast=[{k_: v for k_, v in (f.get('memory_forecast_observation') or {}).items() if k_ != 'peak_note'} for f in cf], inverse=[f.get('preconditioners') for f in cf],
        compressed=[{k_: v for k_, v in (f.get('compressed') or {}).items() if not isinstance(v, (dict, list))} for f in cf])
    if kw.get('dense', '1') == '1':
        sweep._qr_basis = base_qr
        with patch.object(sweep, 'solve', verify): dmeta, reference, dsec = run('dense', 'off')
        if len(checks) != len(batches): raise RuntimeError('Incomplete audit')
        M = lambda k_: max(c[k_] for c in checks)
        rel = (np.max(abs((fields-reference).reshape(-1, 2)), axis=0)/np.max(abs(reference.reshape(-1, 2)), axis=0)).tolist()
        rep.update(checks=checks, physical=M('physical'), equilibrated=M('equilibrated'), columns_over_1e12=sum(c['columns_over_1e12'] for c in checks), columns=sum(c['columns'] for c in checks),
            dense_equilibrated=M('dense_equilibrated'), field=rel, reference_values=[[z.real, z.imag] for z in reference.tolist()], rA=M('rA'), rH=M('rH'), operator_term=M('operator_term'), cw_zero=M('componentwise_zero_rows'), cw_support=M('componentwise_support_rows'),
            native=max((c.get('native') or 0) for c in checks), forward=M('forward'), dense_seconds=dsec)
    rep['error'] = None
except Exception as exc:
    import traceback; rep['error'] = '%s: %s' % (type(exc).__name__, str(exc)[:300]); rep['trace'] = traceback.format_exc()[-900:]
rep['tiledefect'] = defect_log; rep['sample_check_values'] = sample_log; rep['variant'] = variant; rep['variant_weights'] = variant_log; rep['tile_row_scaling'] = globals().get('tile_applied'); rep['failcorr'] = globals().get('failcorr_log'); rep['eqall_history'] = eqlog; rep['cpu_seconds'] = cpu_seconds; json.dump(rep, open(out, 'w'), indent=1, default=str); print(json.dumps({k: v for k, v in rep.items() if k not in ('checks', 'stages', 'qr_calls', 'factors', 'compressed', 'forecast', 'inverse', 'fit_weights', 'field_values')}, default=str))
