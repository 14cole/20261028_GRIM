"""Accuracy-policy study (dense LU only, product code unchanged).
usage: pol.py GHOST_ROOT GEO FREQ UNITS OUT.json [etas=1e-12,1e-10,1e-8 ppw=N ppw2=M nang=361]
For each eta the delivered solution is replaced in memory by the first-order solution of (A + E) x = b with |E_ij| = eta |A_ij| and random phases
(a componentwise relative perturbation of the matrix, i.e. a solve whose backward error is about eta on every row), and the far field is compared
with the unperturbed dense result on the same mesh.  With ppw and ppw2, two meshes are compared (discretisation error)."""
import json, os, sys, warnings
from unittest.mock import patch
import numpy as np
root, geo, freq, units, out = sys.argv[1:6]; kw = dict(a.split('=', 1) for a in sys.argv[6:])
os.environ['GHOST_2D_MIRROR_LU'] = '0'; sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.linalg import sweep
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
base, directory = load_geometry_snapshot(geo, {}); nang = int(kw.get('nang', 361)); angles = np.linspace(0., 360., nang).tolist()
def run(snapshot):
    options = dict(basis_order=1, mesh_strategy='global', factorization='dense', assembly_threads=1, blas_threads=1, angle_batch_size=256, rhs_compression='off', dense_residual_storage='memory')
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        with execution_scope(options, limit_blas=True), compact_samples():
            r = solve_monostatic_rcs_2d(snapshot, [float(freq)], angles, material_base_dir=directory, geometry_units=units, compute_condition_number=True, strict_quality_gate=False)
    m = r['metadata']; return np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['samples']]).reshape(-1, 2), m
def metrics(test, ref):
    """Per channel (column): levels are relative to the channel peak of the reference."""
    res = {}; peak = np.max(abs(ref), axis=0); level = 20*np.log10(np.maximum(abs(ref), 1e-300)/peak); err = abs(test-ref)
    res['peak_normalised_complex'] = float(np.max(err/peak)); res['deepest_null_db'] = float(level.min())
    for floor in (-40, -80, -120):
        m = level >= floor
        db = abs(20*np.log10(np.maximum(abs(test), 1e-300)/np.maximum(abs(ref), 1e-300)))[m]; ph = abs(np.degrees(np.angle(test*np.conj(ref))))[m]
        res['max_db_above_%d' % floor] = float(db.max()); res['max_phase_deg_above_%d' % floor] = float(ph.max()); res['samples_above_%d' % floor] = int(m.sum())
    below = level < -80; res['samples_below_-80'] = int(below.sum())
    res['abs_error_below_-80_over_peak'] = float(np.max((err/peak)[below])) if below.any() else None
    res['pass_engineering'] = bool(res['max_db_above_-80'] <= 1e-5 and res['max_phase_deg_above_-80'] <= 1e-5 and (res['abs_error_below_-80_over_peak'] or 0) <= 1e-4*1.7453e-7)
    res['pass_field_1e-10'] = bool(res['peak_normalised_complex'] <= 1e-10); return res
rep = dict(geo=os.path.basename(geo), freq=float(freq), runs=[])
if 'ppw' in kw:
    a, ma = run(specified_mesh_snapshot(base, dict(panels_per_wavelength=float(kw['ppw'])))); b, mb = run(specified_mesh_snapshot(base, dict(panels_per_wavelength=float(kw['ppw2']))))
    rep['mesh'] = dict(ppw=[float(kw['ppw']), float(kw['ppw2'])], dofs=[ma.get('dense_linear_system_size') or ma.get('unknowns'), mb.get('dense_linear_system_size') or mb.get('unknowns')], **metrics(a, b))
else:
    ref, meta = run(base); rep.update(dofs=meta.get('dense_linear_system_size') or meta.get('unknowns'), condition=meta.get('condition_est') or meta.get('condition_number') or next((v for k, v in meta.items() if 'condition' in k and isinstance(v, float)), None))
    original = sweep.solve
    for eta in [float(e) for e in kw.get('etas', '1e-12,1e-10,1e-8').split(',')]:
        seen = {}
        def perturbed(factor, rhs, *a_, **k_):
            x = original(factor, rhs, *a_, **k_); A = np.asarray(factor.a); rng = np.random.default_rng(len(A))
            key = hash(A[:, :2].tobytes())  # one perturbation per linear system (two systems of equal size exist per run)
            if key not in seen: seen[key] = eta*abs(A)*np.exp(2j*np.pi*rng.random(A.shape))
            y = x - original(factor, seen[key] @ x, *a_, **k_); p, s = factor.backward_errors_by_column(y, rhs, rhs - A @ y)
            seen['physical'] = max(seen.get('physical', 0.), float(p.max())); seen['equilibrated'] = max(seen.get('equilibrated', 0.), float(s.max()))
            seen['forward'] = max(seen.get('forward', 0.), float(np.max(np.linalg.norm(y-x, axis=0)/np.linalg.norm(x, axis=0)))); return y
        with patch.object(sweep, 'solve', perturbed): test, _ = run(base)
        row = dict(eta=eta, realised_physical=seen['physical'], realised_equilibrated=seen['equilibrated'], solution_relative_change=seen['forward'], **metrics(test, ref)); rep['runs'].append(row)
        print(json.dumps(row), flush=True)
json.dump(rep, open(out, 'w'), indent=1, default=str); print(json.dumps({k: v for k, v in rep.items() if k != 'runs'}, default=str))
