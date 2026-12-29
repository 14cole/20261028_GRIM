"""Ask for a part: a response, and the CSV of the points where it is on the body."""
from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QVBoxLayout,
)

from . import status_colors
from .gap_page import GRIM_FILTER
from .gaps import response_traits
from .line_points import COLUMNS as LINE_COLUMNS
from .line_table import LineTable
from .mirror_choice import MirrorChoice
from .pieces import piece_name
from .placed_points import COLUMNS as COPY_COLUMNS
from .stand_up_choice import StandUpChoice
from .values import in_words
from .vehicle_ui import DIFFERENCES

CSV_FILTER = "Points (*.csv);;All files (*)"
FLIP_TEXT = "Flip the 2-D drawing"
FLIP_HINT = "Check it when the drawing has left and right the other way around."
BARE_METAL_TEXT = "Bare metal: correct slanted looks"
BARE_METAL_HINT = "Not for coated or filled features."
IN_PLACE_TEXT = "Empty: stays where it was solved"
NO_POINTS_TEXT = "Choose the CSV with the points"
SAVED_POINTS_TEXT = "A CSV replaces the saved points"
SAVED_POINTS_HINT = "The points were saved with the vehicle. A CSV that you choose here replaces them."
COPIES_HINT = (
    f"For a copy at each point: columns {COPY_COLUMNS}, with one row per copy. The angle is for a part that isn't "
    "round. It says where the +X of the solved model points, in degrees seen from above: 0 is +x and 90 is +y. "
    "Without it +X points toward +y. Arrows in the 3-D view show it.")


def _stamp(path):
    try:
        found = os.stat(path)
        return path, found.st_size, found.st_mtime_ns
    except OSError:
        return path, None, None


class _PartDialog(QDialog):
    """Pairs a response with a CSV, and shows at once whether the points are on the surface.

    ``look`` takes the path of a CSV and whether to move its points onto the surface, and gives
    what is known about them (see ``VehicleBuilderMixin.look_at_lines``). ``submit`` takes the
    entries. Both raise a ValueError that says what to correct. The response is a difference
    already, or GRIM makes it from a solution with the gap and one without it.
    """

    title = without_csv = ""
    dimensions, each = "2-D", "line"

    def __init__(self, picker_type, submit, look, *, units, csv="", files=("", ""), mirror_axis="x", parent=None):
        super().__init__(parent)
        self._submit, self._look, self._units = submit, look, units
        self.setWindowTitle(self.title)
        self.setMinimumWidth(560)
        layout = QVBoxLayout(self)
        self.form = form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        layout.addLayout(form)
        self.csv = picker_type(caption="Choose the CSV with the points", file_filter=CSV_FILTER, parent=self)
        self.pickers = {}
        for key, which in (("response", "of the part"), ("without_gap", "without the gap")):
            self.pickers[key] = picker_type(
                caption=f"Choose the {self.dimensions} response {which}", file_filter=GRIM_FILTER,
                allow_loaded_dataset=True, parent=self)
        self.name_edit = QLineEdit(self)
        self.mirror = MirrorChoice(self.each, self)
        self.mirror.show_axis(False, mirror_axis)
        self.onto_surface = QCheckBox("Move the points onto the surface", self)
        self._add_rows(form)
        self.check = QLabel(self)           # what was found out about the CSV
        self.problem = QLabel(self)         # what stopped Add
        for label in (self.check, self.problem):
            label.setWordWrap(True)
            layout.addWidget(label)
        self.problem.setStyleSheet(f"color: {status_colors.todo()};")
        self.problem.hide()
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, parent=self)
        self.buttons.button(QDialogButtonBox.Ok).setText("Add")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self._read, self._found, self._named = None, None, ""
        self.csv.set_path(csv)
        for picker, path in zip(self.pickers.values(), files):
            picker.set_path(path)
            picker.editing_finished.connect(self._show_what_is_needed)
        self.csv.editing_finished.connect(self._read_csv)
        self.onto_surface.toggled.connect(self._read_csv)
        self._read_csv()

    def _add_rows(self, form):
        raise NotImplementedError

    def event(self, event):
        # The CSV may have been corrected in another program.
        if event.type() == QEvent.WindowActivate and self._read is not None and self._read != self._reading():
            QTimer.singleShot(0, self._read_csv)
        return super().event(event)

    def _reading(self):
        return *_stamp(self.csv.path()), self.onto_surface.isChecked()

    def _read_csv(self, *_):
        """Read the points and check them against the surface; what can't be read is told."""

        path, reading = self.csv.path(), self._reading()
        if reading == self._read:
            return
        self._read, self._found, text = reading, None, "" if path else self.without_csv
        self.setCursor(Qt.WaitCursor)
        try:
            if path:
                self._found = self._look(path, self.onto_surface.isChecked())
                text = self._found.text
        except (ValueError, OSError, RuntimeError) as exc:
            text = in_words(exc)
            if isinstance(exc, PermissionError):        # read again at the next return to the window
                self._read = ()
        finally:
            self.unsetCursor()
        well = not path or self._found is not None and self._found.well
        self.check.setText(text)
        self.check.setStyleSheet("" if well else f"color: {status_colors.todo()};")
        self.check.setVisible(bool(text))
        response, beside = self.pickers["response"], str(Path(path).with_suffix(".grim")) if path else ""
        if beside and not response.path() and self.dimensions in response_traits(beside):
            response.set_path(beside)
        self._show_what_is_needed()

    def _needs_pair(self, response) -> bool:
        """Whether the first file is not a difference yet, so that the second one is needed."""

        return "whole" in response_traits(response)

    def _name(self, response, csv) -> str:
        """The name to propose."""

        return Path(csv).stem.replace("_", " ") if csv else ""

    def _show_what_is_needed(self):
        found = self._found
        response, without = self.pickers.values()
        pair = bool(without.path()) or self._needs_pair(response.path())
        self.form.setRowVisible(without, pair)
        self.form.labelForField(response).setText("With the gap:" if pair else f"{self.dimensions} response:")
        self.form.setRowVisible(self.onto_surface, self.onto_surface.isChecked() or found is not None and found.near)
        if self.name_edit.text().strip() == self._named:
            self._named = self._name(response.path(), self.csv.path())
            self.name_edit.setText(self._named)
        self.problem.hide()
        self.adjustSize()

    def entries(self) -> dict:
        shown = {key: picker.path() if self.form.isRowVisible(picker) else "" for key, picker in self.pickers.items()}
        return {"points_csv": self.csv.path(), "name": self.name_edit.text().strip(), **shown,
                "mirror": self.mirror.axis(), "onto_surface": self.onto_surface.isChecked()}

    def accept(self):
        self.setCursor(Qt.WaitCursor)
        try:
            self._submit(self.entries())
        except (ValueError, OSError, RuntimeError) as exc:
            self.problem.setText(in_words(exc))
            self.problem.show()
            return
        finally:
            self.unsetCursor()
        super().accept()


