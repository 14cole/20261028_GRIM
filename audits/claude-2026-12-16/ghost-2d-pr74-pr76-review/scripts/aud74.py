"""All-row audit of a compressed solve against same-mesh dense LU, plus a measurement of the dense reference's own rounding error.
After the usual audit (see aud63.py) the dense solve is repeated with each solution improved by two steps of iterative refinement whose
residual b - A x is formed in 80-bit extended precision.  Far fields from (compressed), (dense LU) and (dense LU, refined) are compared.
usage: aud74.py VARIANT(none|flip_both|flip_outer|flip_core) GHOST_ROOT GEO FREQ UNITS OUT.json [ppw=N degree=1 threads=1 env=NAME:VAL;NAME:VAL]"""
import hashlib, json, os, sys, resource, time, warnings
from unittest.mock import patch
import numpy as np
variant, root, geo, freq, units, out = sys.argv[1:7]; kw = dict(a.split('=', 1) for a in sys.argv[7:])
os.environ['GHOST_2D_MIRROR_LU'] = '0'
for item in filter(None, kw.get('env', '').split(';')): os.environ[item.split(':', 1)[0]] = item.split(':', 1)[1]
sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.linalg import sweep
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.formulations import combined_regions as cr
if variant != 'none':
    original_couplings = cr.couplings
    def patched(mesh, layout):
        if 'combined_couplings' in layout: return layout['combined_couplings']
        result = original_couplings(mesh, layout); interfaces = layout['ifaces']
        cores = [i for i, f in enumerate(interfaces) if min(f['r_m'], f['r_p']) < 0]
        for (mi, rid) in list(result):
            if layout['region_props'][rid]['has_incident']: continue
            core = mi in cores
            if variant == 'flip_both' or (variant == 'flip_core' and core) or (variant == 'flip_outer' and not core): result[mi, rid] = -result[mi, rid]
        return result
    cr.couplings = patched
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw: snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
th = int(kw.get('threads', 1)); angles = np.arange(0., 360., 5.).tolist()
def run(method):
    options = dict(basis_order=int(kw.get('degree', 1)), mesh_strategy='global', factorization=method, assembly_threads=th, blas_threads=th,
                   angle_batch_size=48, rhs_compression='auto', dense_residual_storage='memory')
    t0 = time.perf_counter()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        with execution_scope(options, limit_blas=True), compact_samples():
            r = solve_monostatic_rcs_2d(snapshot, [float(freq)], angles, material_base_dir=directory, geometry_units=units, compute_condition_number=True, strict_quality_gate=False)
    f = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['samples']])
    return r['metadata'], f, time.perf_counter()-t0
original = sweep.solve; batches, checks, refined = [], [], []
def capture(factor, rhs, *a, **k):
    x = original(factor, rhs, *a, **k); batches.append((rhs.copy(), x.copy())); return x
def verify(factor, rhs, *a, **k):
    saved, x = batches[len(checks)]
    np.testing.assert_allclose(saved, rhs, rtol=1e-13, atol=0.)
    physical, scaled = factor.backward_errors_by_column(x, rhs, rhs - factor.a @ x)
    exact = original(factor, rhs, *a, **k)
    dp, ds = factor.backward_errors_by_column(exact, rhs, rhs - factor.a @ exact)
    checks.append(dict(rows=rhs.shape[0], columns=rhs.shape[1], physical=float(np.max(physical)), equilibrated=float(np.max(scaled)), columns_over_1e12=int(np.sum(np.asarray(scaled) > 1e-12)),
                       dense_physical=float(np.max(dp)), dense_equilibrated=float(np.max(ds)), relative_solution_l2=float(np.linalg.norm(x-exact)/np.linalg.norm(exact)))); return exact
wide = {}; noisy = {}; alive = []; rng = np.random.default_rng(7); EPS_A = float(kw.get('perturb', 2e-13))
import scipy.linalg as sla
def perturb(factor, rhs, *a, **k):
    original(factor, rhs, *a, **k)          # keeps the solver's own bookkeeping; its solution is replaced below
    if id(factor) not in noisy:
        alive.append(factor)
        A = np.asarray(factor.a); noisy[id(factor)] = sla.lu_factor(A*(1+EPS_A*rng.standard_normal(A.shape)), check_finite=False)
    return sla.lu_solve(noisy[id(factor)], rhs, check_finite=False)
