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
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports import workspace
from GRIM_Backend.ui.app import GrimCutWindow

EXPORT, CLOSE, STAY = "Export deck", "Close without exporting", "Cancel"
WAITING, STOP_WAITING = "The PPT deck is being exported. GRIM closes after that.", "Keep GRIM open"
ESCAPE, X = "Escape", "X"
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
        """Close GRIM as the X does, and click these answers. Return the texts of all questions.

        The message during the export closes by itself if there is no answer left for it.
        """
        answers, self.asked, seen, behind = list(answers), [], [], set()

        def click():
            box = self.app.activeModalWidget()
            if box is not None and box.text() == WAITING and not answers:
                return
            if box is not None and box not in seen:
                seen.append(box)
                self.asked.append(box.text())
                behind.add(self.window.main_tabs.currentWidget())
                answer = answers.pop(0) if answers else ESCAPE
                button = next((button for button in box.buttons() if button.text().replace("&", "") == answer), None)
                if answer == ESCAPE:
                    QTest.keyClick(box, Qt.Key.Key_Escape)
                elif answer == X:
                    box.close()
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
        for answer in (STAY, ESCAPE, X):
            with self.subTest(answer=answer):
                self.window.main_tabs.setCurrentIndex(0)
                self.assertEqual(self.close(answer),
                                 ["The PPT deck holds 2 slides that are not in any exported file." + LOST])
                self.assertFalse(self.closed)
                self.assertIs(self.window.main_tabs.currentWidget(), self.tab)
                self.assertEqual(self.titles(), ["One", "Two"])
                self.assertEqual(self.exported, [])

    def test_close_without_exporting(self):
        self.open_tab()
        self.add("One")
        self.assertEqual(self.close(CLOSE), ["The PPT deck holds 1 slide that is not in any exported file." + LOST])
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
        self.assertIn("1 slide that is not in any exported file", self.close(STAY)[0])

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

    def test_the_window_waits_for_the_export(self):
        """It shows what it does meanwhile, and another close changes nothing."""
        self.open_tab()
        self.add("One")
        self.takes, seen = 1.0, []

        def look():
            if self.tab.job_is_running() and not seen:
                self.window.close()
                box = self.app.activeModalWidget()
                seen.extend((self.tab.status_label.text(), self.window.isVisible(), self.tab.job_is_running(),
                             box and box.text()))

        timer = QTimer(self.window)
        timer.timeout.connect(look)
        timer.start(20)
        used, started = time.process_time(), time.monotonic()
        self.assertEqual(len(self.close(EXPORT)), 1)
        used, took = time.process_time() - used, time.monotonic() - started
        self.assertTrue(self.closed)
        self.assertIn("writing the PowerPoint report", seen[0])
        self.assertEqual(seen[1:], [True, True, WAITING])
        self.assertEqual(len(self.exported), 1)
        self.assertGreater(took, 1.0)
        self.assertLess(used, 0.8 * took, "waiting must not keep the processor busy")

    def test_grim_can_be_used_again_if_powerpoint_does_not_answer(self):
        """The export goes on, and counts if it still ends."""
        self.open_tab()
        for number, answer in enumerate((STOP_WAITING, ESCAPE, X), start=1):
            with self.subTest(answer=answer):
                self.add(str(number))
                self.use_grim_during_the_export(answer)
                self.assertEqual(self.exported[number - 1:], [["1", "2", "3"][:number]])
                self.reopen()

    def use_grim_during_the_export(self, answer):
        self.window.main_tabs.setCurrentWidget(self.tab)
        answers, write, rows = threading.Event(), self.export, self.window.table.rowCount()
        self.addCleanup(answers.set)
        # It answers after a while, so that this test ends even if nothing else ends the wait.
        self.tab._exporter = lambda *plan, **options: (answers.wait(8.0), write(*plan, **options))[1]
        self.assertEqual(self.close(EXPORT, answer)[1:], [WAITING])
        self.assertFalse(self.closed)
        self.assertTrue(self.tab.job_is_running())
        self.assertIsNone(self.app.activeModalWidget())
        self.assertIsNone(self.app.overrideCursor())
        self.window.main_tabs.setCurrentIndex(0)
        self.window._add_dataset_row(sweep(0.02), "Work goes on", "", file_name="other.grim")
        self.assertEqual(self.window.table.rowCount(), rows + 1)
        self.window.main_tabs.setCurrentWidget(self.tab)
        self.assertIn("is still running", self.close("OK")[0])
        self.assertFalse(self.closed)
        answers.set()
        self.finish(True)
        self.assertTrue(self.window.isVisible(), "GRIM was to stay open")
        self.assertIn("PowerPoint report saved", self.tab.status_label.text())
        self.assertEqual(self.close(), [])
        self.assertTrue(self.closed)

    def test_grim_stays_open_if_that_was_chosen_as_the_export_ended(self):
        self.open_tab()
        self.add("One")
        self.tab.report_exported.connect(lambda _path: self.app.activeModalWidget().buttons()[0].click())
        self.close(EXPORT)
        self.assertFalse(self.closed)
        self.assertEqual(self.exported, [["One"]])
        self.finish(True)
        self.assertEqual(self.close(), [])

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
            self.assertIsNone(self.app.activeModalWidget())
            self.assertTrue(self.tab.export_button.isEnabled())
        self.error = ""
        self.assertEqual(len(self.close(EXPORT)), 1)
        self.assertTrue(self.closed)

    def test_a_deck_that_cannot_be_shown_keeps_grim_open(self):
        self.open_tab()
        self.add("One")
        self.assertTrue(self.tab.build_preview())       # The preview shows the current settings, not the deck.
        with patch.object(workspace, "render_plot_png", side_effect=OSError(28, "No space left on device")):
            self.close(EXPORT)
        self.assertEqual((self.closed, self.exported, self.titles()), (False, [], ["One"]))
        self.assertIn("No space left on device", self.tab.last_error)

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
        self.assertEqual(self.close(STAY), ["1 of the 4 slides in the PPT deck is not in any exported file." + LOST])
        self.add("Five")
        self.assertEqual(self.close(STAY), ["2 of the 5 slides in the PPT deck are not in any exported file." + LOST])
        for _ in range(3):
            self.tab.deck_list.setCurrentRow(self.tab.deck_list.count() - 1)
            self.tab.remove_selected_sections()
        self.assertEqual(self.close(STAY), [changed.format(2)])
        self.assertEqual(self.exported, [["One", "Two", "Three"]])
        self.close(EXPORT)
        self.assertEqual((self.closed, self.exported[1:]), (True, [["One", "Two"]]))

    def test_a_deck_whose_file_was_replaced_is_asked_about(self):
        """Its slides are in no file then, unless another export holds them."""
        self.open_tab()
        self.add("One")
        self.add("Two")
        other = self.output.with_name("other.pptx")

        def export(output, *, deck):
            self.tab.output_edit.setText(str(output))
            self.assertTrue(self.tab.preview_deck() if deck else self.tab.build_preview())
            output.touch()      # As the real export leaves it, so that the next one asks before it replaces it.
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                self.finish(self.tab.export_report())

        lost = ["The PPT deck holds 2 slides that are not in any exported file." + LOST]
        export(self.output, deck=True)
        self.tab.deck_title_edit.setText("Not in the deck")
        export(other, deck=False)
        self.assertEqual(self.close(), [], "the other file replaced nothing")
        self.reopen()
        same = self.output.parent / "sub" / ".." / self.output.name
        same.parent.parent.mkdir()
        self.error = "No."
        export(same, deck=False)
        self.assertEqual(self.close(), [], "a failed export leaves the file as it is")
        self.reopen()
        self.error = ""
        export(same, deck=False)
        self.assertEqual(self.exported[-1], ["Not in the deck"])
        self.assertEqual(self.close(STAY), lost)
        self.assertEqual(self.titles(), ["One", "Two"])

        export(self.output, deck=True)
        export(other, deck=True)
        export(self.output, deck=False)
        self.assertEqual(self.close(), [], "the other file still holds it")
        self.reopen()
        export(other, deck=False)
        self.assertEqual(self.close(STAY), lost)
        with patch.object(QFileDialog, "getExistingDirectory", return_value=str(self.output.parent)):
            self.assertTrue(self.tab.preview_deck())
            self.finish(self.tab.export_images())
        export(self.output, deck=True)
        export(self.output, deck=False)
        self.assertEqual(self.close(), [], "the PNG images still hold it")
        self.assertTrue(self.closed)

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
