"""The table of the parts list: rows in folders that open and close, and that parts are dragged into."""
from __future__ import annotations

from PySide6.QtCore import QItemSelection, QItemSelectionModel, QMimeData, QPointF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QDrag, QDragLeaveEvent, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QAbstractItemView, QTableWidget, QTableWidgetItem

NAME = 1                    # the column with the names
STEP = 14                   # a row in a folder begins this much farther to the right
SIZE = 12                   # of a part's dot and a folder's arrow
DRAGGED = "application/x-grim-parts"
DEPTH, IS_FOLDER, MOVABLE = Qt.ItemDataRole.UserRole, Qt.ItemDataRole.UserRole + 1, Qt.ItemDataRole.UserRole + 2


def _mark(depth, ratio, color, folder, closed):
    """The dot of a part, or the arrow of a folder, with the room before it."""

    picture = QPixmap(round((depth * STEP + SIZE) * ratio), round(SIZE * ratio))
    picture.setDevicePixelRatio(ratio)
    picture.fill(Qt.GlobalColor.transparent)
    painter = QPainter(picture)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.translate(depth * STEP, 0)
    if folder:
        painter.drawPolygon(QPolygonF([QPointF(*point) for point in (
            ((3.5, 1.5), (3.5, 10.5), (9.5, 6)) if closed else ((1.5, 3.5), (10.5, 3.5), (6, 9.5)))]))
    else:
        painter.drawEllipse(QPointF(SIZE / 2, SIZE / 2), 4.5, 4.5)
    painter.end()
    return picture


class PartsTable(QTableWidget):
    folder_clicked = Signal(int)        # its row: open or close it
    folder_opened = Signal(int, bool)   # with the arrow keys
    dropped = Signal(int)               # the row that the marked parts were dragged to, or -1

    def __init__(self, columns, parent=None):
        super().__init__(0, columns, parent)
        self._arrow_held, self._dragging, self._aim, self._drop = False, False, None, None
        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        self.setDropIndicatorShown(False)

    def make_room(self, depth):
        """For the names of parts that are this deep in folders."""

        self.setIconSize(QSize(depth * STEP + SIZE, SIZE))

    def mark(self, rows, current):
        """Select these rows, whichever keys are held at the moment."""

        select, flags = self.selectionModel(), QItemSelectionModel.SelectionFlag
        chosen, last = QItemSelection(), self.columnCount() - 1
        for row in rows:
            chosen.select(self.model().index(row, 0), self.model().index(row, last))
        select.setCurrentIndex(self.model().index(current, NAME), flags.NoUpdate)
        select.select(chosen, flags.ClearAndSelect)

    def name_item(self, label, color, *, depth=0, folder=False, closed=False, movable=True):
        """The cell with the name of a part or folder."""

        mark = _mark(depth, self.devicePixelRatioF(), color, folder, closed)
        icon = QIcon(mark)
        icon.addPixmap(mark if not folder else _mark(depth, self.devicePixelRatioF(), "#ffffff", folder, closed),
                       QIcon.Mode.Selected)             # a part keeps its color on the selected row
        item = QTableWidgetItem(icon, label)
        item.setToolTip(label)
        if folder:
            font = self.font()
            font.setBold(True)
            item.setFont(font)
        for role, value in ((DEPTH, depth), (IS_FOLDER, folder), (MOVABLE, movable)):
            item.setData(role, value)
        return item

    def _of(self, row, role):
        item = self.item(row, NAME) if row >= 0 else None
        return None if item is None else item.data(role)

    def marked_rows(self):
        return sorted(index.row() for index in self.selectionModel().selectedRows())

    def folder_row(self, row):
        """The row of the folder that something dropped on this row goes to, or -1."""

        if row < 0 or self._of(row, IS_FOLDER):
            return row
        depth = self._of(row, DEPTH) or 0
        return next((above for above in range(row, -1, -1)
                     if self._of(above, IS_FOLDER) and self._of(above, DEPTH) < depth), -1)

    # ---- open and close ----------------------------------------------------

    def _on_arrow(self, event):
        """The row of the folder whose arrow is at the pointer, or -1."""

        place = event.position().toPoint()
        item = self.itemAt(place)
        if event.button() != Qt.MouseButton.LeftButton or item is None or item.column() != NAME or not self._of(
                item.row(), IS_FOLDER):
            return -1
        end = self.visualItemRect(item).left() + self._of(item.row(), DEPTH) * STEP + SIZE + 6
        return item.row() if place.x() < end else -1

    def _pressed(self, event, otherwise):
        row = self._on_arrow(event)
        self._arrow_held = row >= 0
        if self._arrow_held:
            self.folder_clicked.emit(row)
        else:
            otherwise(event)

    def mousePressEvent(self, event):
        self._pressed(event, super().mousePressEvent)

    def mouseDoubleClickEvent(self, event):         # the second of two quick clicks
        self._pressed(event, super().mouseDoubleClickEvent)

    def mouseMoveEvent(self, event):
        # A held arrow would mark the rows that it passes. Without a button, Qt would give the keyboard to an eye
        # at the mouse, and so select its part.
        if event.buttons() and not self._arrow_held:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if not self._arrow_held:
            super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        opens = {Qt.Key.Key_Right: True, Qt.Key.Key_Left: False}.get(event.key())
        if opens is not None and self._of(self.currentRow(), IS_FOLDER):
            self.folder_opened.emit(self.currentRow(), opens)
        else:
            super().keyPressEvent(event)

    # ---- drag --------------------------------------------------------------

    def startDrag(self, _actions):
        if not any(self._of(row, MOVABLE) for row in self.marked_rows()):
            return
        data = QMimeData()
        data.setData(DRAGGED, b"parts")
        drag = QDrag(self)
        drag.setMimeData(data)
        self._dragging, self._drop = True, None
        drag.exec(Qt.DropAction.MoveAction)
        self._dragging = False
        self._aim_at(None)
        if self._drop is not None:              # only now, as the list is drawn again then
            self.dropped.emit(self._drop)

    def _aim_at(self, row):
        if row != self._aim:
            self._aim = row
            self.viewport().update()

    def _takes(self, event):
        """Rows of this list. Files are for the tab, which gets what is ignored here."""

        return self._dragging and event.mimeData().hasFormat(DRAGGED)

    def dragEnterEvent(self, event):
        if self._takes(event):
            event.setDropAction(Qt.DropAction.MoveAction)
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if not self._takes(event):
            event.ignore()
            return
        super().dragMoveEvent(event)            # which scrolls a long list
        self._aim_at(self.folder_row(self.rowAt(event.position().toPoint().y())))
        event.setDropAction(Qt.DropAction.MoveAction)
        event.accept()

    def dragLeaveEvent(self, event):
        self._aim_at(None)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        if not self._takes(event):
            event.ignore()
            return
        self._drop = self.folder_row(self.rowAt(event.position().toPoint().y()))
        QAbstractItemView.dragLeaveEvent(self, QDragLeaveEvent())       # which ends the scrolling
        event.setDropAction(Qt.DropAction.MoveAction)
        event.accept()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._aim is not None and self._aim >= 0:
            first, last = (self.visualRect(self.model().index(self._aim, column))
                           for column in (0, self.columnCount() - 1))
            painter = QPainter(self.viewport())
            painter.setPen(QPen(self.palette().highlight().color(), 2))
            painter.drawRect(first.united(last).adjusted(1, 1, -1, -1))
