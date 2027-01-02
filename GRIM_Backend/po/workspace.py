"""The page of the PO Solver tab and of the Full Wave tab: a mesh, its materials and the looks in; a response file out.

The physics lives in ``GRIM_Backend.po.calculation.mesh_estimate``.
"""
from __future__ import annotations

import ctypes
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import re
import threading
import time
from hashlib import sha256

import numpy as np
from matplotlib.colors import to_rgba_array
from PySide6.QtCore import QEvent, QPointF, Qt, QThread, QTimer, Signal, Slot
from PySide6.QtWidgets import (
    QCheckBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPushButton, QScrollArea, QSplitter, QVBoxLayout, QWidget,
)

from GRIM_Backend.assembly import status_colors
from GRIM_Backend.assembly.model import (
    SURFACE_MESH_FILTER, SURFACE_MESH_SUFFIXES, UNIT_ABBREVIATIONS, UNIT_CHOICES, UNIT_SCALE_M,
)
from GRIM_Backend.assembly.panel import _OperationWorker
from GRIM_Backend.assembly.scene_picking import on_screen, surface_depth
from GRIM_Backend.assembly.skin_view import for_the_view
from GRIM_Backend.assembly.vehicle_ui import copy_dropped
from GRIM_Backend.geometry.surface import read_surface_blocks
from GRIM_Backend.po.bounces import BounceChoice, BounceRow, RaySurvey
from GRIM_Backend.po.calculation import coated_skin, estimate_advice, full_wave, mesh_estimate, round_body
from GRIM_Backend.po.entries import (
    METAL_COLOR, MaterialList, MeshChoice, ResultName, SamplesEntry,
)
from GRIM_Backend.po.plot import ResultPlot
from GRIM_Backend.po.runs import (
    AXES, DONE, FAILED, RUNNING, STOPPING, WAITING, Run, RunList, coats, files_of, is_result,
)
from GRIM_Backend.po.scene import LookScene
from GRIM_Backend.po.surveys import Survey, last_saved, native_path
from GRIM_Backend.po.tab import FULL_WAVE_TAB_TITLE, PO_TAB_TITLE, Solving
from GRIM_Backend.ui.no_wheel import NoWheelComboBox
from GRIM_Backend.ui.palette import APPLICATION_PALETTES, DEFAULT_APPLICATION_PALETTE

_ROUND_BODY = "#38bdf8"                     # its outline, on the mesh
_IN_NO_NAME = '<>:"|?*\\/'                  # what no file can have in its name
_MOST_LETTERS = 100                         # for the materials in the name of a result

# The line for the skin of a mesh without blocks, or of its coated part, and that of the rest.
_BODY, _REST = "", "rest"

# What can solve a run on either tab: (the value of ``method_of``, its name in the list, what it is there for).
# The list is shown where there is a choice.
_PO = (("po", "PO", ""),
       ("po_ghost", "PO with GHOST's round body",
        "For a rocket or a missile. GHOST solves the body without its fins, and PO adds the fins.\n"
        "This is closer near the nose and the tail, and takes longer."))
_FULL_WAVE = (("full_wave", "Full wave", ""),)


def method_of(entries):
    """What solves a run with these entries or this record, as its name says it."""
    return "full_wave" if entries.get("full_wave") else "po_ghost" if entries.get("round_body") else "po"


def suggested_name(mesh, materials, method="po"):
    """The name of a result: the mesh, the method, and the coatings with their blocks.
    ``materials`` is {block: file, or nothing for metal}."""
    if not str(mesh).strip():
        return ""
    found, words = coats(materials), []
    for blocks, file in found:
        # A mesh can give its blocks names that no file can have.
        words += [re.sub(f"[{re.escape(_IN_NO_NAME)}]", "_", block) for block in blocks] if len(blocks) < 3 else [
            f"{len(blocks)}_blocks"]
        words.append(Path(file).stem)
    if len(found) > 2 or len("_".join(words)) > _MOST_LETTERS:
        words = [f"{len(found)}_coating{'s' if len(found) > 1 else ''}"]
    return "_".join([Path(mesh).stem, method, *words])


@lru_cache(maxsize=64)
def _impedance(file, _saved, frequencies):
    """That of a coating at these frequencies over free space, read again when the file is saved anew."""
    return coated_skin.bounded(coated_skin.skin_impedance(file, frequencies))


