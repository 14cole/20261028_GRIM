"""Asks for a line part: the CSV of its points and the 2-D response that is expanded along them."""
from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QVBoxLayout,
)

from .gap_page import GRIM_FILTER
from .gaps import response_traits
from .line_points import COLUMNS
from .line_table import WARNING_COLOR, LineTable

CSV_FILTER = "Points (*.csv);;All files (*)"
FLIP_TEXT = "Flip the 2-D drawing"
FLIP_HINT = "Check it when the drawing has left and right the other way around."
MIRROR_TEXT = "Also on the other side (left ↔ right)"


def _stamp(path):
    try:
        found = os.stat(path)
        return path, found.st_size, found.st_mtime_ns
    except OSError:
        return path, None, None


class LineDialog(QDialog):
    """Pairs a CSV with a 2-D response, and shows at once whether the points are on the surface.

    ``look`` takes the path of a CSV and whether to move its points onto the surface, and gives
    what is known about its lines (see ``VehicleBuilderMixin.look_at_lines``). ``submit`` takes
    the entries. Both raise a ValueError that says what to correct. The response is a difference
    already, or GRIM makes it from a solution with the gap and one without it.
    """

    def __init__(self, picker_type, submit, look, *, units, csv="", files=("", ""), parent=None):
        super().__init__(parent)
        self._submit, self._look, self._units = submit, look, units
        self.setWindowTitle("Add a line expansion")
        self.setMinimumWidth(560)
        layout = QVBoxLayout(self)
        self.form = form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        layout.addLayout(form)
        self.csv = picker_type(caption="Choose the CSV with the points", file_filter=CSV_FILTER, parent=self)
        self.csv.setToolTip(f"Columns {COLUMNS}, with one row per point in the order of the line. The line column "
                            "is for several lines. Columns nx, ny, nz give the outward direction where the body "
                            "has no surface.")
        form.addRow("Points CSV:", self.csv)
        self.pickers = {}
        for key, which in (("response", "to expand"), ("without_gap", "without the gap")):
            picker = self.pickers[key] = picker_type(
                caption=f"Choose the 2-D response {which}", file_filter=GRIM_FILTER,
                allow_loaded_dataset=True, parent=self)
            form.addRow("2-D response:" if key == "response" else "Without the gap:", picker)
        self.pickers["response"].setToolTip(
            "From GHOST's 2-D page: the skin with the gap less the same without it. Not subtracted yet? "
            "Choose the one with the gap.")
        self.name_edit = QLineEdit(self)
        form.addRow("Name:", self.name_edit)
        self.mirror = QCheckBox(MIRROR_TEXT, self)
        self.flip = QCheckBox(FLIP_TEXT, self)
        self.flip.setToolTip(FLIP_HINT)
        self.onto_surface = QCheckBox("Move the points onto the surface", self)
        for box in (self.mirror, self.flip, self.onto_surface):
            form.addRow("", box)
        self.lines = LineTable(self)
        layout.addWidget(self.lines)
        self.check = QLabel(self)           # what was found out about the CSV
        self.problem = QLabel(self)         # what stopped Add
        for label in (self.check, self.problem):
            label.setWordWrap(True)
            layout.addWidget(label)
        self.problem.setStyleSheet(f"color: {WARNING_COLOR};")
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
        self.flip.toggled.connect(self._list_lines)
        self._read_csv()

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
        self._read, self._found, text = reading, None, ""
        self.setCursor(Qt.WaitCursor)
        try:
            if path:
                self._found = self._look(path, self.onto_surface.isChecked())
                text = self._found.text
        except (ValueError, OSError, RuntimeError) as exc:
            text = str(exc)
        finally:
            self.unsetCursor()
        if not path:
            text = (f"The CSV has the columns {COLUMNS}, with one row per point in order, in "
                    f"{self._units or 'the units of the vehicle'}. A loop ends at its first point.")
        well = not path or self._found is not None and self._found.well
        self.check.setText(text)
        self.check.setStyleSheet("" if well else f"color: {WARNING_COLOR};")
        self.check.setVisible(bool(text))
        response, parts = self.pickers["response"], self._found.parts if self._found is not None else ()
        for name in (Path(path).stem, *parts) if path and len(parts) < 2 and not response.path() else ():
            beside = str(Path(path).with_name(f"{name}.grim"))      # named after the CSV, or after the part in it
            if name and "2-D" in response_traits(beside):
                response.set_path(beside)
                break
        if self.name_edit.text().strip() == self._named:
            self._named = (parts[0] if len(parts) == 1 and parts[0] else Path(path).stem if path else "").replace("_", " ")
            self.name_edit.setText(self._named)
        self._show_what_is_needed()

    def _show_what_is_needed(self):
        found = self._found
        # The parts of a placement CSV have names and responses of their own.
        several = found is not None and len(found.parts) > 1
        response, without = self.pickers.values()
        # The second file is needed only when the first one is not a difference yet.
        pair = bool(without.path()) or "whole" in response_traits(response.path())
        self.form.setRowVisible(response, not several)
        self.form.setRowVisible(without, pair and not several)
        self.form.labelForField(response).setText("With the gap:" if pair else "2-D response:")
        for field in (self.name_edit, self.mirror, self.flip):
            self.form.setRowVisible(field, not several)
        self.form.setRowVisible(self.onto_surface, self.onto_surface.isChecked() or found is not None and found.near)
        self.problem.hide()
        self._list_lines()

    def _list_lines(self, *_):
        found = self._found
        if found is None:
            self.lines.set_lines((), self._units)
        else:
            self.lines.set_lines(found.lines, self._units, flipped=self.flip.isChecked(), off=found.off, limit=found.limit)
        self.adjustSize()

    def entries(self) -> dict:
        shown = {key: picker.path() if self.form.isRowVisible(picker) else "" for key, picker in self.pickers.items()}
        return {"points_csv": self.csv.path(), "name": self.name_edit.text().strip(), **shown,
                "mirror": self.mirror.isChecked(), "flip_drawing": self.flip.isChecked(),
                "onto_surface": self.onto_surface.isChecked()}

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
