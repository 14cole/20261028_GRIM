"""Draw every plot type of the Plotting tab after every other one, and keep each different picture.

    pictures.py OUT_FOLDER [WIDTHxHEIGHT]

Writes OUT_FOLDER/pictures.json with one hash for every pair (plot before, plot), and each different picture once.
"Export Plot" saves each plot type once as well: NN_export.png.
"""
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import numpy as np
from PIL import Image
from PySide6.QtCore import QItemSelectionModel, QSettings
from PySide6.QtWidgets import QApplication
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui import dataset_actions
from GRIM_Backend.ui.app import GrimCutWindow

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
size = tuple(int(n) for n in (sys.argv[2] if len(sys.argv) > 2 else '1400x900').split('x'))
app = QApplication([])
w = GrimCutWindow(settings=QSettings(str(Path(tempfile.mkdtemp()) / 'g.ini'), QSettings.IniFormat))
w.resize(*size)
w.show()

az, el, f = np.arange(-20, 20.5, 1.), np.array([0., 5., 10.]), np.linspace(8, 12, 17)
C = 0.299792458
for name, points in (('A', ((.3, .1, 1.), (-.5, .4, .7), (.1, -.6, .5))), ('B', ((.3, .1, .8), (-.4, .4, .7)))):
    field = np.zeros((len(az), len(el), len(f), 2), complex)
    a, e, k = np.deg2rad(az)[:, None, None], np.deg2rad(el)[None, :, None], 4 * np.pi * f[None, None, :] / C
    for x, y, s in points:
        field[..., 0] += s * np.exp(1j * k * (x * np.cos(a) + y * np.sin(a)) * np.cos(e))
        field[..., 1] += .6 * s * np.exp(1j * k * (x * np.cos(a) - y * np.sin(a)) * np.cos(e))
    w._add_dataset_row(RcsGrid(az, el, f, ['VV', 'HH'], rcs=field, units=dict(azimuth='deg', elevation='deg', frequency='GHz')),
                       name, '', file_name=f'{name}.grim')


def settle(limit=30.):
    end, quiet = time.monotonic() + limit, 0
    while quiet < 4 and time.monotonic() < end:
        app.processEvents()
        timer = getattr(w, '_autoplot_timer', None)
        busy = (timer is not None and timer.isActive() or getattr(w, '_ordinary_plot_pending', False)
                or w.inline_analysis is not None and w.inline_analysis._analysis_runner.busy or w._background_job_active()
                or getattr(w, '_isar_busy', False))
        quiet = 0 if busy else quiet + 1
        if busy:
            time.sleep(.003)
    return quiet >= 4


buttons = w._plot_controls_by_tab['plotting']
if buttons['auto_plot'].isChecked():
    buttons['auto_plot'].click()
for row in range(2):
    w.table.selectionModel().select(w.table.model().index(row, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)
settle()


def pick(listing, rows):
    listing.clearSelection()
    for row in rows:
        listing.item(row).setSelected(True)


ALL_AZ, ALL_F = range(len(az)), range(len(f))
KINDS = {'azimuth_rect': (ALL_AZ, [0], [0, 8]), 'azimuth_polar': (ALL_AZ, [0], [0, 8]), 'frequency': ([20, 30], [0], ALL_F),
         'elevation_sweep': ([20], range(3), [0, 8]), 'waterfall': (ALL_AZ, [0], ALL_F), 'compare': (ALL_AZ, [0], [8]),
         'delta_map': (ALL_AZ, [0], ALL_F), 'polarization': (ALL_AZ, [0], [8]), 'sector_stats': (ALL_AZ, [0], [8])}
w.analysis_controls.set_sector_settings(boxes=[
    dict(name=n, azimuth_band=b, frequency_band=(8e9, 12e9)) for n, b in (('Front', (-5., 5.)), ('Side', (10., 18.)))])
VIEWS = ('Magnitude + phase', 'I/Q trajectory', 'I/Q overlay A / B', 'I/Q difference A − B', 'I/Q phase / delay compensation',
         'I/Q repeated runs', 'Phase residual A − B', 'Frequency phase-slope fit')


def draw(kind):
    view = kind if kind in VIEWS else None
    azs, els, fs = KINDS.get(kind, ([20], [0], ALL_F))
    pick(w.list_az, azs), pick(w.list_elev, els), pick(w.list_freq, fs), pick(w.list_pol, [0])
    settle()
    if view:
        box = w.inline_analysis.phase_view if w.inline_analysis is not None else None
        buttons['phase_analysis'].click()
        settle()
        box = w.inline_analysis.phase_view
        if box.currentText() != view:
            box.setCurrentIndex(box.findText(view))
    else:
        buttons[kind].click()
    if not settle():
        return None
    w.plot_canvas.draw()
    return np.asarray(w.plot_canvas.buffer_rgba())[..., :3].copy()


def every_pair(names):
    """A tour in which every name follows every name once."""
    left = {name: list(names) for name in names}
    tour, stack = [], [names[0]]
    while stack:
        if left[stack[-1]]:
            stack.append(left[stack[-1]].pop())
        else:
            tour.append(stack.pop())
    return tour[::-1]


names, pairs, kept = [*KINDS, *VIEWS], {}, {}
started = time.monotonic()
before = None
for kind in every_pair(names):
    picture = draw(kind)
    if picture is None:
        pairs[f'{before} > {kind}'] = 'not finished'
    else:
        key = hashlib.sha1(picture.tobytes()).hexdigest()[:12]
        pairs[f'{before} > {kind}'] = key
        if (kind, key) not in kept:
            kept[kind, key] = before
            Image.fromarray(picture).save(out / f'{names.index(kind):02d}_{key}.png')
        file = out / f'{names.index(kind):02d}_export.png'
        if not file.exists():
            dataset_actions.QFileDialog.getSaveFileName = lambda *_, file=file: (str(file), 'PNG Files (*.png)')
            w._export_plot()
    before = kind
(out / 'pictures.json').write_text(json.dumps(dict(names=names, pairs=pairs, size=size), indent=1, ensure_ascii=False), encoding='utf-8')
print(f'{len(pairs)} plots in {time.monotonic() - started:.0f} s, {len(kept)} different pictures of {len(names)} plot types')
sys.stdout.flush()
os._exit(0)
