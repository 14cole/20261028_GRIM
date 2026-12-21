"""Reviewer's all-row audit (G2D-0020): on one exported tree, a dense direct pass supplies the matrices and reference fields; a second pass with the
requested factorization is then checked column by column against those dense matrices (physical and equilibrated backward error over all rows)
and field by field against the dense fields.  usage: aud.py TREE CASES_DIR OUT.jsonl MODE case [case ...]     MODE: compressed | automatic"""
import sys, os, json
from types import SimpleNamespace
tree, casedir, out, mode, *cases_ = sys.argv[1:]
ARM=os.environ.get('ARM','stock'); SEED=int(os.environ.get('SEED','0'))
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
os.environ['GHOST_2D_MIRROR_LU'] = '0'
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = os.environ.get('AUD_THREADS', '1')
import numpy as np
sys.path.insert(0, tree); sys.path.insert(1, casedir)
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod import solver
from ghost_backend.linalg import sweep
from ghost_backend.linalg.refined_lu import linear_precision
import cases, time
from ghost_backend.compressed import hmatrix
sys.path.insert(2, os.path.dirname(os.path.abspath(__file__)))
import contrast
EV=None
EVT=[]
import resource
b = SimpleNamespace(build_geometry_snapshot=build_geometry_snapshot, parse_geometry=parse_geometry, ROOT=tree)
orig = sweep.solve; st = {}
def hook(fac, rhs, *a, **k):
    y = orig(fac, rhs, *a, **k)
    if st['pass'] == 'dense':
        if st['last'] is not fac:   # keep a private copy of the matrix: the solver may reuse the buffer for the next polarization
            st['last'] = fac
            if os.environ.get('REFINE'):
                A = np.array(fac.a, dtype=np.clongdouble); r = (rhs.astype(np.clongdouble) - A @ y.astype(np.clongdouble)).astype(complex); dx = orig(fac, r, *a, **k)
                st['refine'].append(float((np.abs(dx).max(axis=0)/np.abs(y).max(axis=0)).max()))
            st['dense'].append(SimpleNamespace(a=np.array(fac.a, copy=True), matrix_inf=fac.matrix_inf, _condition_scaling=fac._condition_scaling, cls=type(fac)))
    else:
        if st['last'] is not fac:
            st['last'] = fac; st['i'] += 1
            if hasattr(fac, 'event'): EVT.append(fac.event)
        # pair with the dense system of the same polarization: the one whose matrix gives the smaller residual (the other differs by many orders)
        if os.environ.get('NODENSE'): return y
        best = None
        for j, d in enumerate(st['dense']):
            if d.a.shape[0] != rhs.shape[0]: continue
            r = rhs - d.a @ y; ph, eq = d.cls.backward_errors_by_column(d, y, rhs, r); ph, eq = np.asarray(ph), np.asarray(eq)
            if best is None or eq.max() < best[1].max(): other = best[1].max() if best else None; best = (ph, eq, j)
            elif other is None or eq.max() < other: other = eq.max()
        ph, eq, j = best; st['pairing'].append((st['i'], j, float(other) if other is not None else None))
        st['rows'].append(dict(system=st['i'], cols=int(rhs.shape[1]), physical=float(ph.max()), equilibrated=float(eq.max()), over=int(((ph > 1e-12) | (eq > 1e-12)).sum())))
    return y
sweep.solve = hook
def run(s, f, u, d, factorization, rhs):
    T = int(os.environ.get('AUD_THREADS', '1')); opts = dict(assembly_threads=T, blas_threads=T, basis_order=1, mesh_strategy='global', factorization=factorization, angle_batch_size=256, rhs_compression=rhs, dense_residual_storage='auto')
    with execution_scope(opts, limit_blas=True), compact_samples(), linear_precision('double'):
        res = solver.solve_monostatic_rcs_2d(s, [f], list(range(361)), geometry_units=u, material_base_dir=d, strict_quality_gate=False, compute_condition_number=True)
    x = np.full((361, 2), np.nan, complex)
    for v in res['samples']: x[int(v['theta_inc_deg']), ('VV', 'HH').index(v['polarization'])] = complex(v['rcs_amp_real'], v['rcs_amp_imag'])
    return x, res['metadata']
