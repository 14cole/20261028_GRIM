"""An older table without a frequency unit: the user says MHz. Then Clear in the Python tab, and one more operation."""
from win import *
out = Path('out_py3').resolve(); out.mkdir(parents=True, exist_ok=True)
body = lambda: W.python_recorder.script.split('raise\n')[-1]
C = 299792458.
f = np.arange(400, 501, 10.)              # MHz; a point 3 m behind the origin
rows = ['azimuth,elevation,frequency,polarization,magnitude_linear,phase_deg']
for a in range(-5, 6):
    for g in f: rows.append(f'{a},0,{g:g},VV,1,{np.degrees(-4*np.pi*g*1e6/C*3) % 360:.9f}')
(out/'legacy.csv').write_text('\n'.join(rows)+'\n')
from PySide6.QtWidgets import QDialog
def unit(d):
    for name in dir(d):
        w = getattr(d, name, None)
        if hasattr(w, 'findText') and w.findText('MHz') >= 0: w.setCurrentIndex(w.findText('MHz')); print('asked:', d.windowTitle(), '-> MHz')
        elif hasattr(w, 'findData') and w.findData('MHz') >= 0: w.setCurrentIndex(w.findData('MHz'))
    return QDialog.Accepted
p.on_dialog['FrequencyUnitDialog'] = unit
load(out/'legacy.csv'); wait(); print(names(), ds(0).units.get('frequency'), ds(0).frequencies[[0, -1]])
print('--- first script'); print(body())
W._python_clean_script = W.python_recorder.script     # as after Copy or Save As: Clear asks nothing
W.btn_python_clear.click(); p.pump()
pick(0)
from GRIM_Backend.ui import dataset_actions as da
def gate(d):
    return QDialog.Accepted
p.inputs.append(2.); W.btn_offset.click(); p.pump(lambda: W.table.rowCount() > 1, what='offset'); wait()
W.table.selectRow(1); p.pump(); p.files.append(str(out/'window.grim')); W.btn_dataset_save.click(); p.pump(lambda: (out/'window.grim').exists(), what='save'); wait()
print('--- after Clear and Offset'); print(body())
(out/'recorded.py').write_text(W.python_recorder.script.replace('window.grim', 'script.grim'))
done()
