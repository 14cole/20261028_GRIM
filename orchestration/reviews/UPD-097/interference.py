"""The Interference page of the Assembly tab against vehicles built without each part, in GRIM's real window.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-097/interference.py [PICTURE_FOLDER]

A body with two kinds of points and a seam in two places, and a wing where the version has such a part (until UPD-120). Every number of the page is compared at every stored angle, elevation, frequency and
polarization with what the saved files say: the vehicle's file less the file of a build in which the part is unchecked. Then a click in the plot of Results,
the window for single points and lines, and a change of the vehicle.
"""
import faulthandler
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 100)), exit=True)          # says where it hangs
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMessageBox
from window import app, open_window, settle
from tests import test_assembly_features as shared
import new_lines                                                # how lines are added, before and since UPD-119
sys.path.insert(1, str(HERE.parents[1] / 'checks'))
from probe_kit import leave                                     # os._exit can crash at the very end on Windows
from GRIM_Backend.datasets.grid import RcsGrid

pictures = Path(sys.argv[1]) if len(sys.argv) > 1 else None
wrong, errors = 0, []
sys.excepthook = lambda kind, value, trace: (errors.append(''.join(traceback.format_exception(kind, value, trace)[-3:])), print('ERROR', errors[-1], flush=True))
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


class Vehicle(shared.BuildFiles):
    def runTest(self):
        pass


v = Vehicle(); v.setUp(); D = v.dir
body = v.body('body.grim', np.arange(0., 360., 15.))
for name, size in (('cavity', 2.), ('vent', 3.)):
    shared.write_point_response(D / f'{name}.grim', shared.handed_point_response(size, 2., .02, shared.GHZ, height=.01, first=0.))
shared.write_points(D / 'points.csv', [['p1', 'cavity', .05, .1, .1, 0, 0, 1, 1, 0, 0], ['p2', 'vent', -.05, .1, .1, 0, 0, 1, 1, 0, 0]])
window = open_window(1500, 950); settle(window, .3)
window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i).startswith('Assembly'))); settle(window, .3)
space, panel = window.assembly_workspace, window.feature_assembly_panel; results, page = space.response_comparison, space.interference_page


def wait(also=lambda: None):
    end, quiet = time.monotonic() + 40, 0
    while quiet < 20 and time.monotonic() < end:
        app.processEvents()
        busy = panel.job_is_running() or panel._geometry_preview_timer.isActive() or window._background_job_active() or results._thread is not None or also() is not None
        quiet = 0 if busy else quiet + 1; time.sleep(.003)


def choose(picker, path):
    picker.set_path(str(path)); picker.editing_finished.emit(); wait()


for combo in (panel.coordinate_units, panel.surface_units):
    combo.setCurrentIndex(combo.findData('meters'))
choose(panel.base_picker, body); choose(panel.surface_picker, D / 'box.stl'); new_lines.add_points(panel, D / 'points.csv', wait); new_lines.add(panel, D / 'lines.csv', wait)
if hasattr(panel, 'add_wing'):
    panel.add_wing([str(D / 'wing.geo')], 'Main wing'); leaf = panel.wing_page
    leaf.geometry_units.setCurrentIndex(leaf.geometry_units.findData('meters')); leaf.table.item(0, 1).setText('0.22, -0.02, 0'); leaf.table.item(0, 2).setText('0.4, -0.05, 0'); wait()
print('parts:', [(part.label, part.problem) for part in panel.vehicle_parts()], '|', panel.next_step_label.text())


def field(name):
    grid = RcsGrid.load(str(D / name)); return grid, grid.rcs / np.sqrt(4 * np.pi)


def build(name):
    panel.build_button.click(); wait(); made = [Path(panel.output_picker.path()), Path(panel.output_picker.path()).with_name(Path(panel.output_picker.path()).stem.removesuffix('_vehicle') + '_parts.grim')]
    for path, new in zip(made, (f'{name}_v.grim', f'{name}_p.grim')):
        if path.is_file():
            shutil.copy(path, D / new)
    return panel.next_step_label.text()


print('built:', build('all'))
grid, whole = field('all_v.grim'); parts = [part for part in panel.vehicle_parts() if part.kind != 'body']; alone = {'Body': whole - field('all_p.grim')[1]}
shown = {}
frequencies, elevations, channels = [[combo.itemData(i) if combo.itemData(i) is not None else combo.itemText(i) for i in range(combo.count())] for combo in (results.frequency, results.elevation, results.polarization)]
print('cuts offered:', frequencies, elevations, channels, '| azimuths', len(grid.azimuths))


def read():
    return {page.table.item(r, 0).text(): [page.table.item(r, c).text() for c in (1, 2, 3)] for r in range(page.table.rowCount())}


def cuts():
    for f in range(len(frequencies)):
        for e in range(len(elevations)):
            for p in range(len(channels)):
                results.frequency.setCurrentIndex(f); results.elevation.setCurrentIndex(e); results.polarization.setCurrentIndex(p); wait(); yield f, e, p


peaks = []
for f, e, p in cuts():
    cut = np.abs(whole[:, e, f, p]); best = float(grid.azimuths[int(np.argmax(cut))]); peaks.append(np.isclose(np.abs(cut[list(grid.azimuths).index(page.azimuth.value())]), cut.max(), rtol=1e-6))
say(all(peaks), f'before any click the page shows the peak of the vehicle, in {len(peaks)} cuts')
for f, e, p in cuts():
    for azimuth in grid.azimuths:
        page.azimuth.setValue(float(azimuth)); app.processEvents(); shown[f, e, p, float(azimuth)] = read(), space.viewer_tabs.tabText(2), page.sample.text()
