"""Dialogs are made and deleted while another thread collects Python's garbage without pause.

    without_pause.py row|nested|direct [SECONDS]

row: a row of widgets is filled and then added to the dialog's layout.   nested: a row in a column that isn't on the dialog yet.   direct: a row that is
added first and filled then. With PySide6 6.12.0, row and nested end with an access violation at once; with 6.11.1, 6.11.3 and 6.12.1 none does.
"""
import faulthandler
import gc
import os
import sys
import threading
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
faulthandler.enable()
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

order, seconds = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 20.
app, stop, rounds = QApplication([]), False, 0


def dialog():
    box = QDialog()
    outer, row = QVBoxLayout(box), QHBoxLayout()
    if order == 'direct':
        outer.addLayout(row)
    row.addWidget(QLabel('name'))
    row.addWidget(QPushButton('press'))
    if order == 'nested':
        column = QVBoxLayout()
        column.addLayout(row)
        outer.addLayout(column)
    elif order == 'row':
        outer.addLayout(row)
    return box


def collector():
    global rounds
    while not stop:
        gc.collect()
        rounds += 1
        time.sleep(0)


dialog()
gc.freeze()                 # what is there already needs no visit, so each collection is quick
thread = threading.Thread(target=collector, daemon=True)
thread.start()
end, count = time.time() + seconds, 0
while time.time() < end:
    box = dialog()
    box.deleteLater()
    del box
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    count += 1
    if count in (1, 10, 100, 1000) or not count % 10000:
        print(f'{count} dialogs closed after {time.time() - end + seconds:.1f} s', flush=True)
stop = True
thread.join()
print(f'{order}: {count} dialogs closed beside {rounds} collections, no crash')
