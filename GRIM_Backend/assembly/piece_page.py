"""The settings of a part that was solved in 3-D, such as an inlet."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFormLayout, QLabel, QLineEdit, QWidget

from .gap_page import GRIM_FILTER


class PiecePage(QWidget):
    """Edits a copy of one record; ``changed`` gives its old name and the new record."""

    changed = Signal(str, dict)

    def __init__(self, picker_type, parent=None):
        super().__init__(parent)
        self._record = None
        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.name_edit = QLineEdit(self)
        self.name_edit.editingFinished.connect(self._edited)
        form.addRow("Name:", self.name_edit)
        self.picker = picker_type(caption="Choose what this part adds", file_filter=GRIM_FILTER,
                                  allow_loaded_dataset=True, parent=self)
        self.picker.setToolTip("The response with this part less the one without it, already subtracted.")
        self.picker.editing_finished.connect(self._edited)
        form.addRow("Response:", self.picker)
        self.info = QLabel(self)
        self.info.setObjectName("featureHint")
        self.info.setWordWrap(True)
        form.addRow(self.info)

    def set_piece(self, record, problem=""):
        """Show one record; showing the same one again keeps what is being typed."""

        if record != self._record:
            self._record = dict(record)
            self.name_edit.setText(record["name"])
            self.picker.set_path(record["response"])
        self.info.setText(
            problem[:1].upper() + problem[1:] + "." if problem else
            "Solved where it is on the vehicle, so there is nothing to place. The body's response must not "
            "include it.")

    def _edited(self):
        if self._record is None:
            return
        record = {**self._record, "name": self.name_edit.text().strip() or self._record["name"],
                  "response": self.picker.path()}
        if record != self._record:
            old, self._record = self._record["name"], record
            self.changed.emit(old, dict(record))
