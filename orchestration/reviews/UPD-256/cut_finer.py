"""cut_finer.py CHECKOUT GHZ OUT.npz [cut=0,1,2] [step=1]: the example rocket with every triangle cut into 4 (once) or 16 (twice), all bounces, at elevations 0 and 10, 100 to 155 degrees off the nose on both sides.
The body stays exactly the same, so the levels should too. Reflecting directions that are a mean of two faces reach half as far with each cut.
cut_finer.py compare A.npz:CUT B.npz:CUT ...: average level by sectors of 15 degrees for each, and how many looks within 40 dB of the peak are more than 1 and 3 dB from the first one."""
import sys
import time

sys.dont_write_bytecode = True
import numpy as np

option = lambda name, usual: next((a.split('=')[1] for a in sys.argv if a.startswith(name + '=')), usual)
if sys.argv[1] == 'compare':
    first = None
    for name in sys.argv[2:]:
        path, cut = name.rsplit(':', 1)
        data = np.load(path)
        db, off = data[f'db{cut}'], abs(data['off'])
        first = db if first is None else first
        near = first > first.max(axis=(0, 1), keepdims=True) - 40
        apart = abs(db - first)
        mean = lambda some, p: 10 * np.log10((10 ** (db[some][:, :, p] / 10)).mean())
        print(f'{path.rsplit("/", 1)[-1]:22s} cut {cut}  ' + '  '.join(
            f'{pol}: ' + ' '.join(f'{low}-{low + 15}: {mean((off >= low) & (off < low + 15), p):6.1f}' for low in (100, 115, 130, 140))
            + f'  over 1 dB {(apart[:, :, p][near[:, :, p]] > 1).mean():4.0%}, over 3 dB {(apart[:, :, p][near[:, :, p]] > 3).mean():4.0%}' for p, pol in enumerate(('VV', 'HH'))))
    sys.exit()
tree, ghz = sys.argv[1], float(sys.argv[2])
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.geometry.surface import read_surface_blocks             # noqa: E402
from GRIM_Backend.po.calculation import mesh_estimate as m                # noqa: E402
from ghost_backend.assembly.fields import radar_frame_basis               # noqa: E402

t = read_surface_blocks(tree + '/GRIM_Backend/po/example/rocket.exo')[0] * .0254


def cut(t):
    a, b, c = t.transpose(1, 0, 2)
    d, e, f = (a + b) / 2, (b + c) / 2, (c + a) / 2
    return np.vstack([np.stack(p, axis=1) for p in ((a, d, f), (b, e, d), (c, f, e), (d, e, f))])


step = float(option('step', 1))
off = np.concatenate([np.arange(-155, -99.9, step), np.arange(100, 155.1, step)])
az, el = 90. + off, [0., 10.]                                             # the nose points at +y
out = dict(off=off)
for times in (int(n) for n in option('cut', '0,1,2').split(',')):
    more = t
    for _ in range(times):
        more = cut(more)
    begun = time.time()
    look, basis = radar_frame_basis(az, el, 90)
    x = m.MeshBody(m.MeshShape(m.to_axis_frame(more)), bounces=None).fields(look, [ghz], workers=1)[:, 0]
    jones = x[:, [0, 2, 2, 1]].reshape(len(look), 2, 2)
    f = np.einsum('nai,nab,nbj->nij', basis, jones, basis).reshape(len(az), len(el), 4)[..., [0, 3]]
    out[f'db{times}'] = 10 * np.log10(4 * np.pi * abs(f) ** 2 + 1e-30)
    print(f'{tree.rstrip("/").rsplit("/", 1)[-1]} {ghz:g} GHz, {len(more)} triangles: {time.time() - begun:.0f} s', flush=True)
np.savez(sys.argv[3], **out)
