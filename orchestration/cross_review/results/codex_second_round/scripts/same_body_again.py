"""The PO Solver's result sent to Assembly twice: what the second time changes. CHECKOUT ROCKET_GRIM"""
import sys, os, shutil, tempfile, time
sys.dont_write_bytecode = True
T, rocket = sys.argv[1:3]; sys.path[:0] = [T, T+'/tools/GHOST']
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QMessageBox
app = QApplication.instance() or QApplication([])
folder = Path(tempfile.mkdtemp()); os.environ['GRIM_ASSEMBLY_DRAFT_DIR'] = str(folder/'drafts')
asked = []
QMessageBox.question = staticmethod(lambda *a, **k: (asked.append(a[2]), QMessageBox.StandardButton.Yes)[1])
from GRIM_Backend.ui.app import GrimCutWindow
W = GrimCutWindow(settings=QSettings(str(folder/'s.ini'), QSettings.Format.IniFormat)); W.show()
def pump(s=.6):
    end = time.monotonic()+s
    while time.monotonic() < end: app.processEvents(); time.sleep(.005)
names = []
for sub in ('one', 'two'):
    (folder/sub).mkdir(); names.append(folder/sub/'rocket.grim'); shutil.copy(rocket, names[-1])
def send(path): W._use_po_result(dict(response=str(path), mesh='', units='inches', flip_normals=False)); pump()
send(names[0]); p = W.feature_assembly_panel
def told(what): print(f'{what}: turn {p.body_turn.text()!r}, looks', [c.text() for c in p.study_fields.values()], 'output', Path(p.output_picker.path()).relative_to(folder).as_posix(), '| asked:', asked[-1:] or 'nothing'); asked.clear()
told('sent once')
p.body_turn.setText('12'); p.body_turn.editingFinished.emit()
f = p.study_fields['study_azimuths_deg']; f.setText('0, 10, 20'); f.editingFinished.emit(); pump(.3); told('entered by hand')
W.main_tabs.setCurrentIndex(0); pump(.2); send(names[0]); told('the same untouched file sent again')
send(names[1]); told('another file of the same name')
sys.stdout.flush(); os._exit(0)
