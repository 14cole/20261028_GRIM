"""What a list or table looks like at the mouse pointer: hover_cells.py CHECKOUT OUT [rules]

With the real mouse on a Windows runner, read from the screen. For every list or table that can be seen in the tabs, in each theme: the color
of a cell in a row that is not selected, without the mouse and with it, and of the cell beside it. Then every cell of a row in Assembly's
parts list: how many points of it the mouse changes. "rules" also tries corrections on that list. On other systems the mouse is only imitated, and the colors of Windows' own style can't be seen.
"""
import os
import sys
import time

from probe_kit import Probe, in_front, leave

p = Probe('hover', limit=600)
window = p.window()
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QHoverEvent
from PySide6.QtWidgets import QAbstractItemView, QApplication, QHeaderView

WINDOWS = sys.platform == 'win32'
if WINDOWS:
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        sys.exit('Only for a Windows runner of GitHub: it moves the real mouse.')
    import ctypes
    user = ctypes.WinDLL('user32')
sys.argv[1:3] = []
from pathlib import Path

app, pictures, spots = QApplication.instance(), 0, {}
example = p.tree / 'GRIM_Backend/assembly/example'
print('style', app.style().objectName(), app.style().metaObject().className(), '| Qt', __import__('PySide6').__version__, '| front', in_front(window), flush=True)


def rest(seconds=.35):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents(); time.sleep(.01)


def mouse(place):
    if WINDOWS:
        ratio = window.devicePixelRatioF()
        user.SetCursorPos(int(place.x() * ratio) - 2, int(place.y() * ratio)); user.mouse_event(1, 0, 0, 0, 0); time.sleep(.03)
        user.SetCursorPos(int(place.x() * ratio), int(place.y() * ratio)); user.mouse_event(1, 0, 0, 0, 0)
    rest()


def seen(view, box):
    """The part of the screen with this box of the view."""
    corner = view.viewport().mapToGlobal(box.topLeft())
    return window.screen().grabWindow(0, corner.x(), corner.y(), box.width(), box.height()).toImage() if WINDOWS else view.viewport().grab(box).toImage()


def color(image, x, y):
    ratio = image.devicePixelRatio()
    return QColor(image.pixel(int(x * ratio), int(y * ratio))).name()


def contrast(one, two):
    def light(name):
        part = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in QColor(name).getRgbF()[:3]]
        return .2126 * part[0] + .7152 * part[1] + .0722 * part[2]
    a, b = sorted((light(one), light(two)))
    return (b + .05) / (a + .05)


