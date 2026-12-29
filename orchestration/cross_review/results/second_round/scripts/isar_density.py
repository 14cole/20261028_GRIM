"""In the window: a coarse sweep joined with a finer sweep of a part of it (same channel).
One point at (0.3, 0.3) m, 0 dBsm. Printed: the strongest level farther than 0.7 m from it inside the shown area, i.e. a target that isn't there."""
import sys
from isar_gui import *
from isar_kit import *
from GRIM_Backend.datasets.grid import RcsGrid
P = [(.3, .3, 0., .3)]
def ch(az, f, pol='VV'): return grid(az, 0., f, field_canon(P, az, f), pols=(pol,))
def image(tag, r_):
    rows(r_); sel(window.list_freq, None); sel(window.list_az, None); sel(window.list_elev, [0]); sel(window.list_pol, [0])
    for b, name in ((window.btn_isar_image, 'ISAR'), (window.btn_isar_composite, 'Composite')):
        window._isar_meshes = []; b.click(); p.pump(ready, what='image'); p.pump()
        q = window._isar_meshes[0]; v = np.asarray(q.native_values).T; r = q._grim_image_record; X, Y = np.asarray(r.x), np.asarray(r.y)
        near = np.hypot(X[:, None] - .3, Y[None, :] - .3) < .7; W = np.where(near, v, np.nan); G = np.where(near, np.nan, v)
        i, j = np.unravel_index(np.nanargmax(W), W.shape); k, l = np.unravel_index(np.nanargmax(G), G.shape)
        m = re.search(r'unambiguous [^,]*, [^,]*?m', status()); n = re.search(r'\d+ missing[^)]*\)|weighted phase coverage[^,]*', status())
        print(f'{tag:42s} {name:9s}: shown ±{window.plot_ax.get_xlim()[1]:.2f} by ±{window.plot_ax.get_ylim()[1]:.2f} m; the point ({X[i]:.2f}, {Y[j]:.2f}) {W[i, j]:+.1f} dBsm; strongest elsewhere ({X[k]:.2f}, {Y[l]:.2f}) {G[k, l]:+.1f} dBsm | status says: {m and m[0]}; {n and n[0]}')
        window.grab().save(f'density_{tag.replace(" ", "_").replace(",", "")}_{name}.png')
window._show_isar_workspace(); choose(window.combo_isar_units, 'm')
f = np.arange(9, 10.001, .02); C_ = np.arange(-20, 20.001, .5); n = 0
def case(tag, *parts):
    global n
    g = parts[0] if len(parts) == 1 else RcsGrid.join_many(*parts); add(tag, g); image(tag, n); n += 1
case('0.5 deg alone', ch(C_, f))
case('0.5 deg, and 0.1 deg in -5..5', ch(C_, f), ch(np.arange(-5, 5.01, .1), f))
case('0.5 deg, and 0.1 deg in 10..20', ch(C_, f), ch(np.arange(10, 20.01, .1), f))
case('0.5 deg, and 0.2 deg in 10..20', ch(C_, f), ch(np.arange(10, 20.01, .2), f))
case('0.5 deg, and 0.25 deg in 10..20', ch(C_, f), ch(np.arange(10, 20.01, .25), f))
f1, f2 = np.arange(8, 12.001, .1), np.arange(8, 12.001, .05); F_ = np.arange(-20, 20.001, .25)
case('100 MHz alone', ch(F_, f1))
case('100 MHz, and 50 MHz in -5..5 deg', ch(F_, f1), ch(np.arange(-5, 5.01, .25), f2))
p.problems.clear(); p.finish()
