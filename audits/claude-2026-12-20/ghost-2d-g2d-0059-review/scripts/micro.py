"""Per-pair cost of the stock and streamed regular-pair routines on identical batches. usage: micro.py TREE KERNEL_DIR OUT
Batches of 488 pairs (the stock batch size at order 16), panels 0.2/|k| long, neighbours 2 to 5 panel lengths apart.
Alternating calls, 60 repeats; minimum and median microseconds per pair. One pinned core."""
import sys, json, time
tree, kdir, out = sys.argv[1:]
sys.path.insert(0, tree); sys.path.insert(0, kdir)
import numpy as np
from ghost_backend.twod import operators as op
import panels
class E: node_ids = (0, 1)
rng = np.random.default_rng(5902); n = 488; rows = []
for k in (1+0j, 1-.03j, 4.1-.0j, 1.9-.05j):
    h = .2/abs(k); m = 2*n
    x = np.arange(m+1)*h; p0 = np.stack([x[:-1], .02*h*np.sin(x[:-1]/h)], 1); p1 = np.stack([x[1:], .02*h*np.sin(x[1:]/h)], 1)
    seg = p1-p0; L = np.hypot(*seg.T); nor = np.stack([seg[:, 1], -seg[:, 0]], 1)/L[:, None]; geo = (p0, p1, seg, L, nor)
    a = rng.integers(0, m-6, n); b = a+rng.integers(2, 6, n)
    for sg, dg in ((True, True), (True, False), (False, True)):
        ts, tn = [], []
        for r in range(60):
            t0 = time.perf_counter(); s = panels.stock([E()], a, b, k, True, 16, sg, dg, geo); t1 = time.perf_counter()
            c = panels.adapter([E()], a, b, k, True, 16, sg, dg, geo); t2 = time.perf_counter()
            ts.append((t1-t0)/n*1e6); tn.append((t2-t1)/n*1e6)
        assert panels.calls['range'] == 0
        rows.append(dict(k=str(k), single=sg, double=dg, stock_min=min(ts), stock_median=float(np.median(ts)), new_min=min(tn), new_median=float(np.median(tn)),
                         agree=float(max(np.abs(c[0]-s[0]).max()/max(np.abs(s[0]).max(), 1e-300), np.abs(c[1]-s[1]).max()/max(np.abs(s[1]).max(), 1e-300)))))
        print(rows[-1])
# a rejected batch: one pair out of range at the end of the batch
k = 1+0j; far = [g.copy() for g in geo]
json.dump(rows, open(out, 'w'), indent=1)