class MeshSurvey(Survey):
    """The blocks of a mesh, its size and whether it is closed. What a tab needs for its methods is tried next."""

    _turn = threading.Lock()                # one for both tabs, as what is tried is timed
    blocks = None                           # {name: share of the skin} once it is read
    shown = ()                              # (triangles, closed, normal) of each block for the view
    size = None                             # in units of the mesh
    count = open_parts = 0
    good_to_ghz = None                      # once the shape is known; were the units meters

    def __init__(self, *files, held=False):
        self._held = held                   # whether trials wait, as a run goes on or the tab is not shown
        super().__init__(*files)

    def _read(self, mesh):
        triangles, block, names = read_surface_blocks(mesh)
        area = np.linalg.norm(np.cross(
            triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1)
        share = np.bincount(block, weights=area, minlength=len(names)) / max(area.sum(), 1e-300)
        self.size, self.count = np.ptp(triangles.reshape(-1, 3), axis=0), len(triangles)
        self.shown = for_the_view(triangles, block, len(names))
        self.blocks = dict(zip(names, share.tolist()))
        shape = estimate_advice.shape_of(triangles, cancel_check=self._stop.is_set)
        self.open_parts = shape.open_part_count
        self.good_to_ghz = shape.coarse_above_ghz()
        self._judge(shape)

    def _stopped(self):
        return self._held or self._stop.is_set()

    def hold(self):
        """Stop what is tried: it would take turns with a run. The mesh is read all the same."""
        self._held = True

    def resume(self):
        """Let trials begin again, once the thread has ended."""
        if self._held and not self.running():
            self._held = False


class PoSurvey(MeshSurvey):
    """Whether GHOST can solve the round body of a mesh, and how fast its looks are."""

    round_body = None                       # as GHOST can solve it, or False if there is none
    apart = None                            # or its parts lie apart: round_body.PartsApart
    speeds = {}                             # (coated, one bounce only): estimate_advice.Speed

    def _judge(self, shape):
        try:
            self.round_body = round_body.find_round_body(
                shape.triangles, cancel_check=self._stop.is_set) or False
        except round_body.PartsApart as apart:
            self.apart, self.round_body = apart, False
        self._try_looks(shape)

    def ask_looks(self):
        """Make the trial looks that are missing, as a run went on or the tab was left."""
        if len(self.speeds) < 4 and not (self.problem or self.running() or self._stopped()):
            self._start(self._try_looks)

    def _try_looks(self, shape=None):
        """``shape`` is large and not kept. Without it the mesh is read again."""
        if shape is None:
            shape = estimate_advice.shape_of(
                read_surface_blocks(self.files[0])[0], cancel_check=self._stopped)
        edges = None
        for once in (False, True):
            for coated in (False, True):
                if self._stopped():
                    return
                if (coated, once) not in self.speeds:
                    edges = edges or estimate_advice.tried_edges(shape, self._stopped)
                    speed = estimate_advice.measured_speed(
                        shape, coated=coated, bounces=1 if once else None, edges=edges,
                        cancel_check=self._stopped)
                    self.speeds = {**self.speeds, (coated, once): speed}


class FullWaveSurvey(MeshSurvey):
    """Whether a mesh can be solved in full wave, and how fast that is."""

    size_of_skin = None                     # full_wave.Size of the shape, if that can solve it
    no_full_wave = ""                       # or why it cannot
    trials = {}                             # {(side, GHz): (triangles, full_wave.Speed), or what is wrong}

    def __init__(self, *files, held=False):
        self._halt = ctypes.c_int(0)        # ends a trial in the library
        super().__init__(*files, held=held)

    def _judge(self, shape):
        try:
            self._skin = full_wave.skin_of(shape, self._stop.is_set)
            self.size_of_skin = full_wave.Size.of(shape)
        except ValueError as exc:
            self.no_full_wave = str(exc)

    def ask(self, *wanted):
        """Make even triangles of this side, in units of the mesh, and try some of them at this frequency,
        as if those were meters. Returns what is found once it is, or what is wrong."""
        self._wanted = wanted
        if wanted not in self.trials and not (self.problem or self.running() or self._stopped()):
            self._halt.value = 0                # only now, as the last trial had to see it
            self._start(self._try)
        return self.trials.get(wanted)

    def _try(self):
        while (wanted := self._wanted) not in self.trials and not self._stopped():
            side, frequency = wanted
            try:
                skin = full_wave.even(self._skin, side, self._halt)
                found = len(skin.faces), full_wave.measured_speed(skin, frequency)
            except ValueError as exc:
                found = str(exc)
            self.trials = {**self.trials, wanted: found}

    def stop(self):
        super().stop()
        self._halt.value = 1

    def hold(self):
        super().hold()
        self._halt.value = 1


class AreaSurvey(Survey):
    """Which share of the skin of a mesh the mesh of a coated area covers."""

    _turn = threading.Lock()
    share, square_meters, warnings, shown = None, 0.0, (), ()

    def _read(self, mesh, area, units):
        share, self.square_meters, self.warnings, triangles, skin = mesh_estimate.coated_share(
            mesh, area, units, cancel_check=self._stop.is_set)
        self.shown = for_the_view(triangles, skin, 2)       # bare, coated
        self.share = share


class _Splitter(QSplitter):
    """A splitter whose least size counts its border, which Qt leaves out."""

    def minimumSizeHint(self):
        return super().minimumSizeHint() + self.size() - self.contentsRect().size()


class SolverWorkspace(QWidget):
    """Mesh, materials and looks on the left; the shape, the runs and their plot on the right.

    It is the page of the PO Solver tab, or of the Full Wave tab. Either shows only what its methods need.
    """

    status_changed = Signal(str)
    show_in_plotting = Signal(object)       # {"files", "cut", "note"}
    use_in_assembly = Signal(object)        # {"response", "mesh", "units", "flip_normals"}

    def __init__(self, parent=None, settings=None, *, full_wave=False, solving=None):
        """``settings`` is the QSettings that keeps the last entries, if any does. ``solving`` knows the
        runs of both tabs; without it the page is alone."""
        super().__init__(parent)
        self.title, self._full = FULL_WAVE_TAB_TITLE if full_wave else PO_TAB_TITLE, full_wave
        self._methods = _FULL_WAVE if full_wave else _PO
        self._settings = settings           # of GRIM, and the keys of the last entries of both tabs there
        self._remembered, self._others = (f"{tab}/entries-v1" for tab in (
            ("full-wave", "po-solver") if full_wave else ("po-solver", "full-wave")))
        self._solving = solving or Solving(self)
        self._solving.pages.append(self)
        self._solving.changed.connect(self._runs_changed)
        self.setObjectName("poSolver")
        self.setStyleSheet("QWidget#poSolverSide QLabel { border: none; background: transparent; }")
        self._survey = self._area_survey = self._ray_survey = self._drawn = self._drawn_rays = None
        self._looked_at = ""                    # the mesh whose blocks can be hidden in the view
        self._thread = self._worker = self._running = None      # of the run that goes on
        # The material lines and the files when Solve was pressed, until the mesh is read.
        self._waiting = None
        self._agreed = {}                       # the coatings that were chosen, {line: file}
        self._carried = []                      # the material files that are dragged over the tab
        self._aimed, self._selected = (), ()    # the lines that they would coat; those selected before
        self._may_replace = None                # the file that was agreed to, as it was then
        self._news = []                         # what was told of runs and files, one line each
        self._note = ""                         # what Plotting could not show of the plot
        self._lost = ""                         # the chosen method whose place PO took, for the mesh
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
        # The second comes even if PO is chosen where the mesh has led to it.
        for signal in (self.method.currentIndexChanged, self.method.activated):
            signal.connect(self._method_changed)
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
            "The whole outer skin as a closed STL, facet or Exodus mesh, with wings and fins.")
        body.addRow("Surface mesh", self.mesh)
        self.units = NoWheelComboBox(self)
        for label, value in UNIT_CHOICES:
            self.units.addItem(label, value)
        self.units.setToolTip("Mesh files do not say their units. Compare the size beside it.")
        self.mesh_size = self._hint("")
        row = QHBoxLayout()
        row.addWidget(self.units)
        row.addWidget(self.mesh_size, 1)
        body.addRow("Mesh units", row)
        self.mesh_hint = self._hint("")
        self.mesh_hint.setStyleSheet(f"color: {status_colors.todo()};")
        body.addRow(self.mesh_hint)
        self.flip_normals = QCheckBox("Flip mesh normals", self)
        self.flip_normals.setToolTip(
            "For a mesh with holes whose triangles face inward. A closed mesh needs no flip.")
        self.show_normals = QCheckBox("Show normals", self)
        self.show_normals.setToolTip(
            "Colors the mesh in the 3-D view: blue where its normals point to you, red where they point "
            "away. A body that is right is blue all around.")
        self.flip_row = QWidget(self)
        row = QHBoxLayout(self.flip_row)
        row.setContentsMargins(0, 0, 0, 0)
        for box in (self.flip_normals, self.show_normals):
            row.addWidget(box)
            box.toggled.connect(self._show_the_normals)
        row.addStretch(1)
        self.flip_normals.clicked.connect(lambda: self.show_normals.setChecked(True))
        body.addRow("", self.flip_row)
        self.method = NoWheelComboBox(self)
        for method, name, _use in self._methods:
            self.method.addItem(name, method)
        body.addRow("Method", self.method)
        self._show_row(self.method, len(self._methods) > 1)

        skin = self._group("2. Material", column)
        self.materials = MaterialList(self)
        self.materials.chosen.connect(self._mark_line)
        self.materials.mesh_folder = lambda: self.mesh.path() and str(Path(self.mesh.path()).parent)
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

        self.output = ResultName(self)
        self.output.taken = self._solving.taken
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
        self.error.setStyleSheet(f"color: {status_colors.error()};")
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
        self.advanced.button.setHidden(self._full)      # full wave has no bounces to choose
        row.addWidget(self.run_time, 1)
        row.addWidget(self.solve_button)
        outer.addLayout(row)
        self.open_button = QPushButton("Open result\u2026", side)
        self.open_button.setToolTip(
            f"Add a saved result of the {PO_TAB_TITLE} or {FULL_WAVE_TAB_TITLE} tab to the list of runs.")
        self.open_button.clicked.connect(self._choose_result)
        self.mimic_button = QPushButton(f"Mimic {'PO' if self._full else 'Full Wave'} tab setup", side)
        self.mimic_button.clicked.connect(self._mimic)
        row = QHBoxLayout()
        row.addWidget(self.open_button)
        row.addWidget(self.mimic_button)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)
        return side

    def eventFilter(self, watched, event):
        """Give the entries no more height than they need, so that Solve stands right below them."""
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
        self.runs = RunList(self)               # hidden until there is a run
        self.runs.use_button.clicked.connect(lambda: self._use(self.runs.current()))
        self.runs.remove_button.clicked.connect(self._remove)
        self.runs.plotted_changed.connect(self._plot_runs)
        self.runs.selected.connect(self._tell_the_run)
        page = QWidget(self)
        page.setObjectName("poSolverSide")
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)
        upper = _Splitter(Qt.Orientation.Horizontal, page)
        upper.setChildrenCollapsible(False)
        for widget in (self.canvas, self.runs):
            upper.addWidget(widget)
        upper.setSizes([1000, 1200])            # the texts of the list need more width than the shape
        column.addWidget(upper, 1)
        # Below both: beside the list, the entries for the rays make the window wider than a laptop.
        self.bounce_row = BounceRow(page)
        column.addWidget(self.bounce_row)
        views.addWidget(page)
        self.result_side = page = QWidget(self)
        page.setObjectName("poSolverSide")
        column = QVBoxLayout(page)
        self.plot = ResultPlot(page)
        self.plot.pointed.connect(self.canvas.point_from)
        self.plot.picked.connect(self.bounce_row.set_look)
        self.plot.redrawn.connect(self._forget_the_note)
        column.addWidget(self.plot, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        self.plotting_button = QPushButton("Show in Plotting", page)
        self.plotting_button.setToolTip(
            "Load what is plotted here into the datasets, and plot the same cut there.")
        self.plotting_button.clicked.connect(self._show_in_plotting)
        self.assembly_button = QPushButton("Use as the body in Assembly", page)
        self.assembly_button.setToolTip(
            "Assembly takes the marked run as the body's response, and the mesh as its surface.")
        self.assembly_button.clicked.connect(self._use_in_assembly)
        self.plot.redrawn.connect(self._offer_to_assembly)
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
        status_colors.follow(palette)
        self.error.setStyleSheet(f"color: {status_colors.error()};")
        for hint in (self.mesh_hint, self.area_hint):
            if hint.styleSheet():               # a warning, and not only what the part covers
                hint.setStyleSheet(f"color: {status_colors.todo()};")
        self.canvas.apply_theme(palette)
        self.materials.apply_application_palette(palette)
        self.runs.apply_application_palette(palette)
        self._follow_rays()
        self.plot.apply_application_palette(palette)

    # ---- what the mesh holds -----------------------------------------------

    def showEvent(self, event):
        super().showEvent(event)
        self._offer_to_mimic()
        self._look_at_files()
        self._look_at_results()

    def hideEvent(self, event):
        super().hideEvent(event)
        if self._survey is not None:
            self._survey.hold()                 # the tab that is shown gets the computer
        self._remember()

    def event(self, event):
        # Back from the CAD program, where a mesh may have been exported again.
        if event.type() == QEvent.Type.WindowActivate:
            self._look_at_files()
            self._look_at_results()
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
        mesh, coating = self.mesh.path(), self._agreed.get(_BODY)
        materials = ({block: self._agreed.get(block) for block in self._block_names()} if self._has_blocks()
                     else {Path(self.area).stem: coating, "": ""} if self.area else {_BODY: coating})
        self.output.propose(suggested_name(mesh, materials, self.method.currentData()),
                            Path(mesh).expanduser().parent if mesh else "")

    def _look_at_files(self):
        """Survey the chosen meshes, once each, while the entries are made."""
        if not self.isVisible():
            return
        units, held = self.units.currentData(), self._solving.goes_on()
        kind = FullWaveSurvey if self._full else PoSurvey
        self._survey = self._surveyed(self._survey, lambda mesh: kind(mesh, held=held), self.mesh.path())
        self._area_survey = self._surveyed(
            self._area_survey, AreaSurvey, self.mesh.path(), self.area, extra=(units,),
            wanted=not self._has_blocks())
        if self._looked_at != self.mesh.path():     # another mesh is shown whole
            self._looked_at, self._lost = self.mesh.path(), ""
            self.materials.show_all()
        self._look.start()
        self._advise()

    @staticmethod
    def _surveyed(survey, kind, *paths, extra=(), wanted=True):
        """The survey of these files: the one there is, or a new one if all of them exist."""
        files = [Path(path).expanduser() for path in paths]
        wanted = wanted and all(paths) and all(file.is_file() for file in files)
        wanted = (*map(str, files), *extra) if wanted else ()
        if survey is not None and (survey.outdated or not (wanted and survey.is_of(*wanted))):
            survey.stop()
            survey = None
        return kind(*wanted) if wanted and survey is None else survey

    def _entered(self, key):
        """The samples of an entry; none while they cannot be read, or hold the 0 that 0.5 GHz begins with."""
        try:
            samples = self.axes[key].samples()
        except ValueError:
            return ()
        return () if key == "frequencies_ghz" and min(samples) <= 0.0 else samples

    def _advise(self):
        """Say what the mesh is and how long the run takes, and show the mesh and the looks."""
        survey = self._survey
        if survey is not None and self.isVisible() and not self._solving.goes_on():
            survey.resume()
        if not any(each is not None and each.running()
                   for each in (survey, self._area_survey, self._ray_survey)):
            ended = self._look.isActive()
            self._look.stop()
            if ended and self.isVisible() and any(
                    each is not None and each.outdated for each in (survey, self._area_survey)):
                self._look_at_files()
                return
        self._tell_the_mesh()
        self._tell_the_skin()
        self._tell_the_looks()
        self._draw_shape()
        self._follow_rays()
        if self._waiting is not None and not self._reading():
            waiting, self._waiting = self._waiting, None
            self._show_reading(False)
            self._solve(*waiting)

    def _reading(self):
        """Whether the mesh is still read, so that its blocks are not known yet."""
        return self._survey is not None and self._survey.blocks is None and not self._survey.problem

    def _tell_the_mesh(self):
        self._offer_methods()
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
            if self._lost:                      # the mesh may have been saved anew and allow it now
                said = f"{self._not_possible(self._lost)} The method is now PO.".lstrip()
            if survey.open_parts and not self._full:
                said = f"{said} The mesh has holes. A closed one is safer.".lstrip()
            if survey.good_to_ghz is not None:
                good_to = mesh_estimate.two_digits(survey.good_to_ghz / UNIT_SCALE_M[self.units.currentData()])
                size += ", good past 100 GHz" if good_to >= 100.0 else f", good to {good_to:g} GHz"
                tip += " They follow the round skin closely enough up to this frequency."
                if max(self._entered("frequencies_ghz"), default=0.0) > good_to:
                    said = f"{said} The mesh is too coarse above {good_to:g} GHz.".lstrip()
            said = f"{said} {self._full_wave_plan()[2]}".strip()
        elif survey is not None:
            size = "Reading the mesh\u2026"
        elif self.mesh.path():
            said = "There is no such file."
        self.mesh_size.setText(size)
        self.mesh_size.setToolTip(tip)
        self.mesh_hint.setText(said.strip())
        self._show_row(self.mesh_hint, bool(said))
        self._show_row(self.flip_row, not self._full and (      # full wave needs a mesh without holes
            bool(survey is not None and survey.open_parts) or self.flip_normals.isChecked()))
        self._show_the_normals()

    def _offer_methods(self):
        """Gray out the methods that the mesh does not allow. The first one takes the place of a chosen one."""
        for index, (method, _name, use) in enumerate(self._methods):
            item, wrong = self.method.model().item(index), self._not_possible(method)
            item.setEnabled(not wrong)
            item.setToolTip(wrong or use)
            if wrong and index and method == self.method.currentData():
                self.method.setCurrentIndex(0)
                self._lost = method
        self.method.setToolTip(self.method.currentData(Qt.ItemDataRole.ToolTipRole))

    def _not_possible(self, method):
        """Why the mesh, as far as it is read, does not allow this method, or an empty text."""
        survey = self._survey
        if method == "po" or survey is None or survey.files != (str(Path(self.mesh.path()).expanduser()),):
            return ""                       # what was read of another mesh does not count
        if method == "full_wave":
            return survey.no_full_wave
        if survey.round_body is not False:
            return ""
        return (survey.apart.told(UNIT_ABBREVIATIONS[self.units.currentData()]) if survey.apart
                else "This mesh has no round body.")

    def _full_wave_plan(self):
        """The full_wave.Plan of the entries, how fast full wave is once that is tried, and what keeps it
        from solving them."""
        survey, frequencies = self._survey, self._entered("frequencies_ghz")
        if not self._full or survey is None:
            return None, None, ""
        if survey.size_of_skin is None or not len(frequencies):
            return None, None, self._not_possible("full_wave")
        scale, idle = UNIT_SCALE_M[self.units.currentData()], self._thread is None
        looks = math.prod(len(self._entered(key)) for key in ("azimuths_deg", "elevations_deg"))
        try:
            impedance, share = self._coated_skin(tuple(frequencies))
            plan = full_wave.Plan(survey.size_of_skin._replace(coated=share), frequencies, looks, impedance, scale)
        except (OSError, ValueError, ArithmeticError):      # Solve says what is wrong with the file, or
            return None, None, ""                           # with a frequency such as 1e200
        if said := plan.too_much(sure=3.0, idle=idle):      # whatever the count is
            return plan, None, said
        top, side = plan.largest()
        found = survey.ask(side / scale, top * scale)
        if survey.running():
            self._look.start()
        if not isinstance(found, tuple):
            return plan, None, found or ""
        plan.counted(found[0], side)
        return plan, found[1], plan.too_much(idle=idle)

    def _coated_skin(self, frequencies):
        """The impedance of each coating at these frequencies, (coating, frequency) or None without one,
        and the share of the skin that has any."""
        materials = self._coated_lines()
        if not materials:
            return None, 0.0
        if self._has_blocks():
            share = sum(self._survey.blocks.get(name, 0.0) for name in materials)
        else:
            part = self._area_survey if self.area else None
            share = 1.0 if part is None or part.share is None else part.share
        return np.array([_impedance(file, tuple(last_saved([file])), frequencies)
                         for file in dict.fromkeys(materials.values())]), share

    def _method_changed(self):
        """Another method is chosen, or PO takes the place of one that the mesh does not allow."""
        self.error.hide()
        self._lost = ""
        self._propose_name()
        self._tell_the_mesh()                   # it may have been read just now
        self._tell_the_skin()
        self._tell_the_looks()
        self._draw_shape()

    def _tell_the_looks(self):
        survey, takes = self._survey, ""
        frequencies, azimuths, elevations = map(self._entered, self.axes)
        memory = ""
        plan, speed, _wrong = self._full_wave_plan()
        if survey is not None and not self._full:
            survey.ask_looks()
            if survey.running():
                self._look.start()
            speed = survey.speeds.get(
                (any(self.materials.materials().values()), self.advanced.bounces() == 1))
        if speed and frequencies and azimuths and elevations:
            looks = len(azimuths) * len(elevations)
            if self._full:
                seconds, memory = plan.seconds(speed), f" and {plan.bytes() / 1e9:,.1f} GB of memory"
            else:
                seconds = speed.seconds(looks, len(frequencies))
            if self.method.currentData() == "po_ghost" and survey.round_body:
                # The looks of the body alone take about as long as those of the whole mesh.
                seconds = 2.0 * seconds + round_body.seconds_of(
                    survey.round_body, frequencies, UNIT_SCALE_M[self.units.currentData()])
            words = estimate_advice.in_words(seconds)
            takes = (f"Takes {'about ' if words[0].isdigit() else ''}{words}{memory} for {looks:,} "
                     f"look{'s' if looks > 1 else ''}.")
        elif survey is not None and survey.running():
            takes = "Looking at the mesh\u2026"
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
        self.area_hint.setStyleSheet(f"color: {status_colors.todo()};" if wrong else "")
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
        self._tell_the_mesh()                   # a coating can take more memory than there is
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
        outlined = self.method.currentData() == "po_ghost" and bool(survey.round_body) and not rays
        drawn = (survey, units, tuple(colors.items()), part if len(area) else None, rays, hidden, outlined)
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
            parts = [(name, triangles * scale, closed, normal, color)
                     for name, (triangles, closed, normal), color in parts if len(triangles)]
            for name, triangles, _closed, _normal, color in parts:      # hidden ones can be outlined too
                canvas.add_body_triangles(
                    name, triangles, label=name.removeprefix("block/"), color=color, drawn=False)
            left = [part for part in parts if part[0] not in hidden]
            whole, parts = len(left) == len(parts), left        # else one can look inside
            if parts:
                # All in one surface, or the parts at the back would be drawn over those in front.
                _names, *drawn, colors = zip(*parts)
                triangles, closed, normal = map(np.concatenate, drawn)
                canvas.add_body_triangles(
                    "body", triangles, alpha=0.3 if rays else 1.0, max_triangles=None,
                    closed=closed & whole, normal=normal,
                    color=to_rgba_array(np.repeat(colors, [len(each) for each in drawn[0]])))
            if outlined:
                canvas.add_lines("round body", round_body.lines_of(survey.round_body, scale),
                                 label="Round body", color=_ROUND_BODY, linewidth=1.2)
            canvas.encircle()
            if not same:
                canvas.fit_visible()
        finally:
            canvas.end_scene_updates()

    def _show_the_normals(self):
        """Color the shape by the way its normals point, while that is wanted and can matter."""
        self.canvas.show_normals(self.show_normals.isChecked() and not self.flip_row.isHidden(),
                                 self.flip_normals.isChecked())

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
        row.setVisible(known and not self._full)
        self._draw_shape()
        self.canvas.show_looks(*(() if row.wanted.isChecked() else self._entered(key)      # rays of one look
                                 for key in ("azimuths_deg", "elevations_deg")))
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

    def _line_at(self, x, y):
        """The key of the line whose surface is seen at this pixel of the view, or None."""
        if self._has_blocks():
            groups = {name: f"block/{name}" for name in self._block_names()}
        elif self.area:
            groups = {_BODY: "coated area", _REST: "bare metal"}
        else:
            groups = {_BODY: f"block/{name}" for name in self._block_names()}
        axes, model, seen = self.canvas.axes, self.canvas.model, []
        for key, group in groups.items():
            if group in model.group_ids and key not in self.materials.hidden():
                depth = surface_depth(
                    on_screen(axes, model.group(group).master_geometry), np.array([x, y], float))
                if depth is not None:
                    seen.append((depth, key))
        return min(seen)[1] if seen else None

    def _choose_block_at(self, x, y, _twice=False):
        """Point out the line of the block that was clicked in the view."""
        if self._has_blocks() and (key := self._line_at(x, y)) is not None:
            self.materials.select(key)

    # ---- entries -----------------------------------------------------------

    def entries(self):
        """What is entered, to be entered again."""
        method = self.method.currentData()
        return dict(mesh=self.mesh.path(), units=self.units.currentData(),
                    flip_normals=self.flip_normals.isChecked(), bounces=self.advanced.bounces(),
                    round_body=method == "po_ghost", full_wave=method == "full_wave",
                    area=self.area, materials=dict(self._agreed),
                    looks={key: entry.entered() for key, entry in self.axes.items()})

    def enter(self, entries):
        """Enter these. Those of the other tab leave the method of this one, with its bounces and whether the
        normals are flipped, as it is."""
        self.mesh.set_path(entries["mesh"])
        self._choose_units(entries["units"])
        self._lost = ""
        if (row := self.method.findData(method_of(entries))) >= 0:
            self.method.setCurrentIndex(row)
            self.advanced.set_bounces(entries["bounces"])
            self.flip_normals.setChecked(bool(entries["flip_normals"]))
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
            self._settings.setValue(self._remembered, json.dumps(dict(
                self.entries(), materials={**self._agreed, **self._coated_lines()},
                agreed=self._agreed, recent=self.mesh.recent, folder=self.output.chosen_folder(),
                paint=self.materials.paint())))

    def _last(self, key):
        """What was entered last in this tab or the other one, or nothing. A mesh that is gone is left out,
        with its materials."""
        try:
            last = json.loads(self._settings.value(key))
            if not Path(last["mesh"]).expanduser().is_file():
                last.update(mesh="", flip_normals=False, area="", materials={}, agreed={})
            return last
        except (AttributeError, KeyError, TypeError, ValueError, OSError):
            return {}                           # nothing was kept, or by another version

    def _offer_to_mimic(self):
        """The other tab keeps its entries when it is left. Without a mesh there is no setup to take."""
        tab = PO_TAB_TITLE if self._full else FULL_WAVE_TAB_TITLE
        offered = bool(self._last(self._others).get("mesh"))
        self.mimic_button.setEnabled(offered and self._waiting is None)
        self.mimic_button.setToolTip(
            f"Enter the mesh, units, materials and radar looks of the {tab} tab here." if offered
            else f"There is no mesh to take from the {tab} tab.")

    def _mimic(self):
        """Enter what is entered in the other tab, but for what only one of the methods has."""
        if not (last := self._last(self._others)).get("mesh"):
            self._offer_to_mimic()              # it is gone since this tab was opened
            return
        self._enter_last(last)
        self._may_replace = None
        self._look_at_files()
        self.materials.repaint_as(last["paint"])

    def _enter_last(self, last):
        """Enter these, which ``_last`` gave, and the folder for results if one was chosen."""
        self.enter(last)
        self._agreed = dict(last["agreed"])
        if last["folder"] and Path(last["folder"]).is_dir():
            self.output.set_folder(last["folder"])
            self.output.next()

    def _restore(self):
        """Enter what was entered last in this tab."""
        try:
            last = self._last(self._remembered)
            recent = {str(path): str(units) for path, units in last["recent"].items()}
            self._enter_last(last)
            self.mesh.use_recent(recent)
            self.materials.repaint_as(last["paint"])
        except (AttributeError, KeyError, TypeError, ValueError, OSError):
            pass                                # nothing was kept, or by another version

    # ---- files dropped on the tab ------------------------------------------

    def dragEnterEvent(self, event):
        other = self._droppable(event.mimeData())
        self._carried = [] if other else self._coatings(event.mimeData())
        if other or self._carried:
            copy_dropped(event)
        else:                                   # other files go to the datasets, as in every tab
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        """A material can be dropped on a line, or on the surface in the view, and nowhere else."""
        if not self._carried:
            super().dragMoveEvent(event)
            return
        keys = self._keys_at(event.position().toPoint())
        self._aim(keys)
        if keys:
            copy_dropped(event)
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._aim(())
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self._aim(())
        if self._carried:
            if not (keys := self._keys_at(event.position().toPoint())):
                event.ignore()
                return
            self.materials.coat(keys, *self._carried)
        for path in self._droppable(event.mimeData()):
            if Path(path).suffix.casefold() in SURFACE_MESH_SUFFIXES:
                self.mesh.set_path(path)
                self.mesh.editing_finished.emit()
            else:
                self.open_result(path)
        copy_dropped(event)

    def _aim(self, keys):
        """Point out these lines while a file is dragged over them, or again those from before for none."""
        if keys != self._aimed:
            if not self._aimed:
                self._selected = self.materials.selected()
            self._aimed = keys
            self.materials.select(*(keys or self._selected))

    def _keys_at(self, point):
        """The keys of the lines that the material would coat if it were dropped at this point of the tab."""
        widget = self.childAt(point)
        # One line takes one file. While Solve still reads the mesh, the entries are locked.
        if widget is None or len(self._carried) != 1 or self._waiting is not None:
            return ()
        if self.materials.isAncestorOf(widget) or widget is self.materials:
            return self.materials.keys_at(self.materials.mapFrom(self, point))
        if widget is not self.canvas:
            return ()
        key = self._line_at(*self.canvas.mouseEventCoords(self.canvas.mapFrom(self, QPointF(point))))
        return () if key is None or key == _REST and not self._has_blocks() else (key,)

    @staticmethod
    def _coatings(dropped):
        """The dropped files, if all of them are material files."""
        files = [url.toLocalFile() for url in dropped.urls()]
        return files if all(map(coated_skin.is_material, files)) else []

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
            coated_skin.skin_impedance(coating, frequencies)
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
                     coated_area="", block_coatings={}, bounces=None if self._full else self.advanced.bounces(),
                     flip_normals=self.flip_normals.isChecked(),
                     round_body=self.method.currentData() == "po_ghost", full_wave=self._full)
        for key, entry in self.axes.items():
            found[key] = entry.samples()
        mesh_estimate.check_estimate_grid(*(found[key] for key in self.axes))
        materials = self.materials.materials()
        if _BODY in materials:
            found.update(self._checked_coating(mesh, found, materials[_BODY]))
        else:
            found["block_coatings"] = materials
            for block, file in materials.items():
                if file:
                    self._check_coating(file, found["frequencies_ghz"], block)
        if wrong := self._full_wave_plan()[2]:
            raise ValueError(wrong)
        if not self.output.path():
            raise ValueError("Enter a name for the result.")
        output = Path(self.output.path())
        if set(output.name) & set(_IN_NO_NAME):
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
            self._waiting = self._may_replace = None
            self._show_reading(False)
            self.status_changed.emit("Canceled. No file was changed.")
        else:
            self._solve(tuple(self.materials.lines()), self.method.currentData())

    def _show_reading(self, reading):
        self._entries.setEnabled(not reading)
        self._offer_to_mimic()
        self.solve_button.setText("Cancel" if reading else "Solve")

    def _solve(self, shown, method, files=None):
        """Solve, if the lines of the materials are still those that were ``shown``.

        ``method`` is what was to solve it when Solve was pressed.
        While the mesh is read the run waits, with its entries locked. ``files`` are those of the
        settings as they were when Solve was pressed.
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
            if method != self.method.currentData():
                raise ValueError(f"GHOST has nothing to solve. {self._not_possible(method)} Press Solve again to "
                                 "solve it without GHOST.")
            settings = self.settings()
        except ValueError as exc:
            self._tell_error(str(exc))
            return
        self.error.hide()
        if same := [run.name for run in self.runs.runs if run.solves(settings)]:
            self._tell_error(f"{same[0]} is in the list with these settings already.")
            return
        output = Path(settings["output_grim"])
        if (page := self._solving.writes(str(output))) is not None:
            self._tell_error(f"A run in the {'list' if page is self else f'{page.title} tab'} will write "
                             f"{output.name}. Enter another name.")
            return
        files, there = files_of(settings) if files is None else files, last_saved([str(output)])
        if there and there != self._may_replace:
            if QMessageBox.question(
                    self, "Replace the file?", f"{output.name} exists already. Replace it?",
            ) != QMessageBox.StandardButton.Yes:
                return
            self._may_replace = there
        if reading:
            self._waiting = shown, method, files
            self._show_reading(True)
            self.status_changed.emit("Reading the mesh\u2026")
            self._look.start()
            return
        self._may_replace = None
        self.mesh.remember(settings["units"])
        self._remember()
        run = Run(output, self.entries(), settings, files, there)
        self.runs.add(run)
        self.runs.select(run)
        self.output.next()                      # the next run gets a file of its own
        self._go_on()

    def _tell_error(self, text):
        self.error.setText(text)
        self.error.show()

    def _tell_news(self, text):
        """Tell what happened to a run or its file, below earlier news that is still shown."""
        shown = not self.error.isHidden() and self.error.text() == "\n".join(self._news)
        self._news = [*(each for each in self._news if shown and each != text), text][-3:]
        self._tell_error("\n".join(self._news))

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
        settings = run.settings

        def may_write(path):
            """Whether the result may be saved there: over no file that is new, nor that of another run."""
            if path.lower() == run.path.lower():
                return run.may_be_saved()
            return path.lower() not in {each.lower() for each in self.output.taken()}

        def operation(cancel_check, progress_callback):
            return mesh_estimate.estimate_body_from_mesh(
                **settings, may_write=may_write, cancel_check=cancel_check, progress_callback=progress_callback)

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
        self._solving.changed.emit()
        thread.start()

    def _runs_changed(self):
        """A run has begun or ended, here or in the other tab. What is tried waits until all of them have."""
        if self._solving.goes_on() and self._survey is not None:
            self._survey.hold()
        self._look_at_files()

    @Slot(int, str)
    def _progressed(self, percent, _message):
        run = self._running
        if run is not None and run.state == RUNNING:
            spent, run.percent = time.monotonic() - run.started, percent
            if percent >= 5 and spent > 2.0:
                run.said = f"{estimate_advice.in_words(spent * (100 - percent) / percent)} left"
            self.runs.refresh(run)

    @Slot(object)
    def _solved(self, result):
        run = self._running
        run.path, run.said = str(result["output"]), ""
        if result["saved_elsewhere"]:
            if self.output.path().lower() == run.path.lower():
                self.output.next()              # it was free when it was proposed
            self._tell_news(f"{result['saved_elsewhere']} The result was saved as {run.path}.")
        try:
            run.read()
        except ValueError as exc:
            self._end(run, f"The body was solved and saved. {exc}")
            return
        self._replace_others(run)
        self.runs.set_plotted(run, alone=True)
        self.runs.mark_what_is_seen()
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
        self._tell_news(f"{run.name}: {problem}")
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
        self.runs.mark_what_is_seen()
        self.output.next()                      # its name is free again
        self.status_changed.emit(f"Canceled {run.name}. No file was changed.")

    @Slot()
    def _ended(self):
        self._thread = self._worker = self._running = None
        self._go_on()
        self._solving.changed.emit()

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
            plotted = run.plotted
            self.runs.remove(run)
            self.runs.mark_what_is_seen()
            if plotted and not self.runs.plotted():
                self.runs.plot_marked()         # the next one

    def goes_on(self):
        """Whether a run goes on."""
        return self._thread is not None

    def will_write(self):
        """The files that the runs which wait or go on will write."""
        return [run.path for run in self.runs.runs if run.is_open()]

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

    def _look_at_results(self, wanted=None):
        """Read the results again that another program has replaced, and say so.

        Of the ``wanted`` runs it is also said when a result is gone. Returns whether all of them are
        as they were.
        """
        writing = {path.lower() for path in self.output.taken()}
        runs = [run for run in self.runs.runs if run.state == DONE and run.path.lower() not in writing]
        replaced, said = [], []
        for run in runs if wanted is None else wanted:
            there = last_saved([run.path])
            if run.is_as_read() or (wanted is None and there == run.seen):
                continue
            name, run.seen = Path(run.path).name, there
            if not there:
                said += [f"{name} is not there anymore."] if wanted is not None else []
                continue
            try:
                run.read()
            except ValueError as exc:
                said.append(f"{name} has changed. {exc}")
                continue
            replaced.append(name)
            self.runs.refresh(run)
        if replaced:
            said.insert(0, f"{' and '.join(replaced)} {'has' if len(replaced) == 1 else 'have'} changed. The list "
                        "and the plot show what the file holds now.")
            self.plot.show_runs(self.runs.plotted())
        if said:
            self._tell_news(" ".join(said))
        return wanted is None or all(run.is_as_read() for run in wanted) and not replaced

    def _show_in_plotting(self):
        """Hand over what is plotted, if the files still hold it."""
        if not self._look_at_results(self.runs.plotted()):
            return
        runs, cut, note = self.plot.for_plotting()
        self.error.hide()
        self._note = note
        if note:                                # Plotting tells it as well, but only until its next message
            self._tell_error(note)
        self.show_in_plotting.emit({"files": [run.path for run in runs], "cut": cut, "note": note})

    def _forget_the_note(self):
        """What Plotting could not show was told of the plot before."""
        if self.error.text() == self._note:
            self.error.hide()

    def _use_in_assembly(self):
        run = self.runs.current()
        if self._look_at_results([run]):
            self.use_in_assembly.emit(self._body_of(run))

    def _plot_runs(self):
        self._look_at_results()
        plotted = self.runs.plotted()
        self.plot.show_runs(plotted)
        self.plotting_button.setEnabled(bool(plotted))
        self._offer_to_assembly()

    def _tell_the_run(self):
        """Offer what can be done with the marked run, and say why it failed if it did."""
        run = self.runs.current()
        self._offer_to_assembly()
        if run is not None and run.state == FAILED:
            self._tell_error(f"{run.name}: {run.said}")

    def _offer_to_assembly(self):
        """Assembly gets the marked run, if it is seen in the plot."""
        run = self.runs.current()
        self.assembly_button.setEnabled(any(run is seen for seen, *_rest in self.plot.curves()[0]))
        self.result_side.setVisible(any(each.state == DONE for each in self.runs.runs))

    def _replace_others(self, run):
        """Drop earlier results of the same file from the list, as it holds this one now."""
        for each in [each for each in self.runs.runs if each is not run and not each.is_open()
                     and each.path.lower() == run.path.lower()]:
            self.runs.remove(each)

    def _choose_result(self):
        paths, _kind = QFileDialog.getOpenFileNames(
            self, f"Open results of {PO_TAB_TITLE} and {FULL_WAVE_TAB_TITLE}", self.result or self.output.path(),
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
        self.runs.set_plotted(run)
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
        """Enter what this run was solved with, or will be, but the method if it is one of the other tab."""
        if self._waiting is not None:           # Solve still reads the mesh of the entries
            return
        files, odd = self._files_of(run)
        entries, record = run.entries, run.record
        if entries is None:
            for key, samples in run.axes.items():
                self.axes[key].show_samples(samples)
            entries = dict(
                self.entries(), **files, units=record.get("mesh_units"), flip_normals=record.get("flip_normals"),
                round_body=record.get("round_body"), full_wave=record.get("full_wave"),
                bounces=None if record.get("all_bounces") or record.get("full_wave")
                else int(record.get("bounces", 1)))
        self.enter(entries)
        if self.units.findData(entries["units"]) < 0:
            odd.append("choose the units of the mesh")
        self.output.follow(run.path, *(suggested_name(entries["mesh"], run.materials(), method)
                                       for method in (method_of(entries), self.method.currentData())))
        self._may_replace = None
        self.error.hide()
        self._look_at_files()
        if odd:
            self._tell_error("Before you solve again: " + ", ".join(dict.fromkeys(odd)) + ".")
