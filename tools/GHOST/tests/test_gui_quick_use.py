"""Check what the GHOST window remembers, which geometry it solves, and what it does with a result.

    python -m unittest tests.test_gui_quick_use      # from the GHOST folder
"""
import math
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
    from PySide6.QtCore import QMimeData, QPoint, QPointF, QSettings, Qt, QUrl
    from PySide6.QtGui import QDragEnterEvent, QDropEvent
    from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit, QMessageBox
    from ghost_backend.ui import geometry, solver
    from ghost_backend.ui.app import GhostMainWindow, GhostWorkspace
except ImportError as error:
    raise unittest.SkipTest(f"The desktop interface is not installed: {error}")
from ghost_backend.ui.remembered import _ENTRIES
from ghost_backend.ui.result_curves import plotting_cut


def rod(radius, title="rod"):
    """A round metal rod, as the text of a .geo file."""
    corners = [(radius * math.cos(-math.pi * k / 6), radius * math.sin(-math.pi * k / 6)) for k in range(13)]
    edges = "\n".join("{} {} {} {}".format(*a, *b) for a, b in zip(corners, corners[1:]))
    return f"Title: {title}\nSegment: skin 2\nproperties: 2 0 0 0 0\n{edges}\nIBCS_Resistances:\nDielectrics:\n"


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.one, self.two = self.folder / "one.geo", self.folder / "two.geo"
        self.one.write_text(rod(0.05))
        self.two.write_text(rod(0.03))
        self.messages, self.answer = [], QMessageBox.Discard
        for kind in ("critical", "warning", "information", "question"):
            box = patch.object(QMessageBox, kind, lambda parent, title, text, *_: self.messages.append(text) or self.answer)
            box.start()
            self.addCleanup(box.stop)
        self.settings = QSettings(str(self.folder / "settings.ini"), QSettings.IniFormat)

    def start(self, **options):
        window = GhostWorkspace(None, self.settings, **options)
        self.addCleanup(window.deleteLater)
        return window

    def until(self, done, seconds=60.0):
        end = time.monotonic() + seconds
        while not done() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.002)
        self.assertTrue(done(), self.messages)

    @staticmethod
    def choose(combo, data):
        combo.setCurrentIndex(combo.findData(data))

    @classmethod
    def enter_small_run(cls, tab, frequencies="0.5"):
        tab.cmb_units.setCurrentText("meters")
        cls.choose(tab.cmb_mesh_workflow, "single")
        tab.cmb_freq_mode.setCurrentIndex(0)
        tab.edit_freq_list.setText(frequencies)
        tab.edit_elev_step.setText("90")

    def solve(self, tab):
        tab.btn_run.click()
        self.assertTrue(tab.job_is_running(), self.messages)
        self.until(lambda: not tab.job_is_running() and tab.progress_box.isHidden())


class EntriesStay(WindowTests):
    def everything(self, tab):
        return (tab._entries(_ENTRIES), tab._azimuths_entered(),
                tab.cmb_solver_kind.currentData(), tab.cmb_scatter_mode.currentData(), tab.cmb_mesh_workflow.currentData())

    def test_the_entries_are_there_at_the_next_start(self):
        tab = self.start().solver_tab
        usual = self.everything(tab)
        tab.edit_elev_stop.setText("180")
        self.choose(tab.cmb_scatter_mode, "bistatic")
        self.choose(tab.cmb_mesh_workflow, "single")
        self.choose(tab.bistatic_options_widget.order, 3)
        tab.edit_elev_list.setText("10 20")
        tab.cmb_freq_mode.setCurrentIndex(0)
        tab.edit_freq_list.setText("2.5 3")
        tab.cmb_units.setCurrentText("meters")
        tab.chk_export_after_solve.setChecked(False)
        entered = self.everything(tab)
        tab._remember()
        window = self.start()
        tab = window.solver_tab
        self.assertEqual(self.everything(tab), entered)
        self.assertNotEqual(entered, usual)
        self.assertEqual((window.geometry_tab.geometry_units(), window.geometry_tab.geometry_mode()), ("meters", "2d"))
        self.assertFalse(tab.btn_tools.isChecked(), "nothing under Advanced differs")
        self.choose(tab.cmb_scatter_mode, "monostatic")
        self.assertEqual(tab.edit_elev_stop.text(), "180")
        self.assertEqual(tab.cmb_mesh_workflow.currentData(), "automatic")

    def test_a_round_body_and_an_unusual_setting(self):
        tab = self.start().solver_tab
        self.choose(tab.cmb_solver_kind, "bor")
        tab.edit_bor_elev_list.setText("-30, 0")
        tab._remember()
        window = self.start()
        self.assertEqual((window.solver_tab.edit_bor_elev_list.text(), window.solver_tab.edit_cfie_alpha.text(),
                          window.geometry_tab.geometry_mode()), ("-30, 0", "0.5", "bor"))
        self.assertFalse(window.solver_tab.btn_tools.isChecked())
        self.choose(window.solver_tab.bor_options_widget.quadrature, "refine")
        window.solver_tab._remember()
        tab = self.start().solver_tab
        self.assertEqual(tab.bor_options_widget.quadrature.currentData(), "refine")
        self.assertTrue(tab.btn_tools.isChecked(), "what changes the result is in sight")

    def test_nothing_or_nonsense_was_kept(self):
        usual = self.everything(self.start().solver_tab)
        for kept in (None, "", "[]", "{", '{"solver": 3}', '{"solver": "gone", "scattering": "gone", "azimuths": {}, '
                     '"mesh": {"bor": "gone"}, "entries": {"cmb_units": "miles"}}'):
            with self.subTest(kept):
                self.settings.setValue("ghost/solver-entries-v1", kept)
                self.assertEqual(self.everything(self.start().solver_tab), usual)
        plain = GhostWorkspace()
        self.addCleanup(plain.deleteLater)
        plain.solver_tab._remember()
        self.assertEqual(self.everything(plain.solver_tab), usual)

    def test_a_run_and_a_change_of_the_page_keep_them(self):
        window = self.start()
        window.show()
        self.addCleanup(window.close)
        window.setCurrentWidget(window.solver_tab)
        window.solver_tab.edit_freq_stop.setText("7")
        window.setCurrentWidget(window.geometry_tab)
        self.assertEqual(self.start().solver_tab.edit_freq_stop.text(), "7")


