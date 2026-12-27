"""The settings of a gap that goes all the way around the body."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFormLayout, QLabel, QLineEdit, QWidget

from .gaps import RING_FILES, ring_problem

GRIM_FILTER = "GRIM response (*.grim);;All files (*)"


def _file_picker(picker_type, which, parent):
    return picker_type(caption=f"Choose the response {which}", file_filter=GRIM_FILTER,
                       allow_loaded_dataset=True, parent=parent)


class RingPage(QWidget):
    """Edits a copy of one gap around the body; ``changed`` gives its old name and the new record."""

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
        self.pickers = {}
        for key, which in RING_FILES.items():
            picker = self.pickers[key] = _file_picker(picker_type, which, self)
            picker.setToolTip(f"The round body {which}, from GHOST's Body of Revolution page.")
            picker.editing_finished.connect(self._edited)
            form.addRow(which.capitalize() + ":", picker)
        self.info = QLabel(self)
        self.info.setObjectName("featureHint")
        self.info.setWordWrap(True)
        form.addRow(self.info)

    def set_ring(self, record, *, base_dir=None):
        """Show one record; showing the same one again keeps what is being typed."""

        if record != self._record:
            self._record = dict(record)
            self.name_edit.setText(record["name"])
            for key, picker in self.pickers.items():
                picker.set_path(record[key])
        problem = ring_problem(record, base_dir=base_dir)
        self.info.setText(
            problem[:1].upper() + problem[1:] + "." if problem else
            "Goes all the way around the body. GRIM adds the difference of the two files, and they say "
            "where the gap is. The wings and fins of the vehicle do not hide it.")

    def _edited(self):
        if self._record is None:
            return
        record = {**self._record, "name": self.name_edit.text().strip() or self._record["name"],
                  **{key: picker.path() for key, picker in self.pickers.items()}}
        if record != self._record:
            old, self._record = self._record["name"], record
            self.changed.emit(old, dict(record))
