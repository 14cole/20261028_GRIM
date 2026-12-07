"""The Solver tab publishes curves and frequency counts at accepted result boundaries."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PySide6.QtCore import QEventLoop, QPoint, QThread, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from ghost_backend.execution import options
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.io.grim import compute_dbke_from_linear, load_grim_npz
from ghost_backend.ui.solver import SolverTab, _SolveWorker


FIXTURE = (Path(__file__).resolve().parents[1] / "ghost_backend/geometry/geometries"
           / "material_examples/type3_bulk_dielectric.geo")


def result_for(*frequencies):
    channels = {
        pol: [
            dict(frequency_ghz=f, theta_inc_deg=a, theta_scat_deg=a, rcs_linear=value)
            for f in frequencies for a in (30., -30.)
        ]
        for pol, value in (("VV", 3.), ("HH", 7.))
    }
    return dict(samples=channels["VV"], co_solved_samples=channels,
                metadata={"quality_gate": {"passed": True}})


class SolverTabSweepTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tab = SolverTab()
        self.tab.resize(1100, 700)
        self.tab.show()
        self.tab.chk_export_after_solve.setChecked(False)
        self.tab.edit_geo_path.setText(str(FIXTURE))

    def tearDown(self):
        self.wait_for_thread()
        self.tab.close()
        self.tab.deleteLater()
        self.app.processEvents()

    def wait_for_thread(self):
        thread = self.tab._solve_thread
        if thread is not None:
            thread.quit()
            self.assertTrue(thread.wait(5000))
        self.app.processEvents()

    def start(self, *frequencies):
        self.tab.cmb_freq_mode.setCurrentIndex(0)
        self.tab.edit_freq_list.setText(", ".join(map(str, frequencies)))
        # Keep the real Run button, worker signals and GUI connections. Deliver
        # deterministic records so this test can inspect each intermediate state.
        with patch.object(_SolveWorker, "run", lambda self: None):
            self.tab.btn_run.click()
        self.assertTrue(self.tab.job_is_running())
        return self.tab._solve_worker

    def assert_count(self, done, total):
        self.assertTrue(self.tab.lbl_frequency_count.isVisibleTo(self.tab))
        self.assertRegex(self.tab.lbl_frequency_count.text(), rf"\b{done}\s*/\s*{total}\b")

    def test_desktop_cpu_reserve_covers_preflight_and_serial_solve(self):
        for kind, scattering in [('2d', 'monostatic'), ('2d', 'bistatic'), ('bor', 'monostatic')]:
            for quota in (1, 4):
                with self.subTest(kind=kind, scattering=scattering, quota=quota), \
                        patch.object(options, '_usable_logical_cpus', return_value=8), \
                        patch.object(options, '_quota_cpu_budget', side_effect=lambda n: min(n, quota)):
                    worker = _SolveWorker({}, '', '', [1.], [0.], 'meters', {},
                                          solver_kind=kind, scattering_mode=scattering)
                    grants = []
                    def solve(**arguments):
                        grants.append(options.allocated_cpu_budget())
                        return {'metadata': {}}
                    def preflight_and_solve():
                        grants.append(options.allocated_cpu_budget())
                        run_fresh(solve, {'frequencies_ghz': [1.], 'elevations_deg': [0.]},
                                  {}, 'double', False, solver_kind=kind)
                    with patch.object(worker, '_execute_run', side_effect=preflight_and_solve):
                        worker.run()
                    self.assertEqual(grants, [max(1, quota-1)] * 2)

    def test_mesh_workflow_and_single_run_controls_stay_with_run_button(self):
        tab = self.tab
        tab.resize(1000, 650)
        options = tab.twod_options_widget
        self.assertTrue(tab.cmb_mesh_workflow.isVisibleTo(tab))
        self.assertEqual(tab.cmb_mesh_workflow.currentData(), 'automatic')
        self.assertFalse(tab.cmb_accuracy_target.isVisibleTo(tab))
        self.assertFalse(options.order.isVisibleTo(tab))
        tab.btn_tools.click()
        self.assertTrue(tab.cmb_accuracy_target.isVisibleTo(tab))
        tab.btn_tools.click()
        tab.cmb_mesh_workflow.setCurrentIndex(tab.cmb_mesh_workflow.findData('single'))
        self.assertTrue(options.order.isVisibleTo(tab))
        self.assertTrue(options.density_mode.isVisibleTo(tab))
        self.assertFalse(options.enforce_mesh_density.isVisibleTo(tab))
        self.app.processEvents()

        scroll = tab.controls_scroll.verticalScrollBar()
        self.assertGreater(scroll.maximum(), 0)
        controls = (tab.cmb_mesh_workflow, options.order, options.density_mode, tab.btn_run)
        positions = [widget.mapTo(tab, QPoint()) for widget in controls]
        scroll.setValue(scroll.maximum())
        self.assertEqual(positions, [widget.mapTo(tab, QPoint()) for widget in controls])
        self.assertTrue(all(tab.rect().contains(pos) for pos in positions))
        self.assertLess(positions[2].y(), positions[3].y())
        worker = self.start(1.)
        self.assertTrue(all(not widget.isEnabled() for widget in controls))
        worker.finished.emit(result_for(1.), str(FIXTURE))
        self.wait_for_thread()
        self.assertTrue(all(widget.isEnabled() for widget in controls))

    def test_single_mesh_density_units_and_workflow_restore(self):
        tab = self.tab
        options = tab.twod_options_widget

        def choose(combo, data):
            combo.setCurrentIndex(combo.findData(data))

        capture = tab._capture_run_setup
        choose(tab.cmb_mesh_workflow, 'single')
        self.assertEqual(options.density_mode.currentData(), 'geometry')
        self.assertFalse(options.panels_per_primitive.isVisibleTo(tab))
        self.assertFalse(options.panels_per_wavelength.isVisibleTo(tab))
        self.assertTrue(options.enforce_mesh_density.isChecked())
        self.assertNotIn('panels_per_primitive', capture())
        self.assertNotIn('panels_per_wavelength', capture())
        choose(options.order, 3)
        choose(options.density_mode, 'panels_per_wavelength')
        self.assertTrue(options.panels_per_wavelength.isVisibleTo(tab))
        options.panels_per_wavelength.setValue(10)
        request = capture()
        self.assertEqual(request['panels_per_wavelength'], 10)
        self.assertNotIn('panels_per_primitive', request)
        self.assertEqual(request['execution_options']['basis_order'], 3)
        self.assertTrue(request['execution_options']['enforce_mesh_density'])
        self.assertFalse(request['mesh_certification'])

        choose(options.density_mode, 'panels_per_primitive')
        self.assertTrue(options.panels_per_primitive.isVisibleTo(tab))
        options.panels_per_primitive.setValue(4)
        tab.btn_tools.click()
        options.enforce_mesh_density.setChecked(False)
        tab.btn_tools.click()
        self.assertTrue(options.density_note.isVisibleTo(tab))
        self.assertIn('|k|L', options.density_note.text())
        request = capture()
        self.assertEqual(request['panels_per_primitive'], 4)
        self.assertNotIn('panels_per_wavelength', request)
        self.assertFalse(request['execution_options']['enforce_mesh_density'])

        for workflow in ('check', 'automatic'):
            choose(tab.cmb_mesh_workflow, workflow)
            self.assertFalse(options.density_mode.isVisibleTo(tab))
            self.assertFalse(options.density_note.isVisibleTo(tab))
            request = capture()
            self.assertNotIn('panels_per_primitive', request)
            self.assertNotIn('panels_per_wavelength', request)
            self.assertTrue(request['execution_options']['enforce_mesh_density'])
            self.assertTrue(request['mesh_certification'])
            self.assertEqual(request['execution_options']['basis_order'], 3 if workflow == 'check' else 1)

        choose(tab.cmb_mesh_workflow, 'single')
        choose(tab.cmb_scatter_mode, 'bistatic')
        self.assertFalse(options.density_mode.isVisibleTo(tab))
        self.assertNotIn('panels_per_primitive', capture())
        choose(tab.cmb_scatter_mode, 'monostatic')
        choose(tab.cmb_solver_kind, 'bor')
        self.assertFalse(options.order.isVisibleTo(tab))
        self.assertNotIn('panels_per_primitive', capture())
        choose(tab.cmb_solver_kind, '2d')
        self.assertEqual(capture()['panels_per_primitive'], 4)
        choose(options.density_mode, 'panels_per_wavelength')
        self.assertEqual(capture()['panels_per_wavelength'], 10)
        saved = options.value()
        choose(options.density_mode, 'geometry')
        self.assertNotIn('panels_per_wavelength', capture())
        self.assertFalse(capture()['execution_options']['enforce_mesh_density'])
        options.set_value(saved)
        self.assertEqual(options.value(), saved)
        options.set_value(dict(saved, panels_per_wavelength=None))
        self.assertEqual(options.density_mode.currentData(), 'geometry')

    def test_manual_mesh_warning_stays_visible_on_preview_and_final_result(self):
        from ghost_backend.runs.quality import solver_report_text
        from ghost_backend.ui.solver import _result_history

        tab = self.tab
        worker = self.start(2., 5.)
        def manual_result(frequencies, qualifications):
            result = result_for(*frequencies)
            result["metadata"].update(survey_mode=True, polynomial_degree=3, panels_per_primitive=4,
                                      execution_options={"enforce_mesh_density": False},
                                      quadrature_qualification=qualifications)
            return result
        long_panel = dict(frequency_ghz=5., maximum_panel_kl=4.1, calibrated_panel_kl_max=3., exceeded_panels=7)
        short_panel = dict(frequency_ghz=2., maximum_panel_kl=1.7, calibrated_panel_kl_max=3., exceeded_panels=0)
        worker._on_frequency_complete(5., manual_result([5.], [long_panel]))
        worker._on_frequency_complete(2., manual_result([2.], [short_panel]))
        self.assertIn("4.1 at 5 GHz", tab.lbl_result_details.text())
        combined = manual_result([2., 5.], [short_panel, long_panel])
        worker.finished.emit(combined, str(FIXTURE))
        self.wait_for_thread()
        self.assertTrue(tab.lbl_result_details.isVisibleTo(tab))
        for text in (tab.lbl_result_details.text(), solver_report_text(combined["metadata"]),
                     _result_history(combined, units="meters")):
            self.assertIn("Uncertified P3", text)
            self.assertIn("N = 4 per primitive", text)
            self.assertIn("density floor off", text)
            self.assertIn("4.1 at 5 GHz", text)
            self.assertIn("small residual", text)

    def test_near_quadrature_refusal_adds_manual_density_guidance(self):
        detail = "Polynomial near quadrature did not converge; refine the mesh. Panels 15 / 16."
        for certified, floor, error in [(False, False, detail), (True, False, detail),
                                         (False, True, detail), (False, False, "Unrelated failure")]:
            with self.subTest(certified=certified, floor=floor, error=error):
                worker = _SolveWorker({}, "", "", [1.], [0.], "meters", {},
                                      mesh_certification=certified, execution_options={"enforce_mesh_density": floor})
                errors = []
                worker.error.connect(errors.append)
                with patch.object(worker, "_run_2d", side_effect=ValueError(error)):
                    worker._execute_profiled_run()
                self.assertEqual(len(errors), 1)
                self.assertIn(error, errors[0])
                self.assertEqual("Increase N" in errors[0], not certified and not floor and error == detail)

    def test_only_completed_frequencies_appear_and_counter_survives_finish(self):
        tab = self.tab
        worker = self.start(1, 2)
        self.assert_count(0, 2)
        worker.progress.emit(100, "Finishing a comparison")
        self.assert_count(0, 2)
        self.assertEqual(len(tab.canvas.ax.lines), 0)

        worker.frequency_completed.emit(worker.run_id - 1, 1., {(1., None, "VV"): ([-30., 30.], [5., 5.])}, [])
        self.assert_count(0, 2)
        self.assertEqual(len(tab.canvas.ax.lines), 0)
        worker._on_frequency_complete(2., result_for(2.))
        self.assert_count(1, 2)
        self.assertFalse(tab.btn_export.isEnabled())
        self.assertEqual(len(tab.canvas.ax.lines), 2)
        for line in tab.canvas.ax.lines:
            np.testing.assert_array_equal(line.get_xdata(), [-30., 30.])
        preview = {line.get_label(): line.get_ydata().copy() for line in tab.canvas.ax.lines}
        worker._on_frequency_complete(2., result_for(2.))
        worker.progress.emit(0, "Starting another comparison")
        self.assert_count(1, 2)
        self.assertEqual(len(tab.canvas.ax.lines), 2)

        worker._on_frequency_complete(1., result_for(1.))
        full = result_for(1., 2.)
        worker.finished.emit(full, str(FIXTURE))
        self.wait_for_thread()
        self.assert_count(2, 2)
        self.assertEqual(tab.progress.value(), 100)
        self.assertTrue(tab.btn_export.isEnabled())
        self.assertEqual(tab.result_table_model.rowCount(), 8)
        self.assertEqual(len(tab.canvas.ax.lines), 4)
        for line in tab.canvas.ax.lines:
            if line.get_label() in preview:
                np.testing.assert_allclose(line.get_ydata(), preview.pop(line.get_label()))
        self.assertFalse(preview)

    def test_canceled_preview_is_distinct_from_an_earlier_exportable_result(self):
        tab = self.tab
        previous = result_for(9.)
        tab.last_result = previous
        tab.last_solve_context = {}
        tab._select_result_view("rcs")
        worker = self.start(1, 2)
        worker._on_frequency_complete(1., result_for(1.))
        worker.canceled.emit("Canceled by user")
        self.wait_for_thread()
        self.assert_count(1, 2)
        self.assertIs(tab.last_result, previous)
        self.assertFalse(tab.btn_export.isEnabled())
        self.assertEqual(len(tab.canvas.ax.lines), 2)
        self.assertIn("cancel", (tab.lbl_result_details.text() + tab.lbl_status.text()).lower())
        tab.cmb_result_view.setCurrentIndex(tab.cmb_result_view.findData("rcs"))
        self.assertTrue(tab.btn_export.isEnabled())
        self.assertEqual(tab.result_table_model.rowCount(), 4)
        tab.cmb_result_view.setCurrentIndex(tab.cmb_result_view.findData("preview"))
        self.assertFalse(tab.btn_export.isEnabled())
        self.assertFalse(tab.table_results.isVisibleTo(tab))

    def test_single_frequency_count_survives_a_busy_bar_without_text(self):
        tab = self.tab
        tab.progress.setTextVisible(False)
        worker = self.start(3)
        self.assertEqual(tab.progress.maximum(), 0)
        self.assert_count(0, 1)
        full = result_for(3.)
        worker._on_frequency_complete(3., full)
        self.assert_count(1, 1)
        worker.finished.emit(full, str(FIXTURE))
        self.wait_for_thread()
        self.assert_count(1, 1)

    def test_partial_result_keeps_the_actual_count(self):
        tab = self.tab
        worker = self.start(1, 2, 3)
        partial = result_for(2.)
        partial["metadata"].update(partial_result=True, run_recovery={"completed": 1, "requested": 3})
        worker._on_frequency_complete(2., partial)
        worker.finished.emit(partial, str(FIXTURE))
        self.wait_for_thread()
        self.assert_count(1, 3)
        self.assertLess(tab.progress.value(), 100)
        self.assertTrue(tab.btn_export.isEnabled())
        self.assertEqual(tab.result_table_model.rowCount(), 4)

    def test_real_worker_plots_each_saved_frequency_before_automatic_export(self):
        tab = self.tab
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        geometry = Path(temporary.name) / FIXTURE.name
        shutil.copyfile(FIXTURE, geometry)
        tab.edit_geo_path.setText(str(geometry))
        tab.cmb_units.setCurrentText("meters")
        tab.cmb_mesh_workflow.setCurrentIndex(tab.cmb_mesh_workflow.findData("single"))
        tab.cmb_freq_mode.setCurrentIndex(0)
        tab.edit_freq_list.setText("1, 1.1")
        tab.cmb_elev_mode.setCurrentIndex(0)
        tab.edit_elev_list.setText("0, 30, 75")
        output = geometry.with_name("sweep.grim")
        tab.edit_output.setText(str(output))
        tab.chk_export_after_solve.setChecked(True)

        # Observe on the GUI thread immediately after Matplotlib adds the real
        # worker's lines. Polling would miss short-lived states on fast hosts.
        updates = []
        preview = {}
        append_lines = tab._append_rcs_lines

        def observe_lines(curves, index):
            append_lines(curves, index)
            if tab.cmb_result_view.currentData() == "preview":
                updates.append((QThread.currentThread() == self.app.thread(),
                                tab.lbl_frequency_count.text(), len(tab.canvas.ax.lines),
                                tab.btn_export.isEnabled(), output.exists()))
                for line in tab.canvas.ax.lines:
                    preview.setdefault(line.get_label(), line.get_ydata().copy())

        loop = QEventLoop()
        timeout = QTimer(singleShot=True)
        timeout.timeout.connect(loop.quit)
        with patch.object(tab, "_append_rcs_lines", observe_lines), patch.object(QMessageBox, "critical") as error:
            tab.btn_run.click()
            self.assertIsNotNone(tab._solve_thread, error.call_args)
            tab._solve_thread.finished.connect(loop.quit)
            timeout.start(60000)
            loop.exec()
            if not timeout.isActive():
                tab.btn_cancel.click()
                self.fail("The numerical worker exceeded 60 seconds")
            timeout.stop()
            error.assert_not_called()

        self.assertEqual(len(updates), 2)
        for i, (on_gui, count, lines, export_enabled, exported) in enumerate(updates, 1):
            self.assertTrue(on_gui)
            self.assertRegex(count, rf"\b{i}\s*/\s*2\b")
            self.assertEqual(lines, 2 * i)
            self.assertFalse(export_enabled or exported)
        self.assert_count(2, 2)
        self.assertEqual(tab.result_table_model.rowCount(), 12)
        self.assertEqual(len(tab.canvas.ax.lines), 4)
        self.assertTrue(output.is_file(), tab.lbl_status.text())
        saved = load_grim_npz(str(output))
        plotted = {line.get_label(): line for line in tab.canvas.ax.lines}
        for fi, freq in enumerate(saved["frequencies"]):
            for pi, pol in enumerate(saved["polarizations"]):
                line = plotted.pop(f"{freq:g} GHz, {pol}")
                np.testing.assert_array_equal(line.get_xdata(), saved["azimuths"])
                power = saved["rcs_power"][:, 0, fi, pi]
                db = [compute_dbke_from_linear(value, freq) for value in power]
                np.testing.assert_allclose(line.get_ydata(), db, atol=2e-5, rtol=0)
                np.testing.assert_array_equal(preview.pop(line.get_label()), line.get_ydata())
        self.assertFalse(plotted)
        self.assertFalse(preview)


if __name__ == "__main__":
    unittest.main()
