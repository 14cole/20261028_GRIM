"""Two passes whose azimuths differ a little, joined in the window, then ISAR."""
import sys
from isar_gui import *
from isar_kit import *
from GRIM_Backend.datasets.grid import RcsGrid
import warnings
f = np.arange(8, 12.001, .05); pt = [(.3, .3, 0., .3)]
base = np.arange(-10, 10.001, .5)
def one(az, pols, name, k=1.): return add(name, grid(az, 0., f, np.stack([field_canon(pt, az, f)*k]*len(pols), -1)[:, None], pols=pols))
def image(tag, rowsel, pol):
    rows(rowsel); sel(window.list_freq, None); sel(window.list_az, None); sel(window.list_elev, [0]); sel(window.list_pol, [pol])
    for b, name in ((window.btn_isar_image, 'ISAR'), (window.btn_isar_composite, 'Composite')):
        window._isar_meshes = []; b.click(); p.pump(ready, what='image'); p.pump()
        m = window._isar_meshes; lv = []
        for q in m[:3]:
            v = np.asarray(q.native_values).T; r_ = q._grim_image_record; i, j = np.unravel_index(np.nanargmax(v), v.shape); lv.append((round(float(np.asarray(r_.x)[i]), 2), round(float(np.asarray(r_.y)[j]), 2), round(float(v[i, j]), 1)))
        print(f'{tag} {name}: panels {len(m)}, strongest place and level of the first ones {lv}\n     status: {status()[:420]}')
        window.grab().save(f'pairs_{tag.replace(" ", "_")}_{name}.png')
window._show_isar_workspace(); choose(window.combo_isar_units, 'm')
r0 = one(base, ('VV',), 'pass 1'); r1 = one(base + .1, ('VV',), 'pass 2'); r2 = one(base + .1, ('HH',), 'pass HH')
image('one pass', r0, 0)
warnings.simplefilter('ignore')
g0, g1, g2 = (window._dataset_grid(r) if hasattr(window, '_dataset_grid') else None for r in (r0, r1, r2))
names = [n for n in dir(window) if 'join' in n.lower()]; print(names[:10])
A = grid(base, 0., f, field_canon(pt, base, f)); B = grid(base + .1, 0., f, field_canon(pt, base + .1, f)); H = grid(base + .1, 0., f, field_canon(pt, base + .1, f), pols=('HH',))

J = RcsGrid.join_many(A, B) if hasattr(RcsGrid, 'join_many') else A.join(B)
K = RcsGrid.join_many(A, H) if hasattr(RcsGrid, 'join_many') else A.join(H)
print('joined', J.shape, K.shape, 'azimuths', J.azimuths[:5], K.polarizations)
rj = add('joined VV VV', J); rk = add('joined VV HH', K)
image('two passes', rj, 0); image('VV and HH passes', rk, 0)
p.problems.clear(); p.finish()