class OneGeometry(WindowTests):
    def setUp(self):
        super().setUp()
        self.window = self.start()
        self.page, self.tab = self.window.geometry_tab, self.window.solver_tab

    def edit(self):
        self.page.table.item(0, 2).setText("4")

    def test_browse_on_the_solver_page_loads_the_geometry_page(self):
        self.assertEqual(self.tab.geometry_name.text(), "")
        with patch.object(geometry.QFileDialog, "getOpenFileName", lambda *_: (str(self.one), "")):
            self.tab.btn_browse_geo.click()
        self.assertEqual((self.page.loaded_path, self.tab.geometry_name.text()), (str(self.one), "one.geo"))
        self.assertEqual(self.page.table.rowCount(), 1)
        self.edit()
        self.assertEqual(self.tab.geometry_name.text(), "one.geo*")
        with patch.object(geometry.QFileDialog, "getSaveFileName", lambda *_: (str(self.folder / "three.geo"), "")):
            self.assertTrue(self.page.save_geo())
        self.assertEqual(self.tab.geometry_name.text(), "three.geo")

    def drop(self, *paths, allowed=Qt.CopyAction | Qt.MoveAction):
        """Drop files with Shift held, for which Explorer proposes to move them."""
        dropped = QMimeData()
        dropped.setUrls([QUrl.fromLocalFile(str(path)) for path in paths])
        event = QDragEnterEvent(QPoint(5, 5), allowed, dropped, Qt.LeftButton, Qt.ShiftModifier)
        self.window.dragEnterEvent(event)
        if event.isAccepted():
            event = QDropEvent(QPointF(5, 5), allowed, dropped, Qt.LeftButton, Qt.ShiftModifier)
            self.window.dropEvent(event)
            self.app.processEvents()
        return event

    def test_a_dropped_geometry(self):
        self.assertTrue(self.window.acceptDrops())
        for editor in self.tab.findChildren(QLineEdit):
            self.assertFalse(editor.acceptDrops(), "it would take the file as text")
        event = self.drop(self.folder / "body.grim", self.two)
        self.assertEqual((event.isAccepted(), event.dropAction()), (True, Qt.CopyAction))
        self.assertEqual(self.tab.geometry_name.text(), "two.geo")
        self.assertFalse(self.drop(self.folder / "body.grim").isAccepted(), "that is for the datasets")
        self.assertFalse(self.drop(self.one, allowed=Qt.MoveAction).isAccepted(), "a move takes the file away")
        self.assertEqual(self.tab.geometry_name.text(), "two.geo")
        self.edit()
        self.answer = QMessageBox.Cancel
        self.drop(self.one)
        self.assertEqual(self.tab.geometry_name.text(), "two.geo*", "unsaved changes stay")

    def test_a_geometry_dropped_on_the_program_of_its_own(self):
        program = GhostMainWindow(self.settings)
        self.addCleanup(program.deleteLater)
        self.window = program.workspace
        event = self.drop(self.folder / "body.grim", self.two)
        self.assertEqual((event.isAccepted(), event.dropAction()), (True, Qt.CopyAction))
        self.assertEqual(self.window.solver_tab.geometry_name.text(), "two.geo")

    def test_save_suggests_the_loaded_file(self):
        suggested = []
        with patch.object(geometry.QFileDialog, "getSaveFileName", lambda *args: suggested.append(args[2]) or ("", "")):
            self.page.save_geo()
            self.page.open_file(str(self.one))
            self.page.save_geo()
        self.assertEqual(suggested, ["geometry.geo", str(self.one)])

    def test_a_file_that_another_program_wrote_is_solved_as_it_is_now(self):
        self.page.open_file(str(self.one))
        self.assertTrue(self.page.follow_file())
        self.one.write_text(rod(0.04, "another"))
        self.assertTrue(self.page.follow_file())
        self.assertEqual(self.page.title, "another")
        self.edit()
        self.one.write_text(rod(0.02, "third one"))
        self.assertTrue(self.page.follow_file())
        self.assertEqual(self.page.title, "another", "edits here are not thrown away")
        self.page.open_file(str(self.one))
        self.one.write_text("Segment: broken")
        self.messages.clear()
        self.assertEqual((self.page.follow_file(), len(self.messages)), (False, 1))
        self.one.unlink()
        self.assertTrue(self.page.follow_file(), "a geometry whose file is gone can still be solved")

    def test_a_title_in_utf_8_and_in_windows_text(self):
        for encoding in ("utf-8", "utf-8-sig", "cp1252"):
            self.one.write_bytes(rod(0.05, "45\u00b0 rod").encode(encoding))
            self.page.open_file(str(self.one))
            self.assertEqual(self.page.title, "45\u00b0 rod", encoding)


