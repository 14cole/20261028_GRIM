"""Review driver: one solve in a fresh process against a chosen GHOST tree.
usage: rv_run.py ROOT GEO FREQ_GHZ UNITS METHOD OUT.npz [key=value ...]
keys: degree ppw threads mirror step(angle step) bistatic(obs step) batch cond strict storage env.X=Y
"""
import json, os, sys, time, resource
from pathlib import Path
import numpy as np
root, geo, freq, units, method, out = sys.argv[1:7]
kw = dict(a.split('=', 1) for a in sys.argv[7:])
for k in list(kw):
    if k.startswith('env.'):
        os.environ[k[4:]] = kw.pop(k)
os.environ['GHOST_2D_MIRROR_LU'] = kw.get('mirror', '0')
sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_bistatic_rcs_2d
threads = int(kw.get('threads', 1)); degree = int(kw.get('degree', 1))
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw:
    snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
angles = np.arange(0., 360., float(kw.get('step', 5.))).tolist()
freqs = [float(f) for f in freq.split(',')]
options = dict(basis_order=degree, mesh_strategy='global', factorization=method, assembly_threads=threads,
               blas_threads=threads, angle_batch_size=int(kw.get('batch', 48)), rhs_compression=kw.get('rhsc', 'auto'),
               dense_residual_storage=kw.get('storage', 'memory'))
t0 = time.perf_counter(); err = None; result = None
try:
    with execution_scope(options, limit_blas=True), compact_samples():
        if 'bistatic' in kw:
            obs = np.arange(0., 360., float(kw['bistatic'])).tolist()
            result = solve_bistatic_rcs_2d(snapshot, freqs, angles, obs, material_base_dir=directory,
                geometry_units=units, compute_condition_number=kw.get('cond', '1') == '1',
                strict_quality_gate=kw.get('strict', '0') == '1')
        else:
            result = solve_monostatic_rcs_2d(snapshot, freqs, angles, material_base_dir=directory,
                geometry_units=units, compute_condition_number=kw.get('cond', '1') == '1',
                strict_quality_gate=kw.get('strict', '0') == '1')
except Exception as exc:
    err = '{}: {}'.format(type(exc).__name__, exc)
elapsed = time.perf_counter() - t0
rep = dict(root=root, geo=geo, freq=freqs, method=method, kw=kw, seconds=elapsed, error=err,
           peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
if result is not None:
    meta = result['metadata']; s = result['samples']
    keys = ('frequency_ghz', 'theta_inc_deg', 'theta_scat_deg', 'polarization', 'rcs_amp_real', 'rcs_amp_imag', 'rcs_linear', 'linear_residual')
    rows = [[r.get(k) for k in keys] for r in s]
    pol = np.array([r[3] for r in rows]); num = np.array([[r[i] for i in (0, 1, 2, 4, 5, 6, 7)] for r in rows], float)
    np.savez(out, pol=pol, num=num)
    def g(k, d=None): return meta.get(k, d)
    rep.update(dofs=g('dense_largest_system'), backend=g('linear_backend'), gate=g('quality_gate'),
               cond=g('condition_est_max'), residual=g('residual_norm_max'),
               stages=(g('runtime_profile') or {}).get('stage_seconds'), nsamples=len(rows),
               mirror=g('mirror_factors'), panels=g('panel_count'), nodes=g('linear_node_count'))
    try:
        me = meta['experimental_cpu']['memory_estimates'][0]; rep['forecast_peak_mib'] = me['peak_bytes']/2**20; rep['forecast_phases'] = {k: v/2**20 for k, v in (me.get('phase_bytes') or {}).items()}
    except Exception:
        pass
    cf = g('compressed_factors') or []
    if cf:
        rep['compressed'] = [dict(c=f.get('compressed'), sbe=f.get('max_sampled_backward_error'),
                                  pre=[{k: p.get(k) for k in ('bytes', 'direct_qr_blocks', 'tolerance', 'max_rank')} for p in f.get('preconditioners', [])])
                             for f in cf]
print(json.dumps(rep, default=str))
Path(out).with_suffix('.json').write_text(json.dumps(rep, default=str))
