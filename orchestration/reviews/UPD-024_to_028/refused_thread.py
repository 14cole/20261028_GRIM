"""The system refuses the thread for opening files once. Do the files open later, and can GRIM be closed?"""
import os
import sys
from unittest.mock import patch

from window import noise, open_window, settle, work
from PySide6.QtCore import QThread
from PySide6.QtWidgets import QMessageBox

w = open_window()
paths = []
for name in ('one', 'two'):
    grid, _ = noise(name, 5)
    grid.save(str(work / f'{name}.grim'))
    paths.append(str(work / f'{name}.grim'))


def show(what):
    print(f'{what:30s} open {w.table.rowCount()}, queued {len(w._pending_import_batches)} | {w.status.currentMessage()[:100]}')


with patch.object(QThread, 'start', lambda *_: None):
    w._handle_files_dropped(paths[:1])
settle(w, 2.5), show('thread refused for one.grim')
w._handle_files_dropped(paths[1:])
settle(w, 2.5), show('two.grim, threads work again')
with patch.object(QMessageBox, 'warning', lambda *_, **__: QMessageBox.Ok), patch.object(QMessageBox, 'question', lambda *_, **__: QMessageBox.Discard):
    print('GRIM can be closed:', w.close())
sys.stdout.flush()
os._exit(0)
