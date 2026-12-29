"""GRIM's window for my checks. Import after sys.argv is (script, tree, out, ...)."""
import os, sys, time, traceback
from probe_kit import Probe, leave
import numpy as np
p = Probe('mine', limit=int(os.environ.get('LIM', '110'))-5)
sys.excepthook = lambda *a: (traceback.print_exception(*a), sys.stdout.flush(), os._exit(3))
w = p.window()
w._confirm_python_script_close = lambda *_: True
from PySide6.QtCore import Qt, QItemSelectionModel
from PySide6 import QtWidgets
def busy():
    v = [getattr(w, '_isar_busy', False), getattr(w, '_isar_pending', None) is not None, getattr(w, '_ordinary_plot_pending', False)]
    for name in ('_dataset_job_active', '_dataset_job_busy'):
        x = getattr(w, name, False); v.append(bool(x() if callable(x) else x))
    v.append(bool(w._background_job_active()))
    return any(v)
def wait(t=60): p.pump(); p.pump(lambda: not busy(), what='jobs', timeout=t); p.pump()
def load(*paths):
    n = w.table.rowCount(); w._handle_files_dropped([str(x) for x in paths])
    p.pump(lambda: w.table.rowCount() >= n+len(paths), what='loading', timeout=15); wait()
    return list(range(n, w.table.rowCount()))
def add(name, data): 
    n = w.table.rowCount(); w._add_dataset_row(data, name, '', notify=False); p.pump(); return n
def rows(*wanted):
    sm = w.table.selectionModel(); sm.clearSelection(); fl = QItemSelectionModel.SelectionFlag
    w.table.setCurrentCell(wanted[0], 0)
    for r in wanted: sm.select(w.table.model().index(r, 0), fl.Select | fl.Rows)
    p.pump()
def sel(box, want):
    if want is None: box.selectAll(); p.pump(); return
    box.clearSelection()
    texts = [box.item(i).text() for i in range(box.count())]
    for v in (want if isinstance(want, (list, tuple, np.ndarray)) else [want]):
        i = texts.index(v) if isinstance(v, str) else int(np.argmin([abs(float(t.split()[0])-v) for t in texts]))
        box.item(i).setSelected(True)
    p.pump()
def pick(pol=None, el=None, f=None, az=None):
    for box, want in ((w.list_pol, pol), (w.list_elev, el), (w.list_freq, f), (w.list_az, az)): sel(box, want)
def choose(combo, text):
    combo.setCurrentIndex(next(i for i in range(combo.count()) if combo.itemText(i).startswith(text))); p.pump()
def say(): return w.status.currentMessage()
def ds(row): return w.table.item(row, 0).data(Qt.UserRole)
def names(): return [w.table.item(r, 0).text() for r in range(w.table.rowCount())]
def end():
    for x in p.problems: print('PROBLEM', x['where'], x['error'], x.get('trace', '')[-1500:])
    for x in p.dialogs: print('DIALOG', x[:700])
    sys.stdout.flush(); leave(0)
