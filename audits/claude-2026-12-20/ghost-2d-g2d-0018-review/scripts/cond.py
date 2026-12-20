"""Reviewer's condition audit on unmodified main (G2D-0016).
usage: cond.py BASE_TREE CASES_DIR OUT.jsonl streams case [case...]     (case may carry @GHz to override the frequency)
For each dense system of each case: the product's own estimate, the exact 1-norm condition of the same row/column scaled matrix from an explicit
numpy inverse (a factorisation separate from the product's LU), and the product's block estimator rerun on that explicit inverse for widths 2, 4, 8, 16
over `streams` probe seeds (seed 0 is the product's fixed stream). Also times widths on a SciPy LU of the scaled matrix (stream 0)."""
import os, sys, json, time, types
tree, casedir, outp, streams, *names = sys.argv[1:]; streams = int(streams)
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
os.environ['GHOST_2D_MIRROR_LU'] = '0'
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = '1'
import numpy as np, scipy.linalg as sl
sys.path.insert(0, os.path.join(tree, 'tools', 'GHOST')); sys.path.insert(1, casedir)
import cases
from ghost_backend.execution import options
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver
from ghost_backend.linalg.dense import DenseFactor
from ghost_backend.linalg.onenorm import onenormest, SEED
stub = types.SimpleNamespace(parse_geometry=lambda text: (text,), build_geometry_snapshot=lambda text: text, ROOT='.')
found = []; orig = DenseFactor._condition
def cond(self, *a, **k):
    r = orig(self, *a, **k); row, col, norm = self._condition_scaling
    e = np.asarray(self.a)/row[:, None]/col[None, :]; n = len(e); n1 = float(np.abs(e).sum(axis=0).max()); inv = np.linalg.inv(e); adj = inv.conj().T.copy()
    cs = np.abs(inv).sum(axis=0); exact = float(cs.max())*n1; defect = float(np.abs(inv @ e - np.eye(n)).max())
    class X:
        shape = (n, n)
        def matmat(_, B): return inv @ B
        def rmatmat(_, B): return adj @ B
    est = {t: [float(onenormest(X(), t=t, seed=SEED + i))*n1 for i in range(streams)] for t in (2, 4, 8, 16)}
    lu = sl.lu_factor(e)
    class Y:
        shape = (n, n)
        def matmat(_, B): return sl.lu_solve(lu, np.asarray(B, complex))
        def rmatmat(_, B): return sl.lu_solve(lu, np.asarray(B, complex), trans=2)
    cpu = {}
    for t in (2, 4, 8, 16):
        t0 = time.process_time(); v = float(onenormest(Y(), t=t, seed=SEED))*n1; cpu[t] = time.process_time() - t0; assert abs(v/est[t][0] - 1) < 1e-6, (v, est[t][0])
    found.append(dict(n=n, product=float(self.diagnostics['condition_est']), method=self.diagnostics.get('condition_method'), norm1=n1, product_norm1=float(norm), exact=exact, inverse_defect=defect,
                      worst_column=int(cs.argmax()), est=est, lu_cpu=cpu))
    return r
DenseFactor._condition = cond
profile = dict(options.automatic_options(10.), mesh_strategy='global', assembly_threads=1, blas_threads=1, factorization='dense', rhs_compression='off')
for name in names:
    case, _, fo = name.partition('@'); text, _, f, units = cases.shape(stub, case); f = float(fo) if fo else f
    geo = outp + '.geo'; open(geo, 'w').write(text + '\n'); snap, base = load_geometry_snapshot(geo, {}); found.clear(); t0 = time.perf_counter()
    res = solver.solve_monostatic_rcs_2d(snap, [f], [0, 83, 271], geometry_units=units, material_base_dir=base, execution_options=profile, compute_condition_number=True, strict_quality_gate=False)
    rec = dict(case=name, f=f, gate=(res['metadata'].get('quality_gate') or {}).get('passed'), reported=res['metadata'].get('condition_est_max'), systems=list(found), seconds=time.perf_counter() - t0)
    open(outp, 'a').write(json.dumps(rec) + '\n')
    print(name, ' | '.join('n %d prod %.0f exact %.0f t2 %.3f t8 %.3f miss2 %d/%d' % (s['n'], s['product'], s['exact'], s['est'][2][0]/s['exact'], s['est'][8][0]/s['exact'], sum(v < 0.999999*s['exact'] for v in s['est'][2]), streams) for s in found), flush=True)
os.remove(outp + '.geo')
