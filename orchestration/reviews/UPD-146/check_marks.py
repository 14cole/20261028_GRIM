"""Can the check marks in GRIM's lists be seen, in every theme, in rows that are chosen and not? In the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST python check_marks.py PICTURES

Two example rows are put into each list. The mark is what changes when a row is checked or unchecked, and the box is what differs from
the row behind it. A contrast of 1 can't be seen. 3 is the least for symbols in the usual accessibility rules (WCAG).
"""
import importlib
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
helpers = HERE.parent / 'UPD-024_to_028' / 'window.py'
exec(compile(helpers.read_text(encoding='utf-8'), str(helpers), 'exec'))
import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import (QLabel, QListWidget, QListWidgetItem, QStyle, QStyleOptionViewItem, QTableWidget, QTableWidgetItem, QTreeWidget,
                               QTreeWidgetItem, QWidget)
from GRIM_Backend.ui.palette import APPLICATION_PALETTES

pictures = Path(sys.argv[1])
pictures.mkdir(parents=True, exist_ok=True)
errors, faint = [], []
sys.excepthook = lambda *all_of_it: errors.append(''.join(traceback.format_exception(*all_of_it))[-900:])
CHECKABLE = Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable


def pixels(widget):
    image = widget.grab().toImage().convertToFormat(QImage.Format_RGB888)
    rows = np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.bytesPerLine())
    return rows[:, :3 * image.width()].reshape(image.height(), image.width(), 3).copy()


def bright(colors):
    part = np.asarray(colors, float) / 255
    linear = np.where(part <= .04045, part / 12.92, ((part + .055) / 1.055) ** 2.4)
    return linear @ [.2126, .7152, .0722]


def contrast(one, two):
    one, two = bright(one), bright(two)
    return (np.maximum(one, two) + .05) / (np.minimum(one, two) + .05)


