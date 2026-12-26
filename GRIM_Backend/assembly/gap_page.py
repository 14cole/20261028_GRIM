"""Adding a gap or seam, and the settings of one that goes all the way around."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QVBoxLayout, QWidget,
)

from GRIM_Backend.ui.no_wheel import NoWheelComboBox

from .gaps import RING_FILES, response_traits, ring_problem
from .wings import DIRECTIONS, format_vector, parse_vector

GRIM_FILTER = "GRIM response (*.grim);;All files (*)"


def _file_picker(picker_type, which, parent):
    return picker_type(caption=f"Choose the response {which}", file_filter=GRIM_FILTER,
                       allow_loaded_dataset=True, parent=parent)


class GapDialog(QDialog):
    """Asks for the two files of a gap and, for one along a line, for its start and end.

    ``submit`` takes the entries and raises a ValueError that says what to correct. With
    ``line`` the dialog only moves that line, given as (name, start, end).
    """

    def __init__(self, picker_type, submit, *, units, has_skin, files=("", ""), line=None, parent=None):
        super().__init__(parent)
        self._submit = submit
        self.setWindowTitle(f"Move {line[0]}" if line else "Add a gap or seam")
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        self.form = form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        layout.addLayout(form)
        self.course = NoWheelComboBox(self)
        for text, around in (("Along a line", False), ("All the way around the body", True)):
            self.course.addItem(text, around)
        form.addRow("The gap runs:", self.course)
        self.pickers = {}
        for (key, which), path in zip(RING_FILES.items(), files):
            picker = self.pickers[key] = _file_picker(picker_type, which, self)
            picker.set_path(path)
            picker.editing_finished.connect(self._files_chosen)
            form.addRow(which.capitalize() + ":", picker)
        self.name_edit = QLineEdit(line[0] if line else "Gap", self)
        form.addRow("Name:", self.name_edit)
        example = "x, y, z in " + (units or "the vehicle's units")
        self.start_edit, self.end_edit = QLineEdit(self), QLineEdit(self)
        for label, edit in (("Starts at:", self.start_edit), ("Ends at:", self.end_edit)):
            edit.setPlaceholderText(example)
            edit.setToolTip("+x right, +y nose, +z up. GRIM moves the place onto the skin."
                            if has_skin else "+x right, +y nose, +z up.")
            form.addRow(label, edit)
        self.faces = NoWheelComboBox(self)
        self.faces.addItem("As the skin there" if has_skin else "Choose…", None)
        for word, direction in DIRECTIONS.items():
            self.faces.addItem(word, direction)
        self.faces.setToolTip("Needed only on a thin part such as a fin, to say on which side of it the gap is."
                              if has_skin else "The way the skin faces at the gap.")
        form.addRow("Faces:", self.faces)
        self.mirror = QCheckBox("Also on the other side (left ↔ right)", self)
        form.addRow("", self.mirror)
        self.hint = QLabel(self)
        self.hint.setObjectName("featureHint")
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        self.problem = QLabel(self)
        self.problem.setWordWrap(True)
        self.problem.setStyleSheet("color: #d97706;")
        self.problem.hide()
        layout.addWidget(self.problem)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, parent=self)
        self.buttons.button(QDialogButtonBox.Ok).setText("Move" if line else "Add")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self._moves, self._has_skin = bool(line), has_skin
        if line:
            self.start_edit.setText(format_vector(line[1]))
            self.end_edit.setText(format_vector(line[2]))
            for field in (self.course, *self.pickers.values(), self.name_edit, self.mirror):
                form.setRowVisible(field, False)
        self.course.currentIndexChanged.connect(self._show_what_is_needed)
        self._files_chosen()
        self._show_what_is_needed()

    def _files_chosen(self):
        """Two round bodies make a gap all the way around, two 2-D responses one along a line."""

        for picker in self.pickers.values():
            traits = response_traits(picker.path()) if picker.path() else ()
            if "round body" in traits or "2-D" in traits:
                self.course.setCurrentIndex(self.course.findData("round body" in traits))
                return

    def _show_what_is_needed(self):
        around = self.course.currentData()
        for field in (self.start_edit, self.end_edit, self.faces):
            self.form.setRowVisible(field, not around)
        self.form.setRowVisible(self.mirror, not around and not self._moves)
        self.pickers["without_gap"].edit.setPlaceholderText(
            "" if around else "blank if the first file is already the difference")
        laid = "GRIM lays the line on the skin of the body." if self._has_skin else (
            "Choose the body's surface mesh first to have GRIM lay the line on its skin.")
        self.hint.setText(
            "The body itself, solved with the gap and without it in GHOST's Body of Revolution page, at "
            "the same angles as the vehicle's body. The files say where the gap is." if around else laid
            if self._moves else "The skin around the gap, solved with the gap and without it in GHOST's 2-D "
            "page. GRIM subtracts the two. " + laid)
        self.problem.hide()
        self.adjustSize()

    def entries(self) -> dict:
        if self.course.currentData():
            return {"around": True, "name": self.name_edit.text().strip(),
                    **{key: picker.path() for key, picker in self.pickers.items()}}
        return {
            "around": False, "name": self.name_edit.text().strip(),
            **{key: picker.path() for key, picker in self.pickers.items()},
            "start": parse_vector(self.start_edit.text(), "Starts at"),
            "end": parse_vector(self.end_edit.text(), "Ends at"),
            "faces": self.faces.currentData(), "mirror": self.mirror.isChecked(),
        }

    def accept(self):
        self.setCursor(Qt.WaitCursor)
        try:
            self._submit(self.entries())
        except (ValueError, OSError, RuntimeError) as exc:
            self.problem.setText(str(exc))
            self.problem.show()
            return
        finally:
            self.unsetCursor()
        super().accept()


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
