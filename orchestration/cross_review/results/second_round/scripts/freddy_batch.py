"""IBC Batch in mm and in: every file against my own solution for the thickness in its name; comparison CSV of the batch."""
import sys, time, tempfile, csv, re
from pathlib import Path
from unittest.mock import patch
import numpy as np
import freddy_tmm as tmm
from PySide6.QtWidgets import QApplication
from ibc import ui
from ibc.compute import LayerConfig
from ghost_backend.twod.geometry import _load_impedance_csv
app = QApplication([]); gui = ui.ImpedanceGui(); gui.resize(1500, 950); gui.show(); folder = Path(tempfile.mkdtemp(dir='.')).resolve()
def finish(limit=100):
    end = time.monotonic()+limit
    while gui.job_is_running() and time.monotonic() < end: app.processEvents(); time.sleep(.003)
    app.processEvents()
msgs = []
for name in ('showerror', 'showwarning', 'showinfo'): setattr(ui.messagebox, name, lambda *a, _n=name, **k: msgs.append((_n, a)))
ui.messagebox.askyesno = lambda *a, **k: True
E = [2.2-.004j, 6-1.5j]; T = [.25, .04]
def const(t, e): return LayerConfig(t, False, '', '', 0., material_source='constant', constant_eps_real=e.real, constant_eps_imag=e.imag)
gui.layers = [const(T[0], E[0]), LayerConfig(0., False, '', '', 0., is_sheet=True, sheet_resistance=450.), const(T[1], E[1])]; gui._refresh_layers()
gui.f_start_var.set('2'); gui.f_stop_var.set('18'); gui.f_step_var.set('0.25'); eta = 376.730313668
from PySide6.QtWidgets import QComboBox
print('layer choices', [c.itemText(i) for c in gui.findChildren(QComboBox) for i in range(c.count()) if 'ayer' in c.itemText(i) and 'PEC' not in c.itemText(i)][:8], '| var', gui.ibc_batch_layer_var.get())
for unit, a, b, s in (('mm', '1', '7', '1.5'), ('in', '0.015', '0.03', '0.005')):
    out = folder/unit; out.mkdir(); gui.ibc_batch_unit_var.set(unit); gui.ibc_batch_start_var.set(a); gui.ibc_batch_stop_var.set(b); gui.ibc_batch_step_var.set(s); gui.ibc_batch_output_dir_var.set(str(out))
    gui._export_ibc_batch(); finish(); print(unit, msgs); msgs.clear()
    index = gui._selected_ibc_batch_layer_index()
    for p in sorted(out.iterdir()):
        t = float(re.search(r'(\d+(?:p\d+)?)(?:mm|in)', p.name)[1].replace('p', '.')); tin = t/25.4 if unit == 'mm' else t
        tt = list(T); tt[0 if index == 0 else 1] = tin
        tab = _load_impedance_csv(str(p)); w = 0; w2 = 0; r = np.random.default_rng(2)
        own = lambda f: complex(tmm.stack(f, 0, [('bulk', E[0], 1+0j, tt[0]*.0254), ('sheet', 450.), ('bulk', E[1], 1+0j, tt[1]*.0254)], 'te')['zin_pec'])
        g = lambda z: (z-eta)/(z+eta)
        for f in np.arange(2, 18.01, 1.): w = max(w, abs(g(tab.sample(f))-g(own(f))))
        for f in r.uniform(2, 18, 60): w2 = max(w2, abs(g(tab.sample(f))-g(own(f))))
        print(f'  {p.name}: layer {index+1} = {tin:.5f} in, rows {len(tab.freqs_ghz)}, |dGamma| at rows {w:.1e}, between rows {w2:.4f}')
panel = gui.analysis_panels['IBC Batch']
with patch('ibc.sweep_results.QFileDialog.getSaveFileName', return_value=(str(folder/'cmp.csv'), '')): panel.export_comparison(); finish()
f = next(folder.glob('cmp*.csv'))
for x in csv.DictReader(open(f, encoding='utf-8-sig')): print(x['selection_axis'], x['selection_value'], Path(x['output_file']).name, '| stack_at_run:', x['stack_at_run'].replace('\n', ' / ')[:200])
print('Run details layers:', panel.result.layers)
