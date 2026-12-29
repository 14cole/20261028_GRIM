"""My helpers around GRIM's real window."""
import sys, os
from probe_kit import Probe, leave, point_targets
import numpy as np, pathlib
from pathlib import Path
FILES = Path('files').resolve(); FILES.mkdir(exist_ok=True)
from GRIM_Backend.datasets.grid import RcsGrid as _Grid
_az, _f = np.arange(-120, 121)*.25, np.round(np.linspace(8, 12, 41), 9)
_k = 2*np.pi*_f*1e9/299792458.; _look = lambda x, y: np.exp(2j*_k[None, :]*(x*np.cos(np.radians(_az))+y*np.sin(np.radians(_az)))[:, None])
_field = {'vehicle': np.asarray(point_targets(_az, [0.], _f), complex)[..., :1], 'po_coated': (_look(.4, .05)+.1*_look(-.2, 0.))[:, None, :, None]}
for _name in ('vehicle', 'po_coated'):
    _Grid(_az, [0.], _f, ['VV'], _field[_name], units={'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz', 'rcs_log_unit': 'dBsm', 'rcs_linear_quantity': 'sigma_3d'}).save(str(FILES/f'{_name}.grim'))
p = Probe('chain', limit=105)
W = p.window()
from PySide6.QtCore import Qt, QItemSelectionModel
from PySide6 import QtWidgets

def jobs_done():
    busy = [getattr(W, '_isar_busy', False), getattr(W, '_isar_pending', None) is not None]
    for name in ('_dataset_job_active', '_dataset_job_busy'):
        v = getattr(W, name, False); busy.append(bool(v() if callable(v) else v))
    return not any(busy)

def wait():
    p.pump(); p.pump(jobs_done, what='jobs'); p.pump()

def load(*paths):
    n = W.table.rowCount(); W._handle_files_dropped([str(x) for x in paths])
    p.pump(lambda: W.table.rowCount() >= n+len(paths), what='loading', timeout=30); wait()
    return list(range(n, W.table.rowCount()))

def pick(*rows, pols=None, el=None, f=None, az=None):
    """Select dataset rows, and values in the lists (None: all; numbers: nearest rows)."""
    sm = W.table.selectionModel(); sm.clearSelection()
    W.table.setCurrentCell(rows[0], 0)
    fl = QItemSelectionModel.SelectionFlag
    for r in rows: sm.select(W.table.model().index(r, 0), fl.Select | fl.Rows)
    p.pump()
    for box, want in ((W.list_pol, pols), (W.list_elev, el), (W.list_freq, f), (W.list_az, az)):
        if want is None: box.selectAll(); continue
        vals = [box.item(i).data(Qt.UserRole) for i in range(box.count())]; box.clearSelection()
        texts = [box.item(i).text() for i in range(box.count())]
        for w in (want if isinstance(want, (list, tuple, np.ndarray)) else [want]):
            i = texts.index(w) if isinstance(w, str) else int(np.argmin([abs(float(t.split()[0])-w) for t in texts]))
            box.item(i).setSelected(True)
    p.pump()

def ds(row): return W.table.item(row, 0).data(Qt.UserRole)
def names(): return [(W.table.item(r, 0).text(), W.table.item(r, 1).text()) for r in range(W.table.rowCount())]
def say(): return W.status.currentMessage()

def done():
    for x in p.problems: print('PROBLEM', x['where'], x['error'], x.get('trace', '')[-1500:])
    for x in p.dialogs: print('DIALOG', x[:600])
    sys.stdout.flush(); leave(0)

import atexit, traceback
_old = sys.excepthook
def _hook(t, v, tb):
    print('EXCEPTION', ''.join(traceback.format_exception(t, v, tb))[-1800:]); sys.stdout.flush(); _old(t, v, tb)
sys.excepthook = _hook
