"""GRIM's FREDDY tab: export, change the layer (or apply an inverse design), press 'Export and attach to current GHOST geometry': which stack arrives?"""
import sys, time, tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
from freddy_fast import reflection, ETA
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from GRIM_Backend.integrations.freddy import FreddyIntegrationWidget
app = QApplication([]); w = FreddyIntegrationWidget(); w.resize(1500, 950); w.show(); app.processEvents(); print('load error:', repr(w.load_error))
gui = w.workspace; ui = sys.modules[type(gui).__module__]; LayerConfig = ui.LayerConfig
folder = Path(tempfile.mkdtemp(dir='.')).resolve(); sent = []
w.attach_to_ghost_requested.connect(lambda k, p: sent.append((k, p)))
def finish(limit=60):
    end = time.monotonic()+limit
    while gui.job_is_running() and time.monotonic() < end: app.processEvents(); time.sleep(.003)
    app.processEvents()
def layer(t): return LayerConfig(t, False, '', '', 0., material_source='constant', constant_eps_real=4., constant_eps_imag=-1.2)
gui.layers = [layer(.10)]; gui._refresh_layers(); gui.f_start_var.set('6'); gui.f_stop_var.set('10'); gui.f_step_var.set('0.25')
print('button before any export:', w.attach_to_ghost_button.text(), '| enabled', w.attach_to_ghost_button.isEnabled())
gui._compute_impedance(); finish()
with patch.object(ui.filedialog, 'asksaveasfilename', return_value=str(folder/'coating.csv')): gui._export_run_csv('Impedance'); finish()
gui.layers[0].thickness_in = .215; gui._refresh_layers(); app.processEvents()
print('after the change to 0.215 in: enabled', w.attach_to_ghost_button.isEnabled(), '| text', w.attach_to_ghost_button.text(), '| tooltip', w.attach_to_ghost_button.toolTip())
before = (folder/'coating.csv').stat().st_mtime_ns; QTest.mouseClick(w.attach_to_ghost_button, Qt.LeftButton); app.processEvents()
print('sent to GHOST:', [(k, Path(p).name) for k, p in sent], '| file rewritten:', (folder/'coating.csv').stat().st_mtime_ns != before)
from ghost_backend.twod.geometry import _load_impedance_csv
tab = _load_impedance_csv(sent[0][1]); z = tab.sample(8.)
print('8 GHz: file', round(20*np.log10(abs((z-ETA)/(z+ETA))), 2), 'dB; 0.100 in', round(20*np.log10(abs(reflection(8., 0, [('bulk', 4-1.2j, 1+0j, .1*.0254)])[0])), 2), 'dB; 0.215 in', round(20*np.log10(abs(reflection(8., 0, [('bulk', 4-1.2j, 1+0j, .215*.0254)])[0])), 2), 'dB')
