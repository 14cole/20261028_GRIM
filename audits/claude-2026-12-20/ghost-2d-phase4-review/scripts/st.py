"""Operator-level stress of the rank-pilot change with explicit matrices (my own, independent of the kit's stress.py).
usage: st.py TREE CASE OUT.json   CASE = kernel:geometry:n:param   one process per tree and case
Builds a dense complex matrix, wraps it in an oracle with get_with_error, assembles HMatrixOperator with product defaults
(no constants patched) and compares products in the three modes against the explicit matrix."""
import sys, os, json, time, resource
tree, case, out = sys.argv[1:4]
sys.path.insert(0, os.path.join(tree, 'tools', 'GHOST'))
import numpy as np
from scipy.special import hankel2
from ghost_backend.compressed import hmatrix as hm
kern, geom, n, par = case.split(':'); n = int(n); par = float(par)
rng = np.random.default_rng(20261219)
t = (np.arange(n)+.5)/n
if geom == 'arc':    xy = np.column_stack((np.cos(1.5*np.pi*t), .6*np.sin(1.5*np.pi*t)))               # open elliptical arc
elif geom == 'gap':  h = n//2; s = (np.arange(h)+.5)/h; xy = np.vstack((np.column_stack((s, 0*s)), np.column_stack((s, 0*s+2e-4))))  # two faces 2e-4 apart
elif geom == 'spiral': xy = np.column_stack(((.2+.8*t)*np.cos(14*np.pi*t), (.2+.8*t)*np.sin(14*np.pi*t)))  # tightly wound, faces see each other
elif geom == 'wing': xy = np.column_stack((np.cos(2*np.pi*t), .06*np.sin(2*np.pi*t)*(1+.5*np.cos(2*np.pi*t))))  # thin closed shape, 16:1
else: raise SystemExit('geometry')
L = np.sum(np.hypot(*np.diff(xy, axis=0).T)); h = L/n
d = xy[:, None, :]-xy[None, :, :]; r = np.hypot(d[..., 0], d[..., 1]); np.fill_diagonal(r, 1.)
if kern in ('helm', 'asym', 'dlp'):
    k = 2*np.pi/(par*h)                                   # par = points per wavelength
    A = hankel2(0, k*r)*h*k
    if kern == 'dlp':                                      # nonsymmetric: normal derivative on the source side
        tan = np.gradient(xy, axis=0); nrm = np.column_stack((tan[:, 1], -tan[:, 0])); nrm /= np.linalg.norm(nrm, axis=1)[:, None]
        A = hankel2(1, k*r)*k*h*np.einsum('ijk,jk->ij', d, nrm)/r
    if kern == 'asym':                                     # nonsymmetric with rows and columns of very different size
        rs = 10.**rng.uniform(-4, 4, n); cs = 10.**rng.uniform(-3, 3, n)
        A = rs[:, None]*(A*np.exp(1j*k*(xy[:, :1]-.3*xy[None, :, 1])))*cs[None, :]
elif kern == 'rank':                                       # exact rank everywhere, no geometry behind it
    q = int(par); z = lambda s: rng.standard_normal(s)+1j*rng.standard_normal(s)
    A = z((n, q))@z((q, n))/np.sqrt(q)
elif kern == 'full':                                       # incompressible far field
    A = rng.standard_normal((n, n))+1j*rng.standard_normal((n, n))
elif kern == 'slow':                                       # algebraic singular value decay: far rank keeps growing with tolerance
    A = np.exp(-par*r)/(r+h)**1.5*(1+0j)*np.cos(40*np.pi*(t[:, None]-t[None, :])**2)
else: raise SystemExit('kernel')
np.fill_diagonal(A, np.abs(A).sum(axis=1).max()*(1+.3j))
class Oracle:
    def __init__(s, M): s.matrix, s.n, s.calls, s.entries = M, len(M), 0, 0
    def get_with_error(s, rows, cols):
        v = s.matrix[np.ix_(rows, cols)]; s.calls += 1; s.entries += v.size
        return v, np.zeros(v.shape)
src = Oracle(A); log = []
if hasattr(hm, '_pilot_guesses'):
    orig = hm._pilot_guesses
    def wrap(previous, finer, shapes):
        shapes = list(shapes); g = orig(previous, finer, shapes); log.append(dict(previous=previous, finer=finer, shapes=[list(map(int, s)) for s in shapes], guesses={int(a): int(b) for a, b in g.items()})); return g
    hm._pilot_guesses = wrap
cross = []
oc = hm.cross_approximation
def cwrap(*a, **kw):
    f, e = oc(*a, **kw); cross.append([list(map(int, a[2])), int(a[4]), int(max(u.shape[0] if u.shape[0] < u.shape[1] else u.shape[1] for u, v in f))]); return f, e
hm.cross_approximation = cwrap
res = dict(case=case, tree=os.path.basename(tree), n=n)
t0 = time.perf_counter(); c0 = time.process_time()
try:
    op = hm.HMatrixOperator(src, xy)
    res.update(seconds=time.perf_counter()-t0, cpu=time.process_time()-c0, bytes=int(op.bytes), dense_far=len(op.dense_far), far=len(op.far), near=len(op.near), fetch_entries=int(op.fetch_entries), fetch_calls=int(op.fetch_calls),
               oracle_entries=src.entries, leaf=op.leaf, tolerance=op.tolerance, max_rank=max([row.u.shape[1] for row in op.far if row.v is not None] or [0]))
    x = rng.standard_normal((n, 3))+1j*rng.standard_normal((n, 3)); err = []
    for mode, M in enumerate((A, A.T, A.conj().T)):
        y = M@x; err.append(float(np.abs(op.matmul(x, mode)-y).max()/np.abs(y).max()))
    res['product_error'] = err
    # row-wise worst error over all rows relative to |A||x| (scaling-free)
    res['product_rowwise'] = float((np.abs(op.matmul(x, 0)-A@x)/(np.abs(A)@np.abs(x))).max())
except Exception as e:
    res.update(seconds=time.perf_counter()-t0, error=type(e).__name__+': '+str(e)[:300], oracle_entries=src.entries)
res.update(rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, pilot=log, pilot_triggers=sum(1 for l in log if l['guesses']), cross=len(cross),
           cross_wasted=sum(1 for s, g, q in cross if q*(s[0]+s[1]) >= s[0]*s[1]))
json.dump(res, open(out, 'w'))
print({k: v for k, v in res.items() if k not in ('pilot',)})
