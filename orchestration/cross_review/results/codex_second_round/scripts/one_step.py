"""one_step.py CHECKOUT GHZ OTHER_GHZ [ELEVATION [LENGTH_M]]: two touching boxes with a step between their tops, just around a tenth of a wavelength high.
The level at GHZ solved alone against the same frequency in a run with OTHER_GHZ (lower, so that the finest pieces stay the same). Expected: no difference."""
import sys; sys.dont_write_bytecode = True
tree, ghz, other = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); el = float(sys.argv[4]) if len(sys.argv) > 4 else 40.
sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
from GRIM_Backend.po.calculation import joints
def box(x0, x1, y1, z1):
    p = np.array([[x, y, z] for x in (x0, x1) for y in (0., y1) for z in (0., z1)])
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([p[list(t)] for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])
LONG = float(sys.argv[5]) if len(sys.argv) > 5 else .2
az = np.radians(np.arange(0., 360., 2.)); e = np.radians(el); looks = np.stack([np.cos(e)*np.cos(az), np.cos(e)*np.sin(az), np.full(len(az), np.sin(e))], 1)
wave = 299792458./(ghz*1e9); db = lambda f: 20*np.log10(np.maximum(abs(f), 1e-300))
body = lambda step: MeshBody(MeshShape(np.concatenate([box(-LONG, 0., .11, .06), box(0., .85*LONG, .11, .06+step)])), bounces=1)
# the longer one of the two wavelengths between which the rule interpolates
from GRIM_Backend.po.calculation import small_roundings
rungs = np.asarray(small_roundings.rungs_of(np.array([wave]))[0] if hasattr(small_roundings, 'rungs_of') else [wave]).ravel()
print('rungs', rungs, 'a tenth of them in mm', np.round(100*rungs, 4))
for cutoff in sorted(set(np.round(.1*rungs, 9))):
    for micro in (-300, -150, -100, -60, -30, -10, -1, 0, 1, 10, 30):
        b = body(cutoff+micro*1e-6); alone = b.fields(looks, [ghz], workers=1)[:, 0, :2]; both = b.fields(looks, [other, ghz], workers=1)[:, 1, :2]
        d = db(both)-db(alone); print(f'  {1e3*cutoff:.4f} mm {micro:+4d} um: level moves by at most {abs(d).max():6.3f} dB, more than 3 dB on {np.count_nonzero(abs(d) > 3)} of {d.size}')
