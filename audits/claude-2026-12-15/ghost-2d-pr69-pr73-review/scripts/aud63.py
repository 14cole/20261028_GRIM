"""All-row audit of a compressed solve against same-mesh dense LU, for any geometry file (same method as the audit mode of
scripts/benchmark_twod_asymmetric.py: every compressed solution batch is checked on every row of the independently assembled dense matrix).
usage: aud63.py GHOST_ROOT GEO FREQ UNITS OUT.json [ppw=N degree=1 threads=1 env=NAME:VAL;NAME:VAL]"""
import hashlib, json, os, sys, resource, warnings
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
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw: snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
th = int(kw.get('threads', 1)); angles = np.arange(0., 360., 5.).tolist()
def run(method):
    options = dict(basis_order=int(kw.get('degree', 1)), mesh_strategy='global', factorization=method, assembly_threads=th, blas_threads=th,
                   angle_batch_size=48, rhs_compression='auto', dense_residual_storage='memory')
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        with execution_scope(options, limit_blas=True), compact_samples():
            r = solve_monostatic_rcs_2d(snapshot, [float(freq)], angles, material_base_dir=directory, geometry_units=units, compute_condition_number=True, strict_quality_gate=False)
    f = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['samples']])
    return r['metadata'], f, [str(x.message)[:160] for x in w]
original = sweep.solve; batches, checks = [], []
def capture(factor, rhs, *a, **k):
    x = original(factor, rhs, *a, **k); batches.append((rhs.copy(), x.copy())); return x
def verify(factor, rhs, *a, **k):
    saved, x = batches[len(checks)]
    np.testing.assert_allclose(saved, rhs, rtol=1e-13, atol=0.)
    physical, scaled = factor.backward_errors_by_column(x, rhs, rhs - factor.a @ x)
    exact = original(factor, rhs, *a, **k)
    checks.append(dict(rows=rhs.shape[0], columns=rhs.shape[1], physical=float(np.max(physical)), equilibrated=float(np.max(scaled)),
                       relative_solution_l2=float(np.linalg.norm(x-exact)/np.linalg.norm(exact)))); return exact
rep = dict(geo=os.path.basename(geo), freq=freq, kw=kw)
try:
    with patch.object(sweep, 'solve', capture): meta, fields, warn = run('compressed')
    cf = meta.get('compressed_factors') or []
    rep.update(dofs=meta.get('dense_largest_system'), backend=meta.get('linear_backend'), gate=meta['quality_gate']['passed'], condition=meta.get('condition_est_max'), warnings=warn,
               operators=[(f.get('compressed') or {}).get('operator') for f in cf], fallback=[(f.get('compressed') or {}).get('hmatrix_fallback') for f in cf],
               sheet_pair=[(f.get('compressed') or {}).get('sheet_partner_storage') for f in cf], spooled_bytes=[(f.get('compressed') or {}).get('spooled_bytes') for f in cf],
               projection=[(f.get('compressed') or {}).get('projection_check') for f in cf], max_rank=[(f.get('compressed') or {}).get('max_rank') for f in cf],
               sampled_backward_error=[f.get('max_sampled_backward_error') for f in cf], field_sha=hashlib.sha256(fields.tobytes()).hexdigest(),
               stages=(meta.get('runtime_profile') or {}).get('stage_seconds'))
    with patch.object(sweep, 'solve', verify): dmeta, reference, _ = run('dense')
    rep['dense_backend'] = dmeta.get('linear_backend'); rep['dense_sha'] = hashlib.sha256(reference.reshape(-1).tobytes()).hexdigest()
    if len(checks) != len(batches) or sum(c['columns'] for c in checks) != len(fields): raise RuntimeError('Incomplete all-row audit: %d/%d batches' % (len(checks), len(batches)))
    peak = np.max(abs(reference.reshape(-1, 2)), axis=0); delta = np.max(abs((fields-reference).reshape(-1, 2)), axis=0)
    rep.update(checks=checks, physical=max(c['physical'] for c in checks), equilibrated=max(c['equilibrated'] for c in checks), solution_l2=max(c['relative_solution_l2'] for c in checks),
               field_error=dict(zip(('VV', 'HH'), (delta/peak).tolist())), error=None)
    if 'save' in kw: np.savez(kw['save'], fields=fields, reference=reference)
except Exception as exc:
    rep['error'] = '%s: %s' % (type(exc).__name__, str(exc)[:300])
rep['peak_mib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps({k: v for k, v in rep.items() if k not in ('checks', 'stages')}))
