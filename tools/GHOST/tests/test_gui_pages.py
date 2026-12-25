"""The pages that GHOST's tab shows.

    python -m unittest tests.test_gui_pages      # from the GHOST folder
"""
import os
from pathlib import Path
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from ghost_backend.ui.app import GhostWorkspace
except ImportError as error:
    raise unittest.SkipTest(f"The desktop interface is not installed: {error}")


class Pages(unittest.TestCase):
    def test_line_expansion_is_hidden(self):
        app = QApplication.instance() or QApplication([])
        ghost = GhostWorkspace()
        ghost.show()
        self.addCleanup(ghost.close)
        app.processEvents()
        self.assertEqual([ghost.tabText(i) for i in range(ghost.count()) if ghost.isTabVisible(i)], ["Geometry", "Solver"])
        for page in (ghost.solver_tab, ghost.geometry_tab):
            QTest.keyClick(ghost, Qt.Key_Tab, Qt.ControlModifier)
            self.assertIs(ghost.currentWidget(), page)


if __name__ == "__main__":
    unittest.main()
