"""One fresh-process solve. usage: one.py TREE MYSRC CASE MODE REP OUTDIR ARM KERNEL_DIR
MODE: time | capture | direct (dense, direct RHS; audits every captured batch in OUTDIR on all rows).
ARM: +-joined set of base, dual, together, light, guard (nested fit with retained-system check). Environment: FORCE=1 forces compression, THREADS=n, FAULT=kind:count, CANCEL=n (cancel in the n-th error check, then solve again), WEIGHTS=1 (hash projection weights)."""
import sys, json, time, resource, hashlib, types, glob, os
t_proc = time.perf_counter()
tree, mysrc, case, mode, rep, out, arm, kdir = sys.argv[1:]; rep = int(rep)
sys.path.insert(0, tree); sys.path.insert(0, mysrc); sys.path.insert(0, kdir)
import numpy as np
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.compressed import hmatrix
from ghost_backend.compressed import coefficients
from ghost_backend.linalg import sweep
import shapes58 as big
ghz, cap, deg = big.SPEC[case]; scene = build_geometry_snapshot(*parse_geometry(big.text(case)))
seeds = []
def draw(bits): seeds.append(7300100+100*rep+len(seeds)); return seeds[-1]
hmatrix.secrets = types.SimpleNamespace(randbits=draw)
events = None; used = None; parts = set(arm.split('+')); weights = []
if parts & {'dual', 'together', 'light'}:
    import candidates; events = candidates.events
if 'dual' in parts: candidates.install('dual')
if 'together' in parts:
    candidates.install('together'); import radial; radial.install(); used = radial.counter
if 'guard' in parts:
    import candidates, layers; events = candidates.events; layers.install('rows'); layers.guard()
if 'light' in parts:
    import memory; memory.install('light')
if os.environ.get('WEIGHTS'):
    # Hash the TE projection weights each batch hands to the far-field projection, and count all-zero rows.
    from ghost_backend.twod.assembly import kernels
    got = kernels._cached_loads
    def seen(*a, **k):
        loads = got(*a, **k)
        if loads and loads.get('dn') is not None:
            w = np.ascontiguousarray(loads['dn']); weights.append([hashlib.sha256(w.tobytes()).hexdigest()[:16], int((np.abs(w).max(axis=1) == 0).sum())])
        return loads
    kernels._cached_loads = seen
fault = os.environ.get('FAULT'); fired = []
if fault:
    kind, count = fault.split(':'); seen = [0]; inner = coefficients.NativeOracle.get_with_error
    def faulty(self, rows, cols):
        if self.query_cache is not None:
            seen[0] += 1
            if seen[0] == int(count):
                fired.append(kind); raise dict(memory=MemoryError, interrupt=InterruptedError, value=ValueError)[kind]('injected')
        return inner(self, rows, cols)
    coefficients.NativeOracle.get_with_error = faulty
cancel = os.environ.get('CANCEL'); second = None
if cancel:
    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
    relative = HMatrixFactor.relative_errors; hits = [0]
    def stop(self, *a, **k):
        hits[0] += 1
        if hits[0] == int(cancel): fired.append('cancel'); raise InterruptedError('injected cancellation')
        return relative(self, *a, **k)
    HMatrixFactor.relative_errors = stop
threads = int(os.environ.get('THREADS', '1'))
opt = dict(automatic_options(cap), assembly_threads=threads, blas_threads=threads, basis_order=deg, mesh_strategy='global', angle_batch_size=256)
if os.environ.get('FORCE') and mode != 'direct': opt.update(factorization='compressed', rhs_compression='auto')
tag = case; batches = []
if mode == 'direct':
    opt = dict(automatic_options(13.), assembly_threads=4, blas_threads=4, basis_order=deg, mesh_strategy='global', angle_batch_size=256, factorization='dense', rhs_compression='off', dense_residual_storage='memory')
if mode in ('capture', 'direct'):
    osolve = sweep.solve
    def hook(fac, rhs, *a, **k):
        i = len(batches); x = osolve(fac, rhs, *a, **k); row = dict(shape=list(rhs.shape), b=hashlib.sha256(np.asarray(rhs).tobytes()).hexdigest())
        if mode == 'capture': np.save('%s/x-%s-%s-%d.npy' % (out, tag, arm, i), x)
        else:
            for f in sorted(glob.glob('%s/x-%s-*-%d.npy' % (out, tag, i))):
                c = np.load(f); p, e = fac.backward_errors_by_column(c, rhs, rhs-fac.a@c)
                row[os.path.basename(f).split('-')[-2]] = [float(p.max()), float(e.max()), int((p > 1e-12).sum()), int((e > 1e-12).sum())]
        batches.append(row); return x
    sweep.solve = hook
t = time.perf_counter(); error = None; r = None
try:
    with execution_scope(opt, limit_blas=mode != 'direct'), compact_samples():
        r = solve_monostatic_rcs_2d(scene, list(ghz), list(range(361)), geometry_units='meters', strict_quality_gate=mode != 'direct', compute_condition_number=True)
except BaseException as exc:
    error = type(exc).__name__+': '+str(exc)[:200]
wall = time.perf_counter()-t
if cancel and error:
    # The same process solves again after the cancelled attempt; its fields must equal a clean run.
    try:
        with execution_scope(opt, limit_blas=True), compact_samples():
            r = solve_monostatic_rcs_2d(scene, list(ghz), list(range(361)), geometry_units='meters', strict_quality_gate=True, compute_condition_number=True)
        second = 'completed'
    except BaseException as exc:
        second = type(exc).__name__+': '+str(exc)[:200]
leak = None
if events is not None:
    import gc
    leak = sum(1 for o in gc.get_objects() if isinstance(o, coefficients.NativeOracle) and o.query_cache is not None)
row = dict(case=case, mode=mode, rep=rep, arm=arm, wall=wall, process=time.perf_counter()-t_proc, peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
           events=events, radial=used, seeds=len(seeds), cap=cap, ghz=ghz, threads=threads, fault=fault, fired=fired, second=second, weights=weights, error=error, live_caches=leak, batches=batches)
if r is not None:
    m = r['metadata']
    F = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['samples']], dtype='<c16').reshape(len(ghz), 361, 2)
    if mode != 'time' or os.environ.get('KEEP'): np.save('%s/f-%s-%s-%s%s.npy' % (out, tag, arm, mode, os.environ.get('KEEP', '')), F)
    fac = m.get('compressed_factors') or []
    row.update(stages=m['runtime_profile']['stage_seconds'], backend=m['linear_backend'], n=m['dense_largest_system'], cond=m['condition_est_max'], passed=bool(m['quality_gate']['passed']),
               digest=hashlib.sha256(F.tobytes()).hexdigest(), ranks=[f['compressed'].get('max_rank') for f in fac], coefficients=[f['compressed'].get('geometry_coefficients') for f in fac],
               estimate=m.get('memory_estimate_gb', m.get('estimated_memory_gb')))
print(json.dumps(row))
