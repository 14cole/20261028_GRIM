"""Where does the time go? build / apply / synth timing of the synthetic inverse, per tree. usage: u66c.py GHOST_ROOT"""
import sys, time
from types import SimpleNamespace
import numpy as np
sys.path.insert(0, sys.argv[1])
from ghost_backend.compressed.hmatrix_factor import HMatrixSystem
from ghost_backend.compressed.hmatrix import HMatrixOperator
n, leaf, kwave = 4000, 96, 300.
t0 = time.perf_counter()
r = np.random.default_rng(n+leaf); t = np.sort(r.random(n))*2*np.pi; t = t[r.permutation(n)]
xy = np.column_stack([np.cos(t)*(1+.3*np.cos(3*t)), .6*np.sin(t)]); d = np.linalg.norm(xy[:, None]-xy[None, :], axis=2)
m = np.exp(-(.2+1j*kwave)*d)/np.sqrt(d+.05)*(1+.5*np.sin(t)[:, None]) + np.diag(40+10*np.cos(t))
def fetch(rows, columns):
    raw = m[np.ix_(rows, columns)]; return raw, np.zeros(raw.shape)
t1 = time.perf_counter(); op = HMatrixOperator(SimpleNamespace(n=n, get_with_error=fetch), xy, leaf=leaf)
t2 = time.perf_counter(); system = HMatrixSystem(op, xy, 1e-10, 4*1024**3, None)
t3 = time.perf_counter(); b = np.random.default_rng(1).normal(size=(n, 3))+0j; x = system.apply(b, solve=True)
t4 = time.perf_counter(); print('synth %.1f operator %.1f inverse %.1f apply %.2f residual %.1e' % (t1-t0, t2-t1, t3-t2, t4-t3, np.linalg.norm(m @ x-b)/np.linalg.norm(b)))
