"""Check what the solver tab tells about its entries: size, number of files and a wrong solver.

    python -m unittest tests.test_gui_solver_entries      # from the GHOST folder
"""
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path[:0] = [str(Path(__file__).resolve().parents[n]) for n in (1, 3)]       # ghost_backend and GRIM_Backend

try:
    from PySide6.QtWidgets import QApplication, QMessageBox
    from ghost_backend.ui.app import GhostWorkspace
    from ghost_backend.ui import solver
except ImportError as error:
    raise unittest.SkipTest(f"The desktop interface is not installed: {error}")
from ghost_backend.runs.setup import HALF_OUTLINE, body_size, looks_like_half_outline

CONE = [(0, 2), (0.5, 0), (0, 0)]                   # half outline, nose up
KITE = [(0, 1), (0.5, 0), (0, -1), (-0.5, 0), (0, 1)]


def snapshot(points):
    return dict(title="", ibcs=[], dielectrics=[], segments=[
        dict(name="skin", seg_type=2, properties=["2", "0", "0", "0", "0", "0"],
             point_pairs=[dict(x1=a[0], y1=a[1], x2=b[0], y2=b[1]) for a, b in zip(points, points[1:])])])


def geo(points):
    lines = "\n".join("{} {} {} {}".format(*a, *b) for a, b in zip(points, points[1:]))
    return f"Title: body\nSegment: skin 2\nproperties: 2 0 0 0 0\n{lines}\nIBCS_Resistances:\nDielectrics:\n"


class BodyTests(unittest.TestCase):
    def test_size_in_words(self):
        x, y = zip(*CONE)
        self.assertEqual(body_size(x, y, "inches"), "0.5 \u00d7 2 in")
        self.assertEqual(body_size(x, y, "inches", round_body=True), "\u00d8 1 \u00d7 2 in")
        self.assertEqual(body_size([0, 0.0254], [0, 0.254], "meters"), "0.0254 \u00d7 0.254 m")
        self.assertEqual(body_size([], [], "inches"), "")

    def test_half_outlines(self):
        nan = float("nan")
        for name, points, expected in (("cone", CONE, True), ("closed", KITE, False), ("plate", [(0, 0), (1, 0)], False),
                                       ("left of the axis", [(-x, y) for x, y in CONE], False),
                                       ("on the axis", [(0, 0), (0, 1)], False), ("not a number", [(0, nan), (1, 0)], False)):
            with self.subTest(name):
                self.assertIs(looks_like_half_outline(snapshot(points)), expected)
        self.assertFalse(looks_like_half_outline(dict(segments=[])))


class EntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        cls.cone = cls.folder / "cone.geo"
        cls.cone.write_text(geo(CONE))

    def setUp(self):
        self.messages = []
        for kind in ("critical", "warning", "information"):
            box = patch.object(QMessageBox, kind, lambda parent, title, text, *_: self.messages.append(text))
            box.start()
            self.addCleanup(box.stop)
        self.window = GhostWorkspace()
        self.addCleanup(self.window.deleteLater)
        self.geometry, self.tab = self.window.geometry_tab, self.window.solver_tab

    def load(self):
        with patch("ghost_backend.ui.geometry.QFileDialog.getOpenFileName", lambda *_: (str(self.cone), "")):
            self.geometry.load_geo()

    def choose(self, combo, data):
        combo.setCurrentIndex(combo.findData(data))

    def test_the_size_is_beside_the_units(self):
        self.assertEqual(self.tab.lbl_run_dimensions.text(), "")
        self.load()
        for label in (self.geometry.lbl_size, self.tab.lbl_run_dimensions):
            self.assertEqual(label.text(), "0.5 \u00d7 2 in")
        self.choose(self.tab.cmb_solver_kind, "bor")
        self.tab.cmb_units.setCurrentText("meters")
        for label in (self.geometry.lbl_size, self.tab.lbl_run_dimensions):
            self.assertEqual(label.text(), "\u00d8 1 \u00d7 2 m")

    def test_bistatic_starts_with_a_single_incident_azimuth(self):
        tab = self.tab
        tab.edit_elev_stop.setText("180")
        self.choose(tab.cmb_scatter_mode, "bistatic")
        self.assertEqual(tab._collect_elevation_values(), [0.0])
        self.assertTrue(tab.run_output_notice.isHidden())
        tab.edit_elev_list.setText("0, 45, 90, 45")
        self.assertIn("3 files", tab.run_output_notice.text())
        self.assertFalse(tab.run_output_notice.isHidden())
        tab.edit_elev_list.setText("0, 4x")
        self.assertIn("Several files", tab.run_output_notice.text())
        tab.edit_elev_list.setText("10")
        self.choose(tab.cmb_scatter_mode, "monostatic")
        self.assertEqual(tab._collect_elevation_values()[-1], 180.0)
        self.choose(tab.cmb_scatter_mode, "bistatic")
        self.assertEqual(tab._collect_elevation_values(), [10.0])

    def test_a_sweep_that_is_being_typed_leaves_no_note(self):
        self.choose(self.tab.cmb_scatter_mode, "bistatic")
        self.tab.cmb_elev_mode.setCurrentIndex(1)
        self.tab.edit_elev_step.setText("7")
        self.assertIn("53 files", self.tab.run_output_notice.text())
        self.assertFalse(getattr(self.tab, "_sweep_notes", []))

    def test_the_output_field_names_the_folder(self):
        self.load()
        self.assertIn(self.folder.name, self.tab.edit_output.placeholderText())
        for save in (False, True):
            self.tab.chk_export_after_solve.setChecked(save)
            self.assertEqual([self.tab.edit_output.isEnabled(), self.tab.btn_browse_output.isEnabled()], [save, save])

    def test_each_sweep_is_on_one_line_and_no_entry_needs_scrolling(self):
        tab = self.tab
        self.window.resize(1340, 700)
        self.window.setCurrentWidget(tab)
        self.window.show()
        self.addCleanup(self.window.close)
        self.choose(tab.cmb_scatter_mode, "bistatic")
        for kind, sweeps in (("2d", [(tab.cmb_freq_mode, tab.edit_freq_step), (tab.cmb_elev_mode, tab.edit_elev_step),
                                     (tab.cmb_obs_mode, tab.edit_obs_step)]),
                             ("bor", [(tab.cmb_elev_mode, tab.edit_elev_step), (tab.cmb_bor_elev_mode, tab.edit_bor_elev_step)])):
            self.choose(tab.cmb_solver_kind, kind)
            for mode, step in sweeps:
                mode.setCurrentIndex(1)
            for _ in range(5):
                self.app.processEvents()
            for mode, step in sweeps:
                self.assertTrue(mode.isVisible() and step.isVisible())
                middles = [box.mapTo(tab, box.rect().center()).y() for box in (mode, step)]
                self.assertLessEqual(abs(middles[0] - middles[1]), 3)
            self.assertEqual(tab.controls_scroll.verticalScrollBar().maximum(), 0, kind)
        self.assertFalse(tab.cmb_obs_mode.isVisible())

    def test_round_bodies_keep_the_defaults_that_are_not_shown(self):
        from ghost_backend.bor.options import DEFAULTS
        options = self.tab.bor_options_widget
        self.assertEqual(options.value(), DEFAULTS)
        self.choose(options.quadrature, "refine")
        self.assertEqual(options.value(), dict(DEFAULTS, quadrature_check="refine"))

    def test_the_mesh_choices(self):
        combo = self.tab.cmb_mesh_workflow
        self.assertEqual([combo.itemText(i) for i in range(combo.count())],
                         ["Automatic", "Fixed, compared with a finer mesh", "Fixed, not checked"])
        self.assertEqual(combo.currentData(), "single")
        self.assertEqual(self.tab.twod_options_widget.value(), dict(
            factorization="automatic", mesh_strategy="local", basis_order=3, mesh_grading=True))
        self.assertEqual(self.tab.bistatic_options_widget.value()["basis_order"], 1)
        self.choose(self.tab.cmb_solver_kind, "bor")
        self.assertEqual(combo.currentData(), "check")

    def test_what_the_checks_found(self):
        passed, mesh = dict(passed=True), dict(mesh_convergence_certified=True)
        for expected, metadata in (
                ("Quality checks NOT REPORTED.", {}),
                ("Quality checks passed.", dict(quality_gate=passed)),
                ("Quality checks passed, mesh not checked.", dict(quality_gate=passed, survey_mode=True)),
                ("Quality checks passed, mesh converged (max 0.12 dB).",
                 dict(mesh, quality_gate=passed, mesh_convergence=dict(passed=True, max_abs_db=0.1234))),
                ("Quality checks passed, mesh NOT CONVERGED: too coarse.",
                 dict(mesh, quality_gate=passed, mesh_convergence=dict(passed=False, reason="too coarse"))),
                ("Quality checks FAILED: a; b (+1 more).", dict(quality_gate=dict(passed=False, violations=["a", "b", "c"]))),
                ("Quality checks FAILED: criteria not met.", dict(quality_gate=dict(passed="yes")))):
            with self.subTest(expected):
                self.assertEqual(solver._checks_in_words(metadata).strip(), expected)

    def test_many_files_are_counted_not_listed(self):
        paths = [str(self.folder / f"body_inc_{n}.grim") for n in range(361)]
        self.assertEqual(solver._files_in_words(paths), f"361 files in {self.folder.name}")
        self.assertEqual(solver._files_in_words(paths[:2]), "body_inc_0.grim, body_inc_1.grim")

    def test_a_half_outline_in_the_2d_solver(self):
        self.load()
        tab = self.tab
        tab.edit_freq_stop.setText("1")
        tab.edit_elev_step.setText("90")
        tab.chk_export_after_solve.setChecked(False)
        self.choose(tab.cmb_mesh_workflow, "single")
        self.messages.clear()
        self.assertTrue(tab.progress_box.isHidden())
        tab._run_solver()
        self.assertFalse(tab.progress_box.isHidden())
        end = time.monotonic() + 60
        while not tab.progress_box.isHidden() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertEqual(len(self.messages), 1)
        self.assertTrue(self.messages[0].startswith(HALF_OUTLINE), self.messages)
        self.assertEqual(tab.lbl_status.text(), f"Solve failed: {HALF_OUTLINE}")
        self.assertTrue(tab.progress_box.isHidden())

    def test_validation_names_the_half_outline(self):
        self.load()
        for mode, expected in (("2d", True), ("bor", False)):
            self.choose(self.geometry.cmb_geometry_mode, mode)
            self.geometry._validation_ready(self.geometry._validation_version, ([], set()))
            texts = [self.geometry.validation_results.item(row, 2).text()
                     for row in range(self.geometry.validation_results.rowCount())]
            self.assertEqual(HALF_OUTLINE in texts, expected)


if __name__ == "__main__":
    unittest.main()
