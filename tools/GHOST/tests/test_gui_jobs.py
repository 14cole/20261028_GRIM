"""Check that the window's thread deletes the GHOST tabs' job objects.

A job object deleted in its own thread can freeze the window for good: Qt holds
a connection lock while PySide waits for Python's lock, which the window may
hold while it waits for the same connection lock.

    python -m unittest tests.test_gui_jobs      # from the GHOST folder
"""
import math
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import weakref

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path[:0] = [str(Path(__file__).resolve().parents[n]) for n in (1, 3)]       # ghost_backend and GRIM_Backend

try:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication, QMessageBox
    from ghost_backend.ui import line_expansion, solver
except ImportError as error:
    raise unittest.SkipTest(f"The desktop interface is not installed: {error}")


class JobObjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        corners = [(0.05 * math.cos(-math.pi * k / 6), 0.05 * math.sin(-math.pi * k / 6)) for k in range(13)]
        edges = "\n".join("{} {} {} {}".format(*a, *b) for a, b in zip(corners, corners[1:]))
        cls.rod = cls.folder / "rod.geo"
        cls.rod.write_text(f"Title: rod\nSegment: skin 2\nproperties: 2 0 0 0 0\n{edges}\nIBCS_Resistances:\nDielectrics:\n")

    def setUp(self):
        self.started, self.may_run = threading.Event(), threading.Event()
        self.fail_job, self.ran_in, self.messages = False, [], []
        self.addCleanup(self.may_run.set)
        for kind in ("critical", "warning", "information"):
            box = patch.object(QMessageBox, kind, lambda parent, title, text, *_: self.messages.append(text))
            box.start()
            self.addCleanup(box.stop)

    def held(self, owner, name):
        """Hold the real work until the test is watching, and let it fail on request."""
        work = getattr(owner, name)

        def job(*args, **options):
            self.ran_in.append(threading.get_ident())
            self.started.set()
            self.may_run.wait(30.0)
            if self.fail_job:
                raise ValueError("The job failed.")
            return work(*args, **options)
        held = patch.object(owner, name, job)
        held.start()
        self.addCleanup(held.stop)

    def solver_tab(self):
        tab = solver.SolverTab()
        self.addCleanup(tab.deleteLater)
        tab.edit_geo_path.setText(str(self.rod))
        tab.cmb_units.setCurrentText("meters")
        tab.cmb_freq_mode.setCurrentIndex(0)
        tab.edit_freq_list.setText("0.5")
        tab.cmb_elev_mode.setCurrentIndex(0)
        tab.edit_elev_list.setText("0 45")
        tab.chk_export_after_solve.setChecked(False)
        return tab

    def check(self, tab, job, start, cancel=None):
        """Run one job. ``job`` names the tab's attribute that holds its object."""
        deleted_in = []
        start()
        self.assertTrue(tab.job_is_running(), self.messages)
        worker = weakref.ref(getattr(tab, job))
        worker().destroyed.connect(
            lambda *_: deleted_in.append(threading.get_ident()), Qt.ConnectionType.DirectConnection)
        self.assertTrue(self.started.wait(30.0), "the job did not start")
        if cancel is not None:
            cancel()
        self.may_run.set()
        deadline = time.monotonic() + 60.0
        while (tab.job_is_running() or not deleted_in) and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.001)
        self.assertFalse(tab.job_is_running(), "the job did not end")
        self.assertNotIn(threading.get_ident(), self.ran_in, "the job must run in the background")
        self.assertEqual(deleted_in, [threading.get_ident()], "the window's thread must delete the job object")
        self.assertIsNone(worker(), "the job object must not outlive its job")
        self.assertIsNone(getattr(tab, job))

    # -- the solver tab ------------------------------------------------------
    def test_solve(self):
        self.held(solver._SolveWorker, "_execute_profiled_run")
        tab = self.solver_tab()
        self.check(tab, "_solve_worker", tab.btn_run.click)
        self.assertIsNotNone(tab.last_result, tab.lbl_status.text())
        self.assertTrue(tab.btn_run.isEnabled())

    def test_failed_solve(self):
        self.held(solver._SolveWorker, "_execute_profiled_run")
        self.fail_job, tab = True, self.solver_tab()
        self.check(tab, "_solve_worker", tab.btn_run.click)
        self.assertIn("The job failed.", tab.lbl_status.text())

    def test_canceled_solve(self):
        self.held(solver._SolveWorker, "_execute_profiled_run")
        tab = self.solver_tab()
        self.check(tab, "_solve_worker", tab.btn_run.click, tab.btn_cancel.click)
        self.assertIn("anceled", tab.lbl_status.text())
        self.assertIsNone(tab.last_result)

    def test_boundary_densities(self):
        self.held(solver, "compute_boundary_densities")
        tab = self.solver_tab()
        self.check(tab, "_density_worker", tab.btn_currents.click)
        self.assertIn("Boundary densities plotted", tab.lbl_status.text())

    def test_failed_boundary_densities(self):
        self.held(solver, "compute_boundary_densities")
        self.fail_job, tab = True, self.solver_tab()
        self.check(tab, "_density_worker", tab.btn_currents.click)
        self.assertIn("The job failed.", tab.lbl_status.text())

    def test_canceled_boundary_densities(self):
        self.held(solver, "compute_boundary_densities")
        tab = self.solver_tab()
        self.check(tab, "_density_worker", tab.btn_currents.click, tab.btn_cancel.click)
        self.assertIn("canceled", tab.lbl_status.text())

    # -- the line expansion tab ----------------------------------------------
    def expansion_tab(self):
        tab = line_expansion.LineExpansionTab()
        self.addCleanup(tab.deleteLater)
        section = {"geometry": str(self.rod), "root": (0.0, 0.0, 0.0), "tip": (0.0, 1.0, 0.0), "normal": (0.0, 0.0, 1.0)}
        tab.sections = lambda: [section]
        tab.output_edit.setText(str(self.folder / "wing.grim"))
        tab.geometry_units.setCurrentIndex(tab.geometry_units.findData("meters"))
        tab.coordinate_units.setCurrentIndex(tab.coordinate_units.findData("meters"))
        for name, samples in (("frequencies_ghz", "0.5"), ("azimuths_deg", "0:20:10"), ("elevations_deg", "0")):
            tab.grid_fields[name].setText(samples)
        return tab

    def test_line_expansion(self):
        self.held(line_expansion, "expand_wing_sections")
        tab = self.expansion_tab()
        self.check(tab, "_worker", tab.run_button.click)
        self.assertIn("Saved", tab.status_label.text())
        self.assertTrue(tab.run_button.isEnabled())

    def test_failed_line_expansion(self):
        self.held(line_expansion, "expand_wing_sections")
        self.fail_job, tab = True, self.expansion_tab()
        self.check(tab, "_worker", tab.run_button.click)
        self.assertIn("The job failed.", tab.status_label.text())

    def test_canceled_line_expansion(self):
        self.held(line_expansion, "expand_wing_sections")
        tab = self.expansion_tab()
        self.check(tab, "_worker", tab.run_button.click, tab.cancel_button.click)
        self.assertIn("cancel", tab.status_label.text().lower())


if __name__ == "__main__":
    unittest.main()
