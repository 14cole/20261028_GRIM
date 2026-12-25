"""The settings of a body estimate from its surface mesh.

The physics lives in ``ghost_backend.assembly.mesh_estimate``.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
import threading
import time

import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout,
)

from GRIM_Backend.assembly.model import (
    SURFACE_MESH_FILTER, UNIT_CHOICES, UNIT_SCALE_M, parse_study_samples,
)
from GRIM_Backend.integrations.ghost import load_ghost_module
from GRIM_Backend.ui.no_wheel import NoWheelComboBox

AXES = (("frequencies_ghz", "Frequencies (GHz):", "frequencies"),
        ("azimuths_deg", "Azimuths (deg):", "azimuths"),
        ("elevations_deg", "Elevations (deg):", "elevations"))


def suggested_output(mesh):
    """Beside the mesh, under a name that says what the file is."""
    source = Path(mesh)
    return str(source.with_name(source.stem + "_estimate.grim")) if str(mesh).strip() else ""


def _last_saved(files):
    """When each of these was saved, and its size; those that are no files are left out."""
    saved = []
    for file in files:
        try:
            found = os.stat(file)
        except OSError:
            continue
        saved.append((file, found.st_mtime_ns, found.st_size))
    return saved


class _Survey:
    """Reads files in the background, while the entries are made."""

    def __init__(self, *files):
        self.files, self.saved = files, _last_saved(files)
        self.problem = ""
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        try:
            self._read(*self.files)
        except InterruptedError:
            pass
        except Exception as exc:        # shown, and raised again by the estimate itself
            self.problem = str(exc)

    def is_of(self, *files):
        """Whether it read these files as they are now, not as they were before a new export."""
        return self.files == files and self.saved == _last_saved(files)

    def running(self):
        return self._thread.is_alive()

    def stop(self):
        self._stop.set()


class MeshSurvey(_Survey):
    """The blocks of a mesh, how wide it is, and how fast its looks are."""

    blocks = None                           # {name: share of the skin} once it is read
    width = speed = None                    # in units of the mesh; estimate_advice.Speed

    def _read(self, mesh):
        advice = load_ghost_module("ghost_backend.assembly.estimate_advice")
        triangles, block, names = load_ghost_module(
            "ghost_backend.geometry.surface").read_surface_blocks(mesh)
        self.width = advice.horizontal_width(triangles)
        area = np.linalg.norm(np.cross(
            triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1)
        share = np.bincount(block, weights=area, minlength=len(names)) / max(area.sum(), 1e-300)
        self.blocks = dict(zip(names, share.tolist()))
        if not self._stop.is_set():
            self.speed = advice.measured_speed(triangles, cancel_check=self._stop.is_set)


class AreaSurvey(_Survey):
    """Which share of the skin of a mesh the mesh of a coated area covers."""

    share, warnings = None, ()

    def _read(self, mesh, area, units):
        self.share, self.warnings = load_ghost_module(
            "ghost_backend.assembly.mesh_estimate").coated_share(mesh, area, units)


class BlockMaterials(QTableWidget):
    """A row for each block of the mesh: metal, or the file of its coating."""

    _METAL, _BROWSE = "Metal (PEC)", "Material file\u2026"
    _ROWS_SHOWN = 8

    def __init__(self, changed, parent=None):
        super().__init__(0, 3, parent)
        self.setHorizontalHeaderLabels(["Block", "Skin", "Material"])
        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.verticalHeader().hide()
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.files, self._changed = {}, changed     # {block: file, or an empty text for metal}
        self._choices, self._folder = [], ""

    def show_blocks(self, shares):
        """List these blocks; one that was there before keeps its material."""
        if list(shares) == [self._name(row) for row in range(self.rowCount())]:
            return
        self._choices = []
        self.setRowCount(len(shares))
        for row, (name, share) in enumerate(shares.items()):
            self.setItem(row, 0, QTableWidgetItem(name))
            self.item(row, 0).setToolTip(name)
            self.setItem(row, 1, QTableWidgetItem(
                f"{100.0 * share:.3g}%" if share >= 0.001 else "under 0.1%"))
            choice = NoWheelComboBox(self)
            choice.setSizeAdjustPolicy(choice.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            choice.setAccessibleName(f"Material of block {name}")
            choice.activated.connect(lambda _index, row=row: self._chosen(row))
            self._choices.append(choice)
            self.setCellWidget(row, 2, choice)
        self._refresh()
        self.resizeRowsToContents()
        shown = min(len(shares), self._ROWS_SHOWN)
        self.setFixedHeight(
            self.horizontalHeader().sizeHint().height() + 2 * self.frameWidth()
            + sum(self.rowHeight(row) for row in range(shown)))

    def _name(self, row):
        return self.item(row, 0).text()

    def _refresh(self):
        """Offer the files in use to every block, so a second one needs no search."""
        files = list(dict.fromkeys(file for file in self.files.values() if file))
        for row, choice in enumerate(self._choices):
            choice.clear()
            choice.addItem(self._METAL, "")
            for file in files:
                choice.addItem(Path(file).name, file)
                choice.setItemData(choice.count() - 1, file, Qt.ItemDataRole.ToolTipRole)
            choice.addItem(self._BROWSE, None)
            choice.setCurrentIndex(choice.findData(self.files.get(self._name(row), "")))
            choice.setToolTip(self.files.get(self._name(row), "") or "Bare metal")

    def _chosen(self, row):
        name, file = self._name(row), self._choices[row].currentData()
        if file is None:
            file, _kind = QFileDialog.getOpenFileName(
                self, f"Choose the material of block {name}", self._folder,
                "Surface impedance (*.csv);;All files (*)")
            if not file:                    # canceled: the row shows what it had
                self._refresh()
                return
            self._folder = str(Path(file).parent)
        self.files[name] = file
        self._refresh()
        self._changed()

    def materials(self):
        """{block: file, or None for metal} of the blocks that are listed."""
        return {name: self.files.get(name) or None
                for name in (self._name(row) for row in range(self.rowCount()))}


class BodyEstimateDialog(QDialog):
    """Ask for the mesh, the frequencies and angles, and where to save."""

    def __init__(self, path_picker, *, mesh="", units="", coating="", coated_area="",
                 block_coatings=None, axes=None, output="", parent=None):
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
            file_filter=SURFACE_MESH_FILTER, parent=self)
        self.mesh.setToolTip(
            "The whole outer skin as a closed STL, facet or Exodus mesh. CAD axes: +x right, +y nose, "
            "+z up. Leave out a wing that you add as a part, or it counts twice.")
        self.mesh.set_path(mesh)
        form.addRow("Surface mesh:", self.mesh)
        self.mesh_hint = self._hint("")
        self.mesh_hint.setStyleSheet("color: #d97706;")
        form.addRow("", self.mesh_hint)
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
        self.coating_hint = self._hint(
            "The IBC file that FREDDY exports for the coating on metal. The mesh is its outer "
            "side.")
        form.addRow("", self.coating_hint)
        self.coated_area = path_picker(
            caption="Choose a mesh of the coated skin",
            file_filter=SURFACE_MESH_FILTER, parent=self)
        self.coated_area.edit.setPlaceholderText("Blank: the whole body")
        self.coated_area.setToolTip(
            "The skin that the coating covers, cut from the same CAD model as the body's mesh. "
            "The rest is bare metal. A closed solid of the coated part works too.")
        self.coated_area.set_path(coated_area)
        form.addRow("Coated area:", self.coated_area)
        self.area_hint = self._hint("")
        form.addRow("", self.area_hint)
        self.blocks = BlockMaterials(lambda: self.error.hide(), self)
        self.blocks.files.update(block_coatings or {})
        form.addRow("Blocks:", self.blocks)
        self.blocks_hint = self._hint(
            "Bare metal, or the IBC file that FREDDY exports for the material on metal. The "
            "mesh is its outer side.")
        form.addRow("", self.blocks_hint)
        self._form = form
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
        outer.addStretch(1)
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
        self.coated_area.editing_finished.connect(self._look_at_files)
        self.coating.edit.textChanged.connect(self._look_at_files)
        for field in self.findChildren(QLineEdit):
            field.textChanged.connect(self.error.hide)
            field.textChanged.connect(self._advise)
        self.units.currentIndexChanged.connect(self.error.hide)
        self.units.currentIndexChanged.connect(self._look_at_files)
        self._survey = self._area_survey = None
        # Loading it checks every backend module, 50 ms each time.
        self._rules = load_ghost_module("ghost_backend.assembly.estimate_advice")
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
        self._look_at_files()

    # ---- angle steps and run time ------------------------------------------

    def showEvent(self, event):
        super().showEvent(event)
        self._show_all_text()
        self._look_at_files()

    def done(self, result):
        self._look.stop()
        for survey in (self._survey, self._area_survey):
            if survey is not None:
                survey.stop()
        super().done(result)

    def _look_at_files(self):
        """Survey the chosen meshes, once each, while the entries are made."""
        if not self.isVisible():
            return
        units = self.units.currentData()
        self._survey = self._surveyed(self._survey, MeshSurvey, self.mesh)
        self._area_survey = self._surveyed(
            self._area_survey, AreaSurvey, self.mesh, self.coated_area, extra=(units,),
            wanted=bool(units and self.coating.path()))
        self._look.start()
        self._advise()

    @staticmethod
    def _surveyed(survey, kind, *pickers, extra=(), wanted=True):
        """The survey of these files: the one there is, or a new one if all of them exist."""
        files = [Path(picker.path()).expanduser() for picker in pickers]
        wanted = wanted and all(picker.path() for picker in pickers) and all(
            file.is_file() for file in files)
        wanted = (*map(str, files), *extra) if wanted else ()
        if survey is not None and not (wanted and survey.is_of(*wanted)):
            survey.stop()
            survey = None
        return kind(*wanted) if wanted and survey is None else survey

    def _entered(self, key):
        """The samples of an entry; none while they cannot be read."""
        try:
            return parse_study_samples(self.axes[key].text()) or ()
        except ValueError:
            return ()

    def _advise(self):
        """Say which azimuth steps the body needs, how long the run takes, what is coated."""
        survey = self._survey
        if not any(each is not None and each.running() for each in (survey, self._area_survey)):
            self._look.stop()
        self._tell_the_skin()
        problem = survey.problem if survey is not None else ""
        self.mesh_hint.setText(problem and "The mesh cannot be used. " + problem.replace(
            str(Path(self.mesh.path()).expanduser()), Path(self.mesh.path()).name))
        self._form.setRowVisible(self.mesh_hint, bool(problem))
        said, step, coarse, takes = "", 0.0, False, ""
        frequencies, azimuths = self._entered("frequencies_ghz"), self._entered("azimuths_deg")
        elevations = self._entered("elevations_deg")
        rules = self._rules
        if (survey is not None and survey.width and self.units.currentData()
                and frequencies and frequencies[0] > 0.0):
            width = survey.width * UNIT_SCALE_M[self.units.currentData()]
            lobe = rules.azimuth_lobe_deg(width, frequencies, elevations or (0.0,))
            step, entered = rules.advised_step_deg(lobe), rules.sweep_step_deg(azimuths)
            coarse = rules.is_too_coarse(entered, lobe)
            said = f"{width:.3g} m across: at {frequencies[-1]:g} GHz, steps of " + (
                f"{entered:.3g}\u00b0 miss peaks, and averages can be several dB off." if coarse
                else f"{step:g}\u00b0 or finer follow every lobe.")
            between = [after - before for before, after in zip(azimuths, azimuths[1:])]
            uneven = bool(between) and max(between) - min(between) > 1e-6
            unread = bool(self.axes["azimuths_deg"].text().strip()) and not azimuths
            if unread or uneven or (azimuths and entered <= step * (1.0 + 1e-9)):
                step = 0.0          # nothing that one sweep could stand for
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

    def _has_blocks(self):
        """Whether the mesh, as far as it is read, has blocks to choose between."""
        return self._survey is not None and len(self._survey.blocks or ()) > 1

    def _tell_the_skin(self):
        """The rows for the skin: a material per block, or a coating and what it covers."""
        blocks = self._has_blocks()
        if blocks:
            self.blocks.show_blocks(self._survey.blocks)
        for rows, wanted in (((self.blocks, self.blocks_hint), blocks),
                             ((self.coating, self.coating_hint), not blocks),
                             ((self.coated_area, self.area_hint),
                              not blocks and bool(self.coating.path()))):
            for row in rows:
                self._form.setRowVisible(row, wanted)
        survey, wrong = self._area_survey, False
        said = ("To coat a part only, export that skin as a mesh of its own, in the units and at "
                "the place of the body's.")
        if survey is not None and survey.problem:
            said, wrong = survey.problem, True
        elif survey is not None and survey.share is not None:
            said = " ".join((f"Covers {100.0 * survey.share:.3g}% of the skin.", *survey.warnings))
            wrong = bool(survey.warnings)
        elif survey is not None:
            said = "Looking for it on the body\u2026"
        self.area_hint.setText(said)
        self.area_hint.setStyleSheet("color: #d97706;" if wrong else "")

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

    def _blocks_of(self, mesh):
        """Whether the mesh has blocks; raise ValueError when they are not on show yet."""
        survey = self._survey
        if survey is None or not survey.is_of(str(mesh)):
            self._survey = survey = MeshSurvey(str(mesh))
            self._look.start()
        shown = self.blocks.rowCount() and not self.blocks.isHidden()
        while survey.running() and survey.blocks is None:
            time.sleep(0.01)
        if survey.problem and survey.blocks is None:
            raise ValueError(survey.problem)
        if not self._has_blocks():
            return False
        if not shown:
            self._advise()
            raise ValueError("The mesh has blocks. Check the material of each.")
        return True

    @staticmethod
    def _check_coating(path, frequencies, block=""):
        """The coating file, if it exists and holds these frequencies."""
        coating = Path(path).expanduser()
        if not coating.is_file():
            raise ValueError(
                f"The coating file {coating.name} " + (
                    f"of block {block} was not found. Choose it again, or metal." if block
                    else "was not found. Choose it again, or clear the field for bare metal."))
        try:
            load_ghost_module("ghost_backend.assembly.coated_skin").skin_impedance(
                coating, frequencies)
        except ValueError as exc:
            raise ValueError(f"Block {block}: {exc}" if block else str(exc)) from exc
        return str(coating)

    def _checked_coating(self, mesh, found):
        """The coating and its area for a mesh without blocks."""
        if not self.coating.path():
            return {}
        coating = self._check_coating(self.coating.path(), found["frequencies_ghz"])
        if not self.coated_area.path():
            return dict(coating=coating)
        area = Path(self.coated_area.path()).expanduser()
        if not area.is_file():
            raise ValueError(f"The mesh {area.name} of the coated area was not found. Choose "
                             "it again, or clear the field to coat the whole body.")
        survey = self._area_survey
        if (survey is not None and survey.problem
                and survey.is_of(str(mesh), str(area), found["units"])):
            raise ValueError(survey.problem)
        return dict(coating=coating, coated_area=str(area))

    def settings(self):
        """The checked entries; raise ValueError with what is missing."""
        mesh = Path(self.mesh.path()).expanduser()
        if not self.mesh.path() or not mesh.is_file():
            raise ValueError("Choose the body's surface mesh.")
        if not self.units.currentData():
            raise ValueError("Choose the units of the mesh.")
        found = dict(mesh=str(mesh), units=str(self.units.currentData()), coating="",
                     coated_area="", block_coatings={})
        for key, _label, name in AXES:
            try:
                found[key] = parse_study_samples(self.axes[key].text())
            except ValueError as exc:
                raise ValueError(f"The {name} cannot be read. {exc}") from exc
            if not found[key]:
                raise ValueError(f"Enter the {name}.")
        load_ghost_module("ghost_backend.assembly.mesh_estimate").check_estimate_grid(
            *(found[key] for key, _label, _name in AXES))
        if self._blocks_of(mesh):
            found["block_coatings"] = self.blocks.materials()
            for block, file in found["block_coatings"].items():
                if file:
                    self._check_coating(file, found["frequencies_ghz"], block)
        else:
            found.update(self._checked_coating(mesh, found))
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