class LineDialog(_PartDialog):
    """A line expansion: the CSV of its points and the 2-D response that is expanded along them."""

    title = "Add a line expansion"

    def __init__(self, picker_type, submit, look, *, units, **files):
        self.without_csv = (f"The CSV has the columns {LINE_COLUMNS}, with one row per point in order, in "
                            f"{units or 'the units of the vehicle'}. A loop ends at its first point.")
        super().__init__(picker_type, submit, look, units=units, **files)

    def _add_rows(self, form):
        self.csv.setToolTip(f"Columns {LINE_COLUMNS}, with one row per point in the order of the line. The line column "
                            "is for several lines. Columns nx, ny, nz give the outward direction where the body "
                            "has no surface, and the side of a fin without thickness.")
        self.pickers["response"].setToolTip(
            "From GHOST's 2-D page: the skin with the gap less the same without it. Not subtracted yet? "
            "Choose the one with the gap.")
        self.flip = QCheckBox(FLIP_TEXT, self)
        self.flip.setToolTip(FLIP_HINT)
        self.flip.toggled.connect(self._list_lines)
        self.bare_metal = QCheckBox(BARE_METAL_TEXT, self)
        self.bare_metal.setToolTip(BARE_METAL_HINT)
        for label, field in (
                ("Points CSV:", self.csv), ("2-D response:", self.pickers["response"]),
                ("Without the gap:", self.pickers["without_gap"]), ("Name:", self.name_edit),
                ("", self.mirror), ("", self.flip), ("", self.bare_metal), ("", self.onto_surface)):
            form.addRow(label, field)
        self.lines = LineTable(self)
        self.layout().addWidget(self.lines)

    def _show_what_is_needed(self):
        super()._show_what_is_needed()
        self._list_lines()

    def _list_lines(self, *_):
        found = self._found
        if found is None:
            self.lines.set_lines((), self._units)
        else:
            self.lines.set_lines(found.lines, self._units, flipped=self.flip.isChecked(), off=found.off, limit=found.limit)
        self.adjustSize()

    def entries(self) -> dict:
        return {**super().entries(), "flip_drawing": self.flip.isChecked(),
                "slant_correction": self.bare_metal.isChecked()}


class SolidDialog(_PartDialog):
    """A 3-D part: a response that stays where it was solved, or a copy of it at each point of a CSV."""

    title = "Add a 3-D part"
    dimensions, each = "3-D", "copy"

    def _add_rows(self, form):
        self.pickers["response"].setToolTip(
            "The solution with the part less the one without it, already subtracted, such as with Coherent - "
            "in Plotting.")
        self.csv.setToolTip(COPIES_HINT)
        self.csv.edit.setPlaceholderText(IN_PLACE_TEXT)
        self.stand_up = StandUpChoice(self)
        for label, field in (
                ("3-D response:", self.pickers["response"]), ("", self.stand_up),
                ("Without the gap:", self.pickers["without_gap"]), ("Points CSV:", self.csv),
                ("Name:", self.name_edit), ("", self.mirror), ("", self.onto_surface)):
            form.addRow(label, field)

    def _needs_pair(self, response):
        # Two round bodies from GHOST, one with a gap all the way around.
        return "round body" in response_traits(response) and not response_traits(response) & DIFFERENCES

    def _name(self, response, csv):
        return piece_name(response or csv) if response or csv else ""

    def _show_what_is_needed(self):
        super()._show_what_is_needed()
        copies = bool(self.csv.path())
        around = self.form.isRowVisible(self.pickers["without_gap"])
        self.form.setRowVisible(self.csv, copies or not around)
        self.form.setRowVisible(self.mirror, copies)
        lies = copies and not around and "on its side" in response_traits(self.pickers["response"].path())
        self.form.setRowVisible(self.stand_up, lies)
        if not lies:
            self.stand_up.show_state(False, True)
        if not copies:
            self.form.setRowVisible(self.onto_surface, False)
        self.adjustSize()

    def entries(self) -> dict:
        return {**super().entries(), "stand_up": self.stand_up.box.isChecked()}
