"""The lines of a gap, door or other line part: where each starts and ends, and how its 2-D drawing lies."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem

from .gaps import RIGHT_SIDE_COLOR, direction_words, right_of_drawing
from .model import UNIT_ABBREVIATIONS

_MOST_ROWS = 200


def _number(value, decimals):
    text = f"{value:.{decimals}f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text == "-0" else text


class LineTable(QTableWidget):
    """Lists the lines that carry a 2-D response along the skin."""

    def __init__(self, parent=None):
        super().__init__(0, 4, parent)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setSelectionMode(QAbstractItemView.NoSelection)
        self.setFocusPolicy(Qt.NoFocus)
        self.setWordWrap(False)
        self.verticalHeader().hide()
        header = self.horizontalHeader()
        header.setDefaultSectionSize(90)
        header.setSectionResizeMode(QHeaderView.ResizeToContents)
        header.setStretchLastSection(True)
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        header.setTextElideMode(Qt.ElideRight)
        color = QPixmap(12, 12)
        color.fill(QColor(RIGHT_SIDE_COLOR))
        self._mark = QIcon(color)
        self.hide()

    def set_lines(self, lines, units, *, flipped=False):
        """``lines`` are (name, vertices, outward directions at them) in the vehicle's units."""

        unit = f" ({UNIT_ABBREVIATIONS[units]})" if units else ""
        self.setHorizontalHeaderLabels(["Line", "Start" + unit, "End" + unit, "Right side of drawing"])
        side = self.horizontalHeaderItem(3)
        side.setIcon(self._mark)
        side.setToolTip(
            "The 2-D drawing stands across the line. This is where its right side points, halfway along. "
            "The 3-D view marks that side in this color, with an arrowhead at the end of the line.")
        shown = lines[:_MOST_ROWS]
        largest = max((abs(value) for _name, points, _facing in shown
                       for end in (points[0], points[-1]) for value in end), default=0.0)
        # About five digits for the largest number, such as 1.9983, 19.983 and 199.83.
        decimals = next((count for count in (4, 3, 2) if largest < 2.0 * 10.0 ** (4 - count)), 1)
        self.setRowCount(len(shown) + (len(lines) > len(shown)))
        for row, (name, points, facing) in enumerate(shown):
            side = direction_words(right_of_drawing(points, facing, flipped=flipped))
            ends = (", ".join(_number(value, decimals) for value in end) for end in (points[0], points[-1]))
            for column, text in enumerate((name, *ends, side)):
                self.setItem(row, column, QTableWidgetItem(text))
        if len(lines) > len(shown):
            for column, text in enumerate((f"{len(lines) - len(shown):,} more", "", "", "")):
                self.setItem(len(shown), column, QTableWidgetItem(text))
        self.setColumnHidden(0, len(lines) == 1)        # that is the part itself
        self.setVisible(bool(lines))
        self._fit()

    def _fit(self):
        """As high as its rows, up to six of them."""

        self.resizeRowsToContents()
        rows = sum(self.rowHeight(row) for row in range(min(self.rowCount(), 6)))
        header, frame = self.horizontalHeader(), 2 * self.frameWidth()
        scrolls = header.length() > self.width() - frame
        self.setFixedHeight(rows + header.sizeHint().height() + frame + (
            self.horizontalScrollBar().sizeHint().height() if scrolls else 0))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self._fit()
