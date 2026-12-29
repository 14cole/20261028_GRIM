"""Ways to keep Windows 11 from filling the cell at the mouse, and what else they change: ways.py CHECKOUT OUT

Sets each style sheet on Assembly's three lists and FREDDY's two, and compares the lists with those of the checkout as it is, in each theme and
without the mouse: as they are, with a row selected, with the keyboard in that row, and with a part left out. Then moves the mouse over every cell of the parts list while a field has the
keyboard: no row may be selected by that, and the field has to keep the keyboard. Works on any system; Windows' own colors need hover_tables.py.
On Windows it moves the real mouse out of the way: only on a GitHub runner there.
"""
import os
import sys
import time
import zlib
from pathlib import Path

from probe_kit import Probe, in_front, leave

if sys.platform == 'win32' and os.environ.get('GITHUB_ACTIONS') != 'true':
    sys.exit('It moves the real mouse: only on a GitHub runner.')
p = Probe('ways', limit=400)
window = p.window()
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit
from GRIM_Backend.assembly.headless import Vehicle
from GRIM_Backend.assembly.vehicle_ui import REVIEW

WAYS = {
    'as it is': None,
    'hover': 'QTableView::item:hover:!selected { background: transparent; }',
    'selection color': 'QTableView { selection-background-color: transparent; }',
    'item border': 'QTableView::item { border: none; }',
    'item background': 'QTableView::item { background: transparent; }',
}
app, example = QApplication.instance(), p.tree / 'GRIM_Backend/assembly/example'
vehicle = Vehicle(example / 'rocket.grim', example / 'rocket.stl', units='inches')
vehicle.add_3d_part(example / 'fastener.grim', example / 'fastener.csv', folder='Fasteners')
vehicle.add_line(example / 'seam.grim', example / 'seam.csv')
path = vehicle.save(p.work / 'rocket.assembly.json')
names = [window.main_tabs.tabText(i) for i in range(window.main_tabs.count())]


def rest(seconds=.15):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents(); time.sleep(.01)


def tab(name):
    window.main_tabs.setCurrentIndex(next(i for i, text in enumerate(names) if text.startswith(name))); rest()


def mouse(place):
    QTest.mouseMove(window.windowHandle(), window.mapFromGlobal(place)); rest(.06)


def look(view):
    image = view.viewport().grab().toImage()
    return zlib.crc32(bytes(image.constBits()))


tab('Assembly')
panel = window.feature_assembly_panel
panel.load_recipe_path(str(path))
p.pump(lambda: panel.parts_table.rowCount() >= 4 and not panel.job_is_running(), 90, 'the vehicle')
panel.preview_button.click()
p.pump(lambda: panel.validation_qa_table.rowCount() > 5 and not panel.job_is_running(), 90, 'the placements')
table = panel.validation_qa_table
every = [('point', *(table.item(row, column).text() for column in range(5))) for row in range(table.rowCount())]
some = [(*row[:-1], 'Not seen from any angle') for row in every[:4]]


def fill():
    """The lists of placements, which any change to the vehicle empties."""
    if not panel.problem_table.rowCount() or not table.rowCount():
        panel._list_placements(every, some); rest()


tab('FREDDY')
gui = window.freddy_integration.workspace
explorer = gui.material_explorer
gui.mode_stack.setCurrentWidget(explorer)
materials = sorted((p.tree / 'tools/FREDDY').rglob('*.csv'), key=lambda path: path.stat().st_size)[-2:]
explorer.add_requests([(str(path), path.stem) for path in materials]); rest(1)
views = {'parts': panel.parts_table, 'to look at': panel.problem_table, 'every placement': panel.validation_qa_table,
         'file summary': explorer.summary_table, 'raw values': explorer.raw_table}
