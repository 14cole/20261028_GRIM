"""How long one picture takes while the vehicle in the Assembly tab is turned with the mouse, and at rest, with more and more wings.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-097/turning.py [FINENESS] [POINTS] [PICTURE]

The body is the rocket of ../UPD-093 (fineness 1: 10,176 triangles, 6: 357,952). Each wing has a section with this many points (default 60).
A version without wing parts (since UPD-120) is measured with the body alone.
"""
import faulthandler
import os
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 100)), exit=True)          # says where it hangs
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parent / 'UPD-093'), str(HERE.parents[1] / 'checks')]
import numpy as np
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMessageBox
from probe_kit import leave
from window import app, open_window, settle
from rocket import rocket
from tests import test_assembly_features as shared
from tests.test_assembly_mesh import write_stl

fine, count = float(sys.argv[1]) if len(sys.argv) > 1 else 1., int(sys.argv[2]) if len(sys.argv) > 2 else 60
errors = []
sys.excepthook = lambda kind, value, trace: (errors.append(''.join(traceback.format_exception(kind, value, trace)[-3:])), print('ERROR', errors[-1], flush=True))
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))


class Vehicle(shared.BuildFiles):
    def runTest(self):
        pass


def section(chord, thick, points):
    """A symmetric airfoil as a .geo file: `points` straight pieces, more of them at the nose."""
    x = .5 * (1 - np.cos(np.linspace(0, np.pi, points // 2 + 1)))
    y = 5 * thick * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x**2 + .2843 * x**3 - .1036 * x**4)
    upper = np.stack([chord * (x - .5), chord * y], 1); lower = np.stack([chord * (x - .5), -chord * y], 1)[::-1]
    loop = np.concatenate([upper, lower[1:-1]]); after = np.roll(loop, -1, 0)
    return 'title: w\nsegment: loop\nproperties: 2 -20 0 0 0\n' + '\n'.join('%.6f %.6f %.6f %.6f' % (*a, *b) for a, b in zip(loop, after)) + '\n'


v = Vehicle(); v.setUp(); D = v.dir
mesh = np.concatenate(list(rocket(fine).values())); write_stl(D / 'rocket.stl', mesh)
body = v.body('body.grim', np.arange(0., 360., 30.))
for number in range(8):
    (D / f'wing{number}.geo').write_text(section(.12 + .01 * number, .06, count))
window = open_window(1500, 950); settle(window, .3)
window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i).startswith('Assembly'))); settle(window, .4)
space, panel = window.assembly_workspace, window.feature_assembly_panel; canvas = space.scene_canvas


def wait(limit=60):
    end, quiet = time.monotonic() + limit, 0
    while quiet < 25 and time.monotonic() < end:
        app.processEvents()
        quiet = 0 if panel.job_is_running() or panel._geometry_preview_timer.isActive() or window._background_job_active() else quiet + 1; time.sleep(.004)


def choose(picker, path):
    picker.set_path(str(path)); picker.editing_finished.emit(); wait()


pictures = []
canvas.mpl_connect('draw_event', lambda _event: pictures.append(time.perf_counter()))


def turn():
    """Median time of a picture while turning, and of the one at rest, in ms."""
    middle = canvas.rect().center(); QTest.mousePress(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, middle); app.processEvents(); taken = []
    for k in range(9):
        before, began = len(pictures), time.perf_counter()
        QTest.mouseMove(canvas, middle + QPoint(12 + 9 * k, 5 + 3 * k))
        while len(pictures) == before and time.perf_counter() - began < 3:
            app.processEvents()
        taken.append(time.perf_counter() - began)
    QTest.mouseRelease(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, middle + QPoint(100, 32)); wait()
    rest = []
    for _ in range(3):
        began = time.perf_counter(); canvas.draw(); rest.append(time.perf_counter() - began)
    return 1e3 * float(np.median(taken[2:])), 1e3 * float(np.median(rest))


panel.surface_units.setCurrentIndex(panel.surface_units.findData('meters')); panel.coordinate_units.setCurrentIndex(panel.coordinate_units.findData('meters'))
choose(panel.base_picker, body); choose(panel.surface_picker, D / 'rocket.stl')
print(f'{len(mesh):,} triangles in the body, wings of {count} points')
for wings in range(9 if hasattr(panel, 'add_wing') else 1):
    if wings:
        number = wings - 1; side, along = (1 if number % 2 else -1), .9 - .45 * (number // 2)
        panel.add_wing([str(D / f'wing{number}.geo')], f'Wing {number}'); page = panel.wing_page
        page.geometry_units.setCurrentIndex(page.geometry_units.findData('meters'))
        page.table.item(0, 1).setText(f'{side * .09}, {along}, 0'); page.table.item(0, 2).setText(f'{side * .4}, {along - .1}, 0'); wait()
    if wings in (0, 1, 2, 4, 6, 8):
        moving, still = turn(); shown = [space.scene_model.group(name).display_count for name in space.scene_model.group_ids if space.scene_model.group(name).kind == 'surface']
        print(f'{wings} wings: {sum(shown):7,} triangles in the view {shown}: a picture takes {moving:4.0f} ms while turning, {still:4.0f} ms at rest', flush=True)
if len(sys.argv) > 3:
    Path(sys.argv[3]).parent.mkdir(parents=True, exist_ok=True); window.grab().save(sys.argv[3])
print('errors:', errors[:2]); leave(0)
