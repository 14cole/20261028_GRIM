"""UPD-166: a .geo and a .grim file in one drop on the GHOST tab, in either order, and one that names a folder; runs with the version before, too.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-166/mixed_drop.py
"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent / 'UPD-024_to_028'))
from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QMessageBox
from window import UNITS, RcsGrid, app, np, open_window, work

told = []
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, _kind=kind, **k: (told.append((_kind, str(a[2])[:200])), QMessageBox.StandardButton.Yes)[1]))
QMessageBox.exec = lambda box: (told.append(('box', box.text()[:200])), 1)[1]


def pause(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents(); time.sleep(.003)


window = open_window(1400, 900)
window._confirm_python_script_close = lambda *_: True
window.main_tabs.setCurrentWidget(window.ghost_integration)
pause(.5)
ghost = window.ghost_integration.workspace
editor = ghost.geometry_tab
outline = [(.05 * np.cos(a), .05 * np.sin(a)) for a in -2 * np.pi * np.arange(13) / 12]
names = []
for name in ('first', 'second'):
    path = work / f'{name}.geo'
    rows = '\n'.join(f'{a[0]:.12g} {a[1]:.12g} {b[0]:.12g} {b[1]:.12g}' for a, b in zip(outline, outline[1:]))
    path.write_text(f'Title: {name}\nSegment: skin 2\nproperties: 2 0 0 0 0\n{rows}\nIBCS_Resistances:\nDielectrics:\n', encoding='utf-8')
    names.append(path)
result = work / 'result.grim'
RcsGrid([0., 1.], [0.], [1.], ['VV'], np.ones((2, 1, 1, 1), complex), units=dict(UNITS)).save(str(result))


def drop(*files):
    told.clear()
    data = QMimeData(); data.setUrls([QUrl.fromLocalFile(str(each)) for each in files])
    where = ghost.mapTo(window, ghost.rect().center())
    handle, spot = window.windowHandle(), QPointF(where)
    enter = QDragEnterEvent(where, Qt.CopyAction | Qt.MoveAction, data, Qt.LeftButton, Qt.NoModifier)
    QApplication.sendEvent(handle, enter)
    move = QDragMoveEvent(where, Qt.CopyAction | Qt.MoveAction, data, Qt.LeftButton, Qt.NoModifier)
    move.setDropAction(enter.dropAction()); move.accept()
    QApplication.sendEvent(handle, move)
    fall = QDropEvent(spot, Qt.CopyAction | Qt.MoveAction, data, Qt.LeftButton, Qt.NoModifier)
    QApplication.sendEvent(handle, fall)
    pause(1.2)
    print(f"{[each.name for each in files]}: accepted {enter.isAccepted()}, {fall.isAccepted()}; geometry {Path(str(getattr(editor, 'loaded_path', '') or '-')).name}; "
          f"{window.table.rowCount()} datasets; tab {window.main_tabs.tabText(window.main_tabs.currentIndex())}; status {window.statusBar().currentMessage()!r}; said {told}", flush=True)
    window.main_tabs.setCurrentWidget(window.ghost_integration); pause(.2)


drop(names[0])
drop(result)
drop(names[1], result)
drop(result, names[0])
drop(names[0], names[1])
drop(work)
window.close()
