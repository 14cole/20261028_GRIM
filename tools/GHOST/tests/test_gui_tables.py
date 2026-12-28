"""The titles of the columns in the table of segments are whole.

    python -m unittest tests.test_gui_tables      # from the GHOST folder
"""
import os
from pathlib import Path
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    from PySide6.QtWidgets import QApplication, QMainWindow
    from ghost_backend.ui.geometry import GeometryTab
except ImportError as error:
    raise unittest.SkipTest(f"The desktop interface is not installed: {error}")


class ColumnTitles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def settle(self):
        for _ in range(20):
            self.app.processEvents()

    def give_width(self, table, width):
        """Make the window so wide that the table has this width for its columns."""
        self.settle()
        self.window.resize(self.window.width() + width - table.viewport().width(), 700)
        self.settle()
        self.assertEqual(table.viewport().width(), width)

    def widths(self, table):
        """The widths of all columns, after a check that no title is cut."""
        header = table.horizontalHeader()
        columns = [column for column in range(table.columnCount()) if not table.isColumnHidden(column)]
        for column in columns:
            self.assertGreaterEqual(header.sectionSize(column), header.sectionSizeHint(column),
                                    table.horizontalHeaderItem(column).text())
        return [header.sectionSize(column) for column in columns]

    def test_segments(self):
        page = GeometryTab()
        page.table.setColumnHidden(5, False)
        table, self.window = page.table, QMainWindow()
        self.window.setCentralWidget(table)         # alone in the window, so that the test can choose its width
        self.window.show()
        self.addCleanup(self.window.close)
        for style in ("", "QHeaderView::section { padding: 6px; }"):        # another theme
            self.window.setStyleSheet(style)
            self.settle()
            self.widths(table)
            titles = [table.horizontalHeader().sectionSizeHint(column) for column in range(6)]
            for spare in (5, 60):
                with self.subTest(style=style, spare=spare):
                    self.give_width(table, sum(titles) + spare)
                    self.assertEqual(sum(self.widths(table)), sum(titles) + spare)
            with self.subTest(style=style, spare="enough for equal widths"):
                self.give_width(table, titles[2] + 5 * max(titles) + 5)
                panels, *widths = sorted(self.widths(table))
                self.assertEqual(panels, titles[2])
                self.assertLessEqual(max(widths) - min(widths), 1)
        with self.subTest("a scroll bar takes some of the width"):
            self.give_width(table, sum(titles) + 60)
            table.setRowCount(200)
            self.settle()
            self.assertLess(table.viewport().width(), sum(titles) + 60)
            self.widths(table)


if __name__ == "__main__":
    unittest.main()