zero = [(key, rows) for key, (rows, _title, _sample) in shown.items() if abs(whole[list(grid.azimuths).index(key[3]), key[1], key[0], key[2]]) < 1e-7 * np.abs(whole).max()]
print(f'   {len(zero)} looks at which the vehicle returns nothing; one of them:', zero[:1])
if pictures:
    pictures.mkdir(parents=True, exist_ok=True); results.elevation.setCurrentIndex(1); results.polarization.setCurrentIndex(0); space.viewer_tabs.setCurrentWidget(page); wait(); window.grab().save(str(pictures / 'page.png'))
# One build without each part.
table = panel.parts_table
for part in parts:
    row = [other.key for other in panel._shown_parts].index(part.key); table.item(row, 0).setCheckState(Qt.CheckState.Unchecked); wait(); told = build('without')
    alone[part.label] = whole - field('without_v.grim')[1]; table = panel.parts_table
    table.item([other.key for other in panel._shown_parts].index(part.key), 0).setCheckState(Qt.CheckState.Checked); wait()
decibels = lambda power: 10 * np.log10(power)
off, compared, strange = [], 0, []
for (f, e, p, azimuth), (rows, title, sample) in shown.items():
    a = list(grid.azimuths).index(azimuth); total = whole[a, e, f, p]
    if set(rows) != {'Whole vehicle', *alone}:
        strange.append((azimuth, sorted(rows))); continue
    if f'{azimuth:g}' not in title or f'{grid.frequencies[f]:g} GHz' not in sample or str(grid.polarizations[p]) not in sample:
        strange.append((title, sample))
    wanted = {'Whole vehicle': [decibels(4 * np.pi * abs(total) ** 2)]}
    for name, values in alone.items():
        mine = values[a, e, f, p]; rest = total - mine
        wanted[name] = [decibels(4 * np.pi * abs(mine) ** 2), np.degrees(np.angle(mine * np.conj(rest))), decibels(abs(rest) ** 2) - decibels(abs(total) ** 2)]
    for name, numbers in wanted.items():
        for column, number in enumerate(numbers):
            text = rows[name][column]; compared += 1
            if text == 'none' and np.isneginf(number):
                continue
            if name != 'Whole vehicle' and abs(alone[name][a, e, f, p]) < 1e-7 * np.abs(whole).max():      # nothing there but rounding in the files
                continue
            if column and name != 'Whole vehicle' and abs(total - alone[name][a, e, f, p]) < 2e-6 * np.abs(whole).max():       # it is all there is, but for rounding in the files
                if text not in ('–', 'none left') and (column == 2 and float(text) > -20):
                    off.append((name, column, azimuth, text, 'the only part'))
                continue
            value = float(text) if text not in ('–', 'none', 'none left') else np.nan
            gap = abs(value - number) if column != 1 else abs((value - number + 180) % 360 - 180)
            if not gap <= (.0501 if column == 0 else .51 if column == 1 else .0501) + (1e-3 if column != 1 else .5):
                off.append((name, column, azimuth, text, round(float(number), 3)))
say(not strange, f'names, title and cut of the page: {strange[:3]}')
say(not off and compared > 1000, f'{compared} numbers on the page against builds without each part, {len(off)} differ: {off[:6]}')
# The arrows, a click in the plot, a drag, and the window for single placements.
for combo, index in ((results.frequency, 0), (results.elevation, results.elevation.count() - 1), (results.polarization, 0)):          # from above, where every part is seen
    combo.setCurrentIndex(index)
wait(); page.azimuth.setValue(30.); app.processEvents(); arrows = [np.diff(np.array(line.get_data()), axis=1)[:, 0] for line in page.axes.lines if len(line.get_xdata()) == 2]
say(np.allclose(sum(arrows[1:]), arrows[0], atol=.01 * np.abs(arrows[0]).max()), f'{len(arrows) - 1} arrows of the parts lead to the end of the arrow of the vehicle')
space.viewer_tabs.setCurrentWidget(results); wait(); canvas, hits = results.canvas, []
for azimuth in (47., 199., 341., 0.):
    canvas.draw(); axes = results.axes; x, y = axes.transData.transform((azimuth, np.mean(axes.get_ylim()))) / canvas.device_pixel_ratio; at = QPoint(round(x), round(canvas.height() - y))
    QTest.mouseMove(canvas, at); QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, at); wait()
    nearest = float(grid.azimuths[np.argmin(np.abs(np.asarray(grid.azimuths) - azimuth))]); hits.append((azimuth, nearest, page.azimuth.value()))
say(all(wanted == got for _at, wanted, got in hits), f'a click in the plot chooses the nearest stored angle: {hits}')
print('built again:', build('again')); again = field('again_v.grim')[1]; say(np.array_equal(again, whole), 'with all parts checked again, the vehicle is the same as at first')
inspector = space.interference_inspector; page.azimuth.setValue(45.); wait(); page.single.click(); wait(lambda: inspector._thread)
key = inspector._result['key'][1:] if inspector._result else None
say(space.interference_dialog.isVisible() and key is not None and key[1] == 45., f'the window for single points and lines opens at the same look: {key}, {inspector.table.rowCount()} rows, says {inspector.total.text()[:90]!r}')
if pictures:
    settle(window, .3); space.interference_dialog.grab().save(str(pictures / 'single.png'))
panel.show_part('body'); panel.shadow.setChecked(not panel.shadow.isChecked()); wait(); page.single.click(); wait(lambda: inspector._thread)
print('   after a change of the vehicle, the window for single points and lines says:', inspector.status.text(), '| its table has', inspector.table.rowCount(), 'rows | the page shows', len(read()), 'rows, title', space.viewer_tabs.tabText(2))
say(not errors, f'errors that the window met: {errors[:2]}')
print('ALL RIGHT' if not wrong else f'{wrong} WRONG'); leave(0)
