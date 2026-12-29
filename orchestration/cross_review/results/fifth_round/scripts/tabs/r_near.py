"""Even sweeps whose step is nearly a whole number of the last decimal: how strong is the false return in the image? argv: axis(f|a) start step n decimals place"""
import sys, numpy as np
from kit import *
from GRIM_Backend.isar.support import sampling_limits
try: from GRIM_Backend.isar.support import without_rounding
except ImportError: without_rounding = None
axis = sys.argv[1]; a0, st, n, dec, p = [float(v) for v in sys.argv[2:7]]; n = int(n)
t = a0 + st*np.arange(n); s = np.round(t, int(dec))
if axis == 'f': taz = az = np.linspace(-2, 2, 21); tf, f = t, s; pt = (0., p, 0.)
else: tf = f = np.linspace(9, 11, 41); taz, az = t - t.mean(), s - np.round(t.mean(), int(dec)); pt = (p, 0., 0.)
F = field([pt], taz, tf)
if without_rounding is not None: v = without_rounding(s)[0]; print('largest position error in steps: stored %.3f, used %.3f' % (abs(s - t).max()/st, abs(v - t - np.mean(v - t)).max()/st))
print('stored steps', dict(zip(*[x.tolist() for x in np.unique(np.round(np.diff(s), 9), return_counts=True)])))
for label, A, G in (('exact', taz, tf), ('stored', az, f)):
    b = image(grid(A, 0., G, F), aperture_mode='coherent')[0]; lim = b['supported_area']['limits']
    print('%-7s target %6.2f dB, strongest elsewhere %6.2f dB at (%.2f, %.2f), shown to x %.2f y %.2f m' % (label, level(b, pt[0], pt[1], .1)[0], *highest_elsewhere(b, [pt[:2]], .5, .4), *lim[:2]))
