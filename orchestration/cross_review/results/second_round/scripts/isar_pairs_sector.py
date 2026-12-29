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

def one_image(tag, rowsel, lo, hi, ap=None, interp=None, b=None):
    rows(rowsel); sel(window.list_freq, None); sel(window.list_elev, [0]); sel(window.list_pol, [0])
    az = np.asarray(window.active_dataset.azimuths); sel(window.list_az, set(np.flatnonzero((az >= lo) & (az <= hi)).tolist()))
    window.chk_isar_aperture.setChecked(False); window.chk_isar_az_interp.setChecked(False)
    if ap: window.spin_isar_ap_center.setValue(ap[0]); window.spin_isar_ap_width.setValue(ap[1]); window.chk_isar_aperture.setChecked(True)
    if interp: window.spin_isar_az_min.setValue(interp[0]); window.spin_isar_az_max.setValue(interp[1]); window.spin_isar_az_step.setValue(interp[2]); window.chk_isar_az_interp.setChecked(True)
    p.pump(); window._isar_meshes = []; (b or window.btn_isar_image).click(); p.pump(ready, what='image'); p.pump()
    m = window._isar_meshes; lv = []
    for q in m[:2]:
        v = np.asarray(q.native_values).T; r_ = q._grim_image_record; X, Y = np.asarray(r_.x), np.asarray(r_.y); W = v.copy(); big = []
        for _ in range(4):
            i, j = np.unravel_index(np.nanargmax(W), W.shape); big.append((round(float(X[i]), 2), round(float(Y[j]), 2), round(float(W[i, j]), 1))); W[np.ix_(abs(X - X[i]) < .15, abs(Y - Y[j]) < .15)] = -200
        lv.append(big)
    print(f'{tag}: panels {len(m)} of {len(window.plot_figure.axes)} axes; strongest places (x, y, dBsm) per panel {lv}\n     status: {status()[:1100]}')
    window.grab().save(f'pairs_{tag.replace(" ", "_")}.png')
one_image('all looks aperture 0+-10', rj, -11, 11, ap=(0., 20.4))
one_image('looks -5..5', rj, -5, 5.2)
one_image('looks -5..5 composite', rj, -5, 5.2, b=window.btn_isar_composite)
one_image('interp az', rj, -11, 11, interp=(-10., 10., .1))
p.problems.clear(); p.finish()
