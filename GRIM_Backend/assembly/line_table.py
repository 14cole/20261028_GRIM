"""The lines of a gap, door or other line part: where each starts and ends, and how its 2-D drawing lies."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QHeaderView, QLabel, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .gaps import RIGHT_SIDE_COLOR, edge_names, right_side_words
from .model import UNIT_ABBREVIATIONS

FROM_CORNERS = "Edges GRIM draws from your corners"
FROM_ENDS = "Line GRIM draws from your start and end"
_MOST_ROWS = 200


def _number(value, decimals):
    text = f"{value:.{decimals}f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text == "-0" else text


class LineList(QWidget):
    """What GRIM made of the places that were entered: a title and the table of the lines."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.title = QLabel(self)
        self.title.setWordWrap(True)
        self.table = LineTable(self)
        layout.addWidget(self.title)
        layout.addWidget(self.table)
        self.hide()

    def set_lines(self, lines, units, title, *, door=False, flipped=False, left_out=()):
        """``lines`` are (name, vertices, outward directions there), in the vehicle's units.

        The four edges of a ``door`` are named by their place. Names in ``left_out`` are not listed.
        """

        used = [number for number, line in enumerate(lines) if line[0] not in left_out]
        shown = used[:_MOST_ROWS]
        if door and lines:
            names = edge_names([line[1] for line in lines])
            sides = right_side_words([line[1:] for line in lines], door=True, flipped=flipped)
        else:
            names = {number: str(lines[number][0]).replace("_", " ") for number in shown}
            sides = dict(zip(shown, right_side_words([lines[number][1:] for number in shown], flipped=flipped)))
        self.title.setText(title)
        self.table.set_rows([(names[number], lines[number][1], sides[number]) for number in shown], units,
                            kind="Edge" if door else "Line", more=len(used) - len(shown))
        self.table.setColumnHidden(0, len(lines) == 1)      # that is the part itself
        self.table.fit()
        self.setVisible(bool(used))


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

    def set_rows(self, rows, units, *, kind, more):
        """``rows`` are (name, vertices, right side of the drawing), and ``more`` lines are not among them."""

        unit = f" ({UNIT_ABBREVIATIONS[units]})" if units else ""
        self.setHorizontalHeaderLabels([kind, "Start" + unit, "End" + unit, "Right side of drawing"])
        side = self.horizontalHeaderItem(3)
        side.setIcon(self._mark)
        side.setToolTip(
            f"The 2-D drawing stands across the {kind.lower()}. This is what its right side is toward, halfway "
            f"along. The 3-D view marks that side in this color, with an arrowhead at the end of the {kind.lower()}.")
        largest = max((abs(value) for _name, points, _side in rows
                       for end in (points[0], points[-1]) for value in end), default=0.0)
        # About five digits for the largest number, such as 1.9983, 19.983 and 199.83.
        decimals = next((count for count in (4, 3, 2) if largest < 2.0 * 10.0 ** (4 - count)), 1)
        self.setRowCount(len(rows) + (more > 0))
        for row, (name, points, side) in enumerate(rows):
            ends = (", ".join(_number(value, decimals) for value in end) for end in (points[0], points[-1]))
            for column, text in enumerate((name, *ends, side)):
                self.setItem(row, column, QTableWidgetItem(text))
        if more:
            for column, text in enumerate((f"{more:,} more", "", "", "")):
                self.setItem(len(rows), column, QTableWidgetItem(text))

    def fit(self):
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
            self.fit()
