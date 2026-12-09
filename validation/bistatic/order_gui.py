"""Exercise offscreen GUI solves, exports and independent order choices."""
from pathlib import Path
import json
from shutil import copyfile
import sys
from unittest.mock import patch
import numpy as np
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from gui import choose
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.io.grim import load_grim_npz
from ghost_backend.ui.solver import SolverTab


def main():
    root,output = [Path(x).resolve() for x in sys.argv[1:3]]
    output.mkdir(parents=True, exist_ok=True)
    src = root/'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type2_pec.geo'
    fixture = output/'square.geo'
    copyfile(src, fixture)
    app = QApplication.instance() or QApplication([])
    tab = SolverTab()
    tab.resize(1250,850)
    tab.show()
    tab.edit_geo_path.setText(str(fixture))
    mono = tab.twod_options_widget
    choose(tab.cmb_mesh_workflow, 'single')
    choose(mono.order, 3)
    choose(tab.cmb_scatter_mode,'bistatic')
    choose(tab.cmb_mesh_workflow,'single')
    bi = tab.bistatic_options_widget
    assert bi.order.isVisibleTo(tab) and not mono.order.isVisibleTo(tab)
    assert bi.order.currentData()==1
    tab.cmb_units.setCurrentText('meters')
    tab.cmb_freq_mode.setCurrentText('List')
    tab.edit_freq_list.setText('.9')
    tab.cmb_elev_mode.setCurrentText('List')
    tab.edit_elev_list.setText('37,0')
    for degree, mode in [(2,'Range'),(3,'List')]:
        choose(bi.order, degree)
        choose(bi.density_mode, 'panels_per_wavelength')
        bi.panels_per_wavelength.setValue(25)
        tab.cmb_obs_mode.setCurrentText(mode)
        if mode=='Range':
            tab.edit_obs_start.setText('45')
            tab.edit_obs_stop.setText('-15')
            tab.edit_obs_step.setText('-15')
            angles=[45.,30.,15.,0.,-15.]
        else:
            tab.edit_obs_angles.setText('100 -5 17 0')
            angles=[100.,-5.,17.,0.]
        setup = tab._capture_run_setup()
        assert setup['execution_options']['basis_order']==degree and setup['execution_options']['factorization']=='dense'
        assert setup['panels_per_wavelength']==25 and not setup['mesh_certification']
        assert setup['observation_angles_deg']==angles
        choose(tab.cmb_mesh_workflow,'check')
        assert not bi.order.isVisibleTo(tab)
        check = tab._capture_run_setup()
        assert check['mesh_certification'] and check['execution_options']['basis_order']==1
        assert 'panels_per_wavelength' not in check
        choose(tab.cmb_mesh_workflow,'single')
        choose(tab.cmb_scatter_mode,'monostatic')
        assert mono.order.isVisibleTo(tab) and not bi.order.isVisibleTo(tab)
        assert mono.order.currentData()==3 and mono.density_mode.currentData()=='geometry'
        choose(tab.cmb_solver_kind,'bor')
        assert not bi.order.isVisibleTo(tab) and not mono.order.isVisibleTo(tab)
        choose(tab.cmb_solver_kind,'2d')
        choose(tab.cmb_scatter_mode,'bistatic')
        assert tab._capture_run_setup()['execution_options']['basis_order']==degree
        assert tab._capture_run_setup()['observation_angles_deg']==angles
        stem=f'P{degree}'
        tab.chk_export_after_solve.setChecked(True)
        tab.edit_output.setText(str(output/(stem+'.grim')))
        loop=QEventLoop()
        timer=QTimer(singleShot=True)
        timer.timeout.connect(loop.quit)
        tab.last_result=None
        with patch.object(QMessageBox,'critical') as fatal, patch.object(QMessageBox,'warning') as warn:
            tab.btn_run.click()
            assert tab._solve_thread, (fatal.call_args,warn.call_args,tab.lbl_status.text())
            tab._solve_thread.finished.connect(loop.quit)
            timer.start(120000)
            loop.exec()
            assert timer.isActive(), tab.lbl_status.text()
            timer.stop()
            fatal.assert_not_called()
        assert tab.last_result is not None and len(tab.canvas.ax.lines)==4
        run=RecoveryRun.open(Path(tab.last_result['_recovery_run']))
        assert run.manifest['state'] in ('completed','exported')
        assert run.request()['arguments']['observation_angles_deg']==angles
        files=sorted(output.glob(stem+'*.grim'))
        assert len(files)==2
        for f in files:
            with load_grim_npz(str(f)) as g:
                md=json.loads(str(g['solver_metadata_json']))['metadata']
                assert md['quality_gate']['passed'] and not md['mesh_convergence_certified']
                assert md['polynomial_degree']==degree and md['execution_options']['factorization']=='dense'
                assert md['panels_per_wavelength']==25
                assert list(g['azimuths'])==sorted(angles)
                amp=g['rcs_amp_real']+1j*g['rcs_amp_imag']
                assert amp.shape==(len(angles),1,1,2) and np.isfinite(amp).all()
        print('Complete GUI solve',stem,mode,angles,'exported',len(files),'files',flush=True)
    assert src.read_bytes()==fixture.read_bytes()
    tab.close()
    app.processEvents()


if __name__=='__main__':
    main()