class Results(WindowTests):
    def setUp(self):
        super().setUp()
        self.window = self.start(plotting=True)
        self.page, self.tab = self.window.geometry_tab, self.window.solver_tab
        self.exported, self.shown = [], []
        self.window.files_exported.connect(lambda files, _kind: self.exported.append(files))
        self.window.show_in_plotting.connect(self.shown.append)
        self.page.open_file(str(self.one))
        self.enter_small_run(self.tab)

    def test_only_a_host_with_a_plotting_page_offers_it(self):
        self.assertFalse(self.tab.btn_plotting.isHidden())
        self.assertTrue(self.start().solver_tab.btn_plotting.isHidden())
        self.assertFalse(self.tab.btn_plotting.isEnabled(), "no result yet")

    def test_the_saved_result_goes_to_plotting(self):
        self.solve(self.tab)
        self.assertEqual(len(self.exported), 1)
        self.assertTrue(self.tab.btn_plotting.isEnabled())
        self.tab.btn_plotting.click()
        self.assertEqual(self.shown, [{"files": self.exported[0], "cut": {"along": "azimuths", "samples": dict(
            polarizations=["VV", "HH"], azimuths=[0.0, 90.0, 180.0, 270.0, 360.0], elevations=[0.0], frequencies=[0.5])}}])
        self.assertEqual(len(self.exported), 1, "it is not saved again")
        self.page.table.item(0, 2).setText("4")
        self.assertEqual((self.tab.btn_plotting.isEnabled(), self.tab.btn_export.isEnabled()), (True, False))

    def test_a_result_that_is_not_saved_is_saved_first(self):
        self.tab.chk_export_after_solve.setChecked(False)
        self.solve(self.tab)
        self.assertEqual(self.exported, [])
        self.tab.btn_plotting.click()
        self.assertEqual(self.shown[0]["files"], self.exported[0])
        self.assertEqual(self.tab.edit_output.text(), "", "the next result gets its own name")
        Path(self.exported[0][0]).unlink()
        self.tab.btn_plotting.click()
        self.assertTrue(Path(self.shown[1]["files"][0]).is_file())

    def test_the_cut(self):
        axes = dict(frequency_ghz={1.0, 2.0}, theta_scat_deg={0.0}, theta_inc_deg={0.0})
        curves = {1.0: {(1.0, None, "HH"): (), (1.0, None, "VV"): ()}}
        for name, grid, along, elevations in (
                ("2D", None, "frequencies", [0.0]),
                ("azimuths", dict(azimuths_deg=[0.0, 5.0], elevations_deg=[-90.0, -5.0, 85.0]), "azimuths", [-5.0]),
                ("elevations", dict(azimuths_deg=[0.0], elevations_deg=[10.0, 0.0]), "elevations", [0.0, 10.0])):
            with self.subTest(name):
                cut = plotting_cut(curves, axes, grid)
                self.assertEqual((cut["along"], cut["samples"]["elevations"]), (along, elevations))
                self.assertEqual((cut["samples"]["polarizations"], cut["samples"]["frequencies"]), (["VV", "HH"], [1.0, 2.0]))

    def test_a_result_outlives_another_file_but_not_an_edit(self):
        self.solve(self.tab)
        self.page.open_file(str(self.two))
        self.assertTrue(self.tab.btn_export.isEnabled())
        self.page.table.item(0, 2).setText("4")
        self.assertTrue(self.tab.btn_export.isEnabled(), "the edit is one of the other file")
        self.solve(self.tab)
        self.page.open_file(str(self.one))
        self.assertFalse(self.tab.btn_export.isEnabled(), "no file holds the geometry that was solved")

    def test_a_result_is_stale_when_its_file_holds_another_drawing(self):
        self.solve(self.tab)
        self.page.open_file(str(self.two))
        self.page.open_file(str(self.one))
        self.assertTrue(self.tab.btn_export.isEnabled(), "the file still holds the geometry that was solved")
        self.page.open_file(str(self.two))
        with patch.object(QFileDialog, "getSaveFileName", lambda *_, **__: (str(self.one), "")):
            self.assertTrue(self.page.save_geo())
        self.assertTrue(self.one.samefile(self.page.loaded_path))     # Windows may write its folder in another way
        self.assertFalse(self.tab.btn_export.isEnabled())
        self.solve(self.tab)
        self.assertTrue(self.tab.btn_export.isEnabled())
        self.page.open_file(str(self.two))
        self.one.write_text(rod(0.04))              # by another program
        self.page.open_file(str(self.one))
        self.assertFalse(self.tab.btn_export.isEnabled())

    def test_an_edit_after_coming_back_to_the_file(self):
        self.solve(self.tab)
        self.page.open_file(str(self.two))
        self.page.open_file(str(self.one))
        self.page.table.item(0, 2).setText("4")
        self.assertFalse(self.tab.btn_export.isEnabled())

    def test_a_run_goes_on_when_its_drawing_is_saved_over_the_last_one(self):
        self.solve(self.tab)
        self.page.open_file(str(self.two))
        self.enter_small_run(self.tab, "0.5 0.6 0.7")
        self.tab.btn_run.click()
        with patch.object(QFileDialog, "getSaveFileName", lambda *_, **__: (str(self.one), "")):
            self.page.save_geo()
        self.until(lambda: not self.tab.job_is_running() and self.tab.progress_box.isHidden())
        self.assertIn("Saved two_rcs_", self.tab.lbl_status.text())

    def test_another_file_during_a_run(self):
        self.enter_small_run(self.tab, "0.5 0.6 0.7")
        self.tab.btn_run.click()
        self.page.open_file(str(self.two))
        self.until(lambda: not self.tab.job_is_running() and self.tab.progress_box.isHidden())
        self.assertIn("Saved one_rcs_", self.tab.lbl_status.text())

    def test_the_rare_actions(self):
        tab = self.tab
        names = [action.text() for action in tab.btn_more.menu().actions()]
        self.assertEqual(names, ["Accuracy report\u2026", "Boundary densities", "Open interrupted run\u2026"])
        self.assertEqual([action.isEnabled() for action in tab.btn_more.menu().actions()], [False, True, True])
        self.choose(tab.cmb_solver_kind, "bor")
        self.assertFalse(tab.action_densities.isEnabled())
        self.choose(tab.cmb_solver_kind, "2d")
        tab.action_densities.trigger()
        self.until(lambda: not tab.job_is_running() and tab.progress_box.isHidden())
        self.assertIn("Boundary densities plotted", tab.lbl_status.text())

    def test_a_canceled_run_is_opened_again(self):
        tab = self.tab
        self.enter_small_run(tab, " ".join(f"{0.3 + k / 100:g}" for k in range(60)))
        tab.btn_run.click()
        self.until(lambda: tab._completed_frequency_count)
        tab.btn_cancel.click()
        self.until(lambda: not tab.job_is_running() and tab.progress_box.isHidden())
        self.assertRegex(tab.lbl_status.text(), r"^Canceled after \d+ of 60 frequencies\.$")
        self.assertFalse(tab.btn_plotting.isEnabled())
        asked = []
        with patch.object(solver.QFileDialog, "getOpenFileName", lambda *args: asked.append(args[2]) or (args[2], "")):
            tab.action_recover.trigger()
        self.assertEqual(Path(asked[0]).name, "run.json")
        self.assertRegex(tab.lbl_status.text(), r"^\d+ of 60 frequencies opened\.")
        tab.btn_plotting.click()
        self.assertEqual(self.shown[0]["files"], self.exported[0])


if __name__ == "__main__":
    unittest.main()
