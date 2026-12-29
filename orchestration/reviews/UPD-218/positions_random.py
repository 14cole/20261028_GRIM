"""Positions before they were rounded (UPD-218): how near is GRIM to the true ones?

usage: positions_random.py CHECKOUT SEED SECONDS

Random sweeps whose true positions are known. "off" is the largest distance from the true positions, less a common offset, in steps of the sweep.
"""
import sys, time
import numpy as np
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP

root = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(root))
from GRIM_Backend.isar.support import without_rounding
rng = np.random.default_rng(int(sys.argv[2])); end = time.time() + float(sys.argv[3])

def half_up(v, unit): return np.array([float((Decimal(repr(round(float(x)/unit, 9)))).quantize(Decimal(1), ROUND_HALF_UP)) for x in v])*unit
def rounded(v, unit):
    kind = rng.integers(3)
    w = np.round(v/unit)*unit if kind == 0 else half_up(v, unit) if kind == 1 else np.floor(v/unit + 1e-9)*unit
    w = np.round(w, 9)
    return w.astype(np.float32).astype(float) if rng.random() < .25 else w
def off(x, true): d = x-true; return (d.max()-d.min())/2
def steps_of(kind):
    n = int(rng.integers(24, 400)); step = float(rng.choice([.05, .1, .125, .15, .2, .25, .3, 1/3, .35, .4, .5, .6, .7, .75, 1., 1.25, 1.5, 2., 2.5, 3.]) if rng.random() < .7 else rng.uniform(.02, 3.))
    start = float(rng.choice([0., -180., 7.05, -33.3, rng.uniform(-90, 90)])); return n, step, start
tally = {}
def note(name, wrong, text):
    t = tally.setdefault(name, [0, 0, []]); t[0] += 1
    if wrong:
        t[1] += 1
        if len(t[2]) < 4: t[2].append(text)
while time.time() < end:
    n, step, start = steps_of(0); numbers = np.arange(n); true = start + step*numbers
    # Exact sweeps stay as they are.
    e = true.astype(np.float32).astype(float) if rng.random() < .5 else true
    x, u = without_rounding(e); note('exact, even', not np.array_equal(x, e), f'step {step:.4g}, {n} looks: moved by {off(x, e)/step:.2f} steps')
    keep = np.sort(rng.permutation(n)[:max(12, int(n*rng.uniform(.95, 1)))]); e2 = true[keep]
    x, u = without_rounding(e2); note('exact, up to 5% of the looks missing', off(x, e2) > .02*step, f'step {step:.4g}, {n} looks, {n-len(keep)} missing: moved by {off(x, e2)/step:.2f} steps')
    # Truly uneven positions, stored finely.
    jitter = float(rng.uniform(.02, .25)); j = true + jitter*step*rng.uniform(-1, 1, n)
    if (np.diff(j) > 0).all():
        fine = float(10.**np.floor(np.log10(jitter*step/5))); s = np.round(np.round(j/fine)*fine, 9); x, u = without_rounding(s)
        note('truly uneven (2 to 25% of a step), stored finely', off(x, j) > off(s, j)+.02*step, f'step {step:.4g}, jitter {jitter:.2f}, unit {fine:g}, {n} looks: off by {off(x, j)/step:.2f} instead of {off(s, j)/step:.2f} steps')
    # Rounded ones.
    unit = float(rng.choice([1., .5, .1, .05, .01, .001, 1/64])); 
    if not .03 < unit/step < .8: continue
    r = rounded(true, unit)
    if not (np.diff(r) > 0).all(): continue
    x, u = without_rounding(r); note('even, rounded', off(x, true) > max(.35*unit, 1e-6), f'step {step:.4g}, unit {unit:g}, {n} looks: off by {off(x, true)/step:.3f} steps, stored {off(r, true)/step:.3f}')
    r2, t2 = r[keep], true[keep]
    x, u = without_rounding(r2); note('even, rounded, up to 5% missing', off(x, t2) > max(.35*unit, 1e-6), f'step {step:.4g}, unit {unit:g}, {n} looks, {n-len(keep)} missing: off by {off(x, t2)/step:.3f} steps, stored {off(r2, t2)/step:.3f}')
    r3 = rounded(j, unit)
    if (np.diff(j) > 0).all() and (np.diff(r3) > 0).all():
        x, u = without_rounding(r3); note('truly uneven and rounded', off(x, j) > off(r3, j)+.25*unit, f'step {step:.4g}, jitter {jitter:.2f}, unit {unit:g}, {n} looks: off by {off(x, j)/step:.2f} instead of {off(r3, j)/step:.2f} steps')
    # Two parts with other steps, each rounded.
    m = int(rng.integers(12, 200)); other = step*float(rng.choice([.5, 2., 3., 1.5])); t = np.r_[true, true[-1] + other*np.arange(1, m+1)]; r = rounded(t, unit)
    if (np.diff(r) > 0).all() and unit/other < .8:
        x, u = without_rounding(r); note('two parts with other steps, rounded', off(x, t) > off(r, t)+.1*unit, f'steps {step:.4g} and {other:.4g}, unit {unit:g}, {n}+{m} looks: off by {off(x, t)/step:.2f} instead of {off(r, t)/step:.2f} steps')
for name, (count, wrong, texts) in tally.items():
    print(f'{name:52s} {wrong:6d} wrong of {count}')
    for text in texts: print('      ', text)
