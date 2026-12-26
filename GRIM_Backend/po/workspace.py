"""The PO solver tab: a mesh, its materials and the looks in; a response file out.

The physics lives in ``ghost_backend.assembly.mesh_estimate``.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import threading
import time
from hashlib import sha256

import numpy as np
from matplotlib.colors import to_rgba_array
from PySide6.QtCore import QEvent, Qt, QThread, QTimer, Signal, Slot
from PySide6.QtWidgets import (
    QCheckBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPushButton, QScrollArea, QSplitter, QVBoxLayout, QWidget,
)

from GRIM_Backend.assembly.model import (
    SURFACE_MESH_FILTER, SURFACE_MESH_SUFFIXES, UNIT_ABBREVIATIONS, UNIT_CHOICES, UNIT_SCALE_M,
)
from GRIM_Backend.assembly.panel import _OperationWorker
from GRIM_Backend.assembly.scene_picking import on_screen, surface_depth
from GRIM_Backend.integrations.ghost import load_ghost_module
from GRIM_Backend.po.bounces import BounceChoice, BounceRow, RaySurvey
from GRIM_Backend.po.entries import (
    METAL_COLOR, MaterialList, MeshChoice, ResultName, SamplesEntry,
)
from GRIM_Backend.po.plot import ResultPlot
from GRIM_Backend.po.runs import (
    AXES, DONE, FAILED, RUNNING, STOPPING, WAITING, Run, RunList, is_result,
)
from GRIM_Backend.po.scene import LookScene
from GRIM_Backend.po.surveys import Survey, native_path
from GRIM_Backend.ui.no_wheel import NoWheelComboBox
from GRIM_Backend.ui.palette import APPLICATION_PALETTES, DEFAULT_APPLICATION_PALETTE

_SHOWN = 28_000         # triangles of a mesh in the 3-D view, about; it takes 30,000
_PARTS_ACROSS = 16      # into which the body is split there at least
_WARNING, _ERROR = "color: #d97706;", "color: #d65a4a;"
_REMEMBERED = "po-solver/entries-v1"        # the key of the last entries in the settings of GRIM

# The line for the skin of a mesh without blocks, or of its coated part, and that of the rest.
_BODY, _REST = "", "rest"


def suggested_name(mesh, materials=(), area=""):
    """The name of a result: the mesh, this solver, and the coatings on it."""
    if not str(mesh).strip():
        return ""
    coats = list(dict.fromkeys(Path(file).stem for file in materials if file))
    part = [Path(area).stem] if area and coats else []
    return "_".join([Path(mesh).stem, "po", *part, *(
        coats if len(coats) < 3 else [f"{len(coats)}_coatings"])])


class MeshSurvey(Survey):
    """The blocks of a mesh, its size, whether it is closed, and how fast its looks are."""

    _turn = threading.Lock()
    blocks = None                           # {name: share of the skin} once it is read
    shown = ()                              # (triangles, closed) of each block for the view
    size = width = None                     # in units of the mesh
    count = open_parts = 0
    good_to_ghz = math.inf                  # were the units meters
    speeds = {}                             # (coated, one bounce only): estimate_advice.Speed
    _shape = None                           # what the trial looks need, until they are made

    def __init__(self, *files, held=False):
        self._held = held                   # whether the trial looks wait, as a run goes on
        super().__init__(*files)

    def _read(self, mesh):
        advice = load_ghost_module("ghost_backend.assembly.estimate_advice")
        triangles, block, names = load_ghost_module(
            "ghost_backend.geometry.surface").read_surface_blocks(mesh)
        area = np.linalg.norm(np.cross(
            triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1)
        share = np.bincount(block, weights=area, minlength=len(names)) / max(area.sum(), 1e-300)
        self.size = np.ptp(triangles.reshape(-1, 3), axis=0)
        self.width, self.count = advice.horizontal_width(triangles), len(triangles)
        self.shown = for_the_view(triangles, block, len(names))
        self.blocks = dict(zip(names, share.tolist()))
        self._shape = advice.shape_of(triangles, cancel_check=self._stop.is_set)
        self.open_parts = self._shape.open_part_count
        self.good_to_ghz = self._shape.coarse_above_ghz()
        self._try_looks()

    def _stopped(self):
        return self._held or self._stop.is_set()

    def _try_looks(self):
        advice = load_ghost_module("ghost_backend.assembly.estimate_advice")
        for once in (False, True):
            for coated in (False, True):
                if self._stopped():
                    return
                if (coated, once) not in self.speeds:
                    speed = advice.measured_speed(self._shape, coated=coated, bounces=1 if once else None,
                                                  cancel_check=self._stopped)
                    self.speeds = {**self.speeds, (coated, once): speed}
        self._shape = None

    def hold(self):
        """Stop the trial looks: they would take turns with a run. The mesh is read all the same."""
        self._held = True

    def resume(self):
        """Go on with the trial looks that were held for a run, once the thread has ended."""
        if self._held and not self.running():
            self._held = False
            if self._shape is not None:
                self._start(self._try_looks)


def for_the_view(triangles, part, parts, most=_SHOWN):
    """About ``most`` of these triangles without gaps between them, for each of the ``parts``
    that ``part`` numbers: with their outside out, and whether each belongs to a closed piece.
    """
    skin = load_ghost_module("ghost_backend.geometry.orientation")
    extent = np.ptp(triangles.reshape(-1, 3), axis=0).max()
    corner = skin.welded(triangles, extent)
    kept = (corner != corner[:, [1, 2, 0]]).all(axis=1) & skin.drawn_once(corner)
    triangles, corner, label = triangles[kept], corner[kept], 2 * part[kept]
    if len(triangles):
        try:
            # As the solver does, but a face that two solids share stays for when one is hidden.
            rest = np.flatnonzero(~skin.shared_faces(triangles, corner))
            found = skin.outside(triangles[rest], corner[rest])
            turn = rest[found.turn]
            triangles[turn], corner[turn] = triangles[turn][:, ::-1], corner[turn][:, ::-1]
            label[rest] += ~found.open[found.part]
        except ValueError:                      # its outside is unclear
            pass
    if len(triangles) > most:
        triangles, label = _with_fewer_corners(triangles, corner, label, most)
    else:
        triangles, label = _without_long_sides(triangles, label, extent / _PARTS_ACROSS, most)
    return [(triangles[label // 2 == number], label[label // 2 == number] % 2 == 1)
            for number in range(parts)]


def _without_long_sides(triangles, label, across, most):
    """Long triangles are split, as the view sorts all of them by their depth."""
    while True:
        long = np.linalg.norm(triangles - triangles[:, [1, 2, 0]], axis=2).max(axis=1) > across
        if not long.any() or len(triangles) + 3 * long.sum() > most:
            return triangles, label
        a, b, c = np.moveaxis(triangles[long], 1, 0)
        ab, bc, ca = (a + b) / 2.0, (b + c) / 2.0, (c + a) / 2.0
        triangles = np.concatenate([triangles[~long], *(
            np.stack(part, 1) for part in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)))])
        label = np.concatenate([label[~long], np.tile(label[long], 4)])


def _with_fewer_corners(triangles, corner, label, most):
    """Corners that lie close to each other become one, which would change a result.

    The two sides of a thin part stay apart, or it would lose one of them.
    """
    spread = 0.5 * np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    points = np.empty((corner.max() + 1, 3))
    points[corner] = triangles
    # A slanted skin goes through more cells than a level one of the same area.
    size = max(math.sqrt(2.0 * np.abs(spread).sum() / most), 1e-6 * np.ptp(points, axis=0).max())
    cell = np.floor((points - points.min(axis=0)) / size).astype(np.int64)
    _, wide, high = cell.max(axis=0) + 1
    _, cell = np.unique((cell[:, 0] * wide + cell[:, 1]) * high + cell[:, 2], return_inverse=True)
    # The direction of the skin at each corner, and the main one of all corners in a cell.
    outward = np.stack([np.bincount(corner.ravel(), np.repeat(spread[:, axis], 3), len(points))
                        for axis in range(3)], axis=1)
    main = np.zeros((cell.max() + 1, 3, 3))
    np.add.at(main, cell, outward[:, :, None] * outward[:, None])
    along = np.einsum("ij,ij->i", outward, np.linalg.eigh(main)[1][cell, :, 2])
    along /= np.maximum(np.linalg.norm(outward, axis=1), 1e-300)
    along *= np.where(np.bincount(cell, along) < 0.0, -1.0, 1.0)[cell]
    _, group = np.unique(2 * cell + (along < -0.3), return_inverse=True)
    middle = np.stack([np.bincount(group, points[:, axis]) for axis in range(3)], axis=1)
    middle /= np.bincount(group)[:, None]
    corner = group[corner]
    kept = np.flatnonzero((corner != corner[:, [1, 2, 0]]).all(axis=1))
    kept = kept[load_ghost_module("ghost_backend.geometry.orientation").drawn_once(corner[kept])]
    triangles, label = middle[corner[kept]], label[kept]
    # One that was turned over by this is drawn from both sides, or it would leave a hole.
    turned = np.einsum("ij,ij->i", spread[kept], np.cross(
        triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])) <= 0.0
    return triangles, label - (label % 2) * turned


class AreaSurvey(Survey):
    """Which share of the skin of a mesh the mesh of a coated area covers."""

    _turn = threading.Lock()
    share, square_meters, warnings, shown = None, 0.0, (), ()

    def _read(self, mesh, area, units):
        share, self.square_meters, self.warnings, triangles, skin = load_ghost_module(
            "ghost_backend.assembly.mesh_estimate").coated_share(
                mesh, area, units, cancel_check=self._stop.is_set)
        self.shown = for_the_view(triangles, skin, 2)       # bare, coated
        self.share = share


class _Splitter(QSplitter):
    """A splitter whose least size counts its border, which Qt leaves out."""

    def minimumSizeHint(self):
        return super().minimumSizeHint() + self.size() - self.contentsRect().size()


class PoSolverWorkspace(QWidget):
    """Mesh, materials and looks on the left; the shape and the result on the right."""

    status_changed = Signal(str)
    show_in_plotting = Signal(object)       # {"files", "cut"}
    use_in_assembly = Signal(object)        # {"response", "mesh", "units", "flip_normals"}

    def __init__(self, parent=None, settings=None):
        """``settings`` is the QSettings that keeps the last entries, if any does."""
        super().__init__(parent)
        self._settings = settings
        self.setObjectName("poSolver")
        self.setStyleSheet("QWidget#poSolverSide QLabel { border: none; background: transparent; }")
        # Loading it checks every backend module, 50 ms each time.
        self._rules = load_ghost_module("ghost_backend.assembly.estimate_advice")
        self._survey = self._area_survey = self._ray_survey = self._drawn = self._drawn_rays = None
        self._looked_at = ""                    # the mesh whose blocks can be hidden in the view
        self._thread = self._worker = self._running = None      # of the run that goes on
        # The material lines shown when Solve was pressed, until the mesh is read.
        self._waiting = None
        self._agreed = {}                       # the coatings that were chosen, {line: file}
        self._may_replace = None
        self._dark = bool(APPLICATION_PALETTES[DEFAULT_APPLICATION_PALETTE]["is_dark"])
        splitter = _Splitter(Qt.Orientation.Horizontal, self)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._entries_side())
        splitter.addWidget(self._view_side())
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([470, 800])
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(splitter)

        self.mesh.editing_finished.connect(self._mesh_changed)
        self.materials.changed.connect(self._materials_changed)
        self.materials.painted.connect(self._follow_rays)
        for signal in (self.mesh.changed, self.output.changed,
                       *(entry.changed for entry in self.axes.values())):
            signal.connect(self.error.hide)
            signal.connect(self._advise)
        self.units.currentIndexChanged.connect(self.error.hide)
        self.units.currentIndexChanged.connect(self._look_at_files)
        self.flip_normals.toggled.connect(self._follow_rays)
        self.advanced.changed.connect(self._tell_the_looks)
        for signal in (self.advanced.changed, self.bounce_row.changed):
            signal.connect(self._follow_rays)
        self._look = QTimer(self)
        self._look.setInterval(150)
        self._look.timeout.connect(self._advise)
        self.setAcceptDrops(True)
        for field in self.findChildren(QLineEdit):
            field.setAcceptDrops(False)         # it would take a dropped file as text
        self._restore()
        self._advise()

    # ---- layout ------------------------------------------------------------

    def _entries_side(self):
        side = QWidget(self)
        side.setObjectName("poSolverSide")
        outer = QVBoxLayout(side)
        outer.setContentsMargins(0, 0, 0, 0)
        self._entries = QWidget(side)
        column = QVBoxLayout(self._entries)
        column.setContentsMargins(0, 0, 6, 0)
        body = self._group("1. Body", column)
        self.mesh = MeshChoice("Choose the surface mesh", SURFACE_MESH_FILTER, self)
        self.mesh.setToolTip(
            "The whole outer skin as a closed STL, facet or Exodus mesh.\n"
            "Leave out a wing that you add in Assembly, or it counts twice.")
        body.addRow("Surface mesh", self.mesh)
        self.units = NoWheelComboBox(self)
        for label, value in UNIT_CHOICES:
            self.units.addItem(label, value)
        self.units.setToolTip("Mesh files do not say their units. Compare the size beside it.")
        self.mesh_size = self._hint("")
        self.mesh_size.setWordWrap(False)
        row = QHBoxLayout()
        row.addWidget(self.units)
        row.addWidget(self.mesh_size, 1)
        body.addRow("Mesh units", row)
        self.mesh_hint = self._hint("")
        self.mesh_hint.setStyleSheet(_WARNING)
        body.addRow(self.mesh_hint)
        self.flip_normals = QCheckBox("Flip mesh normals", self)
        self.flip_normals.setToolTip(
            "For a mesh with holes whose triangles face inward. A closed mesh needs no flip.")
        body.addRow("", self.flip_normals)

        skin = self._group("2. Material", column)
        self.materials = MaterialList(self)
        self.materials.chosen.connect(self._mark_line)
        self.area = ""                          # the mesh of a coated part, or an empty text
        self.part_button, self.whole_button = QPushButton(self), QPushButton("Whole body", self)
        self.whole_button.setToolTip("Coat the whole body again.")
        self.part_button.setToolTip(
            "Choose a mesh of that part of the skin alone, cut from the same CAD model and exported "
            "in the same units at the same place. The rest stays bare metal.")
        self.part_button.clicked.connect(self._choose_part)
        self.whole_button.clicked.connect(lambda: self.set_area(""))
        beside = QVBoxLayout()                  # each beside a line: the part, and the rest
        for button in (self.part_button, self.whole_button):
            beside.addWidget(button)
        row = QHBoxLayout()
        row.addWidget(self.materials, 1)
        row.addLayout(beside)
        skin.addRow(row)
        self.area_hint = self._hint("")
        skin.addRow(self.area_hint)

        looks = self._group("3. Radar looks", column)
        self.axes = {}
        for key, _axis, name, label, samples, turn in AXES:
            entry = self.axes[key] = SamplesEntry(name, samples, turn, self)
            looks.addRow(label, entry)
            if key == "azimuths_deg":
                self.advice = self._hint("")
                self.use_step = QPushButton(self)
                self.use_step.setToolTip("Enters this step. Start and stop stay as they are.")
                self.use_step.clicked.connect(
                    lambda: self.axes["azimuths_deg"].set_step(float(self.use_step.property("step"))))
                row = QHBoxLayout()
                row.addWidget(self.advice, 1)
                row.addWidget(self.use_step, 0, Qt.AlignmentFlag.AlignTop)
                looks.addRow(row)

        self.output = ResultName(self)
        self.output.taken = lambda: [run.path for run in self.runs.runs if run.is_open()]
        self._group("4. Result", column).addRow("Name", self.output)
        self.advanced = BounceChoice(self)
        column.addWidget(self.advanced)
        column.addStretch(1)
        self._entries.installEventFilter(self)
        area = self._entries_area = QScrollArea(side)
        # The names by which the themes know the background of such an area.
        area.setObjectName("featureReviewScroll")
        self._entries.setObjectName("featureAssemblyContent")
        area.setWidgetResizable(True)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setFrameShape(QScrollArea.Shape.NoFrame)
        area.setWidget(self._entries)
        # What opens at the lower end would be out of sight. It has its height after this event.
        self.advanced.button.toggled.connect(lambda: QTimer.singleShot(
            0, lambda: area.ensureWidgetVisible(self.advanced)))
        area.setMinimumHeight(180)
        outer.addWidget(area, 1000)

        self.error = QLabel(side)
        self.error.setWordWrap(True)
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.setStyleSheet(_ERROR)
        self.error.hide()
        outer.addWidget(self.error)
        self.run_time = self._hint("")
        self.run_time.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.solve_button = QPushButton("Solve", side)
        self.solve_button.setObjectName("featureWorkflowAction")
        self.solve_button.setProperty("primaryAction", True)
        self.solve_button.clicked.connect(self.solve)
        row = QHBoxLayout()
        row.addWidget(self.advanced.button)
        row.addWidget(self.run_time, 1)
        row.addWidget(self.solve_button)
        outer.addLayout(row)
        self.runs = RunList(side)
        self.runs.open_button.clicked.connect(self._choose_result)
        self.runs.use_button.clicked.connect(lambda: self._use(self.runs.current()))
        self.runs.remove_button.clicked.connect(self._remove)
        self.runs.ticked.connect(self._plot_runs)
        self.runs.selected.connect(self._tell_the_run)
        outer.addWidget(self.runs, 1)
        return side

    def eventFilter(self, watched, event):
        """Give the entries the size that they need, and the list of runs the rest of the height."""
        if watched is self._entries and event.type() in (QEvent.Type.LayoutRequest, QEvent.Type.Resize):
            area, layout = self._entries_area, watched.layout()
            width = area.viewport().width()
            area.setMaximumHeight(max(
                area.minimumHeight(), layout.totalHeightForWidth(width)
                if layout.hasHeightForWidth() else layout.totalSizeHint().height()))
            # The scroll bar takes its place from them.
            area.parentWidget().setMinimumWidth(max(400, layout.totalMinimumSize().width()
                                                    + area.verticalScrollBar().sizeHint().width()))
        return super().eventFilter(watched, event)

    def _view_side(self):
        views = _Splitter(Qt.Orientation.Vertical, self)
        views.setChildrenCollapsible(False)
        self.canvas = LookScene(self)
        self.canvas.clicked.connect(self._choose_block_at)
        page = QWidget(self)
        page.setObjectName("poSolverSide")
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(self.canvas, 1)
        self.bounce_row = BounceRow(page)
        column.addWidget(self.bounce_row)
        views.addWidget(page)
        self.result_side = page = QWidget(self)
        page.setObjectName("poSolverSide")
        column = QVBoxLayout(page)
        self.plot = ResultPlot(page)
        self.plot.pointed.connect(self.canvas.point_from)
        self.plot.picked.connect(self.bounce_row.set_look)
        column.addWidget(self.plot, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        self.plotting_button = QPushButton("Show in Plotting", page)
        self.plotting_button.setToolTip(
            "Load what is plotted here into the datasets, and plot the same cut there.")
        self.plotting_button.clicked.connect(lambda: self.show_in_plotting.emit(
            {"files": [run.path for run in self.runs.plotted()], "cut": self.plot.cut()}))
        self.assembly_button = QPushButton("Use as the body in Assembly", page)
        self.assembly_button.setToolTip(
            "Assembly takes the marked run as the body's response, and the mesh as its surface.")
        self.assembly_button.clicked.connect(
            lambda: self.use_in_assembly.emit(self._body_of(self.runs.current())))
        row.addWidget(self.plotting_button)
        row.addWidget(self.assembly_button)
        column.addLayout(row)
        page.hide()                             # until there is a result
        views.addWidget(page)
        views.setSizes([1000, 1000])
        return views

    def _group(self, title, column):
        group = QGroupBox(title, self)
        form = QFormLayout(group)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        column.addWidget(group)
        return form

    def _hint(self, text):
        label = QLabel(text, self)
        label.setObjectName("featureHint")
        label.setWordWrap(True)
        return label

    @staticmethod
    def _show_row(widget, wanted):
        """Show or hide a row of the form that this widget stands in."""
        widget.parentWidget().layout().setRowVisible(widget, wanted)

    def apply_application_palette(self, palette):
        self._dark = bool(palette.get("is_dark", True))
        self.canvas.apply_theme(palette)
        self.materials.apply_application_palette(palette)
        self.runs.apply_application_palette(palette)
        self._follow_rays()
        self.plot.apply_application_palette(palette)

    # ---- what the mesh holds -----------------------------------------------

    def showEvent(self, event):
        super().showEvent(event)
        self._look_at_files()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._remember()

    def event(self, event):
        # Back from the CAD program, where a mesh may have been exported again.
        if event.type() == QEvent.Type.WindowActivate:
            self._look_at_files()
        return super().event(event)

    def closeEvent(self, event):
        for survey in (self._survey, self._area_survey, self._ray_survey):
            if survey is not None:
                survey.stop()
        super().closeEvent(event)

    def _mesh_changed(self):
        self._choose_units(self.mesh.recent.get(self.mesh.path()))
        self._propose_name()
        self._look_at_files()

    def _choose_units(self, units):
        if (index := self.units.findData(units)) >= 0:
            self.units.setCurrentIndex(index)

    def _propose_name(self):
        mesh = self.mesh.path()
        self.output.propose(suggested_name(mesh, self._agreed.values(), self.area),
                            Path(mesh).expanduser().parent if mesh else "")

    def _look_at_files(self):
        """Survey the chosen meshes, once each, while the entries are made."""
        if not self.isVisible():
            return
        units, held = self.units.currentData(), self._thread is not None
        self._survey = self._surveyed(
            self._survey, lambda mesh: MeshSurvey(mesh, held=held), self.mesh.path())
        self._area_survey = self._surveyed(
            self._area_survey, AreaSurvey, self.mesh.path(), self.area, extra=(units,),
            wanted=not self._has_blocks())
        if self._looked_at != self.mesh.path():     # another mesh is shown whole
            self._looked_at = self.mesh.path()
            self.materials.show_all()
        self._look.start()
        self._advise()

    @staticmethod
    def _surveyed(survey, kind, *paths, extra=(), wanted=True):
        """The survey of these files: the one there is, or a new one if all of them exist."""
        files = [Path(path).expanduser() for path in paths]
        wanted = wanted and all(paths) and all(file.is_file() for file in files)
        wanted = (*map(str, files), *extra) if wanted else ()
        if survey is not None and not (wanted and survey.is_of(*wanted)):
            survey.stop()
            survey = None
        return kind(*wanted) if wanted and survey is None else survey

    def _entered(self, key):
        """The samples of an entry; none while they cannot be read."""
        try:
            return self.axes[key].samples()
        except ValueError:
            return ()

    def _advise(self):
        """Say what the mesh is, which azimuth steps it needs, and how long the run takes."""
        survey = self._survey
        if survey is not None and self._thread is None:
            survey.resume()
        if not any(each is not None and each.running()
                   for each in (survey, self._area_survey, self._ray_survey)):
            self._look.stop()
        self._tell_the_mesh()
        self._tell_the_skin()
        self._tell_the_looks()
        self._draw_shape()
        self._follow_rays()
        if self._waiting is not None and not self._reading():
            shown, self._waiting = self._waiting, None
            self._show_reading(False)
            self._solve(shown)

    def _reading(self):
        """Whether the mesh is still read, so that its blocks are not known yet."""
        return self._survey is not None and self._survey.blocks is None and not self._survey.problem

    def _tell_the_mesh(self):
        survey, size, said, tip = self._survey, "", "", ""
        if survey is not None and survey.problem:
            said = "The mesh cannot be used. " + survey.problem.replace(
                str(Path(self.mesh.path()).expanduser()), Path(self.mesh.path()).name)
        elif survey is not None and survey.blocks is not None:
            size = (" \u00d7 ".join(f"{size:,.0f}" if size >= 1000.0 else f"{size:.3g}"
                                   for size in survey.size)
                    + f" {UNIT_ABBREVIATIONS[self.units.currentData()]}")
            self.mesh.remember()
            tip = f"The size along x, y and z. The mesh has {survey.count:,} triangles."
            if survey.open_parts:
                said = "The mesh has holes. A closed one is safer."
            good_to = survey.good_to_ghz / UNIT_SCALE_M[self.units.currentData()]
            if max(self._entered("frequencies_ghz"), default=0.0) > good_to:
                said = f"{said} The flat triangles stand for a round shape up to about {good_to:.2g} " \
                       "GHz. Export the mesh finer for higher frequencies.".lstrip()
        elif survey is not None:
            size = "Reading the mesh\u2026"
        elif self.mesh.path():
            said = "There is no such file."
        self.mesh_size.setText(size)
        self.mesh_size.setToolTip(tip)
        self.mesh_hint.setText(said.strip())
        self._show_row(self.mesh_hint, bool(said))
        self._show_row(self.flip_normals, bool(survey is not None and survey.open_parts)
                       or self.flip_normals.isChecked())

    def _tell_the_looks(self):
        survey, rules = self._survey, self._rules
        said, tip, step, coarse, takes = "", "", 0.0, False, ""
        frequencies, azimuths = self._entered("frequencies_ghz"), self._entered("azimuths_deg")
        elevations = self._entered("elevations_deg")
        if survey is not None and survey.width and frequencies and frequencies[0] > 0.0:
            units = self.units.currentData()
            lobe = rules.azimuth_lobe_deg(
                survey.width * UNIT_SCALE_M[units], frequencies, elevations or (0.0,))
            if lobe < 90.0:
                step, entered = rules.advised_step_deg(lobe), rules.sweep_step_deg(azimuths)
                coarse = rules.is_too_coarse(entered, lobe)
                peaks = (f"At {frequencies[-1]:g} GHz this body, {survey.width:,.3g} "
                         f"{UNIT_ABBREVIATIONS[units]} across, has peaks as narrow as {lobe:.2g}\u00b0. ")
                tip = peaks + f"Steps of {step:g}\u00b0 follow them."
                fine = entered <= step * (1.0 + 1e-9)       # a few single looks need no step
                if coarse:
                    said = peaks + f"Steps of {entered:.3g}\u00b0 can miss them."
                elif not fine:
                    said = tip
                if not self.axes["azimuths_deg"].is_range() or azimuths and fine:
                    step = 0.0          # nothing to enter
        speed = survey is not None and survey.speeds.get(
            (any(self.materials.materials().values()), self.advanced.bounces() == 1))
        if speed and frequencies and azimuths and elevations:
            looks = len(azimuths) * len(elevations)
            seconds = speed.seconds(looks, len(frequencies))
            words = rules.in_words(seconds)
            takes = (f"Takes {'about ' if words[0].isdigit() else ''}{words} for {looks:,} "
                     f"look{'s' if looks > 1 else ''}.")
        elif survey is not None and survey.running():
            takes = "Looking at the mesh\u2026"
        self.axes["azimuths_deg"].setToolTip(tip)
        self.advice.setText(said)
        self.advice.setVisible(bool(said))
        self.advice.setStyleSheet(_WARNING if coarse else "")
        self.use_step.setText(f"Set step to {step:g}\u00b0")
        self.use_step.setProperty("step", step)
        self.use_step.setVisible(bool(step))
        self.run_time.setText(takes)

    def _has_blocks(self):
        """Whether the mesh, as far as it is read, has blocks to choose between."""
        return len(self._block_names()) > 1

    def _block_names(self):
        return tuple((self._survey is not None and self._survey.blocks) or ())

    def _tell_the_skin(self):
        """A line for the material of each block, or of the whole body, or of its coated part."""
        if self._reading() and self.materials.lines():
            return                          # those of the mesh before, for a moment
        blocks, survey, said, wrong = self._has_blocks(), self._area_survey, "", False
        if blocks:
            lines = [(name, name, f"{name}: " + (
                f"{100.0 * share:.3g}% of the skin" if share >= 0.001 else "under 0.1% of the skin"),
                True) for name, share in self._survey.blocks.items()]
        elif self.area:
            part = Path(self.area).stem
            lines = [(_BODY, part, self.area, True),
                     (_REST, "Rest of the body", "Bare metal, where the coated part ends", False)]
            if survey is not None and survey.problem:
                said, wrong = survey.problem, True
            elif survey is not None and survey.share is not None:
                said = " ".join((f"{part} covers {100.0 * survey.share:.3g}% of the skin, "
                                 f"{survey.square_meters:.3g} m\u00b2.", *survey.warnings))
                wrong = bool(survey.warnings)
            elif survey is not None:
                said = f"Looking for {part} on the body\u2026"
            elif not Path(self.area).expanduser().is_file():
                said, wrong = f"The mesh {Path(self.area).name} was not found.", True
        else:
            lines = [(_BODY, "Whole body", "", True)]
        self.materials.show_lines(lines)
        self._propose_name()
        if self._other_materials() and not said:
            said, wrong = "The mesh has other blocks than before. Check the materials.", True
        self.area_hint.setText(said)
        self.area_hint.setStyleSheet(_WARNING if wrong else "")
        self._show_row(self.area_hint, bool(said))
        self.part_button.setVisible(not blocks)
        self.part_button.setText("Another part\u2026" if self.area else "Coat only a part\u2026")
        self.whole_button.setVisible(bool(self.area) and not blocks)

    def _other_materials(self):
        """Whether the coatings of the lines are others than were chosen, as the blocks changed."""
        return (self._survey is not None and self._survey.blocks is not None
                and self._agreed != self._coated_lines())

    def _coated_lines(self):
        return {key: file for key, file in self.materials.materials().items() if file}

    def _choose_part(self):
        path, _kind = QFileDialog.getOpenFileName(
            self, "Choose a mesh of the coated part of the skin", self.area or self.mesh.path(),
            SURFACE_MESH_FILTER)
        if path:
            self.set_area(path)

    def set_area(self, path):
        """Coat only the part of the skin that this mesh shows, or the whole body for no path."""
        self.area = native_path(path)
        self.error.hide()
        self._look_at_files()
        self._tell_the_skin()

    # ---- the shape ---------------------------------------------------------

    def _materials_changed(self):
        self.error.hide()
        self._agreed = self._coated_lines()
        self._tell_the_skin()
        self._tell_the_looks()
        self._draw_shape()

    def _draw_shape(self):
        """Draw the mesh in the colors of its materials, when any of that has changed."""
        survey, units = self._survey, self.units.currentData()
        if survey is None or survey.blocks is None:
            if self._drawn is not None:
                self._drawn = None
                self.canvas.clear()
            self.canvas.set_feedback(
                "empty", "Reading the mesh\u2026" if survey is not None and survey.running()
                else "The mesh cannot be shown" if survey is not None
                else "Choose a surface mesh, or drop one here, to see its shape")
            return
        colors, area, part = self.materials.colors(), (), self._area_survey
        hidden = {f"block/{name}" for name in self.materials.hidden()}
        if not self._has_blocks():
            if self.area:
                area = part.shown if part is not None else ()
            hidden = {"coated area" if key == _BODY else "bare metal" for key in self.materials.hidden()}
            colors = {**dict.fromkeys(survey.blocks, colors[_REST if self.area else _BODY]),
                      "coated area": colors[_BODY]}
        # The surveys themselves, not their ids: a new one could get the id of the last.
        rays = self.bounce_row.wanted.isChecked()
        if rays:                                # the rays go through it, and have colors of their own
            colors = dict.fromkeys(colors, METAL_COLOR)
        drawn = (survey, units, tuple(colors.items()), part if len(area) else None, rays, hidden)
        if drawn == self._drawn:
            return
        same = self._drawn is not None and self._drawn[:2] == drawn[:2]
        self._drawn, self._drawn_rays, scale = drawn, None, UNIT_SCALE_M.get(units, 1.0)
        canvas = self.canvas
        canvas.begin_scene_updates()
        try:
            canvas.clear()
            if len(area):
                parts = [("bare metal", area[0], next(iter(colors.values()))),
                         ("coated area", area[1], colors["coated area"])]
            else:
                parts = [(f"block/{name}", shown, colors.get(name, METAL_COLOR))
                         for name, shown in zip(survey.blocks, survey.shown)]
            parts = [(name, triangles * scale, closed, color)
                     for name, (triangles, closed), color in parts if len(triangles)]
            for name, triangles, _closed, color in parts:       # hidden ones can be outlined too
                canvas.add_body_triangles(
                    name, triangles, label=name.removeprefix("block/"), color=color, drawn=False)
            left = [part for part in parts if part[0] not in hidden]
            whole, parts = len(left) == len(parts), left        # else one can look inside
            if parts:
                # All in one surface, or the parts at the back would be drawn over those in front.
                canvas.add_body_triangles(
                    "body", np.concatenate([triangles for _name, triangles, _closed, _color in parts]),
                    alpha=0.3 if rays else 1.0, max_triangles=None,
                    closed=np.concatenate([closed for _name, _triangles, closed, _color in parts]) & whole,
                    color=to_rgba_array(np.repeat(
                        [color for _name, _triangles, _closed, color in parts],
                        [len(triangles) for _name, triangles, _closed, _color in parts])))
            canvas.encircle()
            if not same:
                canvas.fit_visible()
        finally:
            canvas.end_scene_updates()

    def _follow_rays(self):
        """Draw the rays of the look under the shape, as soon as they are followed."""
        self._tell_the_skin()                   # the mesh may have been read a moment ago
        row, files = self.bounce_row, (self.mesh.path(), "flipped" if self.flip_normals.isChecked() else "")
        known = self._survey is not None and self._survey.blocks is not None
        wanted = known and row.wanted.isChecked() and self.isVisible()
        if not wanted or self._ray_survey is not None and not self._ray_survey.is_of(*files):
            if self._ray_survey is not None:
                self._ray_survey.stop()
            self._ray_survey = None
        row.setVisible(known)
        self._draw_shape()
        if not wanted:
            return
        if self._ray_survey is None:
            self._ray_survey = RaySurvey(row.look(), *files)
        survey = self._ray_survey
        if not survey.ask(row.look()):
            row.said.setText(survey.problem or "Following the rays\u2026")
            if not survey.problem:
                self._look.start()
            return
        shown = survey, survey.look, self.advanced.bounces(), self._dark
        if self._drawn_rays == (*shown, row.least.currentIndex()):
            return
        row.tell(survey.paths, *shown[2:])
        self._drawn_rays = *shown, row.least.currentIndex()
        canvas, scale = self.canvas, UNIT_SCALE_M.get(self.units.currentData(), 1.0)
        canvas.begin_scene_updates()
        try:
            self._remove_rays()
            for name, lines, style in row.lines(survey.paths, *shown[2:]):
                canvas.add_lines(f"rays/{name}", lines * scale, label=name, linewidth=1.4, **style)
        finally:
            canvas.end_scene_updates()

    def _remove_rays(self):
        for name in self.canvas.model.group_ids:
            if name.startswith("rays/"):
                self.canvas.model.remove_group(name)

    def _mark_line(self, key):
        """Outline a block in the view, or the coated part."""
        name = f"block/{key}" if self._has_blocks() and key else "coated area" if (
            self.area and key == _BODY and self.materials.is_selected(key)) else None
        self.canvas.mark_group(name)

    def _choose_block_at(self, x, y, _twice=False):
        """Point out the line of the block that was clicked in the view."""
        axes, model, seen = self.canvas.axes, self.canvas.model, []
        for name in self._block_names() if self._has_blocks() else ():
            group = f"block/{name}"
            if group in model.group_ids and name not in self.materials.hidden():
                depth = surface_depth(
                    on_screen(axes, model.group(group).master_geometry), np.array([x, y], float), 0.0)
                if depth is not None:
                    seen.append((depth, name))
        if seen:
            self.materials.select(min(seen)[1])

    # ---- entries -----------------------------------------------------------

    def entries(self):
        """What is entered, to be entered again."""
        return dict(mesh=self.mesh.path(), units=self.units.currentData(),
                    flip_normals=self.flip_normals.isChecked(), bounces=self.advanced.bounces(),
                    area=self.area, materials=dict(self._agreed),
                    looks={key: entry.entered() for key, entry in self.axes.items()})

    def enter(self, entries):
        self.mesh.set_path(entries["mesh"])
        self._choose_units(entries["units"])
        self.flip_normals.setChecked(bool(entries["flip_normals"]))
        self.advanced.set_bounces(entries["bounces"])
        self.area = entries["area"]
        self.materials.use(entries["materials"])
        self._agreed = {key: file for key, file in self.materials.files.items() if file}
        for key, entered in entries["looks"].items():
            self.axes[key].enter(entered)
        self._propose_name()

    def _remember(self):
        """Keep the entries and the last meshes for the next start of GRIM."""
        if self._settings is not None:
            # A coating can show in the list again with a block of a mesh before. Solve asks about it
            # until it is chosen anew, so what was chosen is kept beside what is shown.
            self._settings.setValue(_REMEMBERED, json.dumps(dict(
                self.entries(), materials={**self._agreed, **self._coated_lines()},
                agreed=self._agreed, recent=self.mesh.recent, folder=self.output.chosen_folder(),
                paint=self.materials.paint())))

    def _restore(self):
        """Enter what was entered last. A mesh that is gone is left out, with its materials."""
        try:
            last = json.loads(self._settings.value(_REMEMBERED))
            recent = {str(path): str(units) for path, units in last["recent"].items()}
            if not Path(last["mesh"]).expanduser().is_file():
                last.update(mesh="", flip_normals=False, area="", materials={})
            self.enter(last)
            if last["mesh"] and "agreed" in last:
                self._agreed = dict(last["agreed"])
            self.mesh.use_recent(recent)
            if "paint" in last:                 # an earlier version did not keep the colors
                self.materials.repaint_as(last["paint"])
            if last["folder"] and Path(last["folder"]).is_dir():
                self.output.set_folder(last["folder"])
                self.output.next()
        except (AttributeError, KeyError, TypeError, ValueError, OSError):
            pass                                # nothing was kept, or by another version

    # ---- files dropped on the tab ------------------------------------------

    def dragEnterEvent(self, event):
        if self._droppable(event.mimeData()):
            event.acceptProposedAction()
        else:                                   # other files go to the datasets, as in every tab
            super().dragEnterEvent(event)

    def dropEvent(self, event):
        for path in self._droppable(event.mimeData()):
            if Path(path).suffix.casefold() in SURFACE_MESH_SUFFIXES:
                self.mesh.set_path(path)
                self.mesh.editing_finished.emit()
            else:
                self.open_result(path)
        event.acceptProposedAction()

    def _droppable(self, dropped):
        """The first mesh among the dropped files, or else the results of this solver."""
        if self._waiting is not None:           # Solve still reads the mesh of the entries
            return []
        files = [url.toLocalFile() for url in dropped.urls() if url.isLocalFile()]
        meshes = [file for file in files if Path(file).suffix.casefold() in SURFACE_MESH_SUFFIXES]
        return meshes[:1] or [file for file in files if is_result(file)]

    @staticmethod
    def _check_coating(path, frequencies, block=""):
        """The coating file, if it exists and holds these frequencies."""
        coating = Path(path).expanduser()
        if not coating.is_file():
            raise ValueError(
                f"The coating file {coating.name} " + (
                    f"of block {block} " if block else "") + "was not found. Choose it again, or metal.")
        try:
            load_ghost_module("ghost_backend.assembly.coated_skin").skin_impedance(
                coating, frequencies)
        except ValueError as exc:
            raise ValueError(f"Block {block}: {exc}" if block else str(exc)) from exc
        return str(coating)

    def _checked_coating(self, mesh, found, coating):
        """The coating and its area for a mesh without blocks."""
        if not coating:
            return {}
        coating = self._check_coating(coating, found["frequencies_ghz"])
        if not self.area:
            return dict(coating=coating)
        area = Path(self.area).expanduser()
        if not area.is_file():
            raise ValueError(f"The mesh {area.name} of the coated part was not found. Choose another "
                             "part, or coat the whole body.")
        survey = self._area_survey
        if (survey is not None and survey.problem
                and survey.is_of(str(mesh), str(area), found["units"])):
            raise ValueError(survey.problem)
        return dict(coating=coating, coated_area=str(area))

    def settings(self):
        """The checked entries; raise ValueError with what is missing."""
        mesh, survey = Path(self.mesh.path()).expanduser(), self._survey
        if not self.mesh.path() or not mesh.is_file():
            raise ValueError("Choose the surface mesh of the body.")
        if survey is not None and survey.problem and survey.blocks is None:
            raise ValueError(survey.problem)
        found = dict(mesh=str(mesh), units=str(self.units.currentData()), coating="",
                     coated_area="", block_coatings={}, bounces=self.advanced.bounces(),
                     flip_normals=self.flip_normals.isChecked())
        for key, entry in self.axes.items():
            found[key] = entry.samples()
        load_ghost_module("ghost_backend.assembly.mesh_estimate").check_estimate_grid(
            *(found[key] for key in self.axes))
        materials = self.materials.materials()
        if _BODY in materials:
            found.update(self._checked_coating(mesh, found, materials[_BODY]))
        else:
            found["block_coatings"] = materials
            for block, file in materials.items():
                if file:
                    self._check_coating(file, found["frequencies_ghz"], block)
        if not self.output.path():
            raise ValueError("Enter a name for the result.")
        output = Path(self.output.path())
        if set(output.name) & set('<>:"|?*\\/'):
            raise ValueError(f"The name of a file cannot hold any of < > : \" | ? *. Change {output.stem}.")
        if not output.parent.is_dir():
            raise ValueError(f"The folder {output.parent} does not exist.")
        try:
            os.stat(output)
        except FileNotFoundError:
            pass
        except OSError as exc:                  # such as a name that is too long
            raise ValueError(f"No file can have this name ({exc.strerror}). Enter another.") from exc
        found["output_grim"] = str(output)
        return found

    # ---- solving -----------------------------------------------------------

    def solve(self):
        """Check the entries and solve in the background, after the runs that wait."""
        if self._waiting is not None:           # the button cancels, as long as the mesh is read
            self._waiting = None
            self._show_reading(False)
            self.status_changed.emit("Canceled. No file was changed.")
        else:
            self._solve(tuple(self.materials.lines()))

    def _show_reading(self, reading):
        self._entries.setEnabled(not reading)
        self.solve_button.setText("Cancel" if reading else "Solve")

    def _solve(self, shown):
        """Solve, if the lines of the materials are still those that were ``shown``.

        While the mesh is read the run waits, with its entries locked.
        """
        self._look_at_files()
        reading = self._reading()
        self._tell_the_skin()                   # the mesh may have been read just now
        try:
            if not reading and (shown != tuple(self.materials.lines()) or self._other_materials()):
                self._agreed = self._coated_lines()
                self._tell_the_skin()
                raise ValueError("The mesh has other blocks than before. Check the materials, then "
                                 "press Solve again.")
            settings = self.settings()
        except ValueError as exc:
            self._tell_error(str(exc))
            return
        self.error.hide()
        if same := [run.name for run in self.runs.runs if run.solves(settings)]:
            self._tell_error(f"{same[0]} is in the list with these settings already.")
            return
        output = Path(settings["output_grim"])
        if str(output).lower() in {path.lower() for path in self.output.taken()}:
            self._tell_error(f"A run in the list will write {output.name}. Enter another name.")
            return
        if output.exists() and output != self._may_replace:
            if QMessageBox.question(
                    self, "Replace the file?", f"{output.name} exists already. Replace it?",
            ) != QMessageBox.StandardButton.Yes:
                return
            self._may_replace = output
        if reading:
            self._waiting = shown
            self._show_reading(True)
            self.status_changed.emit("Reading the mesh\u2026")
            self._look.start()
            return
        self._may_replace = None
        self.mesh.remember(settings["units"])
        self._remember()
        run = Run(output, self.entries(), settings)
        self.runs.add(run)
        self.runs.select(run)
        self.output.next()                      # the next run gets a file of its own
        self._go_on()

    def _tell_error(self, text):
        self.error.setText(text)
        self.error.show()

    def _go_on(self):
        """Start the first run that waits, unless one goes on."""
        waiting, started = [run for run in self.runs.runs if run.state == WAITING], self._thread is None
        while waiting and self._thread is None:
            run = waiting.pop(0)
            if changed := run.changed_file():   # it would solve something else than was asked for
                self._end(run, f"{changed} has changed since this run was added. Press Use these "
                               "settings, then Solve.")
            else:
                self._start(run)
        if self._running is not None:
            self.status_changed.emit((f"Solving {self._running.name}\u2026" if started
                                      else f"{waiting[-1].name} is solved later.") + (
                f" {len(waiting)} run{'s' if len(waiting) > 1 else ''} waiting." if waiting else ""))

    def _start(self, run):
        if self._survey is not None:
            self._survey.hold()
        settings = run.settings

        def operation(cancel_check, progress_callback):
            return load_ghost_module("ghost_backend.assembly.mesh_estimate").estimate_body_from_mesh(
                **settings, cancel_check=cancel_check, progress_callback=progress_callback)

        thread, worker = QThread(self), _OperationWorker(operation, cooperative=True)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.progress.connect(self._progressed)
        for signal, slot in ((worker.succeeded, self._solved), (worker.failed, self._failed),
                             (worker.cancelled, self._canceled)):
            signal.connect(slot)
            signal.connect(thread.quit)
        # The window drops the worker once the thread has ended. A worker that deletes itself in
        # its own thread can freeze GRIM.
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._ended)
        self._thread, self._worker, self._running = thread, worker, run
        run.state, run.started = RUNNING, time.monotonic()
        self.runs.refresh(run)
        thread.start()

    @Slot(int, str)
    def _progressed(self, percent, _message):
        run = self._running
        if run is not None and run.state == RUNNING:
            spent, run.percent = time.monotonic() - run.started, percent
            if percent >= 5 and spent > 2.0:
                run.said = f"{self._rules.in_words(spent * (100 - percent) / percent)} left"
            self.runs.refresh(run)

    @Slot(object)
    def _solved(self, result):
        run = self._running
        run.path, run.said = str(result["output"]), ""
        if result["saved_elsewhere"]:
            self._tell_error(f"{result['saved_elsewhere']} The result was saved as {run.path}.")
        try:
            run.read()
        except ValueError as exc:
            self._end(run, f"The body was solved and saved. {exc}")
            return
        self._replace_others(run)
        self.runs.tick(run)
        self._tell_the_run()
        count, waiting = len(result["warnings"]), sum(each.state == WAITING for each in self.runs.runs)
        self.status_changed.emit(
            f"Solved the body and saved {Path(run.path).name}." + (
                f" {count} thing{'s' if count > 1 else ''} to check: rest the pointer on the run."
                if count else "") + (f" {waiting} more to go." if waiting else ""))

    def _end(self, run, problem):
        """Leave a run that failed in the list, and say why."""
        run.state, run.said = FAILED, problem
        self.runs.refresh(run)
        self._tell_error(f"{run.name}: {problem}")
        self.status_changed.emit(f"{run.name} failed.")

    @Slot(str)
    def _failed(self, text):
        self._end(self._running, text)

    @Slot(str)
    def _canceled(self, _text):
        self._drop(self._running)

    def _drop(self, run):
        """Take a run off the list that has written nothing."""
        self.runs.remove(run)
        self.output.next()                      # its name is free again
        self.status_changed.emit(f"Canceled {run.name}. No file was changed.")

    @Slot()
    def _ended(self):
        self._thread = self._worker = self._running = None
        self._go_on()
        self._look_at_files()

    def _remove(self):
        """Take the marked run off the list, or cancel it when it goes on or waits."""
        run = self.runs.current()
        if run is None or run.state == STOPPING:
            return
        if run.state == RUNNING:
            self._worker.request_cancel()
            run.state, run.said = STOPPING, ""
            self.runs.refresh(run)
        elif run.state == WAITING:
            self._drop(run)
        else:
            self.runs.remove(run)

    def job_is_running(self):
        """Whether a run goes on or waits."""
        return self._thread is not None or self._waiting is not None or any(
            run.is_open() for run in self.runs.runs)

    @Slot()
    def request_cancel(self):
        """Cancel every run, as the window is closed."""
        if self._waiting is not None:
            self.solve()
        for run in [run for run in self.runs.runs if run.state == WAITING]:
            self._drop(run)
        for run in [run for run in self.runs.runs if run.state == RUNNING]:
            self.runs.select(run)
            self._remove()

    # ---- results -----------------------------------------------------------

    @property
    def result(self):
        """The file of the marked run, once it is solved."""
        run = self.runs.current()
        return run.path if run is not None and run.state == DONE else ""

    def _plot_runs(self):
        plotted = self.runs.plotted()
        self.plot.show_runs(plotted)
        self.plotting_button.setEnabled(bool(plotted))
        self.result_side.setVisible(any(run.state == DONE for run in self.runs.runs))

    def _tell_the_run(self):
        """Offer what can be done with the marked run, and say why it failed if it did."""
        run = self.runs.current()
        self.assembly_button.setEnabled(run is not None and run.state == DONE)
        self.result_side.setVisible(any(each.state == DONE for each in self.runs.runs))
        if run is not None and run.state == FAILED:
            self._tell_error(f"{run.name}: {run.said}")

    def _replace_others(self, run):
        """Drop earlier results of the same file from the list, as it holds this one now."""
        for each in [each for each in self.runs.runs if each is not run and not each.is_open()
                     and each.path.lower() == run.path.lower()]:
            self.runs.remove(each)

    def _choose_result(self):
        paths, _kind = QFileDialog.getOpenFileNames(
            self, "Open results of the PO solver", self.result or self.output.path(),
            "GRIM response (*.grim);;All files (*)")
        for path in paths:
            self.open_result(path)

    def open_result(self, path):
        """Add a saved result to the list. Without a mesh in the entries, take its settings too."""
        run = Run(path)
        try:
            run.read()
        except ValueError as exc:
            self._tell_error(str(exc))
            return
        self._replace_others(run)
        self.runs.add(run)
        self.runs.select(run)
        self.runs.tick(run)
        self.error.hide()
        if not self.mesh.path():
            self._use(run)

    def _files_of(self, run):
        """The mesh, the coated area and the materials of a run, and what is odd about them."""
        if run.entries is not None:
            changed = run.changed_files() if run.state == DONE else ()
            return ({key: run.entries[key] for key in ("mesh", "area", "materials")},
                    [f"{name} has changed since" for name in changed])
        folders = [Path(run.path).parent, *(Path(file).parent for file in (
            self.mesh.path(), *self.materials.files.values()) if file)]
        odd = []

        def found(entry, kind):
            """The file, looked for beside the result, the mesh and the last coating."""
            name, contents = str(entry.get(kind) or ""), entry.get(kind + "_sha256")
            files = [folder / name for folder in folders if name and (folder / name).is_file()]
            same = [file for file in files if sha256(file.read_bytes()).hexdigest() == contents]
            if name and not same:
                odd.append(f"{name} has changed since" if files else f"{name} was not found")
            return str((same + files + [name])[0])

        mesh = found(run.record, "mesh")
        folders.append(Path(mesh).parent)
        return dict(mesh=mesh, area=found(run.record, "coated_area"), materials={
            _BODY: found(run.record, "coating"), **{
                str(block["name"]): found(block, "coating") for block in run.record.get("blocks") or ()}}), odd

    def _body_of(self, run):
        """What Assembly needs of a run."""
        mesh = self._files_of(run)[0]["mesh"]
        return dict(response=run.path, mesh=mesh if Path(mesh).is_file() else "",
                    units=run.record.get("mesh_units", ""), flip_normals=bool(run.record.get("flip_normals")))

    def _use(self, run):
        """Enter what this run was solved with, or will be."""
        if self._waiting is not None:           # Solve still reads the mesh of the entries
            return
        files, odd = self._files_of(run)
        entries, record = run.entries, run.record
        if entries is None:
            for key, samples in run.axes.items():
                self.axes[key].show_samples(samples)
            entries = dict(
                self.entries(), **files, units=record.get("mesh_units"), flip_normals=record.get("flip_normals"),
                bounces=None if record.get("all_bounces") else int(record.get("bounces", 1)))
        self.enter(entries)
        self.output.follow(run.path)
        self._may_replace = None
        self.error.hide()
        self._look_at_files()
        if odd:
            self._tell_error("Before you solve again: " + ", ".join(dict.fromkeys(odd)) + ".")
