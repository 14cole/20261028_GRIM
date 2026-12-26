"""How often the Assembly tab works out the picture of the body anew, in the window's own thread, for a vehicle with wings.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-097/redraw.py [WINGS] [FINENESS]          (KEPT=32 in the environment tries another size of the cache)

A rocket (fineness 6: 357,952 triangles) with this many wings. Then: the tip of a wing is moved, a point is selected, the body is hidden and shown, and the
detail of the view is changed. After each: how long the window stood still, and which pictures were worked out, for how long and by which thread.
"""
import faulthandler
import os
import sys
import threading
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 100)), exit=True)          # says where it hangs
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parent / 'UPD-093')]
import numpy as np
from PySide6.QtWidgets import QMessageBox
from window import app, open_window, settle
from rocket import rocket
from tests import test_assembly_features as shared
from tests.test_assembly_grim import WING_GEO
from tests.test_assembly_mesh import write_stl

wings, fine = int(sys.argv[1]) if len(sys.argv) > 1 else 4, float(sys.argv[2]) if len(sys.argv) > 2 else 6.
errors = []
sys.excepthook = lambda kind, value, trace: (errors.append(''.join(traceback.format_exception(kind, value, trace)[-3:])), print('ERROR', errors[-1], flush=True))
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))


class Vehicle(shared.BuildFiles):
    def runTest(self):
        pass


v = Vehicle(); v.setUp(); D = v.dir
mesh = np.concatenate(list(rocket(fine).values())); write_stl(D / 'rocket.stl', mesh)
body = v.body('body.grim', np.arange(0., 360., 30.)); (D / 'wing.geo').write_text(WING_GEO)
window = open_window(1500, 950); settle(window, .3)
window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i).startswith('Assembly'))); settle(window, .4)
space, panel = window.assembly_workspace, window.feature_assembly_panel
made = []
try:
    from GRIM_Backend.assembly import skin_view
    original = skin_view.for_the_view
    def watched(triangles, *a, **k):
        began = time.perf_counter(); found = original(triangles, *a, **k)
        made.append((len(triangles), 1e3 * (time.perf_counter() - began), threading.current_thread() is threading.main_thread())); return found
    skin_view.for_the_view = watched
    skin_view._KEPT = int(os.environ.get('KEPT', skin_view._KEPT))                              # to try another number of kept pictures
    print('pictures kept:', skin_view._KEPT)
except ImportError:
    print('this version draws a sample of the triangles')


def wait(limit=60):
    """Until all is quiet; the longest time in which the window did nothing else, in ms."""
    end, quiet, still = time.monotonic() + limit, 0, 0.
    while quiet < 30 and time.monotonic() < end:
        began = time.perf_counter(); app.processEvents(); still = max(still, time.perf_counter() - began)
        busy = panel.job_is_running() or panel._geometry_preview_timer.isActive() or window._background_job_active()
        quiet = 0 if busy else quiet + 1; time.sleep(.004)
    return 1e3 * still


def step(name, act):
    made.clear(); began = time.monotonic(); act(); still = wait(); took = time.monotonic() - began
    print(f"{name:44} window still for {still:5.0f} ms, all done after {took:4.1f} s | worked out: "
          + (', '.join(f"{count:,} triangles in {ms:.0f} ms ({'window' if own else 'worker'})" for count, ms, own in made) or 'nothing'), flush=True)


def choose(picker, path):
    picker.set_path(str(path)); picker.editing_finished.emit()


print(f'{len(mesh):,} triangles, {wings} wings')
step('body', lambda: choose(panel.base_picker, body))
panel.surface_units.setCurrentIndex(panel.surface_units.findData('meters')); panel.coordinate_units.setCurrentIndex(panel.coordinate_units.findData('meters'))
step('mesh', lambda: choose(panel.surface_picker, D / 'rocket.stl'))
def add(number):
    panel.add_wing([str(D / 'wing.geo')], f'Wing {number}'); page = panel.wing_page
    page.geometry_units.setCurrentIndex(page.geometry_units.findData('meters'))
    page.table.item(0, 1).setText(f'0.09, {.2 * number}, 0'); page.table.item(0, 2).setText(f'0.4, {.2 * number}, 0')
for number in range(wings):
    step(f'wing {number + 1}', lambda: add(number))
for again in range(3):
    step(f'the tip of the last wing moves ({again + 1})', lambda: panel.wing_page.table.item(0, 2).setText(f'0.{41 + again}, {.2 * (wings - 1)}, 0'))
step('the body is selected', lambda: panel.show_part('body'))
group = next(name for name in space.scene_model.group_ids if name.endswith('/body'))
print('   triangles in the view:', {name.split('/')[-1]: space.scene_model.group(name).display_count for name in space.scene_model.group_ids})
step('the body is hidden', lambda: space.scene_canvas.set_group_visible(group, False)); step('and shown', lambda: space.scene_canvas.set_group_visible(group, True))
choice = space.cmb_triangle_detail if hasattr(space, 'cmb_triangle_detail') else None
if choice is not None:
    for text in [choice.itemText(i) for i in range(choice.count())]:
        step(f'detail {text}', lambda: choice.setCurrentText(text))
print('errors:', errors[:2]); sys.stdout.flush(); os._exit(0)
