"""Codex's T9 case (8 to 12 GHz, 0.12 and 0.6 degree parts, the second with every fourth frequency, 3% missing):
strongest false return beyond three resolution cells in GRIM's image, for the reference, GRIM and equal looks. t9_grim.py CHECKOUT SEEDS CODEX_T9 (branch review/plotting-codex-2, review/plotting_codex_2/t9)"""
import sys, warnings; warnings.simplefilter('ignore')
sys.path.insert(0, sys.argv[3])
import numpy as np
from methods import C, current, alternative, phase, taper, ideal_axes, fast
from scenes import scene, POINT
DX, DY = C/(4*1e10*np.sin(np.radians(12))), C/(2*4e9); db = lambda v: 20*np.log10(max(float(v), 1e-12))
def outside(x, y, z):
    far = np.ones(z.shape, bool)
    for xx, yy, _a in POINT: far &= ((x[:, None]-xx)/DX)**2+((y-yy)/DY)**2 > 9
    return db(z[far].max())
for label in ('complete', 'missing', 'hole'):
    out = []
    for seed in range(int(sys.argv[2]) if label == 'missing' else 1):
        a, f, h = scene('ISAR', label, seed, POINT); x, y, now = current('ISAR', a, f, h); at, ft = ideal_axes('ISAR', a, f)
        ideal = fast('ISAR', at, ft, phase(at, ft, POINT), x, y, taper('ISAR', at, ft)); rows = alternative('rows', 'ISAR', a, f, h, x, y)
        out.append((outside(x, y, ideal), outside(x, y, now), outside(x, y, rows)))
    q = np.array(out); print(label, len(out), 'masks; median strongest false return: complete even sweep %.1f, GRIM %.1f (worst %.1f), equal share for each look %.1f dB' % (np.median(q[:, 0]), np.median(q[:, 1]), q[:, 1].max(), np.median(q[:, 2])))
