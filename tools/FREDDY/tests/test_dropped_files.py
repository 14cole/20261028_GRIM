"""Check that files dropped on FREDDY's windows stay in their folder, also with Shift held."""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
    from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
    from PySide6.QtWidgets import QApplication
    from ibc.converter_dialog import FileConverterDialog
    from ibc.material_explorer import MaterialExplorerWidget
except ImportError:
    QApplication = None


@unittest.skipIf(QApplication is None, 'PySide6 is not installed')
class DroppedFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.files = [Path(folder.name, name) for name in ('one.csv', 'two.csv')]
        for file in self.files:
            file.write_text('frequency_ghz,eps_real,eps_imag,mu_real,mu_imag\n8,3,-0.1,1,0\n9,3,-0.1,1,0\n')

    def drag(self, window, offered, keys, files):
        """Drag files over the window and drop them there, as the system does: its answers."""
        self.addCleanup(window.deleteLater)
        window.show()
        self.app.processEvents()
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(file)) for file in files])
        place, answers = QPointF(window.rect().center()), []
        for kind in (QDragEnterEvent, QDragMoveEvent, QDropEvent):
            event = kind(place if kind is QDropEvent else place.toPoint(), offered, mime, Qt.LeftButton, keys)
            if kind is QDragMoveEvent and answers[-1] is not None:  # Qt goes on with the last answer
                event.setDropAction(answers[-1])
                event.accept()
            self.app.sendEvent(window.windowHandle(), event)
            answers.append(event.dropAction() if event.isAccepted() else None)
        window.close()
        return answers

    def test_the_answer_is_always_copy(self):
        copy, move, link = Qt.DropAction.CopyAction, Qt.DropAction.MoveAction, Qt.DropAction.LinkAction
        for offered, keys, expected in ((copy | move | link, Qt.ShiftModifier, copy), (copy | move | link, Qt.NoModifier, copy),
                                        (copy, Qt.NoModifier, copy), (link, Qt.NoModifier, link), (move, Qt.NoModifier, None)):
            with self.subTest(offered=offered, keys=keys):
                converter = FileConverterDialog()
                self.assertEqual(self.drag(converter, offered, keys, self.files[:1]), [expected] * 3)
                explorer = MaterialExplorerWidget()
                self.assertEqual(self.drag(explorer, offered, keys, self.files), [expected] * 3)
                if expected is not None:
                    self.assertEqual(Path(converter.path_edit.text()), self.files[0])
                    self.assertEqual(len(explorer.model.sources), 2)

    def test_files_that_are_not_used_are_not_taken(self):
        everything = Qt.DropAction.CopyAction | Qt.DropAction.MoveAction
        # The converter takes one file. Two show that only when they are dropped.
        self.assertIsNone(self.drag(FileConverterDialog(), everything, Qt.ShiftModifier, self.files)[-1])
        self.assertEqual(self.drag(FileConverterDialog(importing=True), everything, Qt.ShiftModifier, self.files[:1]), [None] * 3)
        other = self.files[0].with_suffix('.txt')
        self.assertEqual(self.drag(MaterialExplorerWidget(), everything, Qt.ShiftModifier, [other]), [None] * 3)


if __name__ == '__main__':
    unittest.main()
