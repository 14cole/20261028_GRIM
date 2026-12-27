"""The settings of a 3-D part that stays where it was solved, such as an inlet."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFormLayout, QLabel, QLineEdit, QWidget

from .gap_page import GRIM_FILTER
from .gaps import as_sentence
from .part_dialogs import COPIES_HINT, CSV_FILTER, IN_PLACE_TEXT


class PiecePage(QWidget):
    """Edits a copy of one record; ``changed`` gives its old name and the new record.

    ``points_chosen`` gives the name and a CSV, with a copy of the part at each of its points.
    """

    changed = Signal(str, dict)
    points_chosen = Signal(str, str)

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
        form.addRow("3-D response:", self.picker)
        self.csv = picker_type(caption="Choose the CSV with the points", file_filter=CSV_FILTER, parent=self)
        self.csv.edit.setPlaceholderText(IN_PLACE_TEXT)
        self.csv.setToolTip(COPIES_HINT)
        self.csv.editing_finished.connect(self._points_edited)
        form.addRow("Points CSV:", self.csv)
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
        if not self.csv.edit.hasFocus():
            self.csv.set_path("")
        self.info.setText(
            as_sentence(problem) if problem else "The body's response must not include this part.")

    def _points_edited(self):
        path = self.csv.path()
        if self._record is not None and path:
            self.csv.set_path("")
            self.points_chosen.emit(self._record["name"], path)

    def _edited(self):
        if self._record is None:
            return
        record = {**self._record, "name": self.name_edit.text().strip() or self._record["name"],
                  "response": self.picker.path()}
        if record != self._record:
            old, self._record = self._record["name"], record
            self.changed.emit(old, dict(record))
