"""The "Choose…" buttons for response files of the Assembly tab in GRIM's real window, pressed with the mouse.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-096/choose.py [PICTURE_FOLDER]

Body, page of a point, page of a line and the table of all responses: with nothing loaded, with saved, changed, renamed, saved again, moved and removed
datasets, with two files of one name, with a file that is no .grim, while a file loads, with 60 datasets, and in the smallest window.
"""
import faulthandler
import os
import shutil
import sys
import time
import traceback
from pathlib import Path
from unittest import mock

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 90)), exit=True)          # says where it hangs
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QMessageBox, QPushButton, QScrollArea
sys.path.insert(1, str(HERE.parent / 'UPD-097'))
import new_lines                                                # how lines are added, before and since UPD-119
sys.path.insert(1, str(HERE.parents[1] / 'checks'))
from probe_kit import leave                                     # os._exit can crash at the very end on Windows
from window import app, choose_rows, noise, open_window, settle, work
from tests import test_assembly_features as shared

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


v = Vehicle(); v.setUp()
body = v.body('body.grim', np.arange(0., 360., 30.))
shared.write_point_response(v.dir / 'cavity.grim', shared.handed_point_response(2., 2., .02, shared.GHZ, height=.01, first=0.))
shared.write_points(v.dir / 'points.csv', [['p1', 'cavity', .05, .1, .1, 0, 0, 1, 1, 0, 0], ['p2', 'vent', -.05, .1, .1, 0, 0, 1, 1, 0, 0]])
other = v.dir / 'other'; other.mkdir()
shutil.copy(v.dir / 'seam.grim', other / 'seam.grim'); shutil.copy(v.dir / 'cavity.grim', v.dir / 'a & b.grim')
window = open_window(1400, 900); settle(window, .2)


def load(*files):
    with mock.patch.object(QFileDialog, 'getOpenFileNames', return_value=([str(f) for f in files], '')):
        window._load_dataset_files()
    settle(window, .4)


def assembly():
    window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i).startswith('Assembly'))); settle(window, .3)
    return window._feature_assembly_panel


def wait(panel):
    end, quiet = time.monotonic() + 30, 0
    while quiet < 25 and time.monotonic() < end:
        app.processEvents(); quiet = 0 if panel.job_is_running() or panel._geometry_preview_timer.isActive() or window._background_job_active() else quiet + 1; time.sleep(.004)


def buttons(panel):
    """{name: (all buttons of the field, how to read the chosen file)}"""
    points, lines = panel.point_mapping, panel.line_mapping
    def row(mapping, key):
        table = mapping.table
        at = [table.item(r, 0).text() for r in range(table.rowCount())].index(key)
        return [table.cellWidget(at, c) for c in range(table.columnCount()) if isinstance(table.cellWidget(at, c), QPushButton) and table.cellWidget(at, c).text().rstrip('…') in ('Choose', 'Browse', 'Use loaded')]
    fields = {
        'body': (panel.base_picker.findChildren(QPushButton), panel.base_picker.path),
        'page of a point': (panel.vehicle_feature_controls['point']['response'].findChildren(QPushButton), lambda: points.mapping().get('vent', '')),
        'page of a line': (panel.vehicle_feature_controls['line']['response'].findChildren(QPushButton), lambda: lines.mapping().get('seam', '')),
        'table, point': (row(points, 'cavity'), lambda: points.mapping().get('cavity', ''))}
    if not new_lines.BY_POINTS:                                  # since UPD-119 there is no table of all lines
        fields['table, line'] = row(lines, 'seam'), lambda: lines.mapping().get('seam', '')
    return fields


PAGES = {'body': ('body', ''), 'page of a point': ('point', 'vent'), 'page of a line': ('line', 'seam')}


def open_list(panel, name):
    """Press the button with the mouse. Its open list, or None when a file dialog came instead."""
    kind = 'line' if 'line' in name else 'point'
    panel.show_part(*PAGES.get(name, (kind, {'point': 'vent', 'line': 'seam'}[kind])))
    settle(window, .05)
    button = buttons(panel)[name][0][0]
    if name not in PAGES:                                        # the table of all responses is in a fold of the page
        fold = button.parentWidget()
        while not hasattr(fold, 'header'):
            fold = fold.parentWidget()
        if not fold.header.isChecked():
            QTest.mouseClick(fold.header, Qt.MouseButton.LeftButton)
        settle(window, .05)
    area = button.parentWidget()
    while area is not None:
        if isinstance(area, QScrollArea):
            area.ensureWidgetVisible(button)
        area = area.parentWidget()
    settle(window, .05)
    if button.visibleRegion().boundingRect().height() < button.height() // 2:
        say(False, f'{name}: the button cannot be seen')
    QTest.mousePress(button, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, button.visibleRegion().boundingRect().center())
    app.processEvents()
    QTest.mouseRelease(button, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, button.visibleRegion().boundingRect().center())
    app.processEvents()
    menu = button.menu()
    return menu if menu is not None and menu.isVisible() else None


