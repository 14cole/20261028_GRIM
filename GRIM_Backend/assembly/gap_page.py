"""Adding a gap or seam, and the settings of one that goes all the way around."""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QVBoxLayout, QWidget,
)

from GRIM_Backend.ui.no_wheel import NoWheelComboBox

from .gaps import RING_FILES, response_traits, ring_problem
from .line_table import FROM_CORNERS, FROM_ENDS, LineList
from .wings import DIRECTIONS, format_vector, parse_vector

GRIM_FILTER = "GRIM response (*.grim);;All files (*)"
FLIP_TEXT = "Flip the 2-D drawing"
FLIP_HINT = ("Check it when the drawing has left and right the other way around, such as with the door on "
             "its left side.")


def _file_picker(picker_type, which, parent):
    return picker_type(caption=f"Choose the response {which}", file_filter=GRIM_FILTER,
                       allow_loaded_dataset=True, parent=parent)


class GapDialog(QDialog):
    """Asks for the response of a gap and where it is: its start and end, or two corners of a door.

    The response is a difference already, or GRIM makes it from a solution with the gap and one
    without it. ``submit`` takes the entries and raises a ValueError that says what to correct.
    With ``line`` the dialog only moves that line or door, given as (name, start, end).
    ``lay`` gives the lines for the entries, which are listed as soon as both places are entered.
    """

    def __init__(self, picker_type, submit, *, units, has_skin, files=("", ""), course="line", line=None,
                 lay=None, flipped=False, parent=None):
        super().__init__(parent)
        self._submit, self._lay, self._units = submit, lay, units
        self.setWindowTitle(f"Move {line[0]}" if line else "Add a gap or seam")
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        self.form = form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        layout.addLayout(form)
        self.course = NoWheelComboBox(self)
        for text, each in (("Along a line", "line"), ("Around a door or panel", "door"),
                           ("All the way around the body", "around")):
            self.course.addItem(text, each)
        self.course.setCurrentIndex(self.course.findData(course))
        form.addRow("The gap runs:", self.course)
        self.pickers = {}
        for (key, which), path in zip(RING_FILES.items(), files):
            picker = self.pickers[key] = _file_picker(picker_type, which, self)
            picker.set_path(path)
            picker.editing_finished.connect(self._files_chosen)
            form.addRow(which.capitalize() + ":", picker)
        self.name_edit = QLineEdit(line[0] if line else self._usual_name(), self)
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
        self.flip = QCheckBox(FLIP_TEXT, self)
        self.flip.setToolTip(FLIP_HINT)
        self.flip.setChecked(flipped)
        form.addRow("", self.flip)
        self.lines = LineList(self)
        layout.addWidget(self.lines)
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
        self._named = self.name_edit.text()
        if line:
            self.start_edit.setText(format_vector(line[1]))
            self.end_edit.setText(format_vector(line[2]))
            for field in (self.course, *self.pickers.values(), self.name_edit, self.mirror, self.flip):
                form.setRowVisible(field, False)
        self._listing = QTimer(self)
        self._listing.setSingleShot(True)
        self._listing.setInterval(250)
        self._listing.timeout.connect(self._list_lines)
        for edit in (self.start_edit, self.end_edit):
            edit.textChanged.connect(self._listing.start)
        self.faces.currentIndexChanged.connect(self._list_lines)
        self.flip.toggled.connect(self._list_lines)
        self.course.currentIndexChanged.connect(self._show_what_is_needed)
        self._files_chosen()

    def _usual_name(self):
        return "Door" if self.course.currentData() == "door" else "Gap"

    def _files_chosen(self):
        """Round bodies make a gap all the way around, 2-D responses one along a line or a door."""

        for picker in self.pickers.values():
            traits = response_traits(picker.path()) if picker.path() else ()
            if "round body" in traits:
                self.course.setCurrentIndex(self.course.findData("around"))
            elif "2-D" in traits and self.course.currentData() == "around":
                self.course.setCurrentIndex(self.course.findData("line"))
            else:
                continue
            break
        self._show_what_is_needed()

    def _show_what_is_needed(self):
        course = self.course.currentData()
        around, door = course == "around", course == "door"
        if self.name_edit.text() == self._named and not self._moves:
            self._named = self._usual_name()
            self.name_edit.setText(self._named)
        for field in (self.start_edit, self.end_edit, self.faces):
            self.form.setRowVisible(field, not around)
        self.form.labelForField(self.start_edit).setText("One corner:" if door else "Starts at:")
        self.form.labelForField(self.end_edit).setText("Opposite corner:" if door else "Ends at:")
        for field in (self.mirror, self.flip):
            self.form.setRowVisible(field, not around and not self._moves)
        # The second file is needed only when the first one is not a difference yet.
        with_gap, without_gap = self.pickers.values()
        traits = response_traits(with_gap.path()) if with_gap.path() else frozenset()
        pair = bool(without_gap.path()) or bool(traits) and (
            "whole" in traits if "2-D" in traits else around and not traits & {"difference", "parts only"})
        self.form.setRowVisible(without_gap, pair and not self._moves)
        self.form.labelForField(with_gap).setText("With the gap:" if pair else "Response:")
        laid = ("GRIM lays the four edges on the skin of the body: two along it and two across." if door
                else "GRIM lays the line on the skin of the body.") if self._has_skin else (
            "Choose the body's surface mesh first to have GRIM lay the " + (
                "door" if door else "line") + " on its skin.")
        source = "GRIM subtracts the two." if pair else (
            f"From GHOST's {'Body of Revolution' if around else '2-D'} page: the {'body' if around else 'skin'} with "
            "the gap less the same without it. Not subtracted yet? Choose the one with the gap.")
        self.hint.setText(laid if self._moves else source + " " + (
            "The files say where the gap is." if around else laid))
        self.problem.hide()
        self._list_lines()

    def _list_lines(self):
        """The lines that these entries give; none while a place is missing or off the skin."""

        self._listing.stop()
        lines = ()
        if self._lay is not None and self.course.currentData() != "around":
            try:
                lines = self._lay(self.entries())
            except (ValueError, OSError, RuntimeError):
                pass
        door = self.course.currentData() == "door"
        self.lines.set_lines(lines, self._units, FROM_CORNERS if door else FROM_ENDS,
                             door=door, flipped=self.flip.isChecked())
        self.adjustSize()

    def entries(self) -> dict:
        course = self.course.currentData()
        shown = {key: picker.path() if self.form.isRowVisible(picker) else "" for key, picker in self.pickers.items()}
        entries = {"course": course, "name": self.name_edit.text().strip(), **shown}
        if course == "around":
            return entries
        first, second = ("One corner", "Opposite corner") if course == "door" else ("Starts at", "Ends at")
        return {**entries, "start": parse_vector(self.start_edit.text(), first),
                "end": parse_vector(self.end_edit.text(), second),
                "faces": self.faces.currentData(), "mirror": self.mirror.isChecked(),
                "flip_drawing": self.flip.isChecked()}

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
