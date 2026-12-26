"""Check how a dataset job ends.

The window, not the job's own thread, must delete it: a job that deletes itself
in its own thread can freeze GRIM. The freeze needs bad timing, so this checks
the thread instead of waiting for one. Until the window has cleared the job
away, no other job may start, or it would be cleared away in its place.
"""
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PySide6.QtCore import QSettings, Qt, QThread
from PySide6.QtWidgets import QApplication

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow


class JobTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.window = GrimCutWindow(settings=QSettings(str(self.folder / "grim.ini"), QSettings.IniFormat))
        self.addCleanup(self.window.deleteLater)
        self.addCleanup(self.window._dispose_native_plot_snapshots)

    def wait(self):
        deadline = time.monotonic() + 20.0
        while self.window._background_worker is not None or self.window._background_job_active():
            self.assertLess(time.monotonic(), deadline, "the job did not end")
            self.app.processEvents()
            time.sleep(0.002)
        self.app.processEvents()

    def save_dataset(self):
        path = self.folder / "opened.grim"
        RcsGrid(np.arange(5.0), [0.0], [10.0], ["HH"], rcs=np.ones((5, 1, 1, 1), complex),
                units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}).save(str(path))
        return str(path)


class NextJob(JobTestCase):
    def end_the_thread_of_a_job(self):
        """Stop where the thread has ended and the window has not noticed yet."""
        results = []
        self.assertTrue(self.window._start_background_callable("First", lambda: "first", results.append))
        thread = self.window._background_worker_thread
        thread.quit()
        self.assertTrue(thread.wait(20_000))
        return results

    def test_an_operation_waits_until_the_last_job_is_cleared_away(self):
        results = self.end_the_thread_of_a_job()
        self.assertFalse(self.window._start_background_callable("Second", lambda: "second", results.append))
        self.assertIn("First is still running", self.window.status.currentMessage())
        self.wait()
        self.assertEqual(results, ["first"])
        self.assertTrue(self.window._start_background_callable("Second", lambda: "second", results.append))
        self.wait()
        self.assertEqual(results, ["first", "second"])

    def test_a_file_dropped_at_that_moment_opens_afterwards(self):
        self.end_the_thread_of_a_job()
        self.window._handle_files_dropped([self.save_dataset()])
        self.wait()
        self.assertEqual(self.window.table.rowCount(), 1)

    def test_a_thread_that_cannot_start_leaves_the_window_usable(self):
        with patch("GRIM_Backend.ui.dataset_actions.QThread.start"):
            self.assertFalse(self.window._start_background_callable("Job", lambda: 1, self.fail))
        self.assertFalse(self.window._background_job_active())
        self.assertFalse(self.window.dataset_job_progress.isVisibleTo(self.window))
        self.assertIn("Job could not start", self.window.status.currentMessage())
        results = []
        self.assertTrue(self.window._start_background_callable("Job", lambda: 7, results.append))
        self.wait()
        self.assertEqual(results, [7])

    def drop_file_without_a_thread(self, refused):
        """The system refuses the first ``refused`` threads."""
        start, calls = QThread.start, []

        def limited(thread, *arguments):
            calls.append(thread)
            if len(calls) > refused:
                start(thread, *arguments)
        with patch("GRIM_Backend.ui.dataset_actions.QThread.start", limited):
            self.window._handle_files_dropped([self.save_dataset()])
            self.assertEqual(len(self.window._pending_import_batches), 1)
            deadline = time.monotonic() + 20.0
            while self.window._pending_import_batches:
                self.assertLess(time.monotonic(), deadline, "the file stays in the queue")
                self.app.processEvents()
                time.sleep(0.002)
            self.wait()

    def test_a_file_opens_when_its_thread_can_start_a_second_later(self):
        self.drop_file_without_a_thread(1)
        self.assertEqual(self.window.table.rowCount(), 1)

    def test_a_file_that_gets_no_thread_leaves_the_window_usable(self):
        self.drop_file_without_a_thread(2)
        self.assertEqual(self.window.table.rowCount(), 0)
        self.assertIn("Could not open opened.grim", self.window.status.currentMessage())
        self.window._handle_files_dropped([str(self.folder / "opened.grim")])
        self.wait()
        self.assertEqual(self.window.table.rowCount(), 1)


class JobDeletion(JobTestCase):
    def setUp(self):
        super().setUp()
        self.started, self.deleted_by = [], []
        start = self.window._try_start_background_job

        def watched(name, worker):
            # A direct connection runs in the thread that deletes the worker.
            worker.destroyed.connect(lambda *_: self.deleted_by.append(threading.get_ident()),
                                     Qt.ConnectionType.DirectConnection)
            self.started.append(name)
            return start(name, worker)
        watch = patch.object(self.window, "_try_start_background_job", watched)
        watch.start()
        self.addCleanup(watch.stop)

    def finish(self):
        self.wait()
        self.assertEqual(len(self.started), 1)
        self.assertEqual(self.deleted_by, [threading.get_ident()])

    def test_operation(self):
        results = []
        self.assertTrue(self.window._start_background_callable("Job", lambda: 7, results.append))
        self.finish()
        self.assertEqual(results, [7])

    def test_failed_operation(self):
        def fail():
            raise ValueError("no such band")
        self.assertTrue(self.window._start_background_callable("Job", fail, self.fail))
        self.finish()
        self.assertIn("no such band", self.window.status.currentMessage())

    def test_cancelled_operation(self):
        release = threading.Event()
        self.assertTrue(self.window._start_background_callable("Job", lambda: release.wait(20.0), self.fail))
        self.window._cancel_background_job()
        release.set()
        self.finish()

    def test_opening_a_file(self):
        self.window._handle_files_dropped([self.save_dataset()])
        self.finish()
        self.assertEqual(self.window.table.rowCount(), 1)


if __name__ == "__main__":
    unittest.main()
