from compare import *
import os,sys,tempfile,logging
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication,QMessageBox
from unittest.mock import patch
from GRIM_Backend.ui.app import GrimCutWindow
app=QApplication.instance() or QApplication([])
Path('home').mkdir(exist_ok=True)
Path('scratch').mkdir(exist_ok=True)
d=Path(tempfile.mkdtemp(dir='scratch')).resolve()
def show(*args,**kw):
    print('dialog',str(args[2]).replace(str(Path.cwd()),'.')[:250])
    return QMessageBox.Discard
for name in ['critical','warning','information','question']:
    patch.object(QMessageBox,name,show).start()
def launch():
    w=GrimCutWindow(settings=QSettings("home/grim.ini", QSettings.IniFormat))
    assert w.ghost_integration.ensure_loaded()
    g=w.ghost_integration.workspace
    g.setCurrentWidget(g.solver_tab)
    return w,g.geometry_tab,g.solver_tab
def until(test):
    deadline=time.monotonic()+50
    while not test() and time.monotonic()<deadline:
        app.processEvents()
        time.sleep(.01)
    assert test()
def status(phase):
    app.processEvents()
    print(phase,tab.geometry_name.text(),tab.cmb_units.currentText(),page.geometry_units(),
          tab.btn_export.isEnabled(),tab._last_result_stale,(tab.last_solve_context or {}).get('uses_geometry_tab'),
          tab.lbl_status.text().replace(str(Path.cwd()),'.')[:140])
def solve():
    tab.btn_run.click()
    until(lambda: not tab.job_is_running() and tab.progress_box.isHidden())
    status('solved')
def edit():
    item=page.table.item(0,2)
    print('editing',item.text())
    item.setText('32')
    status('edit')
w,page,tab=launch()
for name in ['box','random7']:
    (d/(name+'.geo')).write_text(geo(models[name]))
def load(name):
    page.open_file(str(d/(name+'.geo')))
    status('opened')
load('box')
tab.cmb_units.setCurrentText('meters')
tab.cmb_mesh_workflow.setCurrentIndex(tab.cmb_mesh_workflow.findData('single'))
tab.cmb_freq_mode.setCurrentIndex(0)
tab.edit_freq_list.setText('1.0')
tab.edit_elev_step.setText('90')
tab.chk_export_after_solve.setChecked(False)
solve()
def grab(label):
    z=np.array([field(tab.last_result,p) for p in ('VV','HH')])
    print(label, z)
    save('window'+''.join(sys.argv[1:])+label,dict(samples=[dict(t) for t in tab.last_result['samples']]))
    return z
old=grab('before')
if 'control' not in sys.argv:
    load('random7')
if 'saveas' in sys.argv:
    from PySide6.QtWidgets import QFileDialog
    with patch.object(QFileDialog,'getSaveFileName',lambda *_:(str(d/'box.geo'),'Geometry Files (*.geo)')):
        assert page.save_geo()
    status('replaced via Save')
else:
    (d/'box.geo').write_text(geo(models['random7']))
    load('box')
    edit()
tab.chk_export_after_solve.setChecked(True)
tab.edit_output.setText(str(d/'from_ui.grim'))
tab.btn_export.click()
status('export')
tab.chk_export_after_solve.setChecked(False)
for path in d.glob('*.grim'):
    with np.load(path,allow_pickle=False) as a:
        print(path.name,a['rcs_complex'].ravel()[:4],str(a['source_path']).replace(str(d),'.') if 'source_path' in a else '')
solve()
new=grab('after')
print('peak local',abs(old-new).max()/abs(new).max(),(abs(old-new)/abs(new)).max())
tab.cmb_units.setCurrentText('inches')
status('changed units')
page.table.item(0,2).setText('16')
status('second edit')
tab._remember()
w2,p2,t2=launch()
print('reopen',t2.cmb_units.currentText(),p2.geometry_units(),t2.edit_freq_list.text(),t2.cmb_mesh_workflow.currentData())

if 'extra' in sys.argv:
    from roundbody import meridian
    (d/'half.geo').write_text(geo([pec(meridian('cone'))]))
    load('half')
    tab.cmb_units.setCurrentText('meters')
    print('half outline',tab.lbl_run_dimensions.text())
    solve()
    load('box')
    tab.edit_freq_list.setText(' '.join(f'{1+i/100:.2f}' for i in range(40)))
    tab.btn_run.click()
    until(lambda:tab._completed_frequency_count>0 or not tab.job_is_running())
    tab.btn_cancel.click()
    until(lambda:not tab.job_is_running() and tab.progress_box.isHidden())
    status('canceled')