def listed(menu):
    return [(a.text().replace('&&', '&'), a.isEnabled()) for a in menu.actions() if a.text()]


def press(menu, text):
    if not menu.isVisible():                                     # on a real screen another program's window can come to the front meanwhile
        print('   the list closed before the click', flush=True)
        return
    action = next(a for a in menu.actions() if a.text().replace('&&', '&') == text)
    QTest.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, menu.actionGeometry(action).center())
    app.processEvents()


def choose(panel, name, text=None, answer=''):
    """Press the button and this line of its list. What was chosen, how many file dialogs came, and what the list said."""
    with mock.patch.object(QFileDialog, 'getOpenFileName', return_value=(str(answer), '')) as dialog:
        menu = open_list(panel, name)
        said = listed(menu) if menu is not None else None
        if menu is not None and text:
            press(menu, text)
            if menu.isVisible():
                print('   the list is still open after the click on', repr(text), flush=True)
                menu.close()
        wait(panel)
        return buttons(panel)[name][1](), dialog.call_count, said


def fill(panel):
    for picker, file in ((panel.point_csv_picker, 'points.csv'), (panel.surface_picker, 'box.stl')):
        picker.set_path(str(v.dir / file)); picker.editing_finished.emit(); wait(panel)
    panel.surface_units.setCurrentIndex(panel.surface_units.findData('meters')); panel.coordinate_units.setCurrentIndex(panel.coordinate_units.findData('meters'))
    new_lines.add(panel, v.dir / 'lines.csv', lambda: wait(panel))


# 1. nothing loaded
panel = assembly(); fill(panel)
for name in buttons(panel):
    some = buttons(panel)[name][0]                               # the table of all responses is filled anew after a choice
    say(len(some) == 1 and some[0].text() == 'Choose…', f'{name}: one button, {[b.text() for b in some]}')
    file = body if name == 'body' else v.dir / 'cavity.grim'
    chosen, dialogs, said = choose(panel, name, answer=file)
    say((chosen, dialogs, said) == (str(file), 1, None), f'{name}: with nothing loaded a click opens the file dialog and takes {Path(chosen).name!r}')
    chosen, dialogs, said = choose(panel, name)
    say((chosen, dialogs) == (str(file), 1), f'{name}: closing the dialog changes nothing')
# 2. loaded ones
load(body, v.dir / 'seam.grim', other / 'seam.grim', v.dir / 'a & b.grim')
for name in ('from a table.csv', 'moved away.grim'):
    window._add_dataset_row(noise(name)[0], Path(name).stem, '', file_name=name)
names = [window.table.item(r, 0).text() for r in range(window.table.rowCount())]
print('   loaded:', names)
for name in buttons(panel):
    chosen, dialogs, said = choose(panel, name)
    print('  ', name, said)
    say(said is not None and said[-1] == ('Browse…', True) and dialogs == 0 and len(said) == len(names) + 1, f'{name}: the list has the {len(names)} datasets and Browse…')
    open_list(panel, name).close()
# 3. each line, in each field
for name in buttons(panel):
    texts = [t for t, on in choose(panel, name)[2] if on and t != 'Browse…']
    open_list(panel, name).close()
    found = [Path(choose(panel, name, t)[0]) for t in dict.fromkeys(texts)]
    say([f.name in t for f, t in zip(found, dict.fromkeys(texts))] == [True] * len(found) and all(f.is_file() for f in found), f'{name}: each line chooses its file, {[f.name for f in found]}')
    chosen, dialogs, _ = choose(panel, name, 'Browse…', answer=v.dir / 'cavity.grim')
    say((chosen, dialogs) == (str(v.dir / 'cavity.grim'), 1), f'{name}: Browse… takes a file from the disk')
    # two files of one name: the status bar tells them apart
    menu, told = open_list(panel, name), []
    for action in [a for a in menu.actions() if a.text() == 'seam.grim']:
        for k in range(4):                                       # Qt leaves out the first move after a list has opened
            QTest.mouseMove(menu, menu.actionGeometry(action).center() + QPoint(3 * k, 0)); app.processEvents()
        told.append(window.statusBar().currentMessage() if menu.activeAction() is action else 'the mouse is not on it')
    menu.close(); app.processEvents()
    say(told == [str(v.dir / 'seam.grim'), str(other / 'seam.grim')] and window.statusBar().isVisible(), f'{name}: with the mouse on them the status bar shows {[t[-22:] for t in told]}')
