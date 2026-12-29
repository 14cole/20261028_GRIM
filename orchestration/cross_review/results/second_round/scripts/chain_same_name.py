"""One file name, solved twice and shown twice: the difference in the window, and what the recorded script gives."""
import os, subprocess, sys, time
from pathlib import Path
from probe_kit import Probe, leave
import numpy as np
p = Probe('twice', limit=90); window = p.window(); window._confirm_python_script_close = lambda *_: True
from PySide6.QtCore import QItemSelectionModel, Qt
from PySide6.QtWidgets import QApplication
from GRIM_Backend.datasets.grid import RcsGrid
work = Path('w').resolve(); work.mkdir(exist_ok=True); file = work/'part_po.grim'
az = np.arange(-60., 61, 2); f = np.linspace(8, 12, 5); units = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz', 'rcs_log_unit': 'dBsm', 'rcs_linear_quantity': 'sigma_3d'}
rows = lambda: window.table.rowCount(); grid = lambda r: window.table.item(r, 0).data(Qt.UserRole)
def rest(s):
    end = time.time()+s
    while time.time() < end: QApplication.processEvents(); time.sleep(.005)
for level in (1., .9):
    RcsGrid(az, [0.], f, ['VV'], np.full((61, 1, 5, 1), level, complex), units=units).save(str(file)); n = rows()
    window._plotting_handover().show({'files': [str(file)], 'cut': {'along': 'azimuths', 'samples': {'azimuths': az.tolist(), 'elevations': [0.], 'frequencies': [10.], 'polarizations': ['VV']}}})
    p.pump(lambda: rows() > n, 20, 'the file'); rest(1.)
print('levels in the window', [round(float(np.abs(grid(r).rcs).max()), 3) for r in range(rows())])
model = window.table.selectionModel(); model.clearSelection()
for r in (0, 1): model.select(window.table.model().index(r, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)
rest(.3); n = rows(); window.btn_coherent_sub.click(); end = time.time()+20
while rows() == n and time.time() < end: rest(.05)
print('status', window.statusBar().currentMessage()[:200], '| dialogs', p.dialogs[-2:]); print('difference in the window', round(float(np.abs(grid(n).rcs).max()), 6) if rows() > n else 'none')
model.clearSelection(); model.select(window.table.model().index(n, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows); rest(.2); p.files.append(str(work/'window.grim')); window.btn_dataset_save.click(); rest(1.5)
script = window.python_recorder.script; print('\n'.join(l for l in script.split('\n') if 'load_dataset(' in l or l.startswith('#')))
(work/'again.py').write_text(script.replace('window.grim', 'script.grim')); run = subprocess.run([sys.executable, '-W', 'ignore', str(work/'again.py')], capture_output=True, text=True, timeout=40)
print('script: exit', run.returncode, run.stdout[-200:], run.stderr[-300:]); out = work/'script.grim'; print('difference in the script', round(float(np.abs(RcsGrid.load(str(out)).rcs).max()), 6) if out.exists() else 'no file'); leave(0)
