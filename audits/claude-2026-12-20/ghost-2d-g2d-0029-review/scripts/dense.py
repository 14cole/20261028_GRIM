"""Same-mesh dense LU for the HH (TM) system from exact coefficients stored in permuted positions."""
import sys, json, time, numpy as np, scipy.linalg as la
mm, o, cen = sys.argv[1:4]; runs = sys.argv[4:]
order = np.load(cen)['order']; res = {}
A = np.load(mm, mmap_mode='r'); n = A.shape[0]
def resid(tag, i):
    b = np.load(f'{o}/{tag}-rhs{i}.npy')[order]; x = np.load(f'{o}/{tag}-x{i}.npy')[order]; r = np.empty_like(b); nx = abs(x).sum(0)
    rown = np.empty(n)
    for a in range(0, n, 512):
        blk = np.asarray(A[a:a+512]); r[a:a+512] = blk @ x - b[a:a+512]; rown[a:a+512] = abs(blk).sum(1)
    ninf = rown.max(); be = abs(r).max(0)/(ninf*abs(x).max(0) + abs(b).max(0))
    return dict(backward_max=float(be.max()), over=int((be > 1e-12).sum()), cols=int(b.shape[1]), rel_resid_max=float((abs(r).max(0)/abs(b).max(0)).max()), ninf=float(ninf))
res = json.load(open(f'{o}/resid.json'))
t = time.perf_counter(); M = np.load(mm); print('loaded', time.perf_counter()-t, flush=True)
t = time.perf_counter(); from scipy.linalg.lapack import zgetrf, zgetrs
F = M.T; assert F.flags.f_contiguous
lu, piv, info = zgetrf(F, overwrite_a=1); assert info == 0 and np.shares_memory(lu, M)
solve = lambda b: zgetrs(lu, piv, b, trans=1)[0]; res['lu_seconds'] = time.perf_counter()-t; print('factored', res['lu_seconds'], flush=True)
tag = runs[0]
for i in (2, 3):
    b = np.load(f'{o}/{tag}-rhs{i}.npy')[order]; y = solve(b)
    r = np.empty_like(b)
    for a in range(0, n, 512): r[a:a+512] = np.asarray(A[a:a+512]) @ y - b[a:a+512]
    y2 = y - solve(r)   # one refinement step against the stored exact matrix
    for a in range(0, n, 512): r[a:a+512] = np.asarray(A[a:a+512]) @ y2 - b[a:a+512]
    res[f'dense-resid{i}'] = float((abs(r).max(0)/abs(b).max(0)).max())
    full = np.empty_like(y2); full[order] = y2; np.save(f'{o}/dense-x{i}.npy', full)
    for g in runs:
        bb = np.load(f'{o}/{g}-rhs{i}.npy'); x = np.load(f'{o}/{g}-x{i}.npy')
        res[f'{g}-sol{i}'] = dict(rhs_same=bool(np.array_equal(bb[order], b)), rel_inf=float((abs(x-full).max(0)/abs(full).max(0)).max()))
    print(i, res[f'dense-resid{i}'], {g: res[f'{g}-sol{i}'] for g in runs}, flush=True)
json.dump(res, open(f'{o}/dense.json', 'w'))
