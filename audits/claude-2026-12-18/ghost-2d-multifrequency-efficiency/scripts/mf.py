"""Multifrequency sweep harness (research only; product code is imported, never modified on disk).
usage: mf.py GHOST_ROOT GEO FREQS UNITS OUT.json [key=value ...]
  FREQS      comma list in GHz, or a:b:n (linspace)
  path=fresh|direct     fresh = the desktop path (execution.fresh_sweep.run_fresh, one solver call per frequency); direct = one solver call with all frequencies
  method=automatic|compressed|dense          mesh=own|top|ref:<GHz>|band:<n>   (own: one mesh per frequency; top: one mesh sized for the highest frequency;
                                              band:<n>: n contiguous bands, each meshed for its highest frequency)
  ppw=<N> (run-only override: N panels per wavelength on every segment)  threads=1  workers=1|N|auto (frequency worker processes; 1 = sequential in this process)  nang=361  batch=256  degree=1  budget=<GiB>  cond=1
  fail=<GHz>:<count>[:kind]  (failany=1: dense factors too; kinds sheet|rej|mem|integ|lin)  in memory only: the first <count> non-dense solves at that frequency raise an error (count=all: every one);
                        kind = sheet (SheetCorrectionRejected, default), rej (HMatrixRejected), mem (MemoryError), integ (OperatorIntegrityError)
  recovery=<dir>        run with a product RecoveryRun in that directory
  save=<file.npz>       store the complex amplitudes [frequency, angle, polarisation]
"""
import json, os, sys, time, resource, warnings, traceback
import numpy as np
root, geo, freqs, units, out = sys.argv[1:6]; kw = dict(a.split('=', 1) for a in sys.argv[6:])
os.environ['GHOST_2D_MIRROR_LU'] = '0'
for item in filter(None, kw.get('env', '').split(';')): os.environ[item.split(':', 1)[0]] = item.split(':', 1)[1]
sys.path.insert(0, root)
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver as S2
from ghost_backend.twod.samples import compact_samples
from ghost_backend.compressed import hmatrix as hm
from ghost_backend.linalg import sweep
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw:
    from ghost_backend.runs.controls import specified_mesh_snapshot
    snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
F = np.linspace(float(freqs.split(':')[0]), float(freqs.split(':')[1]), int(freqs.split(':')[2])).round(9).tolist() if ':' in freqs else [float(x) for x in freqs.split(',')]
nang = int(kw.get('nang', 361)); ang = np.linspace(0., 360., nang).tolist() if nang == 361 else np.arange(0., 360., 360./nang).tolist()
method = kw.get('method', 'automatic'); threads = int(kw.get('threads', 1)); budget = float(kw['budget']) if 'budget' in kw else None
base = automatic_options(budget) if method == 'automatic' else dict(factorization=method)
options = dict(base, basis_order=int(kw.get('degree', 1)), mesh_strategy='global', assembly_threads=threads, blas_threads=1 if threads == 1 else threads, angle_batch_size=int(kw.get('batch', 256)), rhs_compression=kw.get('rhs', 'auto'))
if method == 'dense': options['dense_residual_storage'] = 'memory'
mesh = kw.get('mesh', 'own')
def groups():
    if mesh == 'own': return [(F, None)]
    if mesh == 'top': return [(F, max(F))]
    if mesh.startswith('ref:'): return [(F, float(mesh[4:]))]
    n = int(mesh.split(':')[1]); order = sorted(F); parts = [list(p) for p in np.array_split(order, n) if len(p)]
    return [(p, max(p)) for p in parts]
# ---- failure injection ------------------------------------------------------------------------------------------------------------
current = [None]; injected = []; solves = []
orig_solve = sweep.solve
fail_f, fail_n = (float(kw['fail'].split(':')[0]), kw['fail'].split(':')[1]) if 'fail' in kw else (None, None)
fail_kind = kw['fail'].split(':')[2] if 'fail' in kw and kw['fail'].count(':') > 1 else 'sheet'
def failure(text):
    from ghost_backend.execution.errors import OperatorIntegrityError
    return dict(sheet=hm.SheetCorrectionRejected, rej=hm.HMatrixRejected, mem=MemoryError, integ=OperatorIntegrityError, lin=np.linalg.LinAlgError)[fail_kind](text)
