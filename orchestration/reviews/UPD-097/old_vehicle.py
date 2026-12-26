"""A vehicle file that one version saved, opened and built in another one: the same parts, and the same result?

    ../UPD-024_to_028/run.sh OLD_CHECKOUT ../UPD-097/old_vehicle.py save FOLDER
    ../UPD-024_to_028/run.sh NEW_CHECKOUT ../UPD-097/old_vehicle.py open FOLDER

The first builds a vehicle (body, points, lines, a wing, one part unticked, a corner estimate), saves it as a file and notes what it shows and gives.
The second opens that file, compares, and builds it again.
"""
import faulthandler
import json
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
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox
from window import app, open_window, settle
from tests import test_assembly_features as shared
from GRIM_Backend.datasets.grid import RcsGrid

what, D = sys.argv[1], Path(sys.argv[2]).resolve(); D.mkdir(parents=True, exist_ok=True)
wrong, errors, asked = 0, [], []
sys.excepthook = lambda kind, value, trace: (errors.append(''.join(traceback.format_exception(kind, value, trace)[-3:])), print('ERROR', errors[-1], flush=True))
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda parent, title, text, *a, **k: (asked.append(' '.join(str(text).split())[:200]), QMessageBox.StandardButton.Yes)[1]))


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


class Vehicle(shared.BuildFiles):
    def runTest(self):
        pass


window = open_window(1500, 950); settle(window, .3)
window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i).startswith('Assembly'))); settle(window, .3)
space, panel = window.assembly_workspace, window.feature_assembly_panel; results = space.response_comparison


def wait():
    end, quiet = time.monotonic() + 40, 0
    while quiet < 20 and time.monotonic() < end:
        app.processEvents(); quiet = 0 if panel.job_is_running() or panel._geometry_preview_timer.isActive() or window._background_job_active() or results._thread is not None else quiet + 1; time.sleep(.003)


def choose(picker, path):
    picker.set_path(str(path)); picker.editing_finished.emit(); wait()


def shows():
    table = panel.parts_table; rows = []
    for r, part in enumerate(panel._shown_parts):
        tick = table.item(r, 0); rows.append([part.kind, part.name, part.label, tick.checkState() != Qt.CheckState.Unchecked if tick is not None and tick.flags() & Qt.ItemFlag.ItemIsUserCheckable else None, part.problem])
    return dict(parts=rows, body=Path(panel.base_picker.path()).name, mesh=Path(panel.surface_picker.path()).name, units=[panel.coordinate_units.currentData(), panel.surface_units.currentData()], points=Path(panel.point_csv_picker.path()).name,
                lines=Path(panel.line_csv_picker.path()).name, maps=[{k: Path(p).name for k, p in m.mapping().items()} for m in (panel.point_mapping, panel.line_mapping)], shadow=panel.shadow.isChecked(), output=Path(panel.output_picker.path()).name, next=panel.next_step_label.text())


def built(folder):
    folder.mkdir(exist_ok=True); panel.output_picker.set_path(str(folder / 'out.grim')); panel.output_picker.editing_finished.emit(); wait(); panel.build_button.click(); wait()
    parts = next((folder / name for name in ('out_parts.grim', 'out_features_only.grim') if (folder / name).is_file()), None)
    return [RcsGrid.load(str(path)).rcs for path in (folder / 'out.grim', parts)]


if what == 'save':
    v = Vehicle(); v.setUp()
    body = v.body('body.grim', np.arange(0., 360., 15.))
    shared.write_point_response(v.dir / 'vent.grim', shared.handed_point_response(3., 2., .02, shared.GHZ, height=.01, first=0.))
    shared.write_points(v.dir / 'points.csv', [['p2', 'vent', -.05, .1, .1, 0, 0, 1, 1, 0, 0]])
    for path in v.dir.iterdir():
        if path.is_file():
            shutil.copy(path, D / path.name)
    for combo in (panel.coordinate_units, panel.surface_units):
        combo.setCurrentIndex(combo.findData('meters'))
    choose(panel.base_picker, D / Path(body).name); choose(panel.surface_picker, D / 'box.stl'); choose(panel.point_csv_picker, D / 'points.csv'); choose(panel.line_csv_picker, D / 'lines.csv')
    for name, side in (('Left wing', -1), ('Right wing', 1)):
        panel.add_wing([str(D / 'wing.geo')], name); leaf = panel.wing_page
        leaf.geometry_units.setCurrentIndex(leaf.geometry_units.findData('meters')); leaf.table.item(0, 1).setText(f'{side * .22}, -0.02, 0'); leaf.table.item(0, 2).setText(f'{side * .4}, -0.05, 0'); wait()
    row = [part.label for part in panel._shown_parts].index('Left wing'); panel.parts_table.item(row, 0).setCheckState(Qt.CheckState.Unchecked); wait()
    whole, parts = built(D / 'old'); state = shows(); np.savez(D / 'old.npz', whole=whole, parts=parts); path = panel.save_recipe_path(D / 'vehicle.assembly.json')
    (D / 'old.json').write_text(json.dumps(state)); print('saved', Path(path).name, state); say(np.abs(parts).max() > 0, 'the parts return something')
else:
    panel.load_recipe_path(D / 'vehicle.assembly.json'); wait(); state, old = shows(), json.loads((D / 'old.json').read_text())
    print('   after opening it says:', state.pop('next')); old.pop('next')               # that one was noted after a build
    for key in old:
        say(json.loads(json.dumps(state[key])) == old[key], f'{key}: {state[key]}' + ('' if json.loads(json.dumps(state[key])) == old[key] else f' | it was {old[key]}'))
    before = np.load(D / 'old.npz'); whole, parts = built(D / 'new')
    say(np.array_equal(whole, before['whole']) and np.array_equal(parts, before['parts']), f"built again: largest difference {np.abs(whole - before['whole']).max():.1e} of {np.abs(before['whole']).max():.1e}, parts {np.abs(parts - before['parts']).max():.1e}")
print('asked:', asked); say(not errors, f'errors that the window met: {errors[:2]}')
print('ALL RIGHT' if not wrong else f'{wrong} WRONG'); sys.stdout.flush(); os._exit(0)
