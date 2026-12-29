"""Impedance of the first stack, then Inverse Design, Apply, back to Impedance: which page, what does it say, what is exported? Then apply #2."""
import sys, os, time, tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
from freddy_fast import reflection, ETA
from PySide6.QtWidgets import QApplication, QPushButton, QLabel, QToolButton
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from ibc import ui
from ibc.compute import LayerConfig
from ghost_backend.twod.geometry import _load_impedance_csv
app = QApplication([])
gui = ui.ImpedanceGui(); gui.resize(1500, 950); gui.show()
folder = Path(tempfile.mkdtemp(dir='.')).resolve()
def finish(limit=90):
    end = time.monotonic()+limit
    while gui.job_is_running() and time.monotonic() < end:
        app.processEvents(); time.sleep(.003)
    app.processEvents()
msgs, events = [], []
for name in ('showerror', 'showwarning', 'showinfo'):
    if hasattr(ui.messagebox, name): setattr(ui.messagebox, name, lambda *a, _n=name, **k: msgs.append((_n, a)))
ui.messagebox.askyesno = lambda *a, **k: True
gui.nominal_artifact_exported.connect(lambda k, p: events.append((k, Path(p).name)))
gui.nominal_artifact_cleared.connect(lambda: events.append('cleared'))
def click(text):
    b = [w for w in gui.findChildren(QPushButton)+gui.findChildren(QToolButton) if w.text().replace('…', '') == text and w.isVisible()]
    assert b, (text, [w.text() for w in gui.findChildren(QPushButton) if w.isVisible()])
    QTest.mouseClick(b[0], Qt.LeftButton); app.processEvents()
page = lambda: gui.inverse_workspace_tabs.tabText(gui.inverse_workspace_tabs.currentIndex())
gui.layers = [LayerConfig(.10, False, '', '', 0., material_source='constant', constant_eps_real=4., constant_eps_imag=-1.2, inv_t_min_in=.05, inv_t_max_in=.25, inv_t_accuracy_in=.005)]
gui._refresh_layers()
click('Impedance'); gui.f_start_var.set('6'); gui.f_stop_var.set('10'); gui.f_step_var.set('0.25')
click('Compute'); finish(); print('after Compute:', page())
click('Inverse Design')
gui.inv_uncertainty_var.set(False); gui.inv_target_start_var.set('6'); gui.inv_target_stop_var.set('10'); gui.inv_target_step_var.set('0.25')
gui.inv_angle_start_var.set('0'); gui.inv_angle_stop_var.set('0')
gui._run_inverse_design(); finish(); print('Inverse:', page(), len(gui.inverse_candidates), 'candidates; #1', gui.inverse_candidates[0].thickness_in, '#2', gui.inverse_candidates[1].thickness_in, msgs)
gui.inv_results_list.setCurrentRow(0); click(gui.inv_apply_btn.text().replace('…', '')); print('applied:', gui.status_var.get(), msgs, 'layer now', gui.layers[0].thickness_in)
click('Impedance'); print('back on Impedance: page =', page(), '| layer box visible:', gui.layers_group.isVisible(), '| status:', gui.status_var.get())
gui.grab().save(str(folder.parent/'flow_impedance.png'))
with patch.object(ui.filedialog, 'asksaveasfilename', return_value=str(folder/'coating.csv')):
    click('Export IBC CSV'); finish()
print('export:', gui.status_var.get(), msgs, events)
tab = _load_impedance_csv(str(folder/'coating.csv'))
db = lambda z: 20*np.log10(abs((z-ETA)/(z+ETA)))
for f in (6., 8., 10.):
    g = lambda t: 20*np.log10(abs(reflection(f, 0, [('bulk', 4-1.2j, 1+0j, t*.0254)])[0]))
    print(f'  {f:4.1f} GHz: file {db(tab.sample(f)):7.2f} dB; design in the layer list ({gui.layers[0].thickness_in:g} in) {g(gui.layers[0].thickness_in):7.2f} dB; first stack (0.1 in) {g(.10):7.2f} dB')
click('Inverse Design'); print('Inverse page', page())
gui.inv_results_list.setCurrentRow(1); click(gui.inv_apply_btn.text().replace('…', '')); print('apply #2:', gui.status_var.get(), msgs, 'layer now', gui.layers[0].thickness_in)
# after Apply: Save selected stack and Verify candidates
msgs.clear(); from PySide6.QtWidgets import QMessageBox, QFileDialog
shown = []; QMessageBox.warning = staticmethod(lambda *a, **k: shown.append(a[1:])); QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (str(folder/'cand.json'), ''))
gui._save_inverse_candidate(); print('Save selected stack:', shown, (folder/'cand.json').exists())
import importlib; robust_ui = importlib.import_module('ibc.robust_ui'); robust_ui.messagebox.showerror = lambda *a, **k: msgs.append(a)
gui._open_inverse_verification(); gui._inverse_verification_dialog.run(); finish(); print('Verify candidates:', msgs)
gui.layers[0].thickness_in = .10; gui._refresh_layers(); msgs.clear(); gui.inv_results_list.setCurrentRow(1); gui._apply_inverse_candidate(); print('with the old thickness typed back in, apply #2:', gui.layers[0].thickness_in, msgs)
