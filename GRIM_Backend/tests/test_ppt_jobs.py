"""Check that the window's thread deletes the PPT tab's job objects.

A job object deleted in its own thread can freeze the window for good: Qt holds
a connection lock while PySide waits for Python's lock, which the window may
hold while it waits for the same connection lock.
"""
import os
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import weakref

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports import workflow
from GRIM_Backend.reports.workspace import DatasetCatalogEntry, PptWorkspace


class JobObjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.may_finish = threading.Event()
        self.addCleanup(self.may_finish.set)
        self.ran_in = []
        self.tab = PptWorkspace(exporter=self.job, image_exporter=self.job)
        self.addCleanup(self.tab.deleteLater)
        self.addCleanup(self.tab.dispose)
        azimuths = np.arange(-10.0, 11.0)
        self.tab.set_dataset_catalog([DatasetCatalogEntry("a", "A", RcsGrid(
            azimuths, [0.0], [10.0], ["VV"], rcs_power=np.full((21, 1, 1, 1), 0.01)))])
        self.assertTrue(self.tab.build_preview(), self.tab.last_error)

    def job(self, *args, **options):
        """Stand in for the real work, and wait until the test is watching."""
        self.ran_in.append(threading.get_ident())
        self.options = options
        self.may_finish.wait(10.0)
        if self.fail_job:
            raise ValueError("The job failed.")
        return args[1] if len(args) > 1 else ""

    def check(self, start, *, fails=False):
        self.fail_job, deleted_in = fails, []
        start()
        self.assertTrue(self.tab.job_is_running(), self.tab.last_error)
        worker = weakref.ref(self.tab._worker)
        self.tab._worker.destroyed.connect(
            lambda *_: deleted_in.append(threading.get_ident()), Qt.ConnectionType.DirectConnection)
        self.may_finish.set()
        deadline = time.monotonic() + 10.0
        while (self.tab.job_is_running() or not deleted_in) and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.001)
        self.assertFalse(self.tab.job_is_running(), "the job did not end")
        self.assertNotIn(threading.get_ident(), self.ran_in, "the job must run in the background")
        self.assertEqual(deleted_in, [threading.get_ident()], "the window's thread must delete the job object")
        self.assertIsNone(worker(), "the job object must not outlive its job")
        self.assertTrue(self.tab.export_button.isEnabled())

    def test_job_counts_as_running_until_the_window_has_cleared_it(self):
        self.fail_job = False
        self.tab.output_edit.setText(os.path.join(self.folder, "report.pptx"))
        self.assertTrue(self.tab.export_report())
        self.may_finish.set()
        self.tab._thread.quit()
        self.assertTrue(self.tab._thread.wait(10000))
        # The thread has ended, but the window has not yet handled that.
        self.assertTrue(self.tab.job_is_running())
        self.assertFalse(self.tab.export_report())
        self.assertIn("already running", self.tab.last_error)
        deadline = time.monotonic() + 10.0
        while self.tab.job_is_running() and time.monotonic() < deadline:
            self.app.processEvents()
        self.assertFalse(self.tab.job_is_running())
        self.assertEqual(len(self.ran_in), 1)

    def test_powerpoint_export(self):
        self.tab.output_edit.setText(os.path.join(self.folder, "report.pptx"))
        self.check(self.tab.export_report)
        self.assertIn("PowerPoint report saved", self.tab.status_label.text())

    def test_the_job_is_told_whether_a_file_may_be_replaced(self):
        """A file that comes after the click must not count as one the user agreed to replace."""
        output = os.path.join(self.folder, "report.pptx")
        self.tab.output_edit.setText(output)
        self.check(self.tab.export_report)
        self.assertIs(self.options["overwrite"], False)
        with open(output, "wb"):
            pass
        for answer in (QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes):
            with patch.object(QMessageBox, "question", return_value=answer) as question:
                self.options = None
                self.may_finish.clear()
                if answer == QMessageBox.StandardButton.No:
                    self.assertFalse(self.tab.export_report())
                    self.assertIsNone(self.options)
                else:
                    self.check(self.tab.export_report)
                    self.assertIs(self.options["overwrite"], True)
                question.assert_called_once()

    def test_failed_powerpoint_export(self):
        self.tab.output_edit.setText(os.path.join(self.folder, "report.pptx"))
        self.check(self.tab.export_report, fails=True)
        self.assertIn("The job failed.", self.tab.last_error)

    def test_image_export(self):
        with patch.object(QFileDialog, "getExistingDirectory", return_value=self.folder):
            self.check(self.tab.export_images)
        self.assertIn("PNG images saved", self.tab.status_label.text())

    def test_powerpoint_check(self):
        with patch.object(workflow, "inspect_template", self.job):
            self.check(self.tab._check_presentation, fails=True)
        self.assertIn("PowerPoint export unavailable: The job failed.", self.tab.status_label.text())


if __name__ == "__main__":
    unittest.main()