def solve_hook(factor, rhs, *a, **k):
    name = type(factor).__name__; solves.append((current[0], name, int(rhs.shape[1])))
    if fail_f is not None and (name != 'DenseFactor' or kw.get('failany') == '1') and current[0] is not None and abs(current[0]-fail_f) < 1e-9:
        if fail_n == 'all' or len(injected) < int(fail_n):
            injected.append((current[0], name, len(solves))); raise failure('injected failure at %g GHz (%s)' % (current[0], name))
    return orig_solve(factor, rhs, *a, **k)
sweep.solve = solve_hook
calls = []
def counted(*a, **k):
    f = k.get('frequencies_ghz', a[1] if len(a) > 1 else None); current[0] = float(f[0]) if len(f) == 1 else None; t = time.perf_counter()
    if len(f) > 1: current[0] = None
    try: return S2.solve_monostatic_rcs_2d(*a, **k)
    finally: calls.append((list(map(float, f)), time.perf_counter()-t))
counted.__name__ = 'solve_monostatic_rcs_2d'
if kw.get('path', 'fresh') == 'direct' and fail_f is not None:
    # a direct call has no per-frequency boundary visible here: follow the solver's own frequency loop through its coupled-info builder
    _bl = S2._build_linear_coupled_infos
    def _tracking(mesh_, materials, freq_ghz, *a, **k): current[0] = float(freq_ghz); return _bl(mesh_, materials, freq_ghz, *a, **k)
    S2._build_linear_coupled_infos = _tracking
# ---- run ----------------------------------------------------------------------------------------------------------------------------
per = {}; t_last = [time.perf_counter()]
def slim(md):
    cf = md.get('compressed_factors') or []; prof = md.get('runtime_profile') or {}; sel = md.get('backend_selection') or {}
    return dict(dofs=md.get('dense_largest_system'), backend=md.get('linear_backend'), condition=md.get('condition_est_max'), gate=(md.get('quality_gate') or {}).get('passed'),
        panels=md.get('panel_count_max', md.get('panel_count')), mesh_reference=md.get('mesh_reference_ghz_max'), stages=prof.get('stage_seconds'), stage_calls=prof.get('stage_calls'), profile_wall=prof.get('wall_seconds'),
        selected=sel.get('selected'), initial=sel.get('initial_selection'), failed_attempts=[dict(backend=a.get('backend'), error=a.get('error'), seconds=a.get('wall_seconds')) for a in sel.get('failed_attempts') or []],
        retained_bytes=[(f.get('compressed') or {}).get('retained_bytes') for f in cf], coefficients=[(f.get('compressed') or {}).get('geometry_coefficients') for f in cf], operator=[(f.get('compressed') or {}).get('operator') for f in cf],
        max_rank=[(f.get('compressed') or {}).get('max_rank') for f in cf], backward=[f.get('max_backward_error') for f in cf], inverse_bytes=[(f.get('preconditioners') or {}).get('bytes') if isinstance(f.get('preconditioners'), dict) else None for f in cf],
        keys=sorted(k for k in md if 'cond' in k or 'rss' in k or 'memory' in k)[:30])