own = {name: view.styleSheet() for name, view in views.items()}
wrong = 0
print('style', app.style().objectName(), '| the lists have a sheet of their own:', {name: bool(sheet) for name, sheet in own.items()}, flush=True)
other, count, had = {way: [] for way in WAYS}, dict.fromkeys(WAYS, 0), dict.fromkeys(WAYS, 0)
if sys.platform == 'win32':
    import ctypes
    in_front(window); ctypes.windll.user32.SetCursorPos(1919, 1079); rest(.5)
else:
    window.activateWindow()
for theme in ('Dark', 'Colorful', 'Neutral Dark', 'Windows Classic'):
    window._apply_application_palette(theme, persist=False); rest()
    mouse(window.mapToGlobal(QPoint(window.width() // 2, 4)))
    for name, view in views.items():
        if name in ('file summary', 'raw values'):
            tab('FREDDY'); explorer.detail_tabs.setCurrentWidget(view)
        else:
            tab('Assembly'); panel.show_part(*(('body',) if name == 'parts' else REVIEW))
            fill(); panel.advanced_section.header.setChecked(True); panel.checks_section.header.setChecked(True)
        rest(); view.selectRow(1); rest(.05); view.clearSelection(); rest(.05)
        for way, sheet in WAYS.items():
            view.setStyleSheet(own[name] if sheet is None else sheet); rest(.05)
            view.clearSelection(); rest(.02)
            looks = [look(view)]
            view.selectRow(1); rest(.05)
            looks.append(look(view))
            view.setFocus(); view.setCurrentIndex(view.model().index(1, 2)); rest(.05)
            had[way] += app.focusWidget() is view
            looks.append(look(view))
            if name == 'parts':
                box = view.item(1, 0)
                quiet = view.blockSignals(True); box.setCheckState(Qt.CheckState.Unchecked); view.blockSignals(quiet); rest(.05)
                looks.append(look(view))
                quiet = view.blockSignals(True); box.setCheckState(Qt.CheckState.Checked); view.blockSignals(quiet)
            if sheet is None:
                first = looks
            count[way] += len(looks)
            other[way] += [(theme, name, what) for what, one, two in zip(('plain', 'selected', 'keyboard', 'left out'), first, looks) if one != two]
            window.setFocus()
        view.setStyleSheet(own[name]); view.clearSelection()
window._apply_application_palette('Dark', persist=False)
tab('Assembly'); panel.show_part('body'); rest()
parts = panel.parts_table
field = next(box for box in panel.findChildren(QLineEdit) if box.isVisible() and box.isEnabled() and not box.isReadOnly())
window.activateWindow()
for way, sheet in WAYS.items():
    # the mouse over every cell, while a field has the keyboard
    parts.setStyleSheet(own['parts'] if sheet is None else sheet)
    if sheet is None or 'hover' not in sheet:       # as in a table that never had such a rule
        parts.viewport().setMouseTracking(':hover' in parts.styleSheet())
    panel.show_part('body'); field.setFocus(); rest()
    before, taken, moved = parts.marked_rows(), [], []
    for row in range(parts.rowCount()):
        for column in range(parts.columnCount()):
            mouse(parts.viewport().mapToGlobal(parts.visualRect(parts.model().index(row, column)).center()))
            if parts.marked_rows() != before:
                moved.append((row, column)); before = parts.marked_rows()
            if app.focusWidget() is not field:
                taken.append((row, column)); field.setFocus(); rest(.03)
    good = not other[way] and not moved and not taken
    wrong += not good
    print(f'{"right" if good else "WRONG"}  {way:16s} looks other than before: {len(other[way])} of {count[way]} {other[way][:3]} (keyboard in the list {had[way]} of 20 times); rows selected by the mouse alone at {moved}; '
          f'keyboard taken from the field at {taken}; tracking {parts.viewport().hasMouseTracking()}', flush=True)
window._confirm_python_script_close = lambda *_: True
print('problems', p.problems, '|', wrong, 'wrong')
leave(1 if p.problems else 0)
