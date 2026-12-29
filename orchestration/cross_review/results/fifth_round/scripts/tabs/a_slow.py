"""Sweeps whose step changes slowly (even in sine, logarithmic frequencies, chirped), stored with few decimals: limits and positions."""
import numpy as np
from GRIM_Backend.isar.support import sampling_limits, missing_steps
from GRIM_Backend.isar.geometry import aperture_bands
try: from GRIM_Backend.isar.support import without_rounding
except ImportError: without_rounding = None
F = np.linspace(9e9, 11e9, 41); A = np.linspace(-5, 5, 41)
def report(name, exact, stored, axis):
    lim = [sampling_limits(p, F)[0] if axis == 'az' else sampling_limits(A, p*1e9)[1] for p in (exact, stored)]
    b = len(aperture_bands(list(range(len(stored))), stored)[0]) if axis == 'az' else 1
    e = ''
    if without_rounding is not None:
        v, u = without_rounding(stored); d = v - exact; e = 'unit %.4g position error stored %.4f new %.4f of a step' % (u, np.abs(stored-exact).max()/np.diff(exact).mean(), np.abs(d).max()/np.diff(exact).mean())
    print('%-46s limit exact %.3f stored %.3f m (%+.0f%%), bands %d, gaps %d  %s' % (name, *lim, 100*(lim[1]/lim[0]-1), b, missing_steps(np.diff(stored)).sum(), e))
for span in (5, 10, 20, 40):
    for n in (81, 161, 321):
        x = np.degrees(np.arcsin(np.linspace(-np.sin(np.radians(span)), np.sin(np.radians(span)), n)))
        for d in (1, 2, 3):
            s = np.round(x, d)
            if len(np.unique(s)) == n and 10.**-d > .02*np.diff(x).mean(): report(f'even in sine +-{span}, {n} looks, {d} decimals', x, s, 'az')
for lo, hi, n in ((2, 18, 201), (8, 12, 101), (8, 12, 401), (2, 6, 101)):
    x = np.geomspace(lo, hi, n)
    for d in (1, 2, 3):
        s = np.round(x, d)
        if len(np.unique(s)) == n and 10.**-d > .02*np.diff(x).mean(): report(f'logarithmic {lo}-{hi} GHz, {n}, {d} decimals', x, s, 'f')
