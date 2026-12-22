"""One fresh-process solve. usage: one.py TREE MYSRC CASE MODE REP OUTDIR LABEL NATIVE_DIR
LABEL names the arm in output files. MODE: time | capture (save delivered solution batches) | direct (stock dense, direct RHS;
audits every captured batch in OUTDIR on all rows). Environment: NEAR=1 installs the two near-panel kernels, FORCE=1 forces
compression, AUTO=1 runs Automatic with a dense retry already admitted, FITSEED=1 offsets the fit seed by REP, THREADS=n,
INJECT=reject|memory|cancel|perturb|badfix|nanfix|tear (see below)."""
import sys, json, time, resource, hashlib, types, glob, os, warnings
t_proc = time.perf_counter()
tree, mysrc, case, mode, rep, out, arm, kdir = sys.argv[1:]; rep = int(rep)
sys.path.insert(0, tree); sys.path.insert(0, mysrc); sys.path.insert(0, kdir)
os.environ['GHOST_HMATRIX_EXPERIMENT'] = 'standard'
import numpy as np
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.compressed import hmatrix
from ghost_backend.linalg import sweep
import shapes64 as big
deg = int(case[-1]) if case[-3:-1] == '.p' else 1; name = case[:-3] if deg > 1 else case
ghz, cap = big.SPEC[name]; scene = build_geometry_snapshot(*parse_geometry(big.text(name)))
seeds = []
def draw(bits): seeds.append(7300100+100*rep+len(seeds)); return seeds[-1]
hmatrix.secrets = types.SimpleNamespace(randbits=draw)
if os.environ.get('FITSEED'):
    first = hmatrix.HMatrixOperator.__init__
    def init(self, *a, **kw): kw['seed'] = 20261017+rep; return first(self, *a, **kw)
    hmatrix.HMatrixOperator.__init__ = init
if os.environ.get('NEAR'):
    import radial, panels; radial.install(); panels.install()
inject = os.environ.get('INJECT', ''); trace = dict(fills=0, refine=0, protect=[], weights=[], fired=[])
try:
    from ghost_backend.compressed import nested
    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
except ImportError: nested = None
if nested is not None and mode != 'direct':
    fill0 = nested.fill
    def fill(plan, oracle, targets, *a):
        trace['fills'] += 1
        if inject == 'reject': trace['fired'].append('reject'); raise hmatrix.HMatrixRejected('injected fit refusal')
        if inject == 'memory' and trace['fills'] == 1: trace['fired'].append('memory'); raise MemoryError('injected')
        if inject == 'cancel' and trace['fills'] == 1:
            def stop(): trace['fired'].append('cancel'); raise KeyboardInterrupt('injected cancel')
            targets[0].checkpoint = stop
        r = fill0(plan, oracle, targets, *a)
        for t in targets: trace['protect'].append(bool(getattr(t, '_protect_rows', False)))
        if inject == 'tear' and trace['fills'] == 1:
            blk = (targets[0].far or targets[0].near)[0]; blk.u[0, 0] += .1; trace['fired'].append('tear')
        return r
    nested.fill = fill
    scales0 = hmatrix._fit_scales
    def scales(target):
        r, c = scales0(target); w = r/target.compression_rows
        trace['weights'].append([float(w.min()), float(w.max()), int((w > 1.0000001).sum()), int((w >= 511.999).sum()), int(len(w)), bool(np.array_equal(c, target.compression_columns))])
        return r, c
    hmatrix._fit_scales = scales
    if hasattr(HMatrixFactor, '_transmission_refine'):
        refine0 = HMatrixFactor._transmission_refine
        def refine(self, x, b, residual):
            trace['refine'] += 1; saved = None
            if inject in ('perturb', 'badfix'):
                rng = np.random.default_rng(64+trace['refine']); x *= 1+1e-6*rng.standard_normal(x.shape)
                np.subtract(b, self.a.matmul(x), out=residual); np.negative(residual, out=residual); trace['fired'].append(inject)
            if inject == 'nanfix': residual[0, 0] = np.nan; trace['fired'].append(inject)
            if inject == 'badfix': saved = self.factor.apply; self.factor.apply = lambda v, **k: np.zeros_like(v)
            try: return refine0(self, x, b, residual)
            finally:
                if saved is not None: self.factor.apply = saved
        HMatrixFactor._transmission_refine = refine
