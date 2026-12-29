"""Rounded sweeps stored with 32 bits, one or two looks missing, near 0 and near 360 deg: is the image split into more than one band?"""
import numpy as np
from GRIM_Backend.isar.geometry import aperture_bands
rng = np.random.default_rng(5)
for kind in ('float64', 'float32'):
    for place in (0., 170., 345.):
        n = split = 0; ex = None
        for t in range(400):
            d = int(rng.choice([1, 2, 3])); r = float(rng.uniform(1.12, 3.9)); st = r*10.**-d; m = int(rng.integers(40, 500)); 
            if st*m > 14: m = int(14/st)
            true = place + rng.uniform(0, .5) + st*np.arange(m); p = np.round(true, d); drop = rng.choice(np.arange(2, m - 2), int(rng.integers(1, 3)), replace=False); p = np.delete(p, drop)
            if np.any(np.diff(p) <= 0): continue
            q = p.astype(np.float32).astype(float) if kind == 'float32' else p
            b = len(aperture_bands(list(range(len(q))), q)[0]); n += 1
            if b > 1: split += 1; ex = ex or (d, round(r, 3), m, drop.tolist(), b)
        print('%-8s from %5.0f deg: split %3d of %3d %s' % (kind, place, split, n, ex or ''))
