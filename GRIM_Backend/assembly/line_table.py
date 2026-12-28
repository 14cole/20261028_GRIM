"""The lines of a line part: where each starts and ends, how its 2-D drawing lies, and how far it is off."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QPixmap
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem

from . import status_colors
from .line_points import RIGHT_SIDE_COLOR, plain, right_side_words
from .model import UNIT_ABBREVIATIONS

_MOST_ROWS = 200


def fit_height(table, most):
    """Make a table as high as its rows, up to ``most`` of them."""

    rows = sum(table.rowHeight(row) for row in range(min(table.rowCount(), most)))
    header, frame = table.horizontalHeader(), 2 * table.frameWidth()
    scrolls = header.length() > table.width() - frame
    table.setFixedHeight(rows + header.sizeHint().height() + frame + (
        table.horizontalScrollBar().sizeHint().height() if scrolls else 0))


class LineTable(QTableWidget):
    """Lists the lines that carry a 2-D response along the surface."""

    def __init__(self, parent=None):
        super().__init__(0, 5, parent)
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
        header.setTextElideMode(Qt.ElideNone)
        self.hide()

    def set_lines(self, lines, units, *, flipped=False, left_out=(), off=None, limit=0.0):
        """``lines`` are (name, vertices, outward directions there), in the vehicle's units.

        Names in ``left_out`` are not listed. ``off`` gives how far each line is off the surface
        by its name, in the same units, and those beyond the ``limit`` stand out.
        """

        used = [number for number, line in enumerate(lines) if line[0] not in left_out]
        shown = used[:_MOST_ROWS]
        whole = lines if len(lines) <= _MOST_ROWS else [lines[number] for number in shown]
        sides = dict(zip(range(len(lines)) if whole is lines else shown,
                         right_side_words([line[1:] for line in whole], flipped=flipped)))
        unit = f" ({UNIT_ABBREVIATIONS[units]})" if units else ""
        self.setHorizontalHeaderLabels(
            ["Line", "Start" + unit, "End" + unit, "Right side\nof drawing", "Off the\nsurface" + unit])
        mark = QPixmap(12, 12)
        mark.fill(QColor(status_colors.shade(RIGHT_SIDE_COLOR)))
        self.horizontalHeaderItem(3).setIcon(QIcon(mark))
        self.horizontalHeaderItem(3).setToolTip(
            "The 2-D drawing stands across the line. This is what its right side is toward, halfway along. "
            "The 3-D view marks that side in this color, with an arrowhead at the end of the line.")
        self.horizontalHeaderItem(4).setToolTip("Where the line is farthest above or below the surface of the body.")
        ends = {number: (lines[number][1][0], lines[number][1][-1]) for number in shown}
        largest = max((abs(value) for pair in ends.values() for end in pair for value in end), default=0.0)
        # About five digits for the largest number, such as 1.9983, 19.983 and 199.83.
        decimals = next((count for count in (4, 3, 2) if largest < 2.0 * 10.0 ** (4 - count)), 1)
        more = len(used) - len(shown)
        self.setRowCount(len(shown) + (more > 0))
        for row, number in enumerate(shown):
            start, end = (", ".join(plain(value, decimals) for value in place) for place in ends[number])
            away = None if off is None else off.get(lines[number][0])
            for column, text in enumerate((
                    str(lines[number][0]).replace("_", " "), start, "back at the start" if start == end else end,
                    sides[number], "" if away is None else plain(abs(away), max(decimals, 3)))):
                item = QTableWidgetItem(text)
                if column == 4 and away is not None and abs(away) > limit:
                    item.setForeground(QBrush(QColor(status_colors.todo())))
                self.setItem(row, column, item)
        if more:
            for column, text in enumerate((f"{more:,} more", "", "", "", "")):
                self.setItem(len(shown), column, QTableWidgetItem(text))
        self.setColumnHidden(0, len(lines) == 1)        # that is the part itself
        self.setColumnHidden(4, off is None)
        self.fit()
        self.setVisible(bool(used))

    def fit(self):
        """As high as its rows, up to six of them."""

        self.resizeRowsToContents()
        fit_height(self, 6)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self.fit()
