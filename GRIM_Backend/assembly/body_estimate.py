"""The settings of a body estimate from its surface mesh.

The physics lives in ``ghost_backend.assembly.mesh_estimate``.
"""
from __future__ import annotations

import math
from pathlib import Path
import threading

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPushButton, QVBoxLayout,
)

from GRIM_Backend.assembly.model import UNIT_CHOICES, UNIT_SCALE_M, parse_study_samples
from GRIM_Backend.integrations.ghost import load_ghost_module
from GRIM_Backend.ui.no_wheel import NoWheelComboBox

AXES = (("frequencies_ghz", "Frequencies (GHz):", "frequencies"),
        ("azimuths_deg", "Azimuths (deg):", "azimuths"),
        ("elevations_deg", "Elevations (deg):", "elevations"))


def suggested_output(mesh):
    """Beside the mesh, under a name that says what the file is."""
    source = Path(mesh)
    return str(source.with_name(source.stem + "_estimate.grim")) if str(mesh).strip() else ""


class MeshSurvey:
    """Reads a mesh in the background: how wide it is, and how fast its looks are."""

    def __init__(self, mesh):
        self.mesh = mesh
        self.width = self.speed = None      # in units of the mesh; estimate_advice.Speed
        self.problem = ""
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        try:
            advice = load_ghost_module("ghost_backend.assembly.estimate_advice")
            triangles = load_ghost_module(
                "ghost_backend.geometry.surface").read_surface_mesh(self.mesh)
            self.width = advice.horizontal_width(triangles)
            if not self._stop.is_set():
                self.speed = advice.measured_speed(triangles, cancel_check=self._stop.is_set)
        except InterruptedError:
            pass
        except Exception as exc:        # shown, and raised again by the estimate itself
            self.problem = str(exc)

    def running(self):
        return self._thread.is_alive()

    def stop(self):
        self._stop.set()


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
            if key == "azimuths_deg":
                self.advice = self._hint("")
                self.use_step = QPushButton(self)
                self.use_step.clicked.connect(self._use_advised_step)
                row = QHBoxLayout()
                row.addWidget(self.advice, 1)
                row.addWidget(self.use_step, 0, Qt.AlignmentFlag.AlignTop)
                form.addRow("", row)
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
        self.run_time = self._hint("")
        row = QHBoxLayout()
        row.addWidget(self.run_time, 1)
        row.addWidget(self.buttons)
        outer.addLayout(row)
        self._suggested = self.output.path()
        self._may_replace = ""
        self.mesh.editing_finished.connect(self._mesh_changed)
        for field in self.findChildren(QLineEdit):
            field.textChanged.connect(self.error.hide)
            field.textChanged.connect(self._advise)
        self.units.currentIndexChanged.connect(self.error.hide)
        self.units.currentIndexChanged.connect(self._advise)
        self._survey = None
        self._look = QTimer(self)
        self._look.setInterval(150)
        self._look.timeout.connect(self._advise)
        self._advise()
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

        self._look_at_mesh()

    # ---- angle steps and run time ------------------------------------------

    def showEvent(self, event):
        super().showEvent(event)
        self._show_all_text()
        self._look_at_mesh()

    def done(self, result):
        self._look.stop()
        if self._survey is not None:
            self._survey.stop()
        super().done(result)

    def _look_at_mesh(self):
        """Survey the chosen mesh, once, while the entries are made."""
        mesh = Path(self.mesh.path()).expanduser()
        known = self._survey is not None and self._survey.mesh == str(mesh)
        if known or not self.isVisible():
            return
        if self._survey is not None:
            self._survey.stop()
        self._survey = MeshSurvey(str(mesh)) if self.mesh.path() and mesh.is_file() else None
        self._look.start()
        self._advise()

    def _entered(self, key):
        """The samples of an entry; none while they cannot be read."""
        try:
            return parse_study_samples(self.axes[key].text()) or ()
        except ValueError:
            return ()

    def _advise(self):
        """Say which azimuth steps the body needs, and how long the run takes."""
        survey = self._survey
        if survey is None or not survey.running():
            self._look.stop()
        said, step, coarse, takes = "", 0.0, False, ""
        frequencies, azimuths = self._entered("frequencies_ghz"), self._entered("azimuths_deg")
        elevations = self._entered("elevations_deg")
        rules = load_ghost_module("ghost_backend.assembly.estimate_advice")
        if survey is not None and survey.problem:
            said = f"The mesh cannot be used. {survey.problem}"
        elif (survey is not None and survey.width and self.units.currentData()
              and frequencies and frequencies[0] > 0.0):
            width = survey.width * UNIT_SCALE_M[self.units.currentData()]
            lobe = rules.azimuth_lobe_deg(width, frequencies, elevations or (0.0,))
            step, entered = rules.advised_step_deg(lobe), rules.sweep_step_deg(azimuths)
            coarse = rules.is_too_coarse(entered, lobe)
            said = f"{width:.3g} m across: at {frequencies[-1]:g} GHz, steps of " + (
                f"{entered:.3g}\u00b0 miss peaks, and averages can be several dB off." if coarse
                else f"{step:g}\u00b0 or finer follow every lobe.")
            if azimuths and entered <= step * (1.0 + 1e-9):
                step = 0.0
        if survey is not None and survey.speed and frequencies and azimuths and elevations:
            looks = len(azimuths) * len(elevations)
            seconds = survey.speed.seconds(looks, len(frequencies))
            takes = (f"Takes about {rules.in_words(seconds)} for {looks:,} "
                     f"look{'s' if looks > 1 else ''}.")
        elif survey is not None and survey.running():
            takes = "Looking at the mesh\u2026"
        self.advice.setText(said)
        self.advice.setVisible(bool(said))
        self.advice.setStyleSheet("color: #d97706;" if coarse else "")
        self.use_step.setText(f"Use {step:g}\u00b0")
        self.use_step.setProperty("step", step)
        self.use_step.setVisible(bool(step))
        self.run_time.setText(takes)
        self._show_all_text()

    def _show_all_text(self):
        """Grow to the height that the wrapped texts need."""
        self.layout().activate()
        needed = self.layout().totalHeightForWidth(self.width())
        if self.isVisible() and self.height() < needed:
            self.resize(self.width(), needed)

    def _use_advised_step(self):
        """Keep the entered range, and close a full turn without its first look again."""
        step, field = float(self.use_step.property("step")), self.axes["azimuths_deg"]
        azimuths = self._entered("azimuths_deg")
        start, stop = (azimuths[0], azimuths[-1]) if azimuths else (0.0, 360.0 - step)
        if len(azimuths) > 1 and stop + azimuths[-1] - azimuths[-2] >= start + 360.0 - 1e-6:
            stop = start + 360.0 - step
        stop = start + step * math.floor((stop - start) / step + 1e-6)
        field.setText(f"{start:.12g}:{stop:.12g}:{step:.12g}")

    # ---- entries -----------------------------------------------------------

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
            self._show_all_text()
            return
        self.error.hide()
        output = Path(found["output_grim"])
        if output.exists() and self.output.path() != self._may_replace and QMessageBox.question(
                self, "Replace the file?", f"{output.name} exists already. Replace it?",
        ) != QMessageBox.StandardButton.Yes:
            return
        super().accept()
