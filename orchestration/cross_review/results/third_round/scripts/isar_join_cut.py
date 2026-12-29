"""In GRIM's window: join two sweeps that meet at 20.00 and 20.01 deg, plot ISAR, Mask Cut around a target."""
import sys, time
from plot_gui import *
import plot_kit as kit
f = np.round(np.arange(8, 12.0001, .05), 9); gap = float(sys.argv[3]) if len(sys.argv) > 3 else .01
A = np.arange(0, 20.01, .5); B = np.round(A + 20 + gap, 6)
c = np.deg2rad(20.); t = lambda q: (q[0]*np.cos(c)+q[1]*np.sin(c), -q[0]*np.sin(c)+q[1]*np.cos(c), q[2], q[3])
inside = (.15, .1, 0, .7); others = [(-.2, -.15, 0, 2.), (.0, .25, -5, 1.), (-.25, .2, 3, 0.4)]
paths = []
for name, az in (('sweep_a', A), ('sweep_b', B)):
    g = kit.grid(az, f, kit.field([t(q) for q in [inside, *others]], az, f)); path = p.work/f'{name}.grim'; g.save(str(path)); paths.append(path)
load(*paths); rows(0, 1)
p.on_dialog['JoinDialog'] = lambda d: 1
w.btn_join.click()
p.pump(lambda: w.table.rowCount() == 3, what='join', timeout=30); wait()
print(names(), len(ds(2).azimuths), 'azimuths, smallest step', np.diff(np.asarray(ds(2).azimuths, float)).min().round(6), '|', say())
rows(2); pick(); 
w._show_isar_workspace(); choose(w.combo_isar_units, 'm')
combo = getattr(w, 'combo_isar_image', None)
s = time.time(); w._plot_isar_image(composite=False); wait(); print('plot', round(time.time()-s, 1), 's |', say()[:300])
w._show_mask_cut(); panel = w._mask_cut_panel
p.pump(lambda: panel.image is not None and not panel.runner.busy, what='mask source', timeout=30)
choose(panel.shape, 'Rect')
ax = panel.ax
class E: pass
def ev(x, y): e = E(); e.xdata, e.ydata = x, y; return e
panel._rectangle(ev(.05, 0.), ev(.25, .2)); p.pump()
print('note:', [l.text() for l in panel.findChildren(QtWidgets.QLabel) if l.text()][-2:])
s = time.time(); n = w.table.rowCount(); panel._finish()
def over(): return not panel.runner.busy
try: p.pump(over, what='cut', timeout=80)
except TimeoutError as e: print('still busy after', round(time.time()-s), 's'); end()
print('cut took', round(time.time()-s, 1), 's; rows', n, '->', w.table.rowCount(), '|', say()[:200], '|', [l.text() for l in panel.findChildren(QtWidgets.QLabel) if l.text()][-2:])
if w.table.rowCount() > n:
    I = kit.samples(ds(n)); want = kit.field([t(inside)], np.asarray(ds(n).azimuths, float), f)
    print(f'include {kit.rms_db(I)-kit.rms_db(want):+.2f} dB against the exact field')
end()
