"""Check that FREDDY's messages belong to the window in use, from which they take their colors."""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtWidgets import QApplication, QDialog, QMainWindow, QMessageBox
    from ibc.ui_controls import messagebox
except ImportError:
    QApplication = None


@unittest.skipIf(QApplication is None, 'PySide6 is not installed')
class Messages(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.window = QMainWindow()
        self.addCleanup(self.window.deleteLater)

    def parents(self, **options):
        found = []
        for show, method in (('showinfo', 'information'), ('showwarning', 'warning'),
                             ('showerror', 'critical'), ('askyesno', 'question')):
            with patch.object(QMessageBox, method) as message:
                getattr(messagebox, show)('Layer', 'Select a layer to remove.', **options)
                found.append(message.call_args.args[0])
        return found

    def test_a_message_belongs_to_the_window_in_use(self):
        dialog = QDialog(self.window)
        with patch.object(QApplication, 'activeWindow', return_value=dialog):
            self.assertEqual(self.parents(), [dialog] * 4)
            self.assertEqual(self.parents(parent=self.window), [self.window] * 4)

    def test_no_window_is_active_when_a_long_run_ends(self):
        with patch.object(QApplication, 'activeWindow', return_value=None), \
                patch.object(QApplication, 'topLevelWidgets', return_value=[QDialog(self.window), self.window]):
            self.assertEqual(self.parents(), [None] * 4)
            self.window.show()
            self.assertEqual(self.parents(), [self.window] * 4)


if __name__ == '__main__':
    unittest.main()
