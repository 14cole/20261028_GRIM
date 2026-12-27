"""Whether a round part that GHOST solved lying on its side is stood up. Only the user knows."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QWidget


class StandUpChoice(QWidget):
    """What the file says of the part, with a check box to turn it."""

    changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.said = QLabel(self)
        self.box = QCheckBox("Stand it up", self)
        self.box.setToolTip(
            "Turns the part so that its axis points out of the skin. The end that GHOST shows at azimuth 0, the top "
            "of the drawing, points outward. Leave it unchecked if you turned the part already.")
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        row.addWidget(self.said)
        row.addWidget(self.box)
        row.addStretch(1)
        self.show_state(False, True)
        self.box.toggled.connect(self.changed)

    def show_state(self, on, lies):
        """``lies`` is whether the file says that the part lies on its side."""

        self.said.setText("GHOST solved this part lying on its side." if lies else
                          "This file doesn't say that the part lies on its side.")
        blocked = self.box.blockSignals(True)
        self.box.setChecked(on)
        self.box.blockSignals(blocked)
