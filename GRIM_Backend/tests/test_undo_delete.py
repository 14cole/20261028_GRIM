"""Check that deleting datasets, undoing it, and deleting again is safe."""
import os
import subprocess
import sys
import unittest
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QItemSelectionModel, QObject, Qt
from PySide6.QtWidgets import QAbstractItemView, QApplication, QTableWidget, QTableWidgetItem

from GRIM_Backend.ui.dataset_actions import DatasetOpsMixin


class DatasetTable(DatasetOpsMixin):
    """The real Delete and Undo Delete on a table without the rest of the window."""

    def __init__(self, names):
        self.status = SimpleNamespace(showMessage=lambda text: None)
        self.table = QTableWidget(0, 3)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.fill(names)

    def fill(self, names):
        for row, name in enumerate(names):
            self.table.insertRow(row)
            for column in range(2):  # the last cell stays empty
                item = QTableWidgetItem(f"{name}{column}")
                item.setData(Qt.UserRole, {"dataset": name})
                self.table.setItem(row, column, item)

    def _background_job_active(self):
        return False

    def _dataset_row_is_dirty(self, row):
        return False

    def _clear_param_lists(self):
        pass

    def select(self, *rows):
        self.table.clearSelection()
        for row in rows:
            self.table.selectionModel().select(
                self.table.model().index(row, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)

    def items(self):
        return [[self.table.item(row, column) for column in range(3)] for row in range(self.table.rowCount())]


def repeat_delete_and_undo(rounds):
    """In one table, delete, undo and delete again, then create Qt objects as an import does."""
    app = QApplication([])
    window, objects = DatasetTable(""), []
    for _ in range(rounds):
        window.fill("AB")
        window.select(0, 1)
        window._delete_selected_datasets()
        window._undo_last_deleted_datasets()
        window.select(0, 1)
        window._delete_selected_datasets()
        objects = [QObject() for _ in range(200)]  # alive during the next round
    del objects
    app.processEvents()


class UndoDelete(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_undo_returns_the_same_rows_to_their_places(self):
        for rows in ((0,), (3,), (0, 2), (1, 2, 3), (0, 1, 2, 3)):
            with self.subTest(rows=rows):
                window = DatasetTable("ABCD")
                before = window.items()
                for _ in range(2):
                    window.select(*rows)
                    window._delete_selected_datasets()
                    kept = [name for row, name in enumerate("ABCD") if row not in rows]
                    self.assertEqual([row[0].text() for row in window.items()], [f"{name}0" for name in kept])
                    window._undo_last_deleted_datasets()
                    for row, expected in zip(window.items(), before, strict=True):
                        for item, original in zip(row, expected, strict=True):
                            self.assertIs(item, original)
                    self.assertEqual([row[1].data(Qt.UserRole)["dataset"] for row in window.items()], list("ABCD"))

    def test_selected_rows_are_never_empty_while_deleting(self):
        window, seen = DatasetTable("ABCD"), []
        window.select(0, 1, 3)
        window.table.itemSelectionChanged.connect(lambda: seen.extend(
            window.table.item(index.row(), 0) is None for index in window.table.selectionModel().selectedRows()))
        window._delete_selected_datasets()
        self.assertTrue(seen)
        self.assertNotIn(True, seen)

    @unittest.skipIf(sys.platform == "linux" and sys.version_info[:2] == (3, 11),
                     "PySide6 itself fails after many rounds here")
    def test_the_program_survives_many_rounds(self):
        # A crash ends the whole process, so the rounds run in one of their own.
        # With one allocator for Python and Qt, freed items are soon reused.
        environment = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, sys.path)), PYTHONMALLOC="malloc")
        done = subprocess.run([sys.executable, "-c", f"import {__name__} as t; t.repeat_delete_and_undo(3000)"],
                              env=environment, capture_output=True, text=True, timeout=300)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
