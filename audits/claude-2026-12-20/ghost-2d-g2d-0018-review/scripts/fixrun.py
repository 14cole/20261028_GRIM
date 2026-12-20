"""Reviewer's wrapper (G2D-0018): run the study runner with the study's rank-k inner-flux self-block correction applied to the
solutions the runner then records, so the reviewer's separate dense-side audit sees the corrected coefficients.
`build` below is the study's function (src/correct.py at b454c56e) reproduced unchanged apart from layout; the hook follows the study's hook.
usage: FIX_K=12 fixrun.py RUN.PY TREE CASE METHOD TAG opt=val ...     (FIX_K=0: no correction, identical to the plain runner)
FIX_POL=all applies the same correction to both polarizations instead of TM only (a reviewer variant, not the study's)."""
import os, sys, time, json, runpy
from pathlib import Path
runpy_target, root = sys.argv[1], sys.argv[2]; K = int(os.environ.get('FIX_K', '0')); POL = os.environ.get('FIX_POL', 'TM')
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
import numpy as np
from scipy.linalg import qr
sys.path.insert(0, str(Path(root).resolve() / 'tools/GHOST/scripts'))
import benchmark_twod_asymmetric as b
def build(t, k):
    n = t.n // 4
    assert t.oracle.layout['dof_map'][1, 'minus'] == (2*n, n)
    factors = []
    for block in t.far:
        rr = t.order[block.start:block.stop]; cc = t.order[block.columns]
        mask = rr // n == 2; take = cc // n == 2
        rr, cc = rr[mask], cc[take]
        c = min(len(rr) // 2, len(cc), k)
        if c < 1: continue
        keys = np.arange(c) * len(cc) // c + len(cc) // (2*c)
        a, bmat = block.u[mask], block.v[:, take]
        u = a @ bmat[:, keys] - t.oracle.get(rr, cc[keys])
        _, _, p = qr(u.T, mode='economic', pivoting=True, check_finite=False)
        rows = p[:min(3*c, len(rr))]
        z = a[rows] @ bmat - t.oracle.get(rr[rows], cc)
        z[:, keys] = u[rows]
        v = np.linalg.pinv(u[rows], rcond=1.e-3) @ z
        factors.append((rr, cc, u, v))
    return factors
orig = b.sweep.solve; cache = {}; log = dict(k=K, pol=POL, build=0.0, correction=0.0, entries=0, storage=0, blocks=0, batches=0)
def hook(f, batch, *a, **kw):
    x = orig(f, batch, *a, **kw)
    if not K or not hasattr(f.a, 'oracle') or (POL == 'TM' and f.a.oracle.layout['polarization'] != 'TM'): return x
    t = f.a
    if id(t) not in cache:
        before = t.oracle.entries; t0 = time.process_time(); cache[id(t)] = build(t, K); log['build'] += time.process_time() - t0
        log['entries'] += t.oracle.entries - before; log['blocks'] += len(cache[id(t)]); log['storage'] += sum(u.nbytes + v.nbytes + r.nbytes + c.nbytes for r, c, u, v in cache[id(t)])
    t0 = time.process_time(); r = np.zeros_like(x)
    for rr, cc, u, v in cache[id(t)]: r[rr] += u @ (v @ x[cc])
    x = x + f.inverse(r); log['correction'] += time.process_time() - t0; log['batches'] += 1
    return x
b.sweep.solve = hook
sys.path.insert(0, os.path.dirname(os.path.abspath(runpy_target))); sys.argv = [runpy_target] + sys.argv[2:]
try: runpy.run_path(runpy_target, run_name='__main__')
finally:
    os.makedirs('fix', exist_ok=True); json.dump(log, open(os.path.join('fix', sys.argv[4] + '.json'), 'w'))
