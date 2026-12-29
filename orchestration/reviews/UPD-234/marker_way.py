"""marker_way.py CHECKOUT SEED COUNT: the difference between two markers in GRIM's window, on polar and straight plots, sweeps in degrees and radians (Codex's P11). On a polar plot it must be the shortest way around."""
import os, sys, tempfile, time, warnings, logging, re
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen'); warnings.simplefilter('ignore'); logging.getLogger('matplotlib').setLevel(logging.ERROR)
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from PySide6.QtCore import QItemSelection, QItemSelectionModel, QSettings
from PySide6.QtWidgets import QApplication
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow
app = QApplication([]); tmp = tempfile.TemporaryDirectory(); W = GrimCutWindow(settings=QSettings(tmp.name+'/p.ini', QSettings.IniFormat)); W._confirm_python_script_close = lambda *_: True
W.resize(1400, 900); W.show(); W.btn_auto_plot.setChecked(False); r = np.random.default_rng(int(sys.argv[2])); wrong = done = 0
def settle():
    stop = time.time()+12.
    busy = lambda: (getattr(W, '_autoplot_timer', None) is not None and W._autoplot_timer.isActive()) or getattr(W, '_ordinary_plot_pending', False) or W._background_job_active()
    for _ in range(3): app.processEvents()
    while busy() and time.time() < stop: app.processEvents(); time.sleep(.005)
    for _ in range(3): app.processEvents()
def everything(view):
    m = view.model(); view.selectionModel().select(QItemSelection(m.index(0, 0), m.index(m.rowCount()-1, 0)), QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Rows)
for unit, turn in (('deg', 360.), ('rad', 2*np.pi)):
    az = np.arange(0., 360., 2.5) if r.random() < .5 else np.arange(-180., 180., 2.5); g = RcsGrid(az*turn/360, np.zeros(1), np.array([10.]), ['HH'], np.sqrt(10**r.normal(0, .5, len(az))).astype(np.complex64)[:, None, None, None], units=dict(azimuth=unit, elevation=unit, frequency='GHz'))
    W._add_dataset_row(g, unit, 'made', dirty=False); row = W.table.rowCount()-1; W.table.selectionModel().select(W.table.model().index(row, 0), QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Rows); settle()
    everything(W.list_az); W.list_elev.item(0).setSelected(True); W.list_freq.item(0).setSelected(True)
    for role in ('azimuth_polar', 'azimuth_rect'):
        settle(); W._plot_controls_by_tab['plotting'][role].click(); settle(); lines = W._marker_lines()
        if not lines: print('no curve', unit, role, W.status.currentMessage()); wrong += 1; continue
        x, y = W._marker_arrays(lines[0]); polar = role == 'azimuth_polar'
        for _ in range(int(sys.argv[3])):
            i, j = r.choice(len(x), 2, replace=False); W._clear_plot_markers(); a, b = W._add_plot_marker(lines[0], int(i)), W._add_plot_marker(lines[0], int(j)); a, b = (a, b) if isinstance(a, dict) else W._plot_marker_list()[-2:]
            text = W._marker_text(b, a); got = float(re.search(r'Δ M\d+: (\S+),', text).group(1)); full = 360. if unit == 'deg' or not polar and ' deg' in text else turn; way = (x[j]-x[i])*(full/(2*np.pi) if polar else 1.); want = full/2-(full/2-way) % full if polar else way
            ok = abs(got-want) <= max(1e-3*abs(want), 1e-3) or (polar and abs(abs(got)-full/2) < 2e-3*full and abs(abs(want)-full/2) < 2e-3*full and got > 0); done += 1; wrong += not ok
            if not ok and wrong <= 4: print('  WRONG', unit, role, text.replace('\n', ' / '), 'expected', round(want, 4))
print(TREE.name, f'{wrong} of {done} marker differences wrong'); W.close(); os._exit(0)
