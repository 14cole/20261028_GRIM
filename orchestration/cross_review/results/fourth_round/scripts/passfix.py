"""passfix.py: trial for two rounded runs: every second look must be a (rounded) even sweep of its own, and the runs must not lie half a step apart."""
import numpy as np; from both import *
def passes(p):
    if (new_s._rounding_units(np.diff(p), 5e-7 * np.abs(p).max()) > 0).all(): return 1, np.diff(p).mean()   # an even sweep explains it
    for k in (2, 3):
        if len(p) < 6 * k: continue
        subs = [p[i::k] for i in range(k)]; n = min(map(len, subs)); st = [np.diff(s) for s in subs]; step = np.mean([d.mean() for d in st])
        fine = all(np.ptp(d) <= .1 * d.mean() or (new_s._rounding_units(d, 5e-7 * np.abs(p).max()) > 0).all() for d in st)
        off = [np.mean(s[:n] - subs[0][:n]) / step for s in subs]
        if fine and max(abs(o - i / k) for i, o in enumerate(off)) > .1 / k * 1.5: return k, step
    return 1, np.diff(p).mean()
rng = np.random.default_rng(5); F = np.arange(8e9, 12.01e9, 1e8); c = dict(runs=0, now_wrong=0, trial_wrong=0, even=0, even_wrong=0)
for _ in range(4000):
    step = float(rng.choice([1/3, .25, .75, .15, .35, .6, .125, 1.5])); dec = 1 if step != .125 else 2; n = int(rng.integers(12, 150)); a = float(rng.uniform(-90, 90)) + step * np.arange(n); off = float(rng.uniform(.1, .4))
    e = np.unique(np.round(a, dec))
    if len(e) == n: c['even'] += 1; c['even_wrong'] += passes(e)[0] > 1
    p = np.round(np.unique(np.round(np.r_[a, a + off * step], dec)), 9); d = np.unique(np.round(np.diff(p) * 10**dec))
    if len(p) != 2 * n or len(d) < 3: continue
    c['runs'] += 1; c['now_wrong'] += new_s.look_steps(p, F)[1][0].max() < .8 * step; k, s = passes(p); c['trial_wrong'] += k == 1 or abs(s / step - 1) > .1
print(c)
