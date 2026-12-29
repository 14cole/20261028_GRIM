import numpy as np
from kit import *
import GRIM_Backend.isar.geometry as G
rng = np.random.default_rng(6); shown = 0
for t in range(800):
    d = int(rng.choice([1, 2, 3])); r = float(rng.uniform(1.12, 3.9)); st = r*10.**-d; m = int(rng.integers(40, 500)); m = min(m, int(14/st))
    true = 345. + rng.uniform(0, .5) + st*np.arange(m); k = int(rng.integers(3, m - 3)); true = np.delete(true, k); p = np.round(true, d)
    if np.any(np.diff(p) <= 0): continue
    q = p.astype(np.float32).astype(float)
    if len(G.aperture_bands(list(range(len(q))), q)[0]) < 2 or d != 2: continue
    shown += 1
    f = np.round(np.linspace(9, 11, 41), 9); mid = true.mean(); F = field([(.4, .2, 0.), (.4 + .9*.015/np.radians(np.ptp(true))*1.2, .2, 0.)], true - mid, f)
    print('step %.5f stored with 2 decimals, %d looks from %.2f, look %d missing' % (st, m, p[0], k))
    for label, A in (('64 bit', p), ('32 bit', q)):
        b = image(grid(A, 0., f, F)); print('   %s: %d image(s): ' % (label, len(b)), '; '.join('az %.2f to %.2f, peak %.2f dB' % (np.min(x['az_values']), np.max(x['az_values']), 20*np.log10(np.asarray(x['magnitude']).max())) for x in b))
    if shown >= 3: break
