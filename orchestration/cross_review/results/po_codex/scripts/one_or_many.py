"""one_or_many.py CHECKOUT [coated]: the example rocket at 1, 3 and 5 GHz, each frequency alone and all with 10 GHz in one run, all bounces: how far VV and HH move, by depth below the peak."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np
tree = sys.argv[1]; sys.path[:0] = [tree, tree+'/tools/GHOST']; name = tree.rsplit('/', 1)[-1]
from GRIM_Backend.po.calculation import mesh_estimate as m
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
from GRIM_Backend.geometry.surface import read_surface_blocks
t, block, names = read_surface_blocks(tree+'/GRIM_Backend/po/example/rocket.exo'); t = m.to_axis_frame(t)*.0254; az = np.radians(np.arange(3, 360, 9.)); looks = np.concatenate([np.stack([np.cos(az)*np.cos(e), np.sin(az)*np.cos(e), np.full(len(az), np.sin(e))], 1) for e in np.radians([0., 20.])]) @ m.to_axis_frame(np.eye(3))
f = np.array([1., 3., 5., 10.]); coated = 'coated' in sys.argv; skin = np.where(block == 0, 1, 0) if coated else None; Z = np.array([[(150+60j)/376.730313668]*4]) if coated else None
body = MeshBody(MeshShape(t, skin=skin) if coated else MeshShape(t), bounces=None); db = lambda v: 10*np.log10(4*np.pi*np.maximum(np.abs(v)**2, 1e-30)); together = db(body.fields(looks, f, impedance=Z, workers=1))[..., :2]
for i, g in enumerate(f[:3]):
    one = db(body.fields(looks, [g], impedance=None if Z is None else Z[:, :1], workers=1))[:, 0, :2]; off, deep = np.abs(together[:, i]-one), one.max()-one
    print(f'{name}, {"coated nose" if coated else "bare"}, {g:g} GHz: {len(off)} looks, VV and HH; more than 3 dB: {(off > 3).sum()} of {off.size}, of those within 40 dB of the peak {((off > 3) & (deep < 40)).sum()} of {(deep < 40).sum()}, more than 1 dB {((off > 1) & (deep < 40)).sum()}; largest within 40 dB {off[deep < 40].max():.1f} dB', flush=True)
