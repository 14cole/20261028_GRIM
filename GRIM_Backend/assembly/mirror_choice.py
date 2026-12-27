"""Whether a part gets a mirror image too, and across which axis."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QRadioButton, QWidget

from .values import MIRROR_AXES


class MirrorChoice(QWidget):
    """A check box with a radio button for each axis. Which side is left depends on how the body is turned."""

    changed = Signal(object)    # the axis, or False

    def __init__(self, each, parent=None):
        super().__init__(parent)
        self.setObjectName("mirrorChoice")      # the themes draw its buttons
        self.setToolTip(
            f"Adds the mirror image of each {each}. A {each} on the plane between, or one whose image is in "
            "the CSV too, still counts once.")
        self.box = QCheckBox("Mirror", self)
        self.axes = {axis: QRadioButton(f"{axis} \u2192 \u2212{axis}", self) for axis in MIRROR_AXES}
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        for button in (self.box, *self.axes.values()):
            row.addWidget(button)
        row.addStretch(1)
        self.show_axis(False)
        self.box.toggled.connect(self._box_toggled)
        for button in self.axes.values():
            button.toggled.connect(lambda on: self.changed.emit(self.axis()) if on else None)

    def axis(self):
        """The axis, or False without a mirror image."""

        return self.box.isChecked() and next(axis for axis, button in self.axes.items() if button.isChecked())

    def show_axis(self, axis, proposed="x"):
        """Show this axis, or for False no mirror image and the axis that a click would take."""

        blocked = self.blockSignals(True)
        self.axes[axis or proposed].setChecked(True)
        self.box.setChecked(bool(axis))
        self._box_toggled(bool(axis))
        self.blockSignals(blocked)

    def _box_toggled(self, on):
        for button in self.axes.values():
            button.setEnabled(on)
        self.changed.emit(self.axis())
