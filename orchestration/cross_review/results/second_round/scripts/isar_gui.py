"""Shared window helpers: import after sys.argv is set (tree, out)."""
import os, sys, time, re
os.makedirs('tmp', exist_ok=True); os.environ['TMPDIR'] = os.path.abspath('tmp')
import tempfile; tempfile.tempdir = os.environ['TMPDIR']
from probe_kit import Probe, leave
import numpy as np
import isar_kit as kit
p = Probe('mine', limit=170)
import traceback; sys.excepthook = lambda *a: (traceback.print_exception(*a), os._exit(3))
window = p.window()
window._confirm_python_script_close = lambda *_: True
window.resize(1500, 950)
window.show(); p.pump()
def busy():
    w = window
    return bool(getattr(w, '_isar_busy', False)) or getattr(w, '_isar_pending', None) is not None
def ready(): return not busy()
def add(name, data, save=False):
    rows = window.table.rowCount()
    if save:
        path = p.work / f'{name}.grim'; data.save(str(path)); window._handle_files_dropped([str(path)])
        p.pump(lambda: window.table.rowCount() > rows, what=name)
    else:
        window._add_dataset_row(data, name, '', notify=False); p.pump()
    return rows
def rows(*wanted):
    window.table.clearSelection()
    from PySide6.QtCore import QItemSelectionModel
    m = window.table.selectionModel()
    for i, r in enumerate(wanted):
        idx = window.table.model().index(r, 0)
        window.table.setCurrentCell(r, 0, QItemSelectionModel.SelectionFlag.NoUpdate) if i == 0 else None
        m.select(idx, QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows)
    p.pump()
def sel(listing, wanted):
    if wanted is None: listing.selectAll()
    else:
        for i in range(listing.count()): listing.item(i).setSelected(i in wanted)
    p.pump()
def choose(combo, text):
    combo.setCurrentIndex(next(i for i in range(combo.count()) if combo.itemText(i).startswith(text))); p.pump()
def status(): return window.status.currentMessage()
