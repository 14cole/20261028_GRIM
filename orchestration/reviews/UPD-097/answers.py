"""Files dropped on the Assembly tab while questions stay open for a few seconds, as they do for a person; and the angle of the Interference page.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-097/answers.py drops|angles

GRIM's own question boxes open and their event loops run. A timer presses the wanted button after a delay, so whatever goes on in GRIM meanwhile goes on
here too. Lines that begin with "   " tell what happens in cases where more than one answer would do.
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
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import numpy as np
from PySide6.QtCore import QMimeData, QPointF, Qt, QTimer, QUrl
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit, QMessageBox
from probe_kit import leave
from window import app, open_window, settle
from tests import test_assembly_features as shared
from GRIM_Backend.integrations.ghost import load_ghost_module

try:                                                            # since UPD-118 a 2-D file without a line opens a window that asks for its points
    from GRIM_Backend.assembly import line_dialog
except ImportError:
    line_dialog = None
lines_asked = []
if line_dialog:
    line_dialog.LineDialog.exec = lambda self: (lines_asked.append([Path(picker.path()).name for picker in self.pickers.values()]), self.deleteLater(), 0)[-1]
part, wrong, errors, asked, most_open = sys.argv[1], 0, [], [], [0]
sys.excepthook = lambda kind, value, trace: (errors.append(''.join(traceback.format_exception(kind, value, trace)[-3:])), print('ERROR', errors[-1], flush=True))
presses = [('', 'instead', 2.), ('', 'yes', 2.)]                    # (a word of the question, the button, seconds until it is pressed)
seen = {}


def look():
    open_now = [w for w in QApplication.topLevelWidgets() if isinstance(w, QMessageBox) and w.isVisible()]; most_open[0] = max(most_open[0], len(open_now)); box = QApplication.activeModalWidget()
    if not isinstance(box, QMessageBox):
        return
    if box not in seen:
        seen[box] = time.monotonic(); asked.append(' '.join(box.text().split()))
    for word, button, delay in presses:
        fitting = [b for b in box.buttons() if button in b.text().replace('&', '').lower()]
        if word in box.text() and fitting:
            if time.monotonic() - seen[box] >= delay:
                seen.pop(box); fitting[0].click()
            return


timer = QTimer(); timer.setInterval(20); timer.timeout.connect(look); timer.start()


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


class Vehicle(shared.BuildFiles):
    def runTest(self):
        pass


v = Vehicle(); v.setUp(); D = v.dir
small = shared.handed_point_response(4., 4., .02, shared.GHZ, height=.01, first=0.)
for name in ('vent', 'antenna', 'probe'):
    shared.write_point_response(D / f'{name}.grim', small)
shutil.copy(D / 'seam.grim', D / 'gap.grim')
shared.write_points(D / 'points.csv', [['p1', 'vent', .05, .1, .1, 0, 0, 1, 1, 0, 0]])
shared.write_points(D / 'points2.csv', [['q1', 'antenna', .05, .2, .1, 0, 0, 1, 1, 0, 0], ['q2', 'probe', .05, -.2, .1, 0, 0, 1, 1, 0, 0]])
lines = (D / 'lines.csv').read_text(); (D / 'lines2.csv').write_text(lines.replace('seam', 'gap'))
body = v.body('body.grim', np.arange(0., 360., 15.))
window = open_window(1500, 950); settle(window, .2)
window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i).startswith('Assembly'))); settle(window, .3)
space, panel = window.assembly_workspace, window.feature_assembly_panel; view, results, page, inspector = space.scene_canvas, space.response_comparison, space.interference_page, space.interference_inspector


def wait(most=60):
    end, quiet = time.monotonic() + most, 0
    while quiet < 25 and time.monotonic() < end:
        app.processEvents()
        busy = panel.job_is_running() or panel._geometry_preview_timer.isActive() or window._background_job_active() or results._thread is not None or inspector._thread is not None
        quiet = 0 if busy else quiet + 1; time.sleep(.004)


def drop(*names):
    """Drop files on the 3-D view, as Windows would."""
    at = QPointF(view.mapTo(window, view.rect().center())); handle = window.windowHandle(); data = QMimeData(); data.setUrls([QUrl.fromLocalFile(str(D / name)) for name in names])
    how = (Qt.DropAction.CopyAction | Qt.DropAction.MoveAction | Qt.DropAction.LinkAction, data, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    asked.clear(); most_open[0] = 0; QApplication.sendEvent(handle, QDragEnterEvent(at.toPoint(), *how)); QApplication.sendEvent(handle, QDragMoveEvent(at.toPoint(), *how)); QApplication.sendEvent(handle, QDropEvent(at, *how)); app.processEvents(); wait()


def has():
    return dict(body=Path(panel.base_picker.path()).name, mesh=Path(panel.surface_picker.path()).name, units=panel.surface_units.currentData(), points=len(panel.model.point_instances), lines=len(panel.model.line_instances),
                point={k: Path(p).name for k, p in panel.point_mapping.mapping().items()}, line={k: Path(p).name for k, p in panel.line_mapping.mapping().items()})


def says():
    return ' '.join(panel.status_label.text().split())[:230]


def new(*files):
    panel._confirm_dirty_recipe = lambda *a, **k: True; panel.clear_all(); wait()
    for combo in (panel.coordinate_units, panel.surface_units):
        combo.setCurrentIndex(combo.findData('meters'))
    if files:
        drop(*files)


def choose(picker, name):
    picker.set_path(str(D / name)); picker.editing_finished.emit(); wait()


WHOLE = 'body.grim', 'box.stl', 'points.csv', 'lines.csv', 'vent.grim', 'seam.grim'
if part == 'drops':
    estimate = load_ghost_module('ghost_backend.assembly.mesh_estimate'); shared.write_stl(D / 'other.stl', shared.box((.3, .8, .3)))
    def solve(mesh, out, units='meters'): estimate.estimate_body_from_mesh(str(D / mesh), units=units, frequencies_ghz=(3.,), azimuths_deg=np.arange(0., 360., 30.), elevations_deg=(0.,), output_grim=str(D / out))
    solve('box.stl', 'box_po.grim'); solve('other.stl', 'other_po.grim')
    # 1. Points, lines and responses for a vehicle that has points and lines; both questions stay open for two seconds.
    new(*WHOLE); drop('points2.csv', 'lines2.csv', 'antenna.grim', 'probe.grim', 'gap.grim'); h = has()
    say(most_open[0] == 1 and len(asked) == 2, f'two questions, one after the other: {len(asked)} asked, at most {most_open[0]} open at once')
    say(h['point'] == {'antenna': 'antenna.grim', 'probe': 'probe.grim'} and h['line'] == {'gap': 'gap.grim'} and h['body'] == 'body.grim', f'all files are used: {h}')
    # 2. "Add" while a large mesh of the same drop is still being read.
    triangles = np.asarray(shared.box((.4, 1., .2)), float)
    for _ in range(8):
        a, b, c = np.moveaxis(triangles, 1, 0); ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2; triangles = np.concatenate([np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    shared.write_stl(D / 'large.stl', triangles); new('body.grim', 'box.stl', 'points.csv', 'vent.grim'); presses.insert(0, ('already has points', 'add', .6)); drop('large.stl', 'points2.csv', 'antenna.grim', 'probe.grim'); presses.pop(0); h = has()
    say(h['points'] == 3 and set(h['point'].values()) == {'vent.grim', 'antenna.grim', 'probe.grim'} and most_open[0] == 1, f'"Add" while a mesh of {len(triangles):,} triangles is read: {h}, {len(asked)} questions, at most {most_open[0]} open | {says()}')
    # 3. Another body from the PO solver while a point is selected.
    new('box_po.grim', 'points.csv', 'vent.grim'); panel.show_part('point', 'vent'); wait(); drop('other_po.grim'); h = has()
    say(h['body'] == 'other_po.grim' and h['point'] == {'vent': 'vent.grim'}, f'another body from the PO solver, a point is selected: {h} | {says()}')
    panel.show_part('point', 'vent'); wait(); drop('other_po.grim'); h = has(); say(h['body'] == 'other_po.grim' and h['point'] == {'vent': 'vent.grim'}, f"the vehicle's own body again, a point is selected: {h}")
    solve('box.stl', 'other_po.grim', 'inches'); drop('other_po.grim'); h = has(); say((h['body'], h['mesh'], h['units']) == ('other_po.grim', 'box.stl', 'inches'), f'the same, after it was solved again under its name from box.stl in inches: {h}')
    panel.show_part('point', 'vent'); wait(); drop('antenna.grim'); h = has(); say(h['body'] == 'other_po.grim' and h['point'] == {'vent': 'antenna.grim'}, f'a point response, a point is selected: {h}')
    # 4. A response that fits nothing does not keep the others out.
    new('box.stl', 'points.csv', 'seam.grim', 'body.grim', 'vent.grim'); h = has()
    say(h['body'] == 'body.grim' and h['point'] == {'vent': 'vent.grim'} and ('seam.grim' in says() or 'seam.grim' in str(lines_asked)), f'the CSV of the lines was forgotten: {h} | {says()} | windows for a line {lines_asked}')
    # 5. The same files again after the vehicle was saved and opened, and with their paths written in another way. On Windows the first is enough: "C:/" and "C:\".
    new(*WHOLE); panel._pull_values(); from GRIM_Backend.assembly.model import write_feature_assembly_recipe
    saved = write_feature_assembly_recipe(panel.model.values, D / 'whole.assembly.json', name='study', variant='a'); new(Path(saved).name)
    for title in ('an opened vehicle', 'a vehicle whose paths are written in another way'):
        before = has(); drop('points.csv'); say(not asked and has() == before, f"the CSV of {title}, dropped again: {len(asked)} questions, {before['points']} -> {has()['points']} points")
        panel.show_part('point', 'vent'); wait(); drop('body.grim'); say(not asked and has() == before, f'the body of {title}, dropped again while a point is selected: {len(asked)} questions, {has()}')
        for picker, name in ((panel.point_csv_picker, 'points.csv'), (panel.base_picker, 'body.grim')):
            picker.set_path(os.path.join(str(D), '..', D.name, name)); picker.editing_finished.emit(); wait()
    # Cases where more than one answer would do.
    (D / 'bad.csv').write_text((D / 'points.csv').read_text().replace('0.1,', 'text,', 1)); new('bad.csv', 'vent.grim'); print(f"   a CSV that can't be read, and the response of its point: {has()} | {says()}")
    new('box_po.grim', 'other.stl'); print(f'   a body from the PO solver with another mesh: {has()} | {says()}')
    new('box.stl', 'other.stl'); print(f'   two meshes: {has()} | {says()}')
    (D / 'box.stl.assembly.json').write_text('{}'); new('box.stl', 'box.stl.assembly.json', 'body.grim'); print(f'   a mesh with its binding file: {has()} | {says()}')
    (D / 'ansi.csv').write_bytes((D / 'points.csv').read_text().replace('vent', 'Lüfter').encode('cp1252')); new('ansi.csv'); print(f'   a CSV with an umlaut, saved by Excel in the ANSI code page: {has()} | {says()}')
    new('box_po.grim'); panel.surface_units.setCurrentIndex(panel.surface_units.findData('inches')); wait(); drop('box_po.grim'); print(f"   the body again after its units were changed by hand: {has()['units']} | {says()}")
else:
    def built(name):
        choose(panel.base_picker, name); panel.output_picker.set_path(str(D / f'{Path(name).stem}_vehicle.grim')); panel.output_picker.editing_finished.emit(); wait(); panel.build_button.click(); wait()
        if 'Done' not in panel.next_step_label.text():
            print('ERROR not built:', panel.next_step_label.text(), says())

    def line():
        return [float(each.get_xdata()[0]) for each in results.axes.lines if len(set(each.get_xdata())) == 1]

    bodies = {'0 to 345': ('body.grim', np.arange(0., 360., 15.)), '-180 to 180': ('signed.grim', np.arange(-180., 181., 15.)), '0 to 340': ('coarse.grim', np.arange(0., 360., 20.)), '180 to 340': ('half.grim', np.arange(180., 360., 20.))}
    for name, angles in bodies.values():
        v.body(name, angles)
    new('box.stl', 'points.csv', 'lines.csv', 'vent.grim', 'seam.grim', 'body.grim')
    for title in ('0 to 345', '-180 to 180'):
        name, angles = bodies[title]; built(name); space.viewer_tabs.setCurrentWidget(page); off = []
        for typed in (-90., -15., 45., 100., 181., 200., 270., 350., 353., 359., -170., -181.):
            page.azimuth.setValue(typed); app.processEvents(); shown = page.azimuth.value(); apart = np.abs((angles - typed + 180.) % 360. - 180.)
            if abs(abs((shown - typed + 180.) % 360. - 180.) - apart.min()) > 1e-6:
                off.append(f'{typed:g} -> {shown:g}')
        say(not off, f'azimuths {title}: a typed angle goes to the nearest one that is stored' + (f'; not {off}' if off else ''))
    built('body.grim'); page.azimuth.setValue(45.); app.processEvents()
    for title in ('0 to 340', '180 to 340'):
        built(bodies[title][0]); shown, drawn = page.azimuth.value(), line(); say(drawn in ([], [shown]), f'built again with azimuths {title} after 45 was chosen: the page is at {shown:g}, the line in Results at {drawn}')
    # The window for single points and lines.
    built('body.grim'); page.azimuth.setValue(30.); app.processEvents(); page.single.click(); wait(); table = inspector.table
    page.azimuth.setValue(90.); app.processEvents(); page.single.click(); page.azimuth.setValue(120.); app.processEvents(); page.single.click(); wait()
    say(inspector.azimuth.currentData() == page.azimuth.value(), f'asked for a new angle while the last is worked out: page {page.azimuth.value():g}, window {inspector.azimuth.currentData():g}')
    table.setFocus(); table.setCurrentCell(0, 2); table.editItem(table.item(0, 2)); app.processEvents(); editor = table.findChild(QLineEdit); editor.selectAll(); QTest.keyClicks(editor, '0.25'); QTest.keyClick(editor, Qt.Key.Key_Return); wait(); typed = table.item(0, 2).text()
    table.setFocus(); QTest.keyClick(table, Qt.Key.Key_Return); wait(); say(typed == table.item(0, 2).text() == '0.25', f'a strength typed in that window, then Enter once more: {typed} -> {table.item(0, 2).text()}')
print('ALL RIGHT' if not wrong and not errors else f'{wrong} WRONG, {len(errors)} errors'); leave(0)