def look(view, name, keep=''):
    """A cell with text in a row that is not selected, before the mouse comes and with it."""
    global pictures
    model, select = view.model(), view.selectionModel()
    rows = [row for row in range(model.rowCount()) if not select.isRowSelected(row)] or [None]
    if rows[0] is None:
        select.clear(); rows = [0]
    wide = [(view.visualRect(model.index(rows[-1], column)), column) for column in range(model.columnCount())]
    wide = [(box, column) for box, column in wide if box.width() > 24 and box.height() > 8 and view.viewport().rect().contains(box.center())]
    if not wide:
        return
    box, column = next(((box, column) for box, column in wide if str(model.index(rows[-1], column).data() or '')), wide[0])
    beside = next((other for other, number in wide if number != column), None)
    row = view.viewport().rect().intersected(box.adjusted(-4000, -box.height(), 4000, box.height()))
    row.setTop(box.top() - box.height()); row = row.intersected(view.viewport().rect())
    mouse(window.mapToGlobal(QPoint(window.width() // 2, 4)))
    corner = box.right() - 3 - row.left(), box.top() + 3 - row.top()
    before = seen(view, row)
    mouse(view.viewport().mapToGlobal(box.center()))
    after = seen(view, row)
    old, new = color(before, *corner), color(after, *corner)
    near = color(after, beside.right() - 3 - row.left(), beside.top() + 3 - row.top()) if beside is not None else '-'
    ink = view.palette().color(view.foregroundRole()).name()
    painted = max((color(after, x, y) for x in range(box.left() + 2 - row.left(), min(box.right(), row.right()) - 2 - row.left(), 1)
                   for y in range(box.top() + 2 - row.top(), box.bottom() - 2 - row.top())), key=lambda c: contrast(c, new))
    good = 'same ' if old == new else 'right' if contrast(old, new) < 1.6 and contrast(painted, new) > 4 else 'WRONG'
    print(f'{good}  {name:58s} {old} -> {new} (beside it {near}), letters {painted} {contrast(painted, new):.1f}:1', flush=True)
    if keep or good == 'WRONG':
        pictures += 1
        after.save(str(p.out / f'{pictures:02d}_{keep or "wrong"}.png'))


def each_cell(view, name):
    """Does the mouse change anything in the cells of a row that is not selected: the check mark, the letters, the eye?"""
    model, found = view.model(), []
    row = next(row for row in reversed(range(model.rowCount())) if not view.selectionModel().isRowSelected(row))
    for column in range(model.columnCount()):
        box = view.visualRect(model.index(row, column))
        mouse(window.mapToGlobal(QPoint(window.width() // 2, 4)))
        before = seen(view, box)
        mouse(view.viewport().mapToGlobal(box.center()))
        after = seen(view, box)
        found.append(sum(before.pixel(x, y) != after.pixel(x, y) for x in range(before.width()) for y in range(before.height())))
    print(f'{"right" if not any(found) else "note "}  {name}: points of each cell that the mouse changes {found}', flush=True)


def told(view):
    names, up = [view.objectName() or type(view).__name__], view.parentWidget()
    while up is not None and len(names) < 3:
        if up.objectName() and not up.objectName().startswith('qt_'):
            names.append(up.objectName())
        up = up.parentWidget()
    model = view.model()
    heads = [str(model.headerData(column, Qt.Orientation.Horizontal) or '') for column in range(min(model.columnCount(), 3))]
    return f'{" in ".join(names)} [{", ".join(heads)}]'[:58]


from GRIM_Backend.assembly.headless import Vehicle
vehicle = Vehicle(example / 'rocket.grim', example / 'rocket.stl', units='inches')
vehicle.add_3d_part(example / 'fastener.grim', example / 'fastener.csv', folder='Fasteners')
vehicle.add_line(example / 'seam.grim', example / 'seam.csv')
path = vehicle.save(p.work / 'rocket.assembly.json')
window._handle_files_dropped([str(example / name) for name in ('rocket.grim', 'fastener.grim', 'seam.grim')])
p.pump(lambda: window.table.rowCount() >= 3, 60, 'the datasets')
window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i).startswith('Assembly')))
p.pump()
panel = window.feature_assembly_panel
panel.load_recipe_path(str(path))
p.pump(lambda: panel.parts_table.rowCount() >= 4 and not panel.job_is_running(), 90, 'the vehicle')
names = [window.main_tabs.tabText(i) for i in range(window.main_tabs.count())]
for theme in ('Dark', 'Colorful', 'Neutral Dark', 'Windows Classic'):
    window._apply_application_palette(theme, persist=False); rest(.6)
    for number, tab in enumerate(names):
        if tab.startswith(('PPT', 'Python')):
            continue
        window.main_tabs.setCurrentIndex(number); rest(.6)
        for view in window.main_tabs.currentWidget().findChildren(QAbstractItemView):
            if isinstance(view, QHeaderView) or not view.isVisible() or view.model() is None or not view.model().rowCount() or view.window() is not window:
                continue
            if view.viewport().width() > 60 and view.viewport().visibleRegion().boundingRect().height() > 20:
                look(view, f'{theme}, {tab}: {told(view)}', f'{theme.replace(" ", "")}_{tab.split()[0]}' if view is panel.parts_table else '')
for theme in ('Dark', 'Windows Classic'):
    window._apply_application_palette(theme, persist=False)
    window.main_tabs.setCurrentIndex(next(i for i, tab in enumerate(names) if tab.startswith('Assembly'))); rest(.6)
    each_cell(panel.parts_table, f'{theme}, parts list')
if 'rules' in sys.argv:
    window.main_tabs.setCurrentWidget(window.assembly_workspace if window.main_tabs.indexOf(window.assembly_workspace) >= 0 else window.main_tabs.currentWidget())
    window.main_tabs.setCurrentIndex(next(i for i, tab in enumerate(names) if tab.startswith('Assembly')))
    for theme in ('Dark', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False); rest(.6)
        plain = window.styleSheet()
        for name, rule in {
            'hover, transparent': 'QTableWidget::item:hover:!selected, QTableView::item:hover:!selected { background: transparent; }',
            'a row color for hover': 'QTableWidget::item:hover:!selected, QTableView::item:hover:!selected { background: rgba(128, 128, 128, 40); }',
            'selection-background-color': 'QTableWidget, QTableView { selection-background-color: rgba(128, 128, 128, 40); }',
            'an empty rule for every cell': 'QTableWidget::item, QTableView::item { border: none; }',
        }.items():
            window.setStyleSheet(plain + '\n' + rule); rest(.6)
            look(panel.parts_table, f'{theme}, with {name}', f'rule_{theme.split()[0]}_{name.replace(" ", "").replace(",", "")}')
        window.setStyleSheet(plain); rest(.4)
        panel.parts_table.viewport().setAttribute(Qt.WidgetAttribute.WA_Hover, False); rest(.4)
        look(panel.parts_table, f'{theme}, WA_Hover off for the list', f'rule_{theme.split()[0]}_off')
        panel.parts_table.viewport().setAttribute(Qt.WidgetAttribute.WA_Hover, True)
print('hover of the views:', {told(v): v.viewport().testAttribute(Qt.WidgetAttribute.WA_Hover) for v in (panel.parts_table, window.table)})
window._confirm_python_script_close = lambda *_: True
print('problems', p.problems)
leave(1 if p.problems else 0)
