"""Unmodified main, forced hierarchical route, my unseen shapes. Records the column widths the hierarchical inverse is applied to,
the time spent there, and the accuracy of an explicit-inverse version of the same blocks (my own statement of the recursion).
usage: probe.py TREE MYSRC CASE GHZ"""
import sys, json, time
tree, mysrc, case, ghz = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
sys.path.insert(0, tree); sys.path.insert(0, mysrc)
import numpy as np, unseen
from scipy.linalg import lapack
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import execution_scope
from ghost_backend.linalg import sweep
log = dict(case=case, ghz=ghz, calls=[], inv=[]); osolve = sweep.solve; seen = set()
def explicit(node, b, inv):
    if node.leaf: return inv[id(node)]@b
    n = node.left.n; y = explicit(node.left, b[:n], inv); z = explicit(node.right, b[n:], inv)
    if node.lu is None: return np.vstack((y, z))
    w = inv[id(node)]@np.vstack((node.v12@z, node.v21@y)); c = node.e1.shape[1]
    return np.vstack((y-node.e1@w[:c], z-node.e2@w[c:]))
def hook(fac, rhs, *a, **k):
    root = fac.factor.root; orig = root.solve; rec = dict(pol=getattr(fac.a.oracle, 'pol', None), rhs=list(rhs.shape), widths=[], seconds=0., trans=0)
    def timed(b, trans=0):
        t = time.perf_counter(); x = orig(b, trans); rec['seconds'] += time.perf_counter()-t
        if trans: rec['trans'] += 1
        else:
            rec['widths'].append(int(b.shape[1]))
            if id(root) not in seen and b.shape[1] > 4:
                seen.add(id(root)); inv = {}; conds = []
                def build(nd):
                    if nd.lu is not None:
                        lu, piv = nd.lu; an = None
                        v, info = lapack.zgetri(lu, piv, overwrite_lu=False); inv[id(nd)] = v
                        # condition estimate of the block from its factors: ||A^-1||_1 * ||A||_1 with A = P L U rebuilt
                        L = np.tril(lu, -1)+np.eye(len(lu)); U = np.triu(lu); A = L@U
                        conds.append(float(np.linalg.norm(A, 1)*np.linalg.norm(v, 1)))
                    if not nd.leaf: build(nd.left); build(nd.right)
                build(root); y = explicit(root, np.asarray(b), inv)
                log['inv'].append(dict(pol=rec['pol'], width=int(b.shape[1]), blocks=len(inv), max_block=max(len(v) for v in inv.values()), max_block_condition=max(conds), median_block_condition=float(np.median(conds)),
                                       relative_difference=float(np.linalg.norm(y-x)/np.linalg.norm(x)), columnwise_max=float((np.linalg.norm(y-x, axis=0)/np.linalg.norm(x, axis=0)).max())))
        return x
    root.solve = timed; t = time.perf_counter()
    try: x = osolve(fac, rhs, *a, **k)
    finally: root.solve = orig
    rec['total'] = time.perf_counter()-t; log['calls'].append(rec); return x
sweep.solve = hook
scene = build_geometry_snapshot(*parse_geometry(unseen.text(case)))
opt = dict(basis_order=1, mesh_strategy='global', assembly_threads=1, blas_threads=1, factorization='compressed', angle_batch_size=256, rhs_compression='auto')
t = time.perf_counter()
with execution_scope(opt, limit_blas=True, memory_budget_gib=5.5), compact_samples():
    r = solve_monostatic_rcs_2d(scene, [ghz], list(range(361)), geometry_units='meters', strict_quality_gate=True, compute_condition_number=True)
m = r['metadata']; log.update(wall=time.perf_counter()-t, n=m['dense_largest_system'], backend=m['linear_backend'], gate=bool(m['quality_gate']['passed']), condition=m['condition_est_max'], stages=m['runtime_profile']['stage_seconds'])
print(json.dumps(log))
