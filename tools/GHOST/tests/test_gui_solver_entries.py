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
        self.assertIn("One file in", tab.run_output_notice.text())
        tab.edit_elev_list.setText("0, 45, 90, 45")
        self.assertIn("3 files in", tab.run_output_notice.text())
        tab.edit_elev_list.setText("0, 4x")
        self.assertIn("Several files in", tab.run_output_notice.text())
        tab.edit_elev_list.setText("10")
        self.choose(tab.cmb_scatter_mode, "monostatic")
        self.assertEqual(tab._collect_elevation_values()[-1], 180.0)
        self.choose(tab.cmb_scatter_mode, "bistatic")
        self.assertEqual(tab._collect_elevation_values(), [10.0])

    def test_a_sweep_that_is_being_typed_leaves_no_note(self):
        self.choose(self.tab.cmb_scatter_mode, "bistatic")
        self.tab.cmb_elev_mode.setCurrentIndex(1)
        self.tab.edit_elev_step.setText("7")
        self.assertIn("53 files in", self.tab.run_output_notice.text())
        self.assertFalse(getattr(self.tab, "_sweep_notes", []))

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
        tab._run_solver()
        end = time.monotonic() + 60
        while tab._job_is_active() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertEqual(len(self.messages), 1)
        self.assertTrue(self.messages[0].startswith(HALF_OUTLINE), self.messages)
        self.assertEqual(tab.lbl_status.text(), f"Solve failed: {HALF_OUTLINE}")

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
