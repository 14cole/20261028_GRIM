"""Check that FREDDY's messages belong to the main window in use, from which they take their colors."""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication, QDialog, QMainWindow, QMessageBox, QProgressDialog, QWidget
    from shiboken6 import isValid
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

    def test_a_message_belongs_to_the_main_window_in_use(self):
        page = QWidget()
        self.window.setCentralWidget(page)
        dialog = QDialog(page)
        for active in (self.window, dialog, QDialog(dialog)):
            with patch.object(QApplication, 'activeWindow', return_value=active):
                self.assertEqual(self.parents(), [self.window] * 4)
                self.assertEqual(self.parents(parent=dialog), [dialog] * 4)

    def test_a_progress_window_does_not_take_the_message_with_it(self):
        progress, messages = QProgressDialog('Combining response grids…', 'Cancel', 0, 0, self.window), []

        def information(parent, title, text):
            messages.append(QMessageBox(QMessageBox.Icon.Information, title, text, parent=parent))
            messages[0].show()
            progress.close()
            progress.deleteLater()
            self.app.sendPostedEvents(progress, QEvent.Type.DeferredDelete)
        with patch.object(QApplication, 'activeWindow', return_value=progress), \
                patch.object(QMessageBox, 'information', information):
            messagebox.showinfo('Material Mix', 'The search is done.')
        self.assertFalse(isValid(progress))
        self.assertTrue(isValid(messages[0]))
        self.assertTrue(messages[0].isVisible())

    def test_no_window_is_active_when_a_long_run_ends(self):
        with patch.object(QApplication, 'activeWindow', return_value=None), \
                patch.object(QApplication, 'topLevelWidgets', return_value=[QDialog(self.window), self.window]):
            self.assertEqual(self.parents(), [None] * 4)
            self.window.show()
            self.assertEqual(self.parents(), [self.window] * 4)


if __name__ == '__main__':
    unittest.main()
