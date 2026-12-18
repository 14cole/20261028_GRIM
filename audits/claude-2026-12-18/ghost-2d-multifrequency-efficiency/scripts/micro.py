"""Micro-benchmark: frequency-independent geometry arithmetic against the frequency-dependent kernel for one block of point pairs.
Uses the product's own Hankel routine when it can be imported. usage: micro.py GHOST_ROOT"""
import sys, time
import numpy as np
from scipy.special import hankel2
sys.path.insert(0, sys.argv[1])
try:
    from ghost_backend.twod.operators import _stable_hankel2_array as product_h
except Exception: product_h = None
rng = np.random.default_rng(0); m = 1500
x, y = rng.random((2, m)); nx, ny = rng.standard_normal((2, m)); u, v = rng.random((2, m))+3.
def best(f, n=5):
    t = []
    for _ in range(n): t0 = time.perf_counter(); f(); t.append(time.perf_counter()-t0)
    return min(t)
def geom():
    dx = x[:, None]-u[None, :]; dy = y[:, None]-v[None, :]; r = np.sqrt(dx*dx+dy*dy); return r, (dx*nx[:, None]+dy*ny[:, None])/r
r, c = geom(); k = 40.
tg = best(geom); t0 = best(lambda: hankel2(0, k*r)); t1 = best(lambda: hankel2(1, k*r)); tm = best(lambda: (hankel2(1, k*r)*c)*(0.25j*k))
out = dict(pairs=m*m, geometry_seconds=tg, scipy_h0=t0, scipy_h1=t1, combine=tm-t1, geometry_share_of_kernel_work=tg/(tg+t0+t1), cached_bytes_per_pair=16)
if product_h is not None:
    try:
        tp0 = best(lambda: product_h(0, k*r)); tp1 = best(lambda: product_h(1, k*r)); out.update(product_h0=tp0, product_h1=tp1, geometry_share_with_product_kernel=tg/(tg+tp0+tp1))
    except Exception as exc: out['product_kernel_error'] = str(exc)[:100]
import json; print(json.dumps(out, indent=1))
