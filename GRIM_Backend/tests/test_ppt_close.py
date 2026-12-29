"""Check in the real window that GRIM asks before it closes with a PPT deck that isn't exported, and does what is answered."""
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow

EXPORT, CLOSE, STAY = "Export deck", "Close without exporting", "Cancel"
LOST = " The deck is lost when GRIM closes. Export it first?"


def sweep(level=0.01):
    azimuths, frequencies = np.arange(-10.0, 11.0), np.arange(8.0, 12.0)
    return RcsGrid(azimuths, [0.0], frequencies, ["VV"], rcs_power=np.full((21, 1, 4, 1), level),
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})


def titles(plan):
    return [slide.title.removesuffix(" — VV") for slide in plan.slides]


class ClosingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.output = Path(folder.name) / "report.pptx"
        self.window = GrimCutWindow(
            settings=QSettings(str(Path(folder.name) / "grim.ini"), QSettings.IniFormat))
        self.addCleanup(self.app.processEvents)
        self.addCleanup(self.window.deleteLater)
        self.window._add_dataset_row(sweep(), "Body", "", file_name="body.grim")
        self.tab = self.window.ppt_workspace
        self.tab._exporter = self.tab._image_exporter = self.export
        self.exported, self.error, self.notes, self.asked, self.takes = [], "", (), [], 0.05
        self.window.show()

    def export(self, plan, output, *, notes=None, **_options):
        """Stand in for PowerPoint, in the background like the real export."""
        self.assertIsNot(threading.current_thread(), threading.main_thread())
        time.sleep(self.takes)
        self.exported.append(titles(plan))
        if self.error:
            raise RuntimeError(self.error)
        if notes is not None:
            notes.extend(self.notes)
        return str(output)

    def open_tab(self, output=True):
        self.window.main_tabs.setCurrentWidget(self.tab)
        self.tab.set_plot_kind("frequency")
        self.tab.output_edit.setText(str(self.output) if output else "")

    def add(self, title):
        """Add a section of one slide."""
        self.tab.deck_title_edit.setText(title)
        self.assertTrue(self.tab.build_preview(), self.tab.last_error)
        self.assertTrue(self.tab.add_plots_to_deck(), self.tab.last_error)

    def finish(self, started):
        self.assertTrue(started, self.tab.last_error)
        deadline = time.monotonic() + 20.0
        while self.tab.job_is_running() and time.monotonic() < deadline:
            self.app.processEvents()
        self.assertFalse(self.tab.job_is_running())

    def titles(self):
        return [title for section in self.tab.deck_sections() for title in titles(section.plan)]

    def close(self, *answers):
        """Close GRIM as the X does, and click these answers. Return the texts of all questions."""
        answers, self.asked, seen, behind = list(answers), [], [], set()

        def click():
            box = self.app.activeModalWidget()
            if box is not None and box not in seen:
                seen.append(box)
                self.asked.append(box.text())
                behind.add(self.window.main_tabs.currentWidget())
                answer = answers.pop(0) if answers else None
                button = next((button for button in box.buttons() if button.text().replace("&", "") == answer), None)
                if button is None:
                    QTest.keyClick(box, Qt.Key.Key_Escape)
                else:
                    button.click()

        timer = QTimer(self.window)
        timer.timeout.connect(click)
        timer.start(5)
        try:
            self.closed = self.window.close()
        finally:
            timer.stop()
        self.assertEqual(self.closed, not self.window.isVisible())
        self.assertEqual(answers, [], "not every answer was asked for")
        self.assertLessEqual(behind, {self.tab}, "the PPT tab is shown behind its question")
        return self.asked

    def reopen(self):
        self.window.show()

    def test_no_question_without_a_deck(self):
        """Also if the tab was never opened, or shows plots that aren't in a deck."""
        self.assertEqual(self.close(), [])
        self.assertTrue(self.closed)
        self.reopen()
        self.open_tab()
        self.assertTrue(self.tab.build_preview())
        self.assertEqual(self.close(), [])
        self.assertTrue(self.closed)
        self.reopen()
        self.add("One")
        self.tab.deck_list.setCurrentRow(0)
        self.tab.remove_selected_sections()
        self.assertEqual(self.close(), [])
        self.assertTrue(self.closed)

    def test_stay_keeps_the_deck(self):
        self.open_tab()
        self.add("One")
        self.add("Two")
        for answer in (STAY, None):         # None is the Escape key.
            with self.subTest(answer=answer):
                self.window.main_tabs.setCurrentIndex(0)
                self.assertEqual(self.close(*[answer] * bool(answer)),
                                 ["The PPT deck holds 2 slides that have not been exported." + LOST])
                self.assertFalse(self.closed)
                self.assertIs(self.window.main_tabs.currentWidget(), self.tab)
                self.assertEqual(self.titles(), ["One", "Two"])
                self.assertEqual(self.exported, [])

    def test_close_without_exporting(self):
        self.open_tab()
        self.add("One")
        self.assertEqual(self.close(CLOSE), ["The PPT deck holds 1 slide that has not been exported." + LOST])
        self.assertTrue(self.closed)
        self.assertEqual(self.exported, [])

    def test_a_later_question_can_still_keep_grim_open(self):
        """The deck is kept then, and the next close asks about it again."""
        self.open_tab()
        self.add("One")
        self.window._add_dataset_row(sweep(0.02), "Derived", "", file_name="")
        self.assertTrue(self.window._dirty_dataset_rows())
        asked = self.close(CLOSE, STAY)
        self.assertFalse(self.closed)
        self.assertIn("derived dataset(s) have not been saved", asked[1])
        self.assertEqual(self.titles(), ["One"])
        self.assertIn("1 slide that has not been exported", self.close(STAY)[0])

    def test_export_writes_the_deck_and_closes(self):
        """Also from another tab, and while the preview shows other plots than the deck."""
        self.open_tab()
        self.add("One")
        self.add("Two")
        self.tab.deck_title_edit.setText("Not in the deck")
        self.assertTrue(self.tab.build_preview())
        self.window.main_tabs.setCurrentIndex(0)
        self.assertEqual(len(self.close(EXPORT)), 1)
        self.assertTrue(self.closed)
        self.assertEqual(self.exported, [["One", "Two"]])
        self.assertFalse(self.tab.job_is_running())
        self.assertIsNone(self.app.overrideCursor())

    def test_the_window_waits_for_the_export(self):
        """It shows what it does meanwhile, and another close changes nothing."""
        self.open_tab()
        self.add("One")
        self.takes, seen = 1.0, []

        def look():
            if self.tab.job_is_running() and not seen:
                self.window.close()
                seen.extend((self.tab.status_label.text(), self.window.isVisible(), self.tab.job_is_running(),
                             self.app.overrideCursor().shape()))

        timer = QTimer(self.window)
        timer.timeout.connect(look)
        timer.start(20)
        used, started = time.process_time(), time.monotonic()
        self.assertEqual(len(self.close(EXPORT)), 1)
        used, took = time.process_time() - used, time.monotonic() - started
        self.assertTrue(self.closed)
        self.assertIn("writing the PowerPoint report", seen[0])
        self.assertEqual(seen[1:], [True, True, Qt.CursorShape.WaitCursor])
        self.assertEqual(len(self.exported), 1)
        self.assertGreater(took, 1.0)
        self.assertLess(used, 0.8 * took, "waiting must not keep the processor busy")

    def test_a_failed_export_keeps_grim_open(self):
        self.open_tab()
        self.add("One")
        self.error = "PowerPoint went away."
        for _attempt in range(2):
            self.assertEqual(len(self.close(EXPORT)), 1)
            self.assertFalse(self.closed)
            self.assertEqual(self.titles(), ["One"])
            self.assertIs(self.window.main_tabs.currentWidget(), self.tab)
            self.assertEqual(self.tab.status_label.text(), self.error)
            self.assertIsNone(self.app.overrideCursor())
            self.assertTrue(self.tab.export_button.isEnabled())
        self.error = ""
        self.assertEqual(len(self.close(EXPORT)), 1)
        self.assertTrue(self.closed)

    def test_a_canceled_export_keeps_grim_open(self):
        self.open_tab(output=False)
        self.add("One")
        with patch.object(QFileDialog, "getSaveFileName", return_value=("", "")) as dialog:
            self.close(EXPORT)
        self.assertEqual((dialog.call_count, self.closed, self.exported), (1, False, []))
        self.output.write_bytes(b"an older report")
        self.tab.output_edit.setText(str(self.output))
        for answer, closed in (("No", False), ("Yes", True)):
            with self.subTest(replace=answer):
                asked = self.close(EXPORT, answer)
                self.assertIn("The file already exists", asked[1])
                self.assertEqual((self.closed, len(self.exported)), (closed, int(closed)))
                self.assertEqual(self.titles(), ["One"])

    def test_export_asks_for_the_missing_file_name(self):
        self.open_tab(output=False)
        self.add("One")
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(self.output), "")):
            self.close(EXPORT)
        self.assertEqual((self.closed, self.exported), (True, [["One"]]))
        self.assertEqual(self.tab.output_edit.text(), str(self.output))

    def test_a_warning_about_the_report_is_shown_before_grim_closes(self):
        """It is about the deck, which is gone afterward."""
        self.open_tab()
        self.add("One")
        self.notes = ("Warning: the title on slide 1 runs past its box.",)
        self.close(EXPORT)
        self.assertFalse(self.closed)
        self.assertIn(f"PowerPoint report saved: {self.output} {self.notes[0]}", self.tab.status_label.text())
        self.assertEqual(self.close(), [], "it is exported")
        self.assertTrue(self.closed)

    def test_an_exported_deck_is_asked_about_only_after_a_change(self):
        self.open_tab()
        for title in ("One", "Two", "Three"):
            self.add(title)
        self.finish(self.tab.export_report())
        self.assertEqual(self.close(), [])
        self.assertTrue(self.closed)
        self.reopen()
        changed = "The PPT deck with {} slides has changed since it was exported." + LOST

        self.tab.deck_list.move_rows_to_insertion([2], 0)
        self.assertEqual(self.titles(), ["Three", "One", "Two"])
        self.assertEqual(self.close(STAY), [changed.format(3)])
        self.tab.deck_list.move_rows_to_insertion([0], 3)
        self.assertEqual(self.close(), [], "the order is the exported one again")
        self.reopen()

        self.add("Four")
        self.assertEqual(self.close(STAY), ["1 of the 4 slides in the PPT deck has not been exported." + LOST])
        self.add("Five")
        self.assertEqual(self.close(STAY), ["2 of the 5 slides in the PPT deck have not been exported." + LOST])
        for _ in range(3):
            self.tab.deck_list.setCurrentRow(self.tab.deck_list.count() - 1)
            self.tab.remove_selected_sections()
        self.assertEqual(self.close(STAY), [changed.format(2)])
        self.assertEqual(self.exported, [["One", "Two", "Three"]])
        self.close(EXPORT)
        self.assertEqual((self.closed, self.exported[1:]), (True, [["One", "Two"]]))

    def test_which_exports_count(self):
        """PNG images of the deck do. The current plots alone and a failed export don't."""
        self.open_tab()
        self.add("One")
        self.assertTrue(self.tab.build_preview())
        self.finish(self.tab.export_report())
        self.assertEqual(len(self.close(STAY)), 1)
        self.assertTrue(self.tab.preview_deck())
        self.error = "No."
        self.finish(self.tab.export_report())
        self.assertEqual(len(self.close(STAY)), 1)
        self.error = ""
        with patch.object(QFileDialog, "getExistingDirectory", return_value=str(self.output.parent)):
            self.finish(self.tab.export_images())
        self.assertEqual(self.close(), [])
        self.assertTrue(self.closed)

    def test_changed_datasets_do_not_change_the_slides(self):
        self.open_tab()
        self.add("One")
        self.finish(self.tab.export_report())
        self.window.table.item(0, 0).setText("Renamed")
        self.app.processEvents()
        self.assertIn("(data changed since added)", self.tab.deck_list.item(0).text())
        self.assertEqual(self.close(), [])
        self.assertTrue(self.closed)

    def test_a_running_export_keeps_its_message(self):
        self.open_tab()
        self.add("One")
        self.assertTrue(self.tab.export_report())
        asked = self.close("OK")
        self.assertEqual(asked, ["PowerPoint report export is still running. Wait for it to finish before closing GRIM."])
        self.assertFalse(self.closed)
        self.finish(True)
        self.assertEqual(self.close(), [])


if __name__ == "__main__":
    unittest.main()
