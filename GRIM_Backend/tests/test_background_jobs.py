"""Check that the window, not the job's own thread, deletes a finished dataset job.

A job that deletes itself in its own thread can freeze GRIM. The freeze needs
bad timing, so this checks the thread instead of waiting for one.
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
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QApplication

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow


class JobDeletion(unittest.TestCase):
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
        deadline = time.monotonic() + 20.0
        while self.window._background_worker is not None or self.window._background_job_active():
            self.assertLess(time.monotonic(), deadline, "the job did not end")
            self.app.processEvents()
            time.sleep(0.002)
        self.app.processEvents()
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
        path = self.folder / "opened.grim"
        RcsGrid(np.arange(5.0), [0.0], [10.0], ["HH"], rcs=np.ones((5, 1, 1, 1), complex),
                units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}).save(str(path))
        self.window._handle_files_dropped([str(path)])
        self.finish()
        self.assertEqual(self.window.table.rowCount(), 1)


if __name__ == "__main__":
    unittest.main()
