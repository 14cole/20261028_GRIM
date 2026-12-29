"""The eyes of the parts list: what the 3-D view leaves out, with no change to the vehicle."""

from __future__ import annotations

from PySide6.QtCore import QObject, QSize, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QTableWidgetItem, QToolButton

from GRIM_Backend.po.entries import _eye, _picture

_SIZE = 16
_PLAIN = "QToolButton { border: none; background: transparent; padding: 0px; min-height: 0px; }"


class PartEyes(QObject):
    """An eye in each row of the parts list, and one in the header for all features at once.

    A part has the key ``(kind, name)``. One that the view does not draw has no eye. That of a folder
    is for all parts in it, and shut when none of them shows. What is hidden stays hidden when the
    vehicle is drawn again, until the part is gone.
    """

    changed = Signal()

    def __init__(self, table, column):
        super().__init__(table)
        self._table, self._column = table, column
        self._rows, self._buttons = [], []
        self._drawn, self._hidden = frozenset(), frozenset()
        self._ink, self._ink_shut = "#dbeafe", "#94a3b8"
        self._head = QTableWidgetItem()
        table.setHorizontalHeaderItem(column, self._head)
        table.horizontalHeader().sectionClicked.connect(
            lambda section: self.toggle_features() if section == column else None)

    def hidden(self):
        """The keys of the parts that the view leaves out."""

        return self._hidden

    def set_hidden(self, keys):
        """Hide these parts and show the others."""

        keys = frozenset(keys)
        if keys != self._hidden:
            self._hidden = keys
            self.draw()
            self.changed.emit()

    def toggle(self, *keys):
        """Hide these parts, or show them if none of them shows."""

        keys = frozenset(keys)
        self.set_hidden(self._hidden - keys if keys & self._drawn <= self._hidden else self._hidden | keys)

    def toggle_features(self):
        """Show everything, or if nothing is hidden, hide all parts but the body."""

        if self._hidden & self._drawn:
            self.set_hidden(())
        else:
            self.set_hidden(self._features())

    def set_drawn(self, keys):
        """Tell which parts the view draws, or would draw if they were not hidden."""

        keys = frozenset(keys)
        if keys != self._drawn:
            self._drawn = keys
            self.draw()

    def follow(self, palette):
        self._ink, self._ink_shut = str(palette["text"]), str(palette["muted"])
        self.draw()

    def fill(self, rows, parts):
        """Put an eye in each row; ``rows`` tell their label and the keys of the ``parts`` that they stand for."""

        for button in self._buttons:
            button.hide()                       # Qt deletes a replaced one a little later
        self._rows, self._buttons = list(rows), []
        for row, (_label, keys) in enumerate(self._rows):
            button = QToolButton()
            self._buttons.append(button)
            button.setStyleSheet(_PLAIN)
            button.setIconSize(QSize(_SIZE, _SIZE))
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            button.clicked.connect(lambda _on=False, keys=keys: self.toggle(*keys))
            self._table.setItem(row, self._column, QTableWidgetItem())
            self._table.setCellWidget(row, self._column, button)
        # Not told: a hidden part that was removed would show until the vehicle is drawn again.
        self._hidden &= set(parts)
        self.draw()

    def draw(self):
        """Draw the eyes for what is hidden, the theme and the selected row."""

        ratio = self._table.devicePixelRatioF()
        picture = lambda color, shut: QIcon(_picture(_SIZE, ratio, lambda painter: _eye(painter, color, shut)))
        looks = {}
        marked = {index.row() for index in self._table.selectionModel().selectedRows()}
        for row, ((label, keys), button) in enumerate(zip(self._rows, self._buttons)):
            drawn = self._drawn.intersection(keys)
            shut = bool(drawn) and drawn <= self._hidden
            color = "#ffffff" if row in marked else self._ink_shut if shut else self._ink
            if (color, shut) not in looks:
                looks[color, shut] = picture(color, shut)
            button.setEnabled(bool(drawn))
            button.setIcon(looks[color, shut] if drawn else QIcon())
            button.setAccessibleName(f"{'Show' if shut else 'Hide'} {label}" if drawn else "")
            button.setToolTip("" if not drawn else "Show it in the 3-D view" if shut
                              else "Hide it in the 3-D view. It still counts in the vehicle.")
        some = bool(self._hidden & self._drawn)
        there = some or bool(self._features())
        self._head.setIcon(picture(self._ink, some) if there else QIcon())
        self._head.setToolTip("" if not there else "Show all parts" if some
                              else "Hide all parts but the body. They still count in the vehicle.")

    def _features(self):
        return frozenset(key for key in self._drawn if key[0] != "body")
