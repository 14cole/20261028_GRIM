"""Instrument (in memory only) the compressed inverse build on the bridge and dump the block that is rejected.
usage: t_rank1.py ROOT N OUT.npz [text-file]"""
import sys, pickle, numpy as np, scipy.linalg as la, warnings
root, n, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver
import ghost_backend.linalg.hierarchical as hf
import ghost_backend.compressed.hmatrix_factor as hm
ex = root + '/ghost_backend/geometry/geometries/material_examples/type1_dielectric_bridge.geo'
text = open(sys.argv[4]).read() if len(sys.argv) > 4 else open(ex, encoding='utf-8').read().replace('3 16 0 ', '3 %d 0 ' % n).replace('1 32 10 ', '1 %d 10 ' % (2*n))
log = []; last = {}
orig_cb = hm.HMatrixSystem.compress_block
def cb(self, oracle, rows, cols):
    last.update(rows=np.array(rows), cols=np.array(cols), system=self, oracle=oracle)
    try:
        u, v, e = orig_cb(self, oracle, rows, cols)
        log.append((len(rows), len(cols), u.shape[1], self.tolerance)); return u, v, e
    except hf.HierarchicalRejected as exc:
        log.append((len(rows), len(cols), -1, self.tolerance))
        if len(rows) + len(cols) > getattr(self, 'DENSE_FALLBACK_LIMIT', 0) and 'dump' not in last:
            op = self.operator; g = lambda rr, cc: np.vstack([np.asarray(oracle.get(rr[i:i+64], cc)) for i in range(0, len(rr), 64)])
            A = g(rows, cols); s = la.svdvals(A); D = g(cols, rows)
            last['dump'] = True
            np.savez(out, rows=rows, cols=cols, s=s, A=A, D=D, coords=np.asarray(op.coordinates), tol=self.tolerance, msg=str(exc),
                     perm=np.asarray(getattr(self, 'permutation', [])))
            print('REJECTED block %dx%d tol %.1e: %s' % (len(rows), len(cols), self.tolerance, exc))
            print('  singular values: s0 %.3e ; rank at 1e-6/1e-8/1e-10/1e-12 relative: %s' % (s[0], [int(np.sum(s > t*s[0])) for t in (1e-6, 1e-8, 1e-10, 1e-12)]))
            print('  dense fallback limit', getattr(self, 'DENSE_FALLBACK_LIMIT', None), 'leaf', self.leaf)
        raise
hm.HMatrixSystem.compress_block = cb
try:
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        with execution_scope(dict(factorization='compressed', basis_order=1, mesh_strategy='global', assembly_threads=1, blas_threads=1), limit_blas=True):
            r = solver.solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(text)), [1.], [7., 46., 84., 171., 217.], geometry_units='meters', compute_condition_number=True)
    m = r['metadata']; print('SOLVED dofs', m.get('dense_largest_system'), m.get('linear_backend'), 'cond %.2e' % (m.get('condition_est_max') or 0), [str(x.message)[:100] for x in w])
except Exception as exc:
    print('FAILED', type(exc).__name__, str(exc)[:200])
by = {}
for a, b, rk, tol in log: by.setdefault((a + b, tol), []).append(rk)
for (size, tol), rk in sorted(by.items(), key=lambda kv: (-kv[0][1], -kv[0][0])): print('  tol %.0e node size %5d: off-diagonal ranks %s' % (tol, size, rk[:16]))
