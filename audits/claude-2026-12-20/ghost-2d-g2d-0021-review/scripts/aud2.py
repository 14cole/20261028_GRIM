"""Reviewer's all-row audit (G2D-0020): on one exported tree, a dense direct pass supplies the matrices and reference fields; a second pass with the
requested factorization is then checked column by column against those dense matrices (physical and equilibrated backward error over all rows)
and field by field against the dense fields.  usage: aud2.py TREE OUT.jsonl MODE GHZ fixture.geo [fixture.geo ...]   (meshes taken inside the 1-10 GHz sweep mesh scope, as the study did)"""
import sys, os, json
from types import SimpleNamespace
tree, out, mode, ghz, *cases_ = sys.argv[1:]; casedir = tree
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
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.preparation import sweep_mesh_scope
b = SimpleNamespace(build_geometry_snapshot=build_geometry_snapshot, parse_geometry=parse_geometry, ROOT=tree)
orig = sweep.solve; st = {}
def hook(fac, rhs, *a, **k):
    y = orig(fac, rhs, *a, **k)
    if st['pass'] == 'dense':
        if st['last'] is not fac:   # keep a private copy of the matrix: the solver may reuse the buffer for the next polarization
            st['last'] = fac; st['dense'].append(SimpleNamespace(a=np.array(fac.a, copy=True), matrix_inf=fac.matrix_inf, _condition_scaling=fac._condition_scaling, cls=type(fac)))
    else:
        if st['last'] is not fac: st['last'] = fac; st['i'] += 1
        # pair with the dense system of the same polarization: the one whose matrix gives the smaller residual (the other differs by many orders)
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
    with execution_scope(opts, limit_blas=True), compact_samples(), linear_precision('double'), sweep_mesh_scope(list(range(1, 11))):
        res = solver.solve_monostatic_rcs_2d(s, [f], list(range(361)), geometry_units=u, material_base_dir=d, strict_quality_gate=False, compute_condition_number=True)
    x = np.full((361, 2), np.nan, complex)
    for v in res['samples']: x[int(v['theta_inc_deg']), ('VV', 'HH').index(v['polarization'])] = complex(v['rcs_amp_real'], v['rcs_amp_imag'])
    return x, res['metadata']
for case in cases_:
    s, d = load_geometry_snapshot(case, {}); f = float(ghz); u = 'meters'
    st.update({'pass': 'dense', 'dense': [], 'rows': [], 'pairing': [], 'last': None, 'i': -1}); ref, m0 = run(s, f, u, d, 'dense', 'off')
    st['pass'] = 'test'; st['last'] = None; x, m = run(s, f, u, d, mode, 'auto'); pk = np.abs(ref).max(axis=0); e = np.abs(x - ref)/pk
    sysrows = {}
    for r in st['rows']: q = sysrows.setdefault(r['system'], dict(cols=0, physical=0., equilibrated=0., over=0)); q['cols'] += r['cols']; q['over'] += r['over']; q['physical'] = max(q['physical'], r['physical']); q['equilibrated'] = max(q['equilibrated'], r['equilibrated'])
    row = dict(case=os.path.basename(case), ghz=f, miss_angles=[np.where(e[:, j] > 1e-10)[0].tolist() for j in (0, 1)], mode=mode, n=m['dense_largest_system'], backend=m['linear_backend'], gate=bool(m['quality_gate']['passed']), cond=m['condition_est_max'], field=[float(v) for v in e.max(axis=0)],
               field_misses=[int(v) for v in (e > 1e-10).sum(axis=0)], min_level_db=[float(v) for v in 20*np.log10(np.abs(ref).min(axis=0)/pk)], systems=[sysrows[k] for k in sorted(sysrows)], dense_systems=len(st['dense']), pairing=st['pairing'])
    open(out, 'a').write(json.dumps(row) + '\n')
    print(os.path.basename(case), f, row['backend'], row['n'], 'gate', row['gate'], 'cond %.0f' % row['cond'], 'field %.2e %.2e' % tuple(row['field']), 'miss', row['field_misses'], [(q['cols'], '%.1e' % q['physical'], '%.1e' % q['equilibrated'], q['over']) for q in row['systems']], flush=True)