def fill(view):
    """Two example rows; returns the index of the check box in a row, and a function that checks it."""
    view.blockSignals(True)
    if isinstance(view, QTableWidget):
        view.setSortingEnabled(False)
        view.setRowCount(2)
        for row in range(2):
            view.setRowHidden(row, False)
            for column in range(view.columnCount()):
                item = QTableWidgetItem('' if column == 0 else f'row {row + 1}')
                item.setFlags(CHECKABLE if column == 0 else Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                view.setItem(row, column, item)
            view.item(row, 0).setCheckState(Qt.Unchecked)
        return lambda row: view.model().index(row, 0), lambda row, on: view.item(row, 0).setCheckState(Qt.Checked if on else Qt.Unchecked)
    view.clear()
    if isinstance(view, QListWidget):
        for row in range(2):
            item = QListWidgetItem(f'row {row + 1}')
            item.setFlags(CHECKABLE)
            item.setCheckState(Qt.Unchecked)
            view.addItem(item)
        return lambda row: view.model().index(row, 0), lambda row, on: view.item(row).setCheckState(Qt.Checked if on else Qt.Unchecked)
    column = view.columnCount() - 1 if 'Use' in str(view.headerItem().text(view.columnCount() - 1)) else 0
    for row in range(2):
        item = QTreeWidgetItem([f'row {row + 1}'] + [''] * (view.columnCount() - 1))
        item.setFlags(CHECKABLE)
        item.setCheckState(column, Qt.Unchecked)
        view.addTopLevelItem(item)
    return lambda row: view.model().index(row, column), lambda row, on: view.topLevelItem(row).setCheckState(column, Qt.Checked if on else Qt.Unchecked)


def look(name, view, theme):
    for n in range(window.main_tabs.count()):
        if window.main_tabs.widget(n).isAncestorOf(view):
            window.main_tabs.setCurrentIndex(n)
    index, check = fill(view)
    view.doItemsLayout()
    settle(window, .1)
    view.scrollToTop()
    settle(window, .05)
    for row, chosen in (0, False), (1, True):
        view.clearSelection()
        view.setCurrentIndex(index(1))
        view.selectionModel().select(index(1), view.selectionModel().SelectionFlag.Select | view.selectionModel().SelectionFlag.Rows)
        if not chosen:
            view.clearSelection()
        settle(window, .05)
        where, option = view.visualRect(index(row)), QStyleOptionViewItem()
        view.initViewItemOption(option)
        option.rect = where
        delegate = view.itemDelegateForIndex(index(row))
        delegate.initStyleOption(option, index(row))
        box = view.style().subElementRect(QStyle.SE_ItemViewItemCheckIndicator, option, view).adjusted(-1, -1, 1, 1)
        seen = {}
        for on in False, True:
            check(row, on)
            settle(window, .05)
            image = pixels(view.viewport())
            seen[on] = image[max(box.top(), 0):box.bottom() + 1, max(box.left(), 0):box.right() + 1]
        if not seen[True].size:
            print(f'  {name}, {theme}: the box is out of view', flush=True)
            continue
        image = pixels(view.viewport())
        behind = image[min(max(where.top() + 3, 0), image.shape[0] - 1), min(box.right() + 3, image.shape[1] - 1)]
        differs = np.any(seen[True] != seen[False], axis=2)
        mark = float(np.quantile(contrast(seen[True], seen[False])[differs], .8)) if differs.any() else 1.
        outline = float(np.quantile(contrast(seen[False], behind), .95))
        words = f'{name}, {theme}, {"chosen row" if chosen else "other row "}: mark {mark:4.1f}, box {outline:4.1f}'
        if mark < 3 or outline < 1.5:
            faint.append(words)
        print('FAINT' if mark < 3 else 'box? ' if outline < 1.5 else 'seen ', words, flush=True)
    check(0, True)
    check(1, True)
    view.selectionModel().select(index(1), view.selectionModel().SelectionFlag.Select | view.selectionModel().SelectionFlag.Rows)
    settle(window, .05)
    view.grab().save(str(pictures / f'{name}, {theme}.png'))


window = open_window(1500, 1000)
settle(window, .3)
for n in range(window.main_tabs.count()):       # Each tab is built when it is opened.
    window.main_tabs.setCurrentIndex(n)
    settle(window, .3)
freddy = window.freddy_integration
gui = getattr(freddy, 'workspace', None) or freddy
lists = {}
every = window.findChildren(QWidget)
ppt = next(widget for widget in every if hasattr(widget, 'dataset_list') and hasattr(widget, 'frequency_list'))
panel, space = window.feature_assembly_panel, window.assembly_workspace
inner = getattr(panel, 'panel', panel)
lists['Assembly, parts'] = inner.parts_table
lists['Assembly, Choose which'] = inner.spatial_feature_tree
lists['Assembly, Results'] = space.response_comparison.table
lists['Assembly, Interference'] = space.interference_inspector.table
lists['PO Solver, runs'] = next(widget for widget in window.po_solver.workspace.findChildren(QTableWidget) if 'State' in [
    widget.horizontalHeaderItem(n).text() for n in range(widget.columnCount()) if widget.horizontalHeaderItem(n)])
lists['PPT, datasets'], lists['PPT, frequencies'] = ppt.dataset_list, ppt.frequency_list
for n, each in enumerate(gui.findChildren(QTableWidget)):
    heads = [each.horizontalHeaderItem(m).text() for m in range(each.columnCount()) if each.horizontalHeaderItem(m)]
    print('  FREDDY table', n, each.objectName(), heads[:6], flush=True)
    if heads and heads[0].strip() in ('', 'Show', 'Plot', 'Use', '✓', 'Compare'):
        lists[f'FREDDY, {heads[1]}'] = each
package = type(gui).__module__.rpartition('.')[0]
converter = importlib.import_module(package + '.converter_dialog').FileConverterDialog(gui)
lists['FREDDY, converter'] = converter.mapping
converter.show()

for theme in APPLICATION_PALETTES:
    window._apply_application_palette(theme, persist=False)
    settle(window, .3)
    for name, view in lists.items():
        try:
            look(name, view, theme)
        except Exception as error:
            print('  ', name, theme, 'could not be looked at:', repr(error)[:200], traceback.format_exc()[-300:], flush=True)
print(len(faint), 'FAINT', *errors[:2], flush=True)
from probe_kit import leave
leave(0)
