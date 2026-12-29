"""cut_in_window.py: in GRIM's window, a file with rounded azimuths and frequencies beside the same samples with exact ones.

ISAR and Composite, Mask Cut with Include and Exclude: does the cut keep the stored azimuths and frequencies, and is it as clean as from exact positions?
Then the recorded script of the image, run by itself: is it the image of the window?
Start with the fourth round's run.sh: run.sh CHECKOUT ../../../../reviews/UPD-218/cut_in_window.py CHECKOUT out
"""
import sys
from isar_gui import *
from isar_kit import *
from decimal import Decimal, ROUND_HALF_UP
def half_up(v, d): return np.array([float(Decimal(repr(round(float(x), 9))).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP)) for x in v])


A, B = [(1.2, .35, 0., .3)], [(-.9, -.4, -3., 1.)]
az_true, f_true = .15*np.arange(-40, 41), 8 + .025*np.arange(81); az, f = half_up(az_true, 1), half_up(f_true, 2)
F = field_canon(A + B, az_true, f_true); a, w = field_canon(A, az_true, f_true), field_canon(B, az_true, f_true)
wrong = 0
window._show_isar_workspace(); choose(window.combo_isar_units, 'm')
places = [add('exact', grid(np.round(az_true, 9), 0., np.round(f_true, 9), F), save=True), add('rounded', grid(az, 0., f, F), save=True)]
left = {}
for row in places:
    data = window.table.item(row, 0).data(256); name = window.table.item(row, 0).text()
    for button, view in ((window.btn_isar_image, 'ISAR'), (window.btn_isar_composite, 'Composite')):
        for include in (True, False):
            rows(row); sel(window.list_freq, None); sel(window.list_az, None); sel(window.list_elev, [0]); sel(window.list_pol, [0])
            window._isar_meshes = []; button.click(); p.pump(ready, what='image'); p.pump()
            band = window._isar_meshes[0]._grim_image_record.metadata['band']; con = band['image_contract']
            bx, by = np.array(con['cross_range_basis'][:2]), np.array(con['range_basis'][:2]); x, y = bx @ A[0][:2], by @ A[0][:2]
            window.btn_mask_cut.click(); panel = window._mask_cut_panel; p.pump(lambda: not panel.runner.busy, what='source')
            panel.operation.setCurrentIndex(0 if include else 1); panel.shape.setCurrentIndex(1); p.pump(); ev = lambda x, y: type('E', (), dict(xdata=x, ydata=y))()
            panel._rectangle(ev(x - .3, y - .3), ev(x + .3, y + .3)); note = panel.message.text(); n = window.table.rowCount()
            panel._finish(); p.pump(lambda: not panel.runner.busy, what='cut'); p.pump(lambda: window.table.rowCount() > n, what='new row')
            cut = window.table.item(n, 0).data(256); G = np.asarray(cut.rcs)[:, 0, :, 0]/np.sqrt(4*np.pi); s = np.s_[8:-8, 8:-8]
            c = np.linalg.lstsq(np.stack([a[s].ravel(), w[s].ravel()], 1), G[s].ravel(), rcond=None)[0]; rest = G[s] - (a[s] if include else w[s])
            same = np.array_equal(cut.azimuths, data.azimuths) and np.array_equal(cut.frequencies, data.frequencies)
            error = 20*np.log10(np.linalg.norm(rest)/np.linalg.norm(a[s] if include else w[s])); left[name, view, include] = error
            wrong += not same
            print(f'{name:8s} {view:9s} {"Include" if include else "Exclude"}: target inside {20*np.log10(abs(c[0])+1e-9):6.2f} dB, outside {20*np.log10(abs(c[1])+1e-9):6.2f} dB, '
                  f'all that is wrong {error:6.1f} dB; positions as stored: {same}; "{note}"', flush=True)
for (name, view, include), error in left.items():
    if name != 'exact':
        off = error - left['exact', view, include]; bad = off > 3.; wrong += bad
        print(f'{"=== WORSE" if bad else "right"}: {view} {"Include" if include else "Exclude"} from rounded positions {off:+.1f} dB against exact ones', flush=True)

# The recorded script of the image, run by itself.
rows(places[1]); sel(window.list_freq, None); sel(window.list_az, None); sel(window.list_elev, [0]); sel(window.list_pol, [0])
window.python_recorder.clear(); window._isar_meshes = []; window.btn_isar_image.click(); p.pump(ready, what='image'); p.pump()
record = window._isar_meshes[0]._grim_image_record; here = np.array(record.values, float)
script = window.python_recorder.script; script = script() if callable(script) else script
import GRIM_Backend.scripting.plotting as replay
from GRIM_Backend.plotting.modes import isar_mode
kept, real = [], isar_mode.form_isar
def form(*args, **how):
    result = real(*args, **how); kept.append(result[0][0]); return result
isar_mode.form_isar = form
import matplotlib; matplotlib.use('Agg', force=False)
try:
    exec(compile(script, 'recorded', 'exec'), {'__name__': '__main__', '__file__': str(p.work / 'recorded.py')})
except SystemExit:
    pass
isar_mode.form_isar = real
if kept:
    there = np.array(kept[0]['magnitude'], float); there = 20*np.log10(np.maximum(there, 1e-300)) if record.logarithmic else there
    here, there = (here.T if here.shape != there.shape else here), there; seen = np.isfinite(here) & (here > np.nanmax(here) - 80.) if here.shape == there.shape else None
    same = seen is not None and seen.any() and np.abs(there - here)[seen].max() < 1e-3   # dB; the window keeps 32 bits
    wrong += not same; print(f'{"right" if same else "=== DIFFERENT"}: the recorded script forms the image of the window, {there.shape} against {here.shape}')
else:
    wrong += 1; print('=== the script formed no image:', script[-600:])
print(f'=== ALL IN: {wrong} wrong', flush=True)
p.problems.clear(); p.finish()
