"""po_same.py CHECKOUT GHZ [mesh turned|moved|split|alone|shuffled ...]: the example rocket, the same body given in another way (moved, turned about the vertical axis with the radar, each triangle cut in four, triangles in another order, the frequency alone or in a sweep up to twice as high).
How far do levels move, by how far they lie below the strongest look?"""
import sys, time
from pathlib import Path
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from GRIM_Backend.po.calculation import mesh_estimate as m
from GRIM_Backend.geometry.surface import read_surface_blocks
from ghost_backend.assembly.fields import radar_frame_basis
ghz = float(sys.argv[2]); ways = sys.argv[3:] or ['moved', 'turned', 'split', 'shuffled', 'alone']
t, block, names = read_surface_blocks(str(TREE/'GRIM_Backend/po/example/rocket.exo')); t = t*.0254
az = np.arange(0., 360., 2.); el = [0., 10., 20.]
def calc(t, az, freqs, bounces=None):
    L, B = radar_frame_basis(az, el, 90); body = m.MeshBody(m.MeshShape(m.to_axis_frame(t)), bounces=bounces)
    x = body.fields(L, freqs, workers=1)[:, freqs.index(ghz)]; J = x[:, [0, 2, 2, 1]].reshape(len(L), 2, 2)
    return np.einsum('nai,nab,nbj->nij', B, J, B).reshape(len(az), len(el), 4)[..., [0, 3]]
db = lambda f: 10*np.log10(4*np.pi*abs(f)**2+1e-30); rng = np.random.default_rng(1)
q = np.radians(33); c, h = np.cos(q), np.sin(q)
def sub(t): a, b, c_ = t.transpose(1, 0, 2); d, e, f = (a+b)/2, (b+c_)/2, (c_+a)/2; return np.vstack([np.stack(p, axis=1) for p in [(a, d, f), (b, e, d), (c_, f, e), (d, e, f)]])
for bounces in (None, 1):
    s = time.time(); base = db(calc(t, az, [ghz], bounces)); top = base.max((0, 1)); below = top-base
    for way in ways:
        got = db({'moved': lambda: calc(t+[1., 2., 3.], az, [ghz], bounces), 'turned': lambda: calc(t@[[c, h, 0], [-h, c, 0], [0, 0, 1]], az+33, [ghz], bounces), 'split': lambda: calc(sub(t), az, [ghz], bounces),
              'shuffled': lambda: calc(t[rng.permutation(len(t))], az, [ghz], bounces), 'alone': lambda: calc(t, az, [ghz, 2*ghz], bounces)}[way]())
        off = abs(got-base); row = []
        for lo, hi in ((0, 30), (30, 40), (40, 50), (50, 60), (60, 200)):
            some = (below >= lo) & (below < hi); row.append(f'{lo}-{hi}: {int(some.sum()):3d} looks, median {np.median(off[some]) if some.any() else 0:4.2f}, over 1 dB {100*np.mean(off[some] > 1) if some.any() else 0:3.0f}%, over 3 dB {100*np.mean(off[some] > 3) if some.any() else 0:3.0f}%, most {off[some].max() if some.any() else 0:4.1f}')
        print(f'{TREE.name} {ghz:g} GHz {"all bounces" if bounces is None else "one bounce"} {way:8s} | '+' | '.join(row)+f' | {time.time()-s:.0f} s', flush=True)
