"""Files dropped on the Assembly tab of GRIM's real window, through Qt's own search for the widget that takes them.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-097/drop.py files|boxes|busy [PICTURE_FOLDER]

A rocket solved by the PO solver, its mesh, points, lines, responses and a fin; one by one and all at once, on the 3-D view, on rows of the parts list, on
entry boxes, on the other pages and on the list of datasets; files that do not fit, that are broken, or that a drop leaves out; and all while something runs.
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
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parent / 'UPD-093'), str(HERE.parents[1] / 'checks')]
import numpy as np
from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QLineEdit, QMessageBox, QPlainTextEdit, QTextEdit
from probe_kit import leave
from window import app, open_window, settle, work
from rocket import fin, turned_body, outward
from tests import test_assembly_features as shared
from tests.test_assembly_mesh import write_stl
from GRIM_Backend.integrations.ghost import load_ghost_module

try:                                                            # since UPD-118 a 2-D file without a line opens a window that asks for its points
    from GRIM_Backend.assembly import line_dialog
except ImportError:
    line_dialog = None
lines_asked = []
if line_dialog:
    line_dialog.LineDialog.exec = lambda self: (lines_asked.append([Path(picker.path()).name for picker in self.pickers.values()]), self.deleteLater(), 0)[-1]
part, pictures = sys.argv[1], Path(sys.argv[2]) if len(sys.argv) > 2 else None
wrong, errors, asked, answer = 0, [], [], [QMessageBox.StandardButton.Yes]
sys.excepthook = lambda kind, value, trace: (errors.append(''.join(traceback.format_exception(kind, value, trace)[-3:])), print('ERROR', errors[-1], flush=True))


def ask(parent, title, text, *a, **k):
    asked.append(' '.join(str(text).split())); return answer[0]


for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(ask))



def asks(box):
    """A question with buttons of its own, such as "This vehicle already has points from …": press the one that means "use the new file instead"."""
    asked.append(' '.join(box.text().split()) + ' ' + str([button.text() for button in box.buttons()]))
    next((button for button in box.buttons() if 'instead' in button.text().lower()), box.buttons()[0]).click(); return 0


QMessageBox.exec = asks


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


class Vehicle(shared.BuildFiles):
    def runTest(self):
        pass


v = Vehicle(); v.setUp(); D = v.dir
profile = [(0., 1.5), (.05, 1.3), (.09, 1.1), (.1, .95), (.1, 0.), (.1, -1.25), (0., -1.25)]
mesh = np.concatenate([outward(turned_body(profile, 24))] + [outward(fin(-.9, .3, .15, .2, .1, .012, .09, 3, 3))])
write_stl(D / 'rocket.stl', mesh); write_stl(D / 'other.stl', 1.1 * mesh)
estimate = load_ghost_module('ghost_backend.assembly.mesh_estimate')
for name, frequencies in (('rocket_po', (3.,)), ('rocket_6ghz', (6.,))):
    estimate.estimate_body_from_mesh(str(D / 'rocket.stl'), units='meters', frequencies_ghz=frequencies, azimuths_deg=np.arange(0., 360., 30.), elevations_deg=(0.,), output_grim=str(D / f'{name}.grim'))
shared.write_point_response(D / 'vent.grim', shared.handed_point_response(2., 2., .02, shared.GHZ, height=.01, first=0.))
shutil.copy(D / 'vent.grim', D / 'antenna.grim'); shutil.copy(D / 'vent.grim', D / 'ANTENNA2.GRIM'); shutil.copy(D / 'seam.grim', D / 'gap.grim')
shared.write_points(D / 'points.csv', [['p1', 'vent', .1, .1, 0., 1, 0, 0, 0, 0, 1], ['p2', 'antenna', .1, .4, 0., 1, 0, 0, 0, 0, 1]])
shutil.copy(D / 'points.csv', D / 'more_points.csv')
shared.write_lines(D / 'lines.csv', [['top', 'seam', 1, .1, -.3, 0., .1, .3, 0., 1, 0, 0, 1, 0, 0]])          # on the skin, or nothing can be built since UPD-118
(D / 'table.csv').write_text('a,b\n1,2\n'); (D / 'empty.csv').write_text(''); (D / 'utf16.csv').write_bytes('placement_id,x\n'.encode('utf-16'))
(D / 'broken.grim').write_bytes(b'no zip at all'); (D / 'notes.txt').write_text('notes'); (D / 'picture.png').write_bytes(b'\x89PNG')
window = open_window(1500, 950); settle(window, .3); tables = []
window._prompt_pending_table_mappings = lambda *a, **k: tables.append(a)          # the window asks how to read a table
window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i).startswith('Assembly'))); settle(window, .4)
space, panel = window.assembly_workspace, window.feature_assembly_panel


def wait():
    end, quiet = time.monotonic() + 40, 0
    while quiet < 25 and time.monotonic() < end:
        app.processEvents()
        busy = panel.job_is_running() or panel._geometry_preview_timer.isActive() or window._background_job_active() or space.response_comparison._thread is not None
        quiet = 0 if busy else quiet + 1; time.sleep(.004)


def drop(names, on, place=None, finish=True):
    """Drop files where Windows would, and give back whether anything takes them."""
    place = on.rect().center() if place is None else place
    at = QPointF(on.mapTo(window, place)); handle = window.windowHandle(); data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(D / name)) for name in names])
    how = (Qt.DropAction.CopyAction | Qt.DropAction.MoveAction | Qt.DropAction.LinkAction, data, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    enter = QDragEnterEvent(at.toPoint(), *how); QApplication.sendEvent(handle, enter)
    move = QDragMoveEvent(at.toPoint(), *how)
    if enter.isAccepted():                                       # Qt passes the answer on to the next event
        move.setDropAction(enter.dropAction()); move.accept()
    QApplication.sendEvent(handle, move)
    if not (enter.isAccepted() and move.isAccepted()):
        return False
    QApplication.sendEvent(handle, QDropEvent(at, *how)); app.processEvents()
    if finish:
        wait()
    return True


def row(key):
    table = panel.parts_table
    at = [part.key for part in panel._shown_parts].index(key)
    return table.viewport(), table.visualItemRect(table.item(at, 1)).center()


def state():
    parts = {part.key: Path(str(part.source if hasattr(part, 'source') else '')).name for part in panel.vehicle_parts()}
    return dict(body=Path(panel.base_picker.path()).name, mesh=Path(panel.surface_picker.path()).name, units=panel.surface_units.currentData(), points=Path(panel.point_csv_picker.path()).name,
                lines=Path(panel.line_csv_picker.path()).name, point={k: Path(p).name for k, p in panel.point_mapping.mapping().items()}, line={k: Path(p).name for k, p in panel.line_mapping.mapping().items()},
                wings=[part.name for part in panel.vehicle_parts() if part.kind == 'wing'], datasets=window.table.rowCount())


def says():
    return ' '.join(panel.status_label.text().split())


view = space.scene_canvas; panel.coordinate_units.setCurrentIndex(panel.coordinate_units.findData('meters'))
print('empty tab:', state())
# Everything at once on the 3-D view.
took = drop(['seam.grim', 'rocket_po.grim', 'vent.grim', 'antenna.grim', 'points.csv', 'lines.csv'], view); s = state()
say(took and s['body'] == 'rocket_po.grim' and s['mesh'] == 'rocket.stl' and s['units'] == 'meters' and s['point'] == {'vent': 'vent.grim', 'antenna': 'antenna.grim'} and s['line'].get('seam') == 'seam.grim' and s['datasets'] == 0,
    f'six files at once give the whole vehicle: {s}')
print('   next step:', panel.next_step_label.text())
if pictures:
    pictures.mkdir(parents=True, exist_ok=True); window.grab().save(str(pictures / 'dropped.png'))
if part == 'files':
    # One alone on a row of the list, and on the selected part.
    drop(['ANTENNA2.GRIM'], *row(('point', 'antenna'))); say(state()['point'].get('antenna') == 'ANTENNA2.GRIM', f"on a row of the list, a name in capitals: {state()['point']} | {says()}")
    panel.show_part('point', 'vent'); wait()
    drop(['antenna.grim'], view); say(state()['point'] == {'vent': 'vent.grim', 'antenna': 'antenna.grim'}, f"with another part selected, a file named as a part goes to that part: {state()['point']}")
    before = state()
    drop(['gap.grim'], view); say(state() == before and ('line' in says() or lines_asked), f'a 2-D response with a point selected changes nothing by itself: {says()} | windows for a line {lines_asked}')
    # Files that do not fit or are broken.
    for name in ('table.csv', 'empty.csv', 'utf16.csv'):
        before = state(); took = drop([name], view); say(state() == before and name in says(), f'{name}: taken {took}, says: {says()}')
    for name in ('notes.txt', 'picture.png'):
        before = state(); took = drop([name], view); say(state() == before, f'{name}: something takes it: {took}, tables asked about: {len(tables)}, says: {says()}')
    panel.show_part('body'); wait(); before = state(); asked.clear(); answer[0] = QMessageBox.StandardButton.Yes
    drop(['broken.grim'], view); print(f"   broken.grim with the body selected: asked {asked}, body {state()['body']}, says: {says()} | {panel.next_step_label.text()}")
    asked.clear(); drop(['rocket_po.grim'], view); say(state()['body'] == 'rocket_po.grim', f'the body is back: asked {asked}')
    answer[0] = QMessageBox.StandardButton.No; asked.clear(); before = state(); drop(['rocket_6ghz.grim'], view); say(state() == before and len(asked) == 1, f'another body, answered No: {asked}')
    answer[0] = QMessageBox.StandardButton.Yes
    # Several of a kind.
    before = state(); drop(['other.stl', 'rocket.stl'], view); print(f"   two meshes at once: {before['mesh']} -> {state()['mesh']}, says: {says()}")
    drop(['rocket.stl'], view); say((state()['mesh'], state()['units']) == ('rocket.stl', 'meters'), 'the mesh is back, with its units')
    before = state(); drop(['rocket_6ghz.grim', 'broken.grim'], view); say(state()['body'] == before['body'], f'two bodies at once: {says()}')
if part == 'boxes':
    # Entry boxes: each visible one, on every page of the panel.
    texts = {}
    for key in [part.key for part in panel.vehicle_parts()] + ['checks']:
        if key == 'checks':
            panel.review_button.click()
        else:
            panel.show_part(*key)
        wait()
        for box in space.findChildren(QLineEdit) + space.findChildren(QTextEdit) + space.findChildren(QPlainTextEdit):
            if box.isVisible() and box.visibleRegion().boundingRect().width() > 8 and id(box) not in texts:
                old = box.text() if isinstance(box, QLineEdit) else box.toPlainText()
                drop(['picture.png'], box, box.visibleRegion().boundingRect().center(), finish=False)
                new = box.text() if isinstance(box, QLineEdit) else box.toPlainText()
                texts[id(box)] = new == old, box.objectName() or box.toolTip()[:40] or box.placeholderText()[:40] if isinstance(box, QLineEdit) else type(box).__name__
                if new != old:
                    box.setText(old) if isinstance(box, QLineEdit) else box.setPlainText(old)
    bad = [name for ok, name in texts.values() if not ok]
    say(not bad, f'{len(texts)} entry boxes, none takes the name of a file as text; those that do: {bad}')
    print('   boxes that would take a drop:', sorted({type(w).__name__ for w in space.findChildren(QLineEdit) if w.acceptDrops()}), len([w for w in space.findChildren(QLineEdit) if w.acceptDrops()]), 'of', len(space.findChildren(QLineEdit)))
if part == 'busy':
    # On the other pages of the view, and on the list of datasets.
    for page in range(space.viewer_tabs.count()):
        space.viewer_tabs.setCurrentIndex(page); wait(); shown = space.viewer_tabs.currentWidget()
        before = state(); drop(['ANTENNA2.GRIM'], *row(('point', 'antenna'))); drop(['antenna.grim'], shown); say(state()['point']['antenna'] == 'antenna.grim', f"dropped on the page {space.viewer_tabs.tabText(page)!r}: {state()['point']}")
    space.viewer_tabs.setCurrentIndex(0); wait()
    before = state(); took = drop(['vent.grim'], window.table.viewport() if window.table.isVisible() else window.table); settle(window, .5)
    print(f"   on the list of datasets (visible: {window.table.isVisible()}): taken {took}, datasets {before['datasets']} -> {state()['datasets']}")
    # While something runs.
    panel.build_button.click(); app.processEvents(); running = panel.job_is_running(); before = state(); asked.clear()
    drop(['other.stl', 'ANTENNA2.GRIM'], view, finish=False); print(f'   while the vehicle is built (running: {running}): says {says()}'); wait(); s = state(); same = {k: v for k, v in s.items() if k != 'datasets'} == {k: v for k, v in before.items() if k != 'datasets'}          # the vehicle that is done is a dataset
    say(same and running, f'nothing changes while a vehicle is built: {says()} | {panel.next_step_label.text()}')
    drop(['more_points.csv', 'vent.grim', 'antenna.grim', 'seam.grim', 'other.stl', 'lines.csv'], view, finish=False); drop(['rocket.stl'], view, finish=False); wait(); s = state()
    print('   two drops one after the other:', s, '| asked', asked[-1:], '|', says())
say(not errors, f'errors that the window met: {errors[:2]}')
print('ALL RIGHT' if not wrong else f'{wrong} WRONG'); leave(0)