threads = int(os.environ.get('THREADS', '1'))
opt = dict(automatic_options(cap), assembly_threads=threads, blas_threads=threads, basis_order=deg, mesh_strategy='global', angle_batch_size=256)
if os.environ.get('FORCE') and mode != 'direct': opt.update(factorization='compressed', rhs_compression='off' if inject in ('perturb', 'badfix', 'nanfix') else 'auto')
tag = case; batches = []
if mode == 'direct':
    opt = dict(automatic_options(13.), assembly_threads=4, blas_threads=4, basis_order=deg, mesh_strategy='global', angle_batch_size=256, factorization='dense', rhs_compression='off', dense_residual_storage='memory')
if mode in ('capture', 'direct'):
    osolve = sweep.solve
    def hook(fac, rhs, *a, **k):
        i = len(batches); x = osolve(fac, rhs, *a, **k); row = dict(shape=list(rhs.shape), b=hashlib.sha256(np.asarray(rhs).tobytes()).hexdigest())
        if mode == 'capture': np.save('%s/x-%s-%s.%d-%d.npy' % (out, tag, arm, rep, i), x)
        else:
            for f in sorted(glob.glob('%s/x-%s-*-%d.npy' % (out, tag, i))):
                c = np.load(f); p, e = fac.backward_errors_by_column(c, rhs, rhs-fac.a@c)
                row[os.path.basename(f).split('-')[-2]] = [float(p.max()), float(e.max()), int((p > 1e-12).sum()), int((e > 1e-12).sum())]
        batches.append(row); return x
    sweep.solve = hook
def solve():
    import contextlib
    scope = contextlib.nullcontext()
    if os.environ.get('AUTO'):
        from ghost_backend.execution.selection import batch_selection_scope
        opt['factorization'] = 'automatic'; scope = batch_selection_scope(dict(requested='adaptive', selected='compressed', retry_order=['dense'] if os.environ['AUTO'] == 'dense' else []))
    with execution_scope(opt, limit_blas=mode != 'direct'), compact_samples(), scope:
        return solve_monostatic_rcs_2d(scene, [ghz], list(range(361)), geometry_units='meters', strict_quality_gate=mode != 'direct', compute_condition_number=True)
t = time.perf_counter(); error = cause = second = None; r = None
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter('always')
    try: r = solve()
    except BaseException as exc:
        error = type(exc).__name__+': '+str(exc)[:160]; cause = type(exc.__cause__).__name__ if exc.__cause__ else None
    wall = time.perf_counter()-t
    if inject == 'cancel' and error:
        try: r = solve(); second = 'completed'
        except BaseException as exc: second = type(exc).__name__+': '+str(exc)[:160]
row = dict(case=case, mode=mode, rep=rep, arm=arm, tree=os.path.basename(tree.rstrip('/')), near=bool(os.environ.get('NEAR')), force=bool(os.environ.get('FORCE')), auto=os.environ.get('AUTO'),
           inject=inject, threads=threads, wall=wall, process=time.perf_counter()-t_proc, cpu=sum(resource.getrusage(resource.RUSAGE_SELF)[:2]), peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
           error=error, cause=cause, second=second, trace=trace, warnings=sorted({w.category.__name__+': '+str(w.message)[:90] for w in caught}), seeds=len(seeds), cap=cap, ghz=ghz, batches=batches)
if r is not None:
    m = r['metadata']
    F = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['samples']], dtype='<c16').reshape(361, 2)
    if mode != 'time' or os.environ.get('KEEP'): np.save('%s/f-%s-%s.%d-%s.npy' % (out, tag, arm, rep, mode), F)
    fac = m.get('compressed_factors') or []; get = lambda k: [f['compressed'].get(k) for f in fac]
    ev = [{k: v for k, v in f.items() if 'transmission' in k or 'sheet' in k or k in ('max_backward_error', 'max_sampled_backward_error', 'refinement_steps', 'gmres_columns')} for f in fac]
    row.update(stages=m['runtime_profile']['stage_seconds'], backend=m['linear_backend'], n=m['dense_largest_system'], cond=m['condition_est_max'], passed=bool(m['quality_gate']['passed']),
               digest=hashlib.sha256(F.tobytes()).hexdigest(), ranks=get('max_rank'), retained=get('retained_bytes'), coefficients=get('geometry_coefficients'), events=ev,)
print(json.dumps(row))
