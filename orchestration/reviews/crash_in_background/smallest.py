"""The smallest program that crashes the same way, without a line of GRIM: dialogs are closed while other threads read files.

    smallest.py always|window [row|direct] [SECONDS]

always: Python collects garbage as it does by itself, in whichever thread gets to it.   window: only in the thread of the windows, by a timer.
row: a row of widgets is filled first and then added to the dialog's layout, the usual way.   direct: it is added first and filled then.
"""
import ast
import faulthandler
import gc
import os
import sys
import threading
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
faulthandler.enable()
from PySide6.QtCore import QCoreApplication, QEvent, QObject, QTimer
from PySide6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QLayout, QPushButton, QVBoxLayout

how, order, seconds = (sys.argv[1:] + ['always', 'row', '20'][len(sys.argv) - 1:])[:3]
app = QApplication([])


class CollectInWindowThread(QObject):
    def __init__(self, parent):
        super().__init__(parent)
        gc.disable()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.look)
        self.timer.start(50)

    def look(self):
        for generation in (2, 1, 0):
            if gc.get_count()[generation] > gc.get_threshold()[generation]:
                gc.collect(generation)
                return


def dialog():
    box = QDialog()
    column = QVBoxLayout(box)
    for _ in range(6):
        row = QHBoxLayout()
        if order == 'direct':
            column.addLayout(row)
        row.addWidget(QLabel('name'))
        row.addWidget(QPushButton('press'))
        if order == 'row':
            column.addLayout(row)
    return box


def read():
    while not stop:
        ast.literal_eval("{'descr': [('a', '<f8'), ('b', '<c16')], 'fortran_order': False, 'shape': (361, 1, 201, 2)}")


if how == 'window':
    keeper = CollectInWindowThread(app)
first = dialog()
print('a row of the dialog keeps references to', [type(o).__name__ for o in gc.get_referents(first.findChildren(QLayout)[-1]) if not isinstance(o, (type, dict))], flush=True)
stop, count, began = False, 0, time.time()
threads = [threading.Thread(target=read, daemon=True) for _ in range(2)]
for thread in threads:
    thread.start()
while time.time() < began + float(seconds):
    box = dialog()
    box.deleteLater()
    del box
    app.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    count += 1
    if not count % 10:
        print(f'{count} dialogs closed after {time.time() - began:.1f} s', flush=True)
stop = True
for thread in threads:
    thread.join()
print(f'{how}, {order}: {count} dialogs closed in {seconds} s, no crash')
