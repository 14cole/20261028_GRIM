"""w1.py: exact sweeps (not rounded beyond their own decimals) of many kinds. Which ones does GRIM move?"""
import sys, collections
import numpy as np
from rv import tree
from GRIM_Backend.isar.support import without_rounding
rng = np.random.default_rng(5)
out = collections.defaultdict(lambda: [0, 0, 0.0, None])


def check(kind, p):
    p = np.unique(np.round(np.asarray(p, float), 9)); v, u = without_rounding(p)
    step = np.median(np.diff(p)); off = np.abs((v - p) - np.mean(v - p)).max() / step
    o = out[kind]; o[0] += 1
    if off > 0.02:
        o[1] += 1
        if off > o[2]: o[2], o[3] = off, (np.round(np.diff(p) / np.diff(p).min(), 2)[:60].tolist(), round(float(step), 4), len(p))


for step in (1., .5, .25, .1, .2, 1/3, .05, .01, 2.):
    for n in (20, 30, 40, 60, 90, 120, 181, 361, 401, 721):
        p = step * np.arange(n)
        for k in (4, 5, 6, 8, 9, 10, 11, 12, 15, 16, 20, 21, 25, 32, 50, 51, 64, 100, 128):
            for first in (0, 1, k // 2, k - 1):
                m = np.ones(n, bool); m[first::k] = False
                if m.sum() > 12 and (~m).sum() > 0: check(f'every {k}th sample missing', p[m])
            for width in (2, 3, 5):
                m = np.ones(n, bool)
                for s in range(k - width, n, k): m[s:s + width] = False
                if k > width + 3 and m.sum() > 12 and not m.all(): check(f'blocks of {width} missing regularly', p[m])
        for q in (.01, .02, .04, .07, .1, .15, .2, .3):
            for _ in range(8):
                m = rng.random(n) >= q; m[[0, -1]] = True
                if m.sum() > 12 and not m.all(): check(f'missing at random {q:g}', p[m])
        for other in (.5, 2., 1.5, 2/3, .4, 2.5, .2, 5., 3., 1/3, 1.25, .75):
            for joint in (step, step * other, step / 2, step * 1.5):
                for n2 in (5, 11, 30):
                    b = p[:n // 2]; check('two sweeps joined', np.r_[b, b[-1] + joint + step * other * np.arange(n2)])
                    check('fine sector in the middle', np.r_[b, b[-1] + joint + step * other * np.arange(n2), b[-1] + 2 * joint + step * other * (n2 - 1) + b])
            check('union of two sweeps with other steps', np.r_[p, p[:max(4, int(n / other))] * other])
        for shift in (.1, .2, .25, .3, 1/3, .4, .5, .6, 2/3, .75, .8, .9):
            check(f'two passes {min(shift, 1 - shift):.2f} apart', np.r_[p, p + shift * step])
            for q in (.02, .1):
                m = rng.random(2 * n) >= q; check(f'two passes {min(shift, 1 - shift):.2f} apart, some missing', np.sort(np.r_[p, p + shift * step])[m])
print(tree())
for k in sorted(out):
    n, bad, worst, example = out[k]
    if bad: print(f'{k}: {bad} of {n} moved, by up to {worst:.2f} steps, e.g. {example}'[:520])
print('right:', ', '.join(f'{k} ({v[0]})' for k, v in sorted(out.items()) if not v[1]))
