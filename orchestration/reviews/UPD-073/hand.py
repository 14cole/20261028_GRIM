"""The PO Solver tab with its list of runs, used the way a person uses it. For the scripts of this folder and, with the tab since UPD-073, of the older ones."""
import sys
import time
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-063')]
from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog
from by_hand import coat, coat_part, enter, entered, looks


def pause(seconds, until=None):
    """Let the window work, at most this long; whether the condition came true, and the longest time that the window stood still."""
    app, longest, end = QApplication.instance(), 0., time.perf_counter() + seconds
    while time.perf_counter() < end and not (until and until()):
        began = time.perf_counter()
        app.processEvents()
        longest = max(longest, time.perf_counter() - began)
        time.sleep(.003)
    return (bool(until()) if until else True), longest


def read(page):
    """Wait until the mesh is read and the trial looks have ended."""
    return pause(60, lambda: not page._look.isActive())[0]


def browse(page, mesh, wait=True):
    """Press "Browse…" and choose this mesh."""
    with mock.patch.object(QFileDialog, 'getOpenFileName', return_value=(str(mesh), '')):
        page.mesh.button.click()
    return read(page) if wait else None


def drop(widget, *files):
    """Drop files from the file manager onto this widget, by way of Qt; whether they were taken, and by whom."""
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(file)) for file in files])
    where, actions, mouse, keys = QPointF(widget.rect().center()), Qt.DropAction.CopyAction, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
    while widget is not None:                           # as Qt does: the innermost widget that takes drops and accepts these
        if widget.acceptDrops():
            enter = QDragEnterEvent(where.toPoint(), actions, data, mouse, keys)
            enter.ignore()
            QApplication.sendEvent(widget, enter)
            if enter.isAccepted():
                event = QDropEvent(where, actions, data, mouse, keys)
                QApplication.sendEvent(widget, event)
                return widget
        if widget.isWindow():
            return None
        where, widget = QPointF(widget.mapToParent(where.toPoint())), widget.parentWidget()


def set_box(page, run, wanted=True):
    """Press the checkbox of this run."""
    item = page.runs.table.item(page.runs.runs.index(run), 0)
    item.setCheckState(Qt.CheckState.Checked if wanted else Qt.CheckState.Unchecked)


def mark(page, run, title='Name', keys=Qt.KeyboardModifier.NoModifier):
    """Click on the row of this run with the mouse. Since UPD-163 that plots it alone, if it is done."""
    table, row = page.runs.table, page.runs.runs.index(run)
    item = table.item(row, column(page, title))
    if not table.isVisible():                           # as in the older scripts that never show the tab
        table.setCurrentCell(row, 1)
        getattr(page.runs, 'plot_marked', lambda: None)()
        return
    table.scrollToItem(item)
    place = table.visualItemRect(item)
    QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, keys, QPoint(place.left() + 10, place.center().y()) if title == 'Plot' else place.center())


def open_results(page, *files):
    """Press "Open result…" and choose these."""
    with mock.patch.object(QFileDialog, 'getOpenFileNames', return_value=([str(file) for file in files], '')):
        (getattr(page, 'open_button', None) or page.runs.open_button).click()       # beside the entries since UPD-161


def column(page, title):
    """The column of the list with this heading: State is the fifth one since UPD-162."""
    table = page.runs.table
    return next(at for at in range(table.columnCount()) if table.horizontalHeaderItem(at).text() == title)


def rows(page):
    """What the list says: (checked, name, material, state) for each run."""
    table = page.runs.table
    return [(table.item(row, 0).checkState() == Qt.CheckState.Checked, *(table.item(row, column(page, title)).text() for title in ('Name', 'Material', 'State'))) for row in range(table.rowCount())]
