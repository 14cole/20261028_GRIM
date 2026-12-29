"""Positions only: (1) exact frequency lists and joined or thinned bands; (2) sweeps that really jitter, stored rounded. How far does without_rounding move them, and is that nearer to the truth?"""
import sys, numpy as np
from GRIM_Backend.isar.support import without_rounding
rng = np.random.default_rng(int(sys.argv[1])); N = int(sys.argv[2])
lists = {'typical list': [1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18], 'bands': [2, 2.5, 3, 3.5, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 18], 'fib': [1, 2, 3, 5, 8, 13], '6 GHz': [5.4, 5.6, 5.9, 6.1, 6.4, 6.6, 6.9, 7.1], 'halves': [1, 2, 2.5, 3.5, 4, 5, 5.5, 6.5, 7, 8, 8.5, 9.5], 'three/two': [0, .3, .5, .8, 1., 1.3, 1.5, 1.8, 2., 2.3, 2.5]}
for k, v in lists.items(): v = np.array(v, float); w, u = without_rounding(v); print('%-14s unit %.3g moved by up to %.3f of the smallest step' % (k, u, abs(w - v).max()/np.diff(v).min()))
moved = []
for t in range(N):
    st = float(rng.choice([1, 2, 2.5, 5, 10, 12.5, 20, 25, 50, 100])); kind = t % 4; n = int(rng.integers(12, 200)); f = 8000 + st*np.arange(n)
    if kind == 0: keep = np.ones(n, bool); keep[rng.choice(np.arange(1, n - 1), min(n//3, int(rng.integers(1, 12))), replace=False)] = False; f = f[keep]; name = 'single points missing'
    if kind == 1: a = int(rng.integers(3, n - 5)); f = np.r_[f[:a], f[a:] + st*rng.integers(1, 40)]; name = 'two bands'
    if kind == 2: g = f[-1] + float(rng.choice([1, 2, 4, 5]))*st*np.arange(1, int(rng.integers(4, 60))); f = np.r_[f, g]; name = 'coarser second band'
    if kind == 3: g = 8000 + st*rng.integers(1, n)*0 + f[-1] - 8000 + st*float(rng.choice([.2, .25, .5, .4, .75]))*np.arange(1, int(rng.integers(4, 60))); f = np.r_[f, g]; name = 'finer second band'
    v = f/1000; w, u = without_rounding(v); m = abs(w - v).max()/np.diff(v).min()
    if m > 1e-3: moved.append((m, name, len(v), st, u))
print('exact frequency axes', N, 'moved', len(moved), [(round(m, 2), a, n, s, round(u, 5)) for m, a, n, s, u in sorted(moved, reverse=True)[:6]])
rows = []
for t in range(N):
    st = 1.; k = float(rng.uniform(1.2, 12)); u = st/k; n = int(rng.integers(12, 400)); j = float(rng.choice([.01, .02, .03, .05, .1, .2])); start = rng.uniform(-90, 90); true = start + np.arange(n) + rng.uniform(-j, j, n)
    s = np.round(true/u)*u
    if np.any(np.diff(s) <= 0): continue
    w, unit = without_rounding(s)
    if unit == 0: continue
    o = lambda x: x - np.mean(x - true) - true
    rows.append((abs(o(w)).max() - abs(o(s)).max(), np.sqrt(np.mean(o(w)**2)) - np.sqrt(np.mean(o(s)**2)), abs(o(s)).max(), abs(o(w)).max(), k, j, n))
r = np.array(rows); print('jittering sweeps read as rounded: %d; rms error: median stored->used change %.3f step; worse in %d; largest worsening rms %.3f, max %.3f' % (len(r), np.median(r[:, 1]), (r[:, 1] > .005).sum(), r[:, 1].max(), r[:, 0].max()))
for x in r[np.argsort(-r[:, 1])][:4]: print('   max error stored %.2f used %.2f, step/unit %.2f, jitter +-%.0f%%, %d looks' % (x[2], x[3], x[4], 100*x[5], x[6]))
