"""Exercise a fresh application window in offscreen Qt with real solves and real files."""
from pathlib import Path
import sys,time,json,resource,tempfile,hashlib
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R12'))
from study import fixtures,AZ,EL,FREQ,np
from GRIM_Backend.tests.test_po_solver import enter_samples,QApplication,QSettings,QFileDialog
from GRIM_Backend.ui.app import GrimCutWindow
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMessageBox

def wait(check):
    end=time.monotonic()+1800
    while True:
        app.processEvents()
        if check():return
        if time.monotonic()>end:raise TimeoutError('Qt did not settle')
        time.sleep(.01)

def run(folder):
    pairs=list(fixtures(folder))
    start=time.perf_counter()
    stamp=lambda:round(time.perf_counter()-start,4)
    win=GrimCutWindow(settings=QSettings(str(folder/'fresh.ini'),QSettings.IniFormat))
    win.show()
    app.processEvents()
    tab=win.po_solver
    win.main_tabs.setCurrentWidget(tab)
    page=tab.workspace
    report=dict(startup=stamp(),entries=[],states=[],warnings=[])
    def dialogs():
        w=app.activeModalWidget()
        if isinstance(w,QMessageBox):
            report['warnings'].append(w.text().replace(str(folder),'<scratch>'))
            w.reject()
    timer=QTimer()
    timer.timeout.connect(dialogs)
    timer.start(100)
    runs=page.runs
    page.units.setCurrentIndex(page.units.findData('meters'))
    for key,txt in zip(page.axes.values(),[','.join(map(str,FREQ)),'0:359:1','0:30:10']):
        enter_samples(key,txt)
    for i,(mesh,coat) in enumerate(pairs):
        if not i%2:
            page.mesh.set_path(str(mesh))
            page.mesh.editing_finished.emit()
            wait(lambda:not page._look.isActive())
        choice=page.materials.choice('')
        choice.setCurrentIndex(choice.findText('Material file…'))
        with patch.object(QFileDialog,'getOpenFileName',return_value=(str(coat),'')):
            choice.activated.emit(choice.currentIndex())
        wait(lambda:not page._look.isActive())
        report['entries'].append([stamp(),mesh.name,coat.name,Path(page.output.path()).name])
        page.solve_button.click()
        wait(lambda:len(runs.runs)>i or page.error.isVisible())
        states=[r.state for r in runs.runs]
        report.setdefault('accepted',[]).append(stamp())
        print('queue',report['accepted'][-1],states,page.error.text(),flush=True)
        report['states'].append(states)
        assert len(runs.runs)==i+1
    wait(lambda:not page.job_is_running())
    report['solved']=stamp()
    report['results']=[]
    for (mesh,coat),r in zip(pairs,runs.runs):
        assert r.state=='Done',(r.state,r.said)
        assert Path(r.settings['coating'])==coat and Path(r.settings['mesh'])==mesh
        with np.load(r.path) as z:
            x=z['rcs_complex']
            assert x.shape==(360,4,50,3) and np.isfinite(x).all()
            for key,values in [('azimuths',AZ),('elevations',EL),('frequencies',FREQ)]:
                np.testing.assert_allclose(z[key],values,atol=1e-11,rtol=0)
            report['results'].append([Path(r.path).name,list(x.shape),hashlib.sha256(x.tobytes()).hexdigest()])
    report['checked_on_completion']=[r.name for r in runs.plotted()]
    for r in runs.runs:runs.set_plotted(r)
    app.processEvents()
    report['after_six']=[r.name for r in runs.plotted()]
    page.plot.along.setCurrentIndex(page.plot.along.findData('azimuths'))
    page.plot.at['frequencies'][1].setCurrentIndex(9)
    page.plot.at['elevations'][1].setCurrentIndex(2)
    page.plot.polarization.setCurrentIndex(page.plot.polarization.findText('VV and HH'))
    wanted=page.plot.curves()[0]
    page.plotting_button.click()
    wait(lambda:not win._background_job_active() and not win._po_handover._timer.isActive())
    lines=[line for axes in win.plot_figure.axes for line in axes.lines if len(line.get_xdata())==360]
    report['plot_rows']=win.table.rowCount()
    report['plot_lines']=len(lines)
    report['curve_matches']=[[r.name,pol,any(np.array_equal(line.get_xdata(),xs) and
               np.allclose(line.get_ydata(),ys,atol=1e-8,rtol=0) for line in lines)] for r,pol,xs,ys in wanted]
    report['plotted']=stamp()
    win.main_tabs.setCurrentWidget(tab)
    runs.table.selectRow(5)
    page.assembly_button.click()
    panel=win.feature_assembly_panel
    wait(lambda:not panel.job_is_running() and not panel._geometry_preview_timer.isActive())
    report['assembly']=[Path(ctrl.path()).name for ctrl in (panel.base_picker,panel.surface_picker,panel.output_picker)]
    report['end']=stamp()
    report['peak_MiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    timer.stop()
    win.close()
    print(report,flush=True)
    (HERE/'observations.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    app=QApplication.instance() or QApplication([])
    with tempfile.TemporaryDirectory() as d:run(Path(sys.argv[1]) if len(sys.argv)>1 else Path(d))