def done(frequency, result):
    now = time.perf_counter()
    if result is not None: per[float(frequency)] = dict(slim(result.get('metadata', {})), seconds=now-t_last[0], rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    else: per[float(frequency)] = dict(seconds=now-t_last[0])
    t_last[0] = now
def field(result):
    v = {}
    for s in result['samples']: v[(round(float(s['frequency_ghz']), 9), round(float(s['theta_inc_deg']), 9), s['polarization'])] = complex(s['rcs_amp_real'], s['rcs_amp_imag'])
    return v
rep = dict(geo=os.path.basename(geo), freqs=F, kw=kw, angles=len(ang), options={k: v for k, v in options.items() if isinstance(v, (int, float, str, bool, type(None)))})
values = {}; t0 = time.perf_counter(); c0 = time.process_time(); errors = []; merged_meta = []
recovery = None
try:
    with warnings.catch_warnings(record=True) as w_:
        warnings.simplefilter('always')
        for fs, ref in groups():
            args = dict(geometry_snapshot=snapshot, frequencies_ghz=list(fs), elevations_deg=ang, material_base_dir=directory, geometry_units=units, compute_condition_number=kw.get('cond', '1') == '1', strict_quality_gate=False)
            if ref is not None: args['mesh_reference_ghz'] = ref
            if kw.get('path', 'fresh') == 'fresh':
                from ghost_backend.execution.fresh_sweep import run_fresh
                workers = kw.get('workers', '1'); workers = workers if workers == 'auto' else int(workers)
                if 'recovery' in kw:
                    from ghost_backend.execution.recovery import RecoveryRun
                    recovery = RecoveryRun.create(kw['recovery'], args, options, 'double', False)
                with execution_scope(options, limit_blas=True), compact_samples():
                    result = run_fresh(counted if workers == 1 else S2.solve_monostatic_rcs_2d, args, options, 'double', False, frequency_workers=workers, on_frequency_complete=done, recovery=recovery)
            else:
                with execution_scope(options, limit_blas=True), compact_samples():
                    result = counted(**args)
                for f in fs: per[float(f)] = dict(slim(result['metadata']), seconds=None)
            values.update(field(result)); merged_meta.append(slim(result['metadata'])); rep.setdefault('frequency_execution', []).append(result['metadata'].get('frequency_execution'))
    rep['warnings'] = sorted({str(x.message)[:200] for x in w_})[:12]; rep['error'] = None
except BaseException as exc:
    rep['error'] = '%s: %s' % (type(exc).__name__, str(exc)[:400]); rep['trace'] = traceback.format_exc()[-1500:]
if recovery is not None:
    try:
        rep['recovery_completed'] = [float(f) for f in recovery.completed()]; rep['recovery_directory_files'] = sorted(os.listdir(str(recovery.directory)))[:30]
        if rep.get('error'):
            for f in recovery.completed(): values.update(field(recovery.load(f)))
            rep['recovered_from_disk'] = len(values)
    except Exception as exc: rep['recovery_read_error'] = '%s: %s' % (type(exc).__name__, str(exc)[:200])
ru, rc = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
rep.update(seconds=time.perf_counter()-t0, cpu_seconds=time.process_time()-c0, child_cpu_seconds=rc.ru_utime+rc.ru_stime, peak_mib=ru.ru_maxrss/1024, child_peak_mib=rc.ru_maxrss/1024, per_frequency={str(k): v for k, v in sorted(per.items())}, merged=merged_meta,
           solver_calls=calls, injected=injected, completed_frequencies=sorted(per), solves=len(solves), solve_classes=sorted({(s[0], s[1]) for s in solves}, key=str))
if values and 'save' in kw:
    fr = sorted({k[0] for k in values}); an = sorted({k[1] for k in values}); po = sorted({k[2] for k in values})
    A = np.full((len(fr), len(an), len(po)), np.nan+0j)
    for (f, a, p), v in values.items(): A[fr.index(f), an.index(a), po.index(p)] = v
    np.savez_compressed(kw['save'], amp=A, freq=np.array(fr), ang=np.array(an), pol=np.array(po)); rep['saved'] = [len(fr), len(an), len(po), int(np.isnan(A).sum())]
json.dump(rep, open(out, 'w'), indent=1, default=str)
print(json.dumps({k: v for k, v in rep.items() if k not in ('per_frequency', 'solver_calls', 'trace', 'merged', 'solve_classes')}, default=str)[:1500])
for k, v in rep['per_frequency'].items(): print(k, {a: b for a, b in v.items() if a in ('dofs', 'backend', 'condition', 'seconds', 'panels', 'retained_bytes', 'coefficients', 'max_rank', 'selected', 'initial', 'rss_mib')})
if rep.get('error'): print(rep['trace'])
