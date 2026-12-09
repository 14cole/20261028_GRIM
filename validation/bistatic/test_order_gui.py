"""GUI capture, field export and recovery for fixed-order 2D bistatic runs."""
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import numpy as np

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog
from ghost_backend.ui.solver import SolverTab
from ghost_backend.runs.setup import two_d_request
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.runs.quality import specified_mesh_lines

def choose(combo,key):
    i=combo.findData(key)
    assert i>=0,(key,i)
    combo.setCurrentIndex(i)

class FixedBistaticTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.materials=Path(next(iter(sys.modules['ghost_backend'].__path__)))/'geometry/geometries/material_examples'

    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.source=self.root/'square.geo'
        shutil.copyfile(self.materials/'type2_pec.geo',self.source)
        self.tab=SolverTab()
        self.tab.resize(1100,760)
        self.tab.show()
        self.tab.edit_geo_path.setText(str(self.source))
        self.tab.cmb_units.setCurrentText('meters')
        self.tab.cmb_freq_mode.setCurrentIndex(0)
        self.tab.edit_freq_list.setText('0.8, 0.9')
        self.tab.cmb_elev_mode.setCurrentIndex(0)
        self.tab.edit_elev_list.setText('0, 35')

    def tearDown(self):
        self.tab.close()
        self.tab.deleteLater()
        self.app.processEvents()

    def test_independent_mode_controls_and_validation(self):
        tab=self.tab
        mono=tab.twod_options_widget
        b=tab.bistatic_options_widget
        choose(tab.cmb_mesh_workflow,'single')
        choose(mono.order,3)
        choose(mono.factorization,'compressed')
        choose(mono.mesh,'local')
        choose(mono.density_mode, 'panels_per_primitive')
        mono.panels_per_primitive.setValue(11)
        mono.enforce_mesh_density.setChecked(False)
        choose(tab.cmb_scatter_mode,'bistatic')
        self.assertEqual(tab.cmb_mesh_workflow.currentData(),'check')
        self.assertFalse(mono.order.isVisibleTo(tab))
        self.assertFalse(b.order.isVisibleTo(tab))
        self.assertEqual(tab._capture_run_setup()['execution_options']['basis_order'],1)
        choose(tab.cmb_mesh_workflow,'single')
        self.assertTrue(b.order.isVisibleTo(tab))
        self.assertFalse(b.factorization.isVisibleTo(tab))
        self.assertFalse(b.mesh.isVisibleTo(tab))
        defaults=tab._capture_run_setup()
        options=defaults['execution_options']
        self.assertEqual((options['factorization'],options['mesh_strategy'],options['basis_order']),('dense','global',1))
        self.assertTrue(options['enforce_mesh_density'] and options['mesh_grading'])
        self.assertNotIn('panels_per_primitive',defaults)
        b.set_value({'basis_order':2,'panels_per_wavelength':8,'mesh_grading':False})
        specified=tab._capture_run_setup()
        self.assertEqual(specified['execution_options']['basis_order'],2)
        self.assertEqual(specified['panels_per_wavelength'],8)
        self.assertFalse(specified['execution_options']['mesh_grading'])
        for kind in ('check','single'):
            choose(tab.cmb_mesh_workflow,kind)
            setup=tab._capture_run_setup()
            if kind=='check':
                self.assertFalse(b.order.isVisibleTo(tab))
                self.assertNotIn('panels_per_wavelength',setup)
                self.assertTrue(setup['execution_options']['mesh_grading'])
                self.assertEqual(setup['execution_options']['basis_order'],1)
            else:
                self.assertEqual(setup,specified)
        choose(tab.cmb_scatter_mode,'monostatic')
        back=tab._capture_run_setup()
        self.assertEqual(back['panels_per_primitive'],11)
        self.assertEqual(back['execution_options']['factorization'],'compressed')
        self.assertEqual(back['execution_options']['basis_order'],3)
        self.assertFalse(b.order.isVisibleTo(tab))
        choose(tab.cmb_solver_kind,'bor')
        self.assertFalse(b.order.isVisibleTo(tab))
        self.assertFalse(mono.order.isVisibleTo(tab))
        self.assertNotIn('panels_per_primitive',tab._capture_run_setup())
        choose(tab.cmb_solver_kind,'2d')
        choose(tab.cmb_scatter_mode,'bistatic')
        self.assertEqual(tab._capture_run_setup(),specified)
        tab._set_solving_state(True)
        self.assertFalse(b.order.isEnabled())
        self.assertFalse(b.enforce_mesh_density.isEnabled())
        tab._set_solving_state(False)
        for controls,cert in (({'basis_order':2},True),({'basis_order':3,'factorization':'compressed'},False),({'mesh_strategy':'local'},False),({'panels_per_wavelength':3},False)):
            with self.assertRaises(ValueError):two_d_request([1],[0],'meters',cert,'standard','bistatic',[5],controls=controls)

    def test_solve_round_trip(self):
        tab=self.tab
        choose(tab.cmb_scatter_mode,'bistatic')
        choose(tab.cmb_mesh_workflow,'single')
        b=tab.bistatic_options_widget
        tab.cmb_obs_mode.setCurrentIndex(1)
        tab.edit_obs_start.setText('180')
        tab.edit_obs_stop.setText('0')
        tab.edit_obs_step.setText('45')
        src=self.source.read_bytes()
        for degree in (2,3):
            with self.subTest(degree=degree):
                choose(b.order,degree)
                choose(b.density_mode,'panels_per_wavelength' if degree==2 else 'geometry')
                b.panels_per_wavelength.setValue(6)
                tab.edit_output.setText(str(self.root/f'p{degree}.grim'))
                tab.chk_export_after_solve.setChecked(True)
                loop=QEventLoop()
                timeout=QTimer(singleShot=True)
                timeout.timeout.connect(loop.quit)
                with patch.object(QMessageBox,'critical') as errors, patch.object(QMessageBox,'warning'), patch.object(QMessageBox,'information'):
                    tab.btn_run.click()
                    self.assertTrue(tab._solve_thread, errors.call_args)
                    tab._solve_thread.finished.connect(loop.quit)
                    timeout.start(180000)
                    loop.exec()
                    self.assertTrue(timeout.isActive(),tab.lbl_status.text())
                    timeout.stop()
                    errors.assert_not_called()
                result=tab.last_result
                self.assertTrue(result,tab.lbl_status.text())
                self.assertEqual(result['metadata']['polynomial_degree'],degree)
                self.assertIn(f'Uncertified P{degree}',tab.lbl_result_details.text())
                self.assertIn(f'Uncertified P{degree}',specified_mesh_lines(result['metadata'])[0])
                self.assertEqual(src,self.source.read_bytes())
                run=result['_recovery_run']
                if not hasattr(run,'directory'):run=RecoveryRun.open(Path(run))
                args=run.arguments({})
                self.assertEqual(args['observation_angles_deg'],[180,135,90,45,0])
                if degree==2:
                    self.assertEqual(result['metadata']['panels_per_wavelength'],6)
                    self.assertEqual(args['geometry_snapshot']['_2d_panels_per_wavelength'],6)
                with patch.object(QFileDialog,'getOpenFileName',return_value=(str(run.directory/'run.json'),'')), patch.object(QMessageBox,'critical') as errors, patch.object(QMessageBox,'warning') as warnings:
                    tab._recover_completed_run()
                    errors.assert_not_called()
                    warnings.assert_not_called()
                self.assertIn(f'Uncertified P{degree}', tab.lbl_result_details.text())
                self.assertEqual(len(tab.canvas.ax.lines),8)
                paths=list(self.root.glob(f'p{degree}*.grim'))
                self.assertEqual(len(paths),2)
                for path in paths:
                    with np.load(path,allow_pickle=False) as data:
                        self.assertEqual(data['rcs_complex'].shape,(5,1,2,2))
                        self.assertTrue(np.isfinite(data['rcs_complex']).all())
                        self.assertGreater(np.abs(data['rcs_complex']).max(),0.)
                        self.assertIn(f'Uncertified P{degree}',str(data['history']))

if __name__=='__main__': unittest.main(verbosity=2)
