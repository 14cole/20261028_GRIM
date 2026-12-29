"""FREDDY's questions and the layer window: pictures and what is said. freddy_question.py CHECKOUT OUT"""
import sys, time
from pathlib import Path
from win import *
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer
OUT = Path(sys.argv[2]).resolve(); OUT.mkdir(parents=True, exist_ok=True); tabs = W.main_tabs
def show(label): tabs.setCurrentIndex([tabs.tabText(i) for i in range(tabs.count())].index(label)); p.pump()
show('FREDDY'); w = W.freddy_integration; gui = w.workspace; ui = sys.modules[type(gui).__module__]
def layer(t): return ui.LayerConfig(t, False, '', '', 0., material_source='constant', constant_eps_real=4., constant_eps_imag=-1.2)
def finish(): p.pump(lambda: not gui.job_is_running(), 60, 'FREDDY')
gui.layers = [layer(.1)]; gui._refresh_layers(); gui._select_mode(gui._mode_labels.index('Impedance')); gui.f_start_var.set('6'); gui.f_stop_var.set('10'); gui.f_step_var.set('0.25')
gui._compute_impedance(); finish(); asked = []; sent = []; w.attach_to_ghost_requested.connect(lambda k, q: sent.append((k, Path(q).name)))
def question(parent, title, text, buttons, default): asked.append((title, text, default)); return QMessageBox.No
ui.filedialog.asksaveasfilename = lambda **k: str(OUT / 'coating.csv'); gui._export_run_csv('Impedance'); finish(); real = QMessageBox.question; QMessageBox.question = question
def press(what): asked.clear(); sent.clear(); w._request_attach_to_ghost(); p.pump(); print(f'{what}: asked {asked} sent {sent}', flush=True)
press('unchanged')
(OUT / 'coating.csv').write_text((OUT / 'coating.csv').read_text() + '\n'); press('file changed by another program')
gui.layers[0].thickness_in = .215; gui._refresh_layers(); press('and the layer too')
gui._export_run_csv('Impedance'); finish(); press('exported again without Compute')
gui._compute_impedance(); finish(); gui._export_run_csv('Impedance'); finish(); press('Compute, then exported')
QMessageBox.question = real
def shoot():
    box = QApplication.activeModalWidget()
    if box is None: return QTimer.singleShot(200, shoot)
    box.grab().save(str(OUT / 'question.png')); print('the box:', box.windowTitle(), '|', box.text(), '| default', box.defaultButton().text()); box.button(QMessageBox.No).click()
(OUT / 'coating.csv').write_text((OUT / 'coating.csv').read_text() + '\n'); gui.layers[0].thickness_in = .3; gui._refresh_layers(); QTimer.singleShot(500, shoot); sent.clear(); w._request_attach_to_ghost(); print('sent after No:', sent)
done()
