"""The settings of a body estimate from its surface mesh.

The physics lives in ``ghost_backend.assembly.mesh_estimate``.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QMessageBox, QVBoxLayout,
)

from GRIM_Backend.assembly.model import UNIT_CHOICES, parse_study_samples
from GRIM_Backend.integrations.ghost import load_ghost_module
from GRIM_Backend.ui.no_wheel import NoWheelComboBox

AXES = (("frequencies_ghz", "Frequencies (GHz):", "frequencies"),
        ("azimuths_deg", "Azimuths (deg):", "azimuths"),
        ("elevations_deg", "Elevations (deg):", "elevations"))


def suggested_output(mesh):
    """Beside the mesh, under a name that says what the file is."""
    source = Path(mesh)
    return str(source.with_name(source.stem + "_estimate.grim")) if str(mesh).strip() else ""


class BodyEstimateDialog(QDialog):
    """Ask for the mesh, the frequencies and angles, and where to save."""

    def __init__(self, path_picker, *, mesh="", units="", coating="", axes=None, output="",
                 parent=None):
        super().__init__(parent)
        self.setWindowTitle("Estimate the body from its mesh")
        self.setMinimumWidth(560)
        self.resize(560, 0)
        outer = QVBoxLayout(self)
        about = QLabel(
            "A quick estimate for a metal body, bare or coated: what its skin reflects, what "
            "bounces between its surfaces, which parts hide others, and its sharp edges. It leaves "
            "out waves that run along the skin, so it reads too low near the nose and tail of "
            "pointed bodies. Use a solver's response when you have one.", self)
        about.setWordWrap(True)
        outer.addWidget(about)
        form = QFormLayout()
        outer.addLayout(form)
        self.mesh = path_picker(
            caption="Choose the body's surface mesh",
            file_filter="Surface mesh (*.stl *.facet);;All files (*)", parent=self)
        self.mesh.setToolTip(
            "The whole outer skin as a closed STL or facet mesh. CAD axes: +x right, +y nose, "
            "+z up. Leave out a wing that you add as a part, or it counts twice.")
        self.mesh.set_path(mesh)
        form.addRow("Surface mesh:", self.mesh)
        self.units = NoWheelComboBox(self)
        self.units.addItem("Choose…", "")
        for label, value in UNIT_CHOICES:
            self.units.addItem(label, value)
        self.units.setCurrentIndex(max(0, self.units.findData(units)))
        form.addRow("Mesh units:", self.units)
        self.coating = path_picker(
            caption="Choose the coating's surface impedance",
            file_filter="Surface impedance (*.csv);;All files (*)", parent=self)
        self.coating.edit.setPlaceholderText("Blank: bare metal")
        self.coating.setToolTip(
            "Frequency, resistance and reactance of the coating's outer side, with metal behind "
            "it. FREDDY writes this file for a material stack, and GHOST reads the same one.")
        self.coating.set_path(coating)
        form.addRow("Coating:", self.coating)
        form.addRow("", self._hint(
            "The IBC file that FREDDY exports for the coating on metal. It covers the whole "
            "body, and the mesh is its outer side."))
        self.axes = {}
        for key, label, _name in AXES:
            self.axes[key] = QLineEdit((axes or {}).get(key, ""), self)
            form.addRow(label, self.axes[key])
        self.axes["frequencies_ghz"].setPlaceholderText("For example 3, 6, 10 or 2:18:1")
        form.addRow("", self._hint(
            "A list (1, 2, 3) or start:stop:step. Azimuth 0 is the nose, 90 the left side."))
        self.output = path_picker(caption="Save the estimate", save=True, parent=self,
                                  file_filter="GRIM response (*.grim);;All files (*)")
        self.output.set_path(output or suggested_output(mesh))
        form.addRow("Save as:", self.output)
        self.error = QLabel(self)
        self.error.setWordWrap(True)
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.setStyleSheet("color: #d65a4a;")
        self.error.hide()
        outer.addWidget(self.error)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, parent=self)
        self.buttons.button(QDialogButtonBox.Ok).setText("Estimate")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        outer.addWidget(self.buttons)
        self._suggested = self.output.path()
        self._may_replace = ""
        self.mesh.editing_finished.connect(self._mesh_changed)
        for field in self.findChildren(QLineEdit):
            field.textChanged.connect(self.error.hide)
        self.units.currentIndexChanged.connect(self.error.hide)
        # The save window has asked about replacing the file that it returns.
        self.output.button.clicked.connect(
            lambda: setattr(self, "_may_replace", self.output.path()))

    def _hint(self, text):
        label = QLabel(text, self)
        label.setObjectName("featureHint")
        label.setWordWrap(True)
        return label

    def _mesh_changed(self):
        if self.output.path() == self._suggested:
            self._suggested = suggested_output(self.mesh.path())
            self.output.set_path(self._suggested)

    def settings(self):
        """The checked entries; raise ValueError with what is missing."""
        mesh = Path(self.mesh.path()).expanduser()
        if not self.mesh.path() or not mesh.is_file():
            raise ValueError("Choose the body's surface mesh.")
        if not self.units.currentData():
            raise ValueError("Choose the units of the mesh.")
        found = dict(mesh=str(mesh), units=str(self.units.currentData()), coating="")
        for key, _label, name in AXES:
            try:
                found[key] = parse_study_samples(self.axes[key].text())
            except ValueError as exc:
                raise ValueError(f"The {name} cannot be read. {exc}") from exc
            if not found[key]:
                raise ValueError(f"Enter the {name}.")
        load_ghost_module("ghost_backend.assembly.mesh_estimate").check_estimate_grid(
            *(found[key] for key, _label, _name in AXES))
        if self.coating.path():
            coating = Path(self.coating.path()).expanduser()
            if not coating.is_file():
                raise ValueError(f"The coating file {coating.name} was not found. Choose it "
                                 "again, or clear the field for bare metal.")
            load_ghost_module("ghost_backend.assembly.coated_skin").skin_impedance(
                coating, found["frequencies_ghz"])
            found["coating"] = str(coating)
        if not self.output.path():
            raise ValueError("Choose where to save the estimate.")
        output = Path(self.output.path()).expanduser()
        if output.suffix.lower() != ".grim":
            output = output.with_name(output.name + ".grim")
        if not output.is_absolute():
            output = mesh.parent / output
        if not output.parent.is_dir():
            raise ValueError(f"The folder {output.parent} does not exist.")
        found["output_grim"] = str(output)
        return found

    def accept(self):
        try:
            found = self.settings()
        except ValueError as exc:
            self.error.setText(str(exc))
            self.error.show()
            self.adjustSize()
            return
        self.error.hide()
        output = Path(found["output_grim"])
        if output.exists() and self.output.path() != self._may_replace and QMessageBox.question(
                self, "Replace the file?", f"{output.name} exists already. Replace it?",
        ) != QMessageBox.StandardButton.Yes:
            return
        super().accept()