def refine(factor, rhs, *a, **k):
    alive.append(factor); x = original(factor, rhs, *a, **k); A = wide.setdefault(id(factor), np.asarray(factor.a).astype(np.clongdouble)); b = rhs.astype(np.clongdouble); x0 = x.copy(); steps = []
    for _ in range(2):
        r = (b - A @ x.astype(np.clongdouble)).astype(np.complex128); dx = original(factor, r, *a, **k); x = x + dx; steps.append(float(np.linalg.norm(dx)/np.linalg.norm(x)))
    saved, xc = batches[len(refined)]
    refined.append(dict(dense_lu_forward_error=float(np.linalg.norm(x0-x)/np.linalg.norm(x)), compressed_forward_error=float(np.linalg.norm(xc-x)/np.linalg.norm(x)), correction_norms=steps)); return x
rep = dict(geo=os.path.basename(geo), freq=freq, kw=kw, variant=variant)
try:
    with patch.object(sweep, 'solve', capture): meta, fields, seconds = run('compressed')
    cf = meta.get('compressed_factors') or []; C = lambda k_: [(f.get('compressed') or {}).get(k_) for f in cf]
    rep.update(dofs=meta.get('dense_largest_system'), backend=meta.get('linear_backend'), gate=meta['quality_gate']['passed'], condition=meta.get('condition_est_max'),
               used=meta.get('core_coating_used'), absorbing_used=meta.get('absorbing_coating_used'), compressed_seconds=seconds, compressed_peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
               operators=C('operator'), max_rank=C('max_rank'), retained_bytes=C('retained_bytes'), spooled_bytes=C('spooled_bytes'), compressed_keys=sorted((cf[0].get('compressed') or {}).keys()) if cf else None,
               factor_keys=sorted(cf[0].keys()) if cf else None, preconditioners=[[(p.get('max_rank'), p.get('retained_bytes')) for p in (f.get('preconditioners') or [])] for f in cf],
               sampled_backward_error=[f.get('max_sampled_backward_error') for f in cf], field_sha=hashlib.sha256(fields.tobytes()).hexdigest(), stages=(meta.get('runtime_profile') or {}).get('stage_seconds'))
    with patch.object(sweep, 'solve', verify): dmeta, reference, dsec = run('dense')
    rep['dense_seconds'] = dsec
    if len(checks) != len(batches) or sum(c['columns'] for c in checks) != len(fields): raise RuntimeError('Incomplete all-row audit')
    with patch.object(sweep, 'solve', refine): _, better, _ = run('dense')
    wide.clear()
    with patch.object(sweep, 'solve', perturb): _, shaken, _ = run('dense')
    def rel(a, b): return dict(zip(('VV', 'HH'), (np.max(abs((a-b).reshape(-1, 2)), axis=0)/np.max(abs(b.reshape(-1, 2)), axis=0)).tolist()))
    rep.update(checks=checks, refined=refined, physical=max(c['physical'] for c in checks), equilibrated=max(c['equilibrated'] for c in checks), columns_over_1e12=sum(c['columns_over_1e12'] for c in checks),
               columns=sum(c['columns'] for c in checks), dense_physical=max(c['dense_physical'] for c in checks), dense_equilibrated=max(c['dense_equilibrated'] for c in checks),
               field_compressed_vs_dense=rel(fields, reference), field_compressed_vs_refined=rel(fields, better), field_dense_vs_refined=rel(reference, better), field_perturbed_matrix_vs_refined=rel(shaken, better), matrix_perturbation=EPS_A,
               dense_lu_forward_error=max(r['dense_lu_forward_error'] for r in refined), compressed_forward_error=max(r['compressed_forward_error'] for r in refined), error=None)
    if 'save' in kw: np.savez(kw['save'], fields=fields, reference=reference, refined=better)
except Exception as exc:
    import traceback; rep['error'] = '%s: %s' % (type(exc).__name__, str(exc)[:300]); rep['trace'] = traceback.format_exc()[-800:]
rep['peak_mib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps({k: v for k, v in rep.items() if k not in ('checks', 'stages', 'refined', 'compressed_keys', 'factor_keys')}))
