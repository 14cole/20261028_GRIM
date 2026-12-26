"""Check that files dropped on the window stay in their folder, also with Shift held."""
import unittest
from unittest.mock import Mock

import numpy as np
from PySide6.QtCore import QByteArray, QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent

from GRIM_Backend.assembly.tree import MIME_BRANCH, MIME_DATASET
from GRIM_Backend.datasets.grid import RcsGrid
from test_plot_window import WindowTestCase

COPY, MOVE, LINK = Qt.DropAction.CopyAction, Qt.DropAction.MoveAction, Qt.DropAction.LinkAction


class DroppedFiles(WindowTestCase):
    def setUp(self):
        super().setUp()
        self.file = self.folder / "target.grim"
        RcsGrid([0.0, 1.0], [0.0], [9.0, 10.0], ["VV"], rcs=np.ones((2, 1, 2, 1), complex),
                units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}).save(self.file)

    def drag(self, widget, offered, keys):
        """Drag the file over the widget and drop it there, as the system does: the answers of the window."""
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(self.file))])
        place, answers = QPointF(widget.mapTo(self.window, widget.rect().center())), []
        for kind in (QDragEnterEvent, QDragMoveEvent, QDropEvent):
            event = kind(place if kind is QDropEvent else place.toPoint(), offered, mime, Qt.LeftButton, keys)
            if kind is QDragMoveEvent and answers[-1] is not None:  # Qt goes on with the last answer
                event.setDropAction(answers[-1])
                event.accept()
            self.app.sendEvent(self.window.windowHandle(), event)
            answers.append(event.dropAction() if event.isAccepted() else None)
        return answers

    def places(self):
        return {"plot": self.window.plot_canvas, "datasets": self.window.table.viewport(),
                "parameters": self.window.list_az.viewport()}

    def test_the_answer_is_always_copy(self):
        for name, widget in self.places().items():
            for offered, keys in ((COPY | MOVE | LINK, Qt.ShiftModifier), (COPY | MOVE | LINK, Qt.NoModifier),
                                  (COPY | MOVE | LINK, Qt.ControlModifier), (COPY, Qt.NoModifier)):
                with self.subTest(place=name, keys=keys, offered=offered):
                    rows = self.window.table.rowCount()
                    self.assertEqual(self.drag(widget, offered, keys), [COPY] * 3)
                    self.assertTrue(self.wait(lambda: self.window.table.rowCount() == rows + 1))
                    self.settle()

    def test_a_source_that_only_moves_is_refused(self):
        for name, widget in self.places().items():
            with self.subTest(place=name):
                self.assertEqual(self.drag(widget, MOVE, Qt.NoModifier), [None] * 3)
                self.assertEqual(self.drag(widget, LINK, Qt.NoModifier), [LINK] * 3)  # removes nothing
                self.settle()

    def test_drags_of_rows_and_branches_stay_as_they_were(self):
        table = self.window.table
        for source, kind in ((table, MIME_DATASET), (object(), MIME_BRANCH)):
            mime = QMimeData()
            mime.setData(kind, QByteArray(b"name"))
            for handler in (table.dragEnterEvent, table.dragMoveEvent, table.dropEvent):
                with self.subTest(kind=kind, handler=handler.__name__):
                    table._pending_drag_rows = [0]
                    event = Mock(spec=QDropEvent)
                    event.source.return_value, event.mimeData.return_value = source, mime
                    event.position.return_value = QPointF(5.0, 5.0)
                    handler(event)
                    event.acceptProposedAction.assert_called_once_with()
                    event.setDropAction.assert_not_called()


if __name__ == "__main__":
    unittest.main()
