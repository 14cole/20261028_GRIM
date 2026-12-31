"""FINE.npz COARSE.npz NAME=FILE.npz[:KEY] ...: shares of looks within 3 dB of the mean of two reference meshes, where these agree within 0.5 dB, and of all looks against the finer mesh.
Files hold F (look, VV HH) or, with :KEY, levels in dBsm; the looks in the same order (sorted here by azimuth and elevation if the file has them)."""
import sys, numpy as np
from looks import dB
def levels(f):
    f, _, key = f.partition(':'); z = np.load(f); x = z[key] if key else dB(z['F'][:, :2]); return x[np.lexsort((z['el'], z['az']))] if 'az' in z.files and len(z['az']) == len(x) else x.reshape(-1, 2)
a, b = levels(sys.argv[1]), levels(sys.argv[2]); az = np.sort(np.load(sys.argv[1])['az']); ok = np.abs(a - b) <= .5; m = .5 * (a + b); near = np.repeat(az[:, None] <= 30, 2, 1); print(f'{ok.sum()} of {ok.size} looks settled, {(ok & near).sum()} within 30 degrees of the nose')
for s in sys.argv[3:]:
    n, f = s.split('=', 1); x = levels(f); e = np.abs(x - m); print(f'{n:22s} within 3 dB {100 * (e[ok] <= 3).mean():5.1f}%, near the nose {100 * (e[ok & near] <= 3).mean():5.1f}%, most {e[ok].max():4.1f} dB; all looks {100 * (np.abs(x - a) <= 3).mean():5.1f}%')
