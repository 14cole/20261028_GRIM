"""table_beside_envelope.py CHECKOUT [PICTURE.png]: the comparison table beside "Tolerance envelope" on FREDDY's Impedance and Off Angle result pages, whatever bound was chosen in another view before, against the highest curve that is plotted. Also whether the longer column title is cut off, and what "Export comparison CSV" writes."""
import csv, os, sys, tempfile, time
sys.dont_write_bytecode = True; T = sys.argv[1]; sys.path[:0] = [T+'/tools/FREDDY', T+'/tools/GHOST', T]
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from ibc import compute as c
from ibc.ui import ImpedanceGui
for kind in ('information', 'warning', 'critical', 'question'): setattr(QMessageBox, kind, staticmethod(lambda *a, k=kind, **o: print('   message:', k, *[str(x)[:200] for x in a[1:3]], flush=True)))
app = QApplication([]); w = ImpedanceGui(); w.show(); w.resize(1500, 950); wrong = 0
def tick(s=.2):
    end = time.monotonic()+s
    while time.monotonic() < end: app.processEvents(); time.sleep(.01)
w.layers = [c.LayerConfig(.1, False, '', '', 0.0, material_source='constant', constant_eps_real=6., constant_eps_imag=-1.5, constant_mu_real=1.8, constant_mu_imag=-.8)]
w._refresh_layers(); tick()
for prefix in ('', 'angle_'):
    for name, value in dict(f_start_var='8', f_stop_var='12', f_step_var='0.25', unc_t_pct_var='5', unc_eps_pct_var='0', unc_mu_pct_var='0', start_var='0', stop_var='40', step_var='20').items():
        if hasattr(w, prefix+name): getattr(w, prefix+name).set(value)
    getattr(w, prefix+'uncertainty_var').set(True)
for name, start in (('Impedance', w._compute_impedance), ('Off Angle', w._compute_off_angle)):
    w._open_guide_workflow(name); tick(); page = w.analysis_panels[name]; start(); end = time.monotonic()+40
    while time.monotonic() < end and not page.result: tick()
    if not page.result: print(name, 'no result'); wrong += 1; continue
    page.table_toggle.setChecked(True); page.target.setValue(-10.); page.start.setValue(8.); page.stop.setValue(12.)
    for bound in range(page.bound.count()):
        page.view.setCurrentText('Frequency curves'); page.bound.setCurrentIndex(bound); tick(); page.view.setCurrentText('Tolerance envelope'); tick()
        t = page.table; title = t.horizontalHeaderItem(4).text(); told = [t.item(row, 4).text() for row in range(t.rowCount())]
        worst = max(max(line.get_ydata()) for axis in page.figure.axes for line in axis.lines if len(line.get_ydata()) > 5)
        folder = tempfile.mkdtemp(); QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (os.path.join(folder, 'table.csv'), '')); page.export_comparison(); end = time.monotonic()+10
        while time.monotonic() < end and not os.listdir(folder): tick(.05)
        tick(); rows = [row for path in sorted(os.listdir(folder)) if path != 'table_TM.csv' for row in csv.DictReader(open(os.path.join(folder, path), encoding='utf-8-sig'))]  # TE is what the page shows
        head = t.horizontalHeader(); cut = head.sectionSizeHint(4) > head.sectionSize(4); right = any(abs(float(x)-worst) < .006 for x in told)
        right = right and len(rows) == t.rowCount() and all(abs(float(row['worst_reflection_db'])-float(x)) < 2e-3 for row, x in zip(rows, told)); wrong += not right; print(f'{name:10s} {page.bound.itemText(bound):24s} -> {title!r} {told}, highest curve {worst:.3f} dB, box {"shown" if page.bound.isVisible() else "hidden"}{", TITLE CUT OFF" if cut else ""}{"" if right else "   WRONG"}; file: {[(row["bound"], row["worst_reflection_db"][:7]) for row in rows]}', flush=True)
    if len(sys.argv) > 2: tick(.5); w.grab().save(sys.argv[2].replace('.png', f'_{name[:3]}.png'))
print(wrong, 'wrong')
os._exit(0)