for case in cases_:
    s, d, f, u = cases.shape(b, case)
    if os.environ.get('NODENSE'):
        st.update({'pass': 'test', 'dense': [], 'rows': [], 'pairing': [], 'last': None, 'i': -1, 'refine': []})
        if EV is None:
            EV = contrast.install(hmatrix, contrast.refinement(ARM), SEED); RC = __import__('policy').install(hmatrix, os.environ['RULE']) if os.environ.get('RULE') else None
            if os.environ.get('FITTOL'): hmatrix.fit_tolerance = lambda oracle: float(os.environ['FITTOL'])
        EVT.clear(); t0 = time.perf_counter(); x, m = run(s, f, u, d, mode, 'auto'); dt = time.perf_counter() - t0
        import hashlib; cs = m.get('compressed_factors', []) or []; ops = [op.get('compressed', {}) for op in cs]
        open(out, 'a').write(json.dumps(dict(timing=True, label=os.environ.get('LABEL'), case=case, arm=ARM, env={k: os.environ[k] for k in ('FILL','MID','FITTOL','CUTOFF','RULE') if k in os.environ}, seconds=dt, peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
            digest=hashlib.sha256(x.tobytes()).hexdigest()[:16], max_rank=max([o.get('max_rank', 0) for o in ops] + [0]), retained_mib=sum(o.get('retained_bytes', 0) for o in ops)/2**20, coefficients=sum(o.get('geometry_coefficients', 0) for o in ops))) + '\n')
        print('timing', case, ARM, '%.2f' % dt, flush=True); continue
    st.update({'pass': 'dense', 'dense': [], 'rows': [], 'pairing': [], 'last': None, 'i': -1, 'refine': []}); ref, m0 = run(s, f, u, d, 'dense', 'off')
    st['pass'] = 'test'; st['last'] = None
    if EV is None:
        EV = contrast.install(hmatrix, contrast.refinement(ARM), SEED); RC = __import__('policy').install(hmatrix, os.environ['RULE']) if os.environ.get('RULE') else None
        if os.environ.get('FITTOL'): hmatrix.fit_tolerance = lambda oracle: float(os.environ['FITTOL'])
    EVT.clear(); n0 = len(EV); t0 = time.perf_counter(); x, m = run(s, f, u, d, mode, 'auto'); dt = time.perf_counter() - t0; pk = np.abs(ref).max(axis=0); e = np.abs(x - ref)/pk
    sysrows = {}
    for r in st['rows']: q = sysrows.setdefault(r['system'], dict(cols=0, physical=0., equilibrated=0., over=0)); q['cols'] += r['cols']; q['over'] += r['over']; q['physical'] = max(q['physical'], r['physical']); q['equilibrated'] = max(q['equilibrated'], r['equilibrated'])
    cs = m.get('compressed_factors', []) or []
    ops = [op.get('compressed', {}) for op in cs]
    cost = dict(max_rank=max([o.get('max_rank', 0) for o in ops] + [0]), retained_mib=sum(o.get('retained_bytes', 0) for o in ops)/2**20, coefficients=sum(o.get('geometry_coefficients', 0) for o in ops),
                inverse_rank=max([q.get('max_rank', 0) for op in cs for q in op.get('preconditioners', [])] + [0]), corrected=[(e.get('retained_corrected_columns'), e.get('retained_corrected_batches')) for e in EVT])
    row = dict(label=os.environ.get('LABEL'), digest=__import__('hashlib').sha256(x.tobytes()).hexdigest()[:16], cost=cost, extra={k: v for k, v in m.items() if isinstance(v, (int, float)) and any(s in k for s in ('rank', 'retain', 'hmatrix', 'compress', 'correct', 'coefficient', 'storage'))}, dense_forward=st['refine'], case=case, mode=mode, arm=ARM, seed=SEED, env={k: os.environ[k] for k in ('FILL','OUTERMAT','MID','FITTOL','CUTOFF') if k in os.environ}, seconds=dt, boosts=EV[n0:][:4], boost_events=len(EV)-n0, rank=m.get('hmatrix_rank_max', m.get('rank_max')), n=m['dense_largest_system'], backend=m['linear_backend'], gate=bool(m['quality_gate']['passed']), cond=m['condition_est_max'], field=[float(v) for v in e.max(axis=0)],
               field_misses=[int(v) for v in (e > 1e-10).sum(axis=0)], min_level_db=[float(v) for v in 20*np.log10(np.abs(ref).min(axis=0)/pk)], systems=[sysrows[k] for k in sorted(sysrows)], dense_systems=len(st['dense']), pairing=st['pairing'])
    open(out, 'a').write(json.dumps(row) + '\n')
    print(case, ARM, SEED, row['env'], row['boost_events'], '%.1fs' % dt, row['backend'], row['n'], 'gate', row['gate'], 'cond %.0f' % row['cond'], 'field %.2e %.2e' % tuple(row['field']), 'miss', row['field_misses'], [(q['cols'], '%.1e' % q['physical'], '%.1e' % q['equilibrated'], q['over']) for q in row['systems']], flush=True)