# 4. a copy that is not saved, renamed, saved, moved away, removed
choose_rows(window, 1); window._duplicate_selected(); settle(window, .3)
row = window.table.rowCount() - 1
window.table.item(row, 0).setText('my "copy" & more'); settle(window, .1)
said = choose(panel, 'body')[2]; open_list(panel, 'body').close()
say(('my "copy" & more — save unsaved derived dataset first', False) in said and said.index(('my "copy" & more — save unsaved derived dataset first', False)) == len(said) - 2, f'an unsaved copy is gray and last: {said[-2]}')
choose_rows(window, row)
with mock.patch.object(QFileDialog, 'getSaveFileName', return_value=(str(v.dir / 'saved copy.grim'), '')), mock.patch.object(QFileDialog, 'getExistingDirectory', return_value=str(v.dir)):
    window._save_selected_datasets()
settle(window, .6)
said = choose(panel, 'body')[2]; open_list(panel, 'body').close()
print('   after saving:', [s for s in said if 'copy' in s[0]], sorted(f.name for f in v.dir.glob('*copy*')))
say(any('copy' in t and on for t, on in said), 'after saving, the copy can be chosen')
window.table.item(1, 0).setText('front seam'); settle(window, .1)
said = choose(panel, 'page of a line')[2]; open_list(panel, 'page of a line').close()
say(('front seam — seam.grim', True) in said, f'a renamed dataset shows its new name and its file: {[s for s in said if "front" in s[0]]}')
choose_rows(window, 1); window._delete_selected_datasets(); settle(window, .4)
said = choose(panel, 'page of a line')[2]; open_list(panel, 'page of a line').close()
say(not any('front seam' in t for t, _ in said), 'a removed dataset leaves the list')
# 5. the list is open while files load
menu = open_list(panel, 'body')
with mock.patch.object(QFileDialog, 'getOpenFileNames', return_value=([str(v.dir / 'cavity.grim')], '')):
    window._load_dataset_files()
settle(window, .6)
say(any('cavity' in t for t, _ in listed(menu)), f'a file that is loaded meanwhile appears in the open list, which is {"still open" if menu.isVisible() else "closed"}')
menu.close(); app.processEvents()
# 6. many datasets
for number in range(60):
    shutil.copy(v.dir / 'cavity.grim', v.dir / f'part number {number:02}.grim')
load(*[v.dir / f'part number {number:02}.grim' for number in range(60)])
menu = open_list(panel, 'body')
if menu is not None:
    screen, last = menu.screen().availableGeometry(), menu.actionGeometry(menu.actions()[-1])
    print(f'   {len(listed(menu))} lines: list {menu.width()} x {menu.height()} on a screen of {screen.width()} x {screen.height()}; Browse… at {last.x()}, {last.y()}, {"seen at once" if menu.rect().contains(last.center()) else "only after scrolling"}')
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True); menu.grab().save(str(pictures / 'many.png'))
    menu.close()
choose_rows(window, *range(window.table.rowCount())); window._delete_selected_datasets(); settle(window, .4)
chosen, dialogs, said = choose(panel, 'body', answer=body)
say((chosen, dialogs, said) == (str(body), 1, None), 'with all datasets removed a click opens the file dialog again')
# 7. loaded before the tab is opened, and the smallest window
second = open_window(700, 500); window.hide(); window = second; settle(window, .2)
load(body, v.dir / 'seam.grim')
panel = assembly(); fill(panel)
for name in buttons(panel):
    said = choose(panel, name)[2]
    menu = open_list(panel, name); menu.close()
    say(said is not None and len(said) == 3, f'{name}: datasets loaded before the tab was opened are listed, window {window.width()} x {window.height()}')
if pictures:
    panel.show_part('point', 'vent'); settle(window, .2); window.grab().save(str(pictures / 'smallest.png'))
say(not errors, f'no error in the window {errors[:1]}')
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
leave(int(bool(wrong)))
