"""F38: the comparison table beside the Tolerance envelope, before and after the bound was chosen in another view. CHECKOUT"""
import os, sys, time
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen'); T = sys.argv[1]; sys.path[:0] = [T + '/tools/FREDDY', T + '/tools/GHOST', T]
from PySide6.QtWidgets import QApplication, QWidget
from ibc.ui import ImpedanceGui; from ibc import compute as c; from ibc import sweep_results as sr
app = QApplication([]); w = ImpedanceGui(); w.show(); w.resize(1550, 1000)
def tick(s=.2):
    end = time.monotonic()+s
    while time.monotonic() < end: app.processEvents(); time.sleep(.01)
w.layers = [c.LayerConfig(.1, False, '', '', 0.0, material_source='constant', constant_eps_real=6., constant_eps_imag=-1.5, constant_mu_real=1.8, constant_mu_imag=-.8)]
w._refresh_layers(); w.f_start_var.set('8'); w.f_stop_var.set('12'); w.f_step_var.set('0.1'); w.uncertainty_var.set(True)
w.unc_t_pct_var.set('5'); w.unc_eps_pct_var.set('0'); w.unc_mu_pct_var.set('0'); tick()
start = [n for n in dir(w) if 'compute' in n.lower() or 'run' in n.lower()]; run = [n for n in start if n in ('_run_compute', '_compute', '_on_compute', '_run_impedance', '_run', '_compute_clicked')]
print(start[:60]); getattr(w, sys.argv[2])()
pages = [p for p in w.findChildren(QWidget) if hasattr(p, 'comparison_index') and hasattr(p, 'view')]
end = time.monotonic()+60
while time.monotonic() < end and not any(p.result for p in pages): tick()
page = [p for p in pages if p.result][0]; page.table_toggle.setChecked(True); page.target.setValue(-10.); page.start.setValue(8.); page.stop.setValue(12.)
def show(what):
    tick(); t = page.table; print(what, '| view:', page.view.currentText(), '| bound box:', page.bound.currentText(), 'enabled' if page.bound.isEnabled() else 'grayed out')
    print('   ', {t.horizontalHeaderItem(j).text(): t.item(0, j).text() for j in range(1, t.columnCount())})
page.view.setCurrentText('Tolerance envelope'); show('first')
page.view.setCurrentText('Frequency curves'); page.bound.setCurrentText('Upper analyzed bound'); show('then'); page.view.setCurrentText('Tolerance envelope'); show('back'); os._exit(0)
