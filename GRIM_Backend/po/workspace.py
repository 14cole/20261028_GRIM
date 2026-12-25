"""The PO solver tab: a mesh, its materials and the looks in; a response file out.

The physics lives in ``ghost_backend.assembly.mesh_estimate``.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
import threading
import zipfile
from hashlib import sha256
from html import escape

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from PySide6.QtCore import QEvent, Qt, QThread, QTimer, Signal, Slot
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton, QScrollArea, QSplitter,
    QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from GRIM_Backend.assembly.model import (
    MESH_ESTIMATE_KEY, SURFACE_MESH_FILTER, UNIT_ABBREVIATIONS, UNIT_CHOICES, UNIT_SCALE_M,
    format_study_samples, mesh_estimate_record, parse_study_samples,
)
from GRIM_Backend.assembly.panel import _OperationWorker, _PathPicker
from GRIM_Backend.assembly.scene_picking import on_screen, surface_depth
from GRIM_Backend.assembly.workspace import AssemblySceneCanvas
from GRIM_Backend.integrations.ghost import load_ghost_module
from GRIM_Backend.ui.no_wheel import NoWheelComboBox
from GRIM_Backend.ui.palette import APPLICATION_PALETTES, DEFAULT_APPLICATION_PALETTE

_SHOWN = 20_000         # triangles of a mesh in the 3-D view, about
_METAL_COLOR = "#94a3b8"
_COLORS = ("#e24d8b", "#d28e05", "#0aac23", "#9887ef", "#338ced", "#e76624", "#00a888", "#eb6263")
_WARNING, _ERROR = "color: #d97706;", "color: #d65a4a;"

AXES = (("frequencies_ghz", "Frequencies (GHz):", "frequencies"),
        ("azimuths_deg", "Azimuths (deg):", "azimuths"),
        ("elevations_deg", "Elevations (deg):", "elevations"))


def suggested_output(mesh):
    """Beside the mesh, under a name that says what the file is."""
    source = Path(mesh)
    return str(source.with_name(source.stem + "_po.grim")) if str(mesh).strip() else ""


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
    """Reads files in the background, while the entries are made.

    One of each kind at a time, by the lock ``_turn`` of its class: a large mesh takes a while.
    """

    def __init__(self, *files):
        self.files, self.saved = files, _last_saved(files)
        self.problem = ""
        self._stop = threading.Event()
        self._start(self._read, *files)

    def _start(self, work, *files):
        self._thread = threading.Thread(target=self._run, args=(work, *files), daemon=True)
        self._thread.start()

    def _run(self, work, *files):
        try:
            with self._turn:
                if not self._stop.is_set():
                    work(*files)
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
    """The blocks of a mesh, its size, whether it is closed, and how fast its looks are."""

    _turn = threading.Lock()
    blocks = None                           # {name: share of the skin} once it is read
    shown = ()                              # triangles of each block for the view
    size = width = None                     # in units of the mesh
    count = open_parts = 0
    speed = coated_speed = None             # estimate_advice.Speed, in bare metal and coated
    _shape = None                           # what the trial looks need, until they are made

    def _read(self, mesh):
        advice = load_ghost_module("ghost_backend.assembly.estimate_advice")
        triangles, block, names = load_ghost_module(
            "ghost_backend.geometry.surface").read_surface_blocks(mesh)
        area = np.linalg.norm(np.cross(
            triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1)
        share = np.bincount(block, weights=area, minlength=len(names)) / max(area.sum(), 1e-300)
        self.size = np.ptp(triangles.reshape(-1, 3), axis=0)
        self.width, self.count = advice.horizontal_width(triangles), len(triangles)
        shown, shown_block = for_the_view(triangles, block)
        self.shown = [shown[shown_block == number] for number in range(len(names))]
        self.blocks = dict(zip(names, share.tolist()))
        self._shape = advice.shape_of(triangles, cancel_check=self._stop.is_set)
        self.open_parts = self._shape.open_part_count
        self._try_looks()

    def _try_looks(self):
        advice = load_ghost_module("ghost_backend.assembly.estimate_advice")
        if self.speed is None:
            self.speed = advice.measured_speed(self._shape, cancel_check=self._stop.is_set)
        self.coated_speed = advice.measured_speed(
            self._shape, coated=True, cancel_check=self._stop.is_set)
        self._shape = None

    def resume(self):
        """Go on with the trial looks that were stopped for a run, once the thread has ended."""
        if self._shape is not None and self._stop.is_set() and not self.running():
            self._stop.clear()
            self._start(self._try_looks)


def for_the_view(triangles, block, most=_SHOWN):
    """About ``most`` of these triangles and their blocks, without gaps between them.

    Corners that lie close to each other become one. That would change the result, so it is
    for the view only.
    """
    if len(triangles) <= most:
        return triangles, block
    points = triangles.reshape(-1, 3)
    area = 0.5 * np.linalg.norm(np.cross(
        triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1).sum()
    size = max(math.sqrt(2.0 * area / most), 1e-6 * np.ptp(points, axis=0).max())
    cell = np.floor((points - points.min(axis=0)) / size).astype(np.int64)
    _, wide, high = cell.max(axis=0) + 1
    _, corner = np.unique((cell[:, 0] * wide + cell[:, 1]) * high + cell[:, 2], return_inverse=True)
    number = np.bincount(corner)
    middle = np.column_stack([
        np.bincount(corner, weights=points[:, axis]) / number for axis in range(3)])
    corner = corner.reshape(-1, 3)
    order = np.sort(corner, axis=1)
    solid = np.flatnonzero((order[:, 0] != order[:, 1]) & (order[:, 1] != order[:, 2]))
    _, first = np.unique(order[solid], axis=0, return_index=True)
    kept = solid[np.sort(first)]
    return middle[corner[kept]], block[kept]


class AreaSurvey(_Survey):
    """Which share of the skin of a mesh the mesh of a coated area covers."""

    _turn = threading.Lock()
    share, square_meters, warnings, shown = None, 0.0, (), ()

    def _read(self, mesh, area, units):
        triangles = load_ghost_module("ghost_backend.geometry.surface").read_surface_mesh(area)
        self.shown, _ = for_the_view(triangles, np.zeros(len(triangles), int))
        self.share, self.square_meters, self.warnings = load_ghost_module(
            "ghost_backend.assembly.mesh_estimate").coated_share(
                mesh, area, units, cancel_check=self._stop.is_set)


class BlockMaterials(QTableWidget):
    """A row for each block of the mesh: metal, or the file of its coating."""

    chosen = Signal(str)                    # the block whose row was clicked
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
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.itemSelectionChanged.connect(lambda: self.chosen.emit(
            self._name(self.currentRow()) if self.selectedItems() else ""))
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

    def use(self, files):
        """Take these materials, {block: file or an empty text for metal}, for what is listed."""
        self.files = dict(files)
        self._refresh()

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
        colors = self.colors()
        for row in range(self.rowCount()):
            swatch = QPixmap(12, 12)
            swatch.fill(QColor(colors[self._name(row)]))
            icon = QIcon(swatch)
            for mode in (QIcon.Mode.Disabled, QIcon.Mode.Selected):
                icon.addPixmap(swatch, mode)        # the same color as in the view, not faded
            self.item(row, 0).setIcon(icon)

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

    def colors(self):
        """The color of each block, here and in the 3-D view: one for each material."""
        materials = self.materials()
        files = list(dict.fromkeys(file for file in materials.values() if file))
        return {name: _COLORS[files.index(file) % len(_COLORS)] if file else _METAL_COLOR
                for name, file in materials.items()}


class ResultPlot(QWidget):
    """The solved levels in VV and HH along one axis, at one sample of each other axis."""

    _AXES = (("azimuths", "Azimuth", "\u00b0"), ("elevations", "Elevation", "\u00b0"),
             ("frequencies", "Frequency", " GHz"))

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.along = NoWheelComboBox(self)
        self.along.setAccessibleName("Plot along")
        self._along_label = QLabel("Along", self)
        row.addWidget(self._along_label)
        row.addWidget(self.along)
        self.at = {}
        for key, name, _unit in self._AXES:
            label, choice = QLabel(name, self), NoWheelComboBox(self)
            choice.setAccessibleName(name)
            row.addWidget(label)
            row.addWidget(choice)
            choice.currentIndexChanged.connect(self._draw)
            self.at[key] = (label, choice)
        row.addStretch(1)
        self.readout = QLabel("", self)
        row.addWidget(self.readout)
        layout.addLayout(row)
        self.figure = Figure(figsize=(6, 4), dpi=100, layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumHeight(200)
        self.canvas.mpl_connect("motion_notify_event", self._point_out)
        self.canvas.mpl_connect("axes_leave_event", lambda _event: self._point_out(None))
        layout.addWidget(self.canvas, 1)
        self._palette = dict(APPLICATION_PALETTES[DEFAULT_APPLICATION_PALETTE])
        self._samples, self._levels, self._cursor = {}, None, None
        self.along.currentIndexChanged.connect(self._along_changed)

    def load(self, path):
        """Read a response file; ValueError when it holds no VV and HH."""
        with np.load(path, allow_pickle=False) as payload:
            names = [str(name).upper() for name in payload["polarizations"]]
            channels = [names.index(name) for name in ("VV", "HH")]
            power = (4.0 * np.pi * np.abs(payload["rcs_complex"]) ** 2 if "rcs_complex" in payload
                     else np.asarray(payload["rcs_power"], float))
            samples = {key: np.asarray(payload[key], float) for key, _name, _unit in self._AXES}
        with np.errstate(divide="ignore"):
            self._levels = 10.0 * np.log10(power[..., channels])
        self._samples = samples
        swept = [each for each in self._AXES if len(samples[each[0]]) > 1] or [self._AXES[0]]
        self.along.blockSignals(True)
        self.along.clear()
        for key, name, _unit in swept:
            self.along.addItem(name, key)
        self.along.blockSignals(False)
        for widget in (self._along_label, self.along):
            widget.setVisible(len(swept) > 1)
        for key, _name, unit in self._AXES:
            choice = self.at[key][1]
            choice.blockSignals(True)
            choice.clear()
            choice.addItems([f"{value:.6g}{unit}" for value in samples[key]])
            choice.blockSignals(False)
        self._along_changed()

    def _along_changed(self, _index=0):
        for key, (label, choice) in self.at.items():
            for widget in (label, choice):
                widget.setVisible(len(self._samples.get(key, ())) > 1 and key != self.along.currentData())
        self._draw()

    def curves(self):
        """The samples along the shown axis, and the levels there in VV and HH."""
        key = self.along.currentData()
        index = tuple(slice(None) if each == key else max(0, self.at[each][1].currentIndex())
                      for each, _name, _unit in self._AXES)
        return self._samples[key], self._levels[index]

    def apply_application_palette(self, palette):
        self._palette = dict(self._palette, **palette)
        self._draw()

    def _draw(self, _index=0):
        palette, text = self._palette, str(self._palette["text"])
        self.figure.clear()
        self._cursor = None
        self.readout.setText("")
        self.figure.set_facecolor(palette["panel_bg"])
        if self._levels is None:
            self.canvas.draw_idle()
            return
        axes = self.figure.add_subplot(111)
        axes.set_facecolor(palette["panel_bg"])
        samples, levels = self.curves()
        few = len(samples) < 8
        for column, (name, color, style) in enumerate((
                ("VV", palette["plot_line_freq"], "-"), ("HH", palette["plot_line_angle"], "--"))):
            values = np.where(np.isfinite(levels[:, column]), levels[:, column], np.nan)
            axes.plot(samples, values, label=name, color=color, linestyle="none" if few else style,
                      linewidth=1.8, marker=("os"[column] if few else None), markersize=8,
                      fillstyle="full" if column == 0 else "none")
        shown = levels[np.isfinite(levels)]
        if len(shown):
            # Deep nulls stay out of the scale, so that the rest is readable.
            top, low = shown.max(), max(np.percentile(shown, 2), shown.max() - 80.0)
            margin = max(1.0, 0.06 * (top - low))
            axes.set_ylim(low - margin, top + margin)
        if len(samples) > 1 and not few:
            axes.set_xlim(samples[0], samples[-1])
        key = self.along.currentData()
        name, unit = next((name, unit) for each, name, unit in self._AXES if each == key)
        axes.set_xlabel(f"{name} ({unit.strip()})", color=text)
        axes.set_ylabel("RCS (dBsm)", color=text)
        if key != "frequencies":
            axes.xaxis.set_major_locator(MaxNLocator(nbins=9, steps=[1, 1.5, 3, 4.5, 9, 10]))
        axes.grid(color=palette["grid"], linewidth=0.6, alpha=0.5)
        axes.set_axisbelow(True)
        axes.tick_params(colors=text, length=0)
        for side, spine in axes.spines.items():
            spine.set_color(palette["border"])
            spine.set_visible(side in ("left", "bottom"))
        self.figure.legend(loc="outside upper left", ncols=2, frameon=False, labelcolor=text, handlelength=2.6)
        self._cursor = axes.axvline(samples[0], color=palette["muted"], linewidth=1.0, visible=False)
        self.canvas.draw_idle()

    def _point_out(self, event):
        """Tell the levels at the sample next to the pointer."""
        if self._cursor is None:
            return
        shown = event is not None and event.inaxes is self._cursor.axes and event.xdata is not None
        if shown:
            samples, levels = self.curves()
            at = int(np.argmin(np.abs(samples - event.xdata)))
            unit = next(unit for each, _name, unit in self._AXES if each == self.along.currentData())
            self._cursor.set_xdata([samples[at]] * 2)
            self.readout.setText(
                f"{samples[at]:.6g}{unit}: VV {levels[at, 0]:.1f}, HH {levels[at, 1]:.1f} dBsm")
        else:
            self.readout.setText("")
        self._cursor.set_visible(shown)
        self.canvas.draw_idle()


def result_record(path):
    """What the solver stored with a result; ValueError for any other file."""
    try:
        with np.load(path, allow_pickle=False) as payload:
            record = mesh_estimate_record(payload[MESH_ESTIMATE_KEY]) or {}
            axes = {key: format_study_samples(tuple(np.asarray(payload[name], float)))
                    for key, _label, name in AXES}
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        record = {}
    if not record.get("mesh_sha256"):       # a sum of results has none
        raise ValueError(f"{Path(path).name} is not a result of the PO solver.")
    return record, axes


class PoSolverWorkspace(QWidget):
    """Mesh, materials and looks on the left; the shape and the result on the right."""

    status_changed = Signal(str)
    show_in_plotting = Signal(str)
    use_in_assembly = Signal(object)        # {"response", "mesh", "units", "flip_normals"}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("poSolver")
        self.setStyleSheet("QWidget#poSolverSide QLabel { border: none; background: transparent; }")
        # Loading it checks every backend module, 50 ms each time.
        self._rules = load_ghost_module("ghost_backend.assembly.estimate_advice")
        self._survey = self._area_survey = self._drawn = None
        self._thread = self._worker = None
        self._waiting = None                    # the blocks shown when Solve was pressed too early
        self._may_replace = self.result = ""
        self._result_body = {}
        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._entries_side())
        splitter.addWidget(self._view_side())
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([470, 800])
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(splitter)

        self._suggested = ""
        self.mesh.editing_finished.connect(self._mesh_changed)
        self.coated_area.editing_finished.connect(self._look_at_files)
        self.coating.edit.textChanged.connect(self._look_at_files)
        for field in self._entries.findChildren(QLineEdit):
            field.textChanged.connect(self.error.hide)
            field.textChanged.connect(self._advise)
        self.units.currentIndexChanged.connect(self.error.hide)
        self.units.currentIndexChanged.connect(self._look_at_files)
        # The save window has asked about replacing the file that it returns.
        self.output.button.clicked.connect(
            lambda: setattr(self, "_may_replace", self.output.path()))
        self._look = QTimer(self)
        self._look.setInterval(150)
        self._look.timeout.connect(self._advise)
        self._show_result("")
        self._advise()

    # ---- layout ------------------------------------------------------------

    def _entries_side(self):
        side = QWidget(self)
        side.setObjectName("poSolverSide")
        side.setMinimumWidth(400)
        outer = QVBoxLayout(side)
        outer.setContentsMargins(0, 0, 0, 0)
        self._entries = QWidget(side)
        column = QVBoxLayout(self._entries)
        column.setContentsMargins(0, 0, 6, 0)
        about = self._hint(
            "Solves a metal body, bare or coated, from its mesh by physical optics (PO): what its "
            "skin reflects, what bounces between its surfaces, which parts hide others, and its "
            "sharp edges. Waves that run along the skin are left out, so pointed bodies read too "
            "low near the nose and tail, and too high where only the nose is coated.")
        column.addWidget(about)

        body = self._group("1. Body", column)
        self.mesh = _PathPicker(
            caption="Choose the surface mesh", file_filter=SURFACE_MESH_FILTER, parent=self)
        self.mesh.setToolTip(
            "The whole outer skin as a closed STL, facet or Exodus mesh. CAD axes: +x right, +y "
            "nose, +z up. Leave out a wing that you add in Assembly, or it counts twice.")
        body.addRow("Surface mesh:", self.mesh)
        self.mesh_hint = self._hint("")
        body.addRow("", self.mesh_hint)
        self.units = NoWheelComboBox(self)
        self.units.addItem("Choose\u2026", "")
        for label, value in UNIT_CHOICES:
            self.units.addItem(label, value)
        body.addRow("Mesh units:", self.units)
        self.flip_normals = QCheckBox("Flip mesh normals", self)
        self.flip_normals.setToolTip(
            "For a mesh with holes whose triangles face inward. A closed mesh needs no flip.")
        body.addRow("", self.flip_normals)

        skin = self._group("2. Material", column)
        self.coating = _PathPicker(
            caption="Choose the coating's surface impedance",
            file_filter="Surface impedance (*.csv);;All files (*)", parent=self)
        self.coating.edit.setPlaceholderText("Blank: bare metal")
        self.coating.setToolTip(
            "Frequency, resistance and reactance of the coating's outer side, with metal behind "
            "it. FREDDY writes this file for a material stack, and GHOST reads the same one.")
        skin.addRow("Coating:", self.coating)
        self.coating_hint = self._hint(
            "The IBC file that FREDDY exports for the coating on metal. The mesh is its outer "
            "side.")
        skin.addRow("", self.coating_hint)
        self.coated_area = _PathPicker(
            caption="Choose a mesh of the coated skin", file_filter=SURFACE_MESH_FILTER, parent=self)
        self.coated_area.edit.setPlaceholderText("Blank: the whole body")
        self.coated_area.setToolTip(
            "The skin that the coating covers, cut from the same CAD model as the body's mesh. "
            "The rest is bare metal. A closed solid of the coated part works too.")
        skin.addRow("Coated area:", self.coated_area)
        self.area_hint = self._hint("")
        skin.addRow("", self.area_hint)
        self.blocks = BlockMaterials(self._materials_changed, self)
        self.blocks.chosen.connect(self._mark_block)
        skin.addRow(self.blocks)
        self.blocks_hint = self._hint(
            "Bare metal, or the IBC file that FREDDY exports for the material on metal. The "
            "mesh is its outer side.")
        skin.addRow(self.blocks_hint)

        looks = self._group("3. Radar looks", column)
        self.axes = {}
        for (key, label, _name), text in zip(AXES, ("", "0:359:1", "0")):
            self.axes[key] = QLineEdit(text, self)
            looks.addRow(label, self.axes[key])
            if key == "azimuths_deg":
                self.advice = self._hint("")
                self.use_step = QPushButton(self)
                self.use_step.clicked.connect(self._use_advised_step)
                row = QHBoxLayout()
                row.addWidget(self.advice, 1)
                row.addWidget(self.use_step, 0, Qt.AlignmentFlag.AlignTop)
                looks.addRow("", row)
        self.axes["frequencies_ghz"].setPlaceholderText("For example 3, 6, 10 or 2:18:1")
        looks.addRow("", self._hint(
            "A list (1, 2, 3) or start:stop:step. Azimuth 0 is the nose, 90 the left side."))

        file = self._group("4. Result file", column)
        self.output = _PathPicker(caption="Save the result", save=True, parent=self,
                                  file_filter="GRIM response (*.grim);;All files (*)")
        file.addRow("Save as:", self.output)
        column.addStretch(1)
        area = QScrollArea(side)
        # The names by which the themes know the background of such an area.
        area.setObjectName("featureReviewScroll")
        self._entries.setObjectName("featureAssemblyContent")
        area.setWidgetResizable(True)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setFrameShape(QScrollArea.Shape.NoFrame)
        area.setWidget(self._entries)
        outer.addWidget(area, 1)

        self.error = QLabel(side)
        self.error.setWordWrap(True)
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.setStyleSheet(_ERROR)
        self.error.hide()
        outer.addWidget(self.error)
        self.progress = QProgressBar(side)
        self.progress.setRange(0, 100)
        self.cancel_button = QPushButton("Cancel", side)
        self.cancel_button.clicked.connect(self.request_cancel)
        self.run_time = self._hint("")
        self.open_button = QPushButton("Open result\u2026", side)
        self.open_button.setToolTip(
            "Look at a saved result of this solver again, and start from its settings.")
        self.open_button.clicked.connect(self._choose_result)
        self.solve_button = QPushButton("Solve", side)
        self.solve_button.setObjectName("featureWorkflowAction")
        self.solve_button.setProperty("primaryAction", True)
        self.solve_button.clicked.connect(self.solve)
        row = QHBoxLayout()
        row.addWidget(self.run_time, 1)
        row.addWidget(self.progress, 1)
        for button in (self.cancel_button, self.open_button, self.solve_button):
            row.addWidget(button)
        outer.addLayout(row)
        self._show_running(False)
        return side

    def _view_side(self):
        self.views = QTabWidget(self)
        self.canvas = AssemblySceneCanvas(self)
        self.canvas.set_feedback("empty", "Choose a surface mesh to see its shape")
        self.canvas.clicked.connect(self._choose_block_at)
        self.views.addTab(self.canvas, "Shape")
        page = QWidget(self)
        page.setObjectName("poSolverSide")
        column = QVBoxLayout(page)
        self.result_title = QLabel(page)
        self.result_title.setWordWrap(True)
        self.result_title.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        column.addWidget(self.result_title)
        self.plot = ResultPlot(page)
        column.addWidget(self.plot, 1)
        self.result_limits, self.result_checks = self._hint(""), self._hint("")
        self.result_checks.setStyleSheet(_WARNING)
        column.addWidget(self.result_checks)
        column.addWidget(self.result_limits)
        row = QHBoxLayout()
        row.addStretch(1)
        self.plotting_button = QPushButton("Show in Plotting", page)
        self.plotting_button.setToolTip("Load this result into the datasets, beside your other data.")
        self.plotting_button.clicked.connect(lambda: self.show_in_plotting.emit(self.result))
        self.assembly_button = QPushButton("Use as the body in Assembly", page)
        self.assembly_button.setToolTip(
            "Assembly takes this file as the body's response, and the mesh as its surface.")
        self.assembly_button.clicked.connect(
            lambda: self.use_in_assembly.emit(dict(self._result_body)))
        row.addWidget(self.plotting_button)
        row.addWidget(self.assembly_button)
        column.addLayout(row)
        self.views.addTab(page, "Result")
        return self.views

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
        self.canvas.apply_theme(palette)
        self.plot.apply_application_palette(palette)

    # ---- what the mesh holds -----------------------------------------------

    def showEvent(self, event):
        super().showEvent(event)
        self._look_at_files()

    def event(self, event):
        # Back from the CAD program, where a mesh may have been exported again.
        if event.type() == QEvent.Type.WindowActivate:
            self._look_at_files()
        return super().event(event)

    def closeEvent(self, event):
        for survey in (self._survey, self._area_survey):
            if survey is not None:
                survey.stop()
        super().closeEvent(event)

    def _mesh_changed(self):
        if self.output.path() == self._suggested:
            self._suggested = suggested_output(self.mesh.path())
            self.output.set_path(self._suggested)
        self._look_at_files()

    def _look_at_files(self):
        """Survey the chosen meshes, once each, while the entries are made."""
        if not self.isVisible() or self.job_is_running():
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
        """Say what the mesh is, which azimuth steps it needs, and how long the run takes."""
        survey = self._survey
        if survey is not None and not self.job_is_running():
            survey.resume()
        if not any(each is not None and each.running() for each in (survey, self._area_survey)):
            self._look.stop()
        self._tell_the_mesh()
        self._tell_the_skin()
        self._tell_the_looks()
        self._draw_shape()
        if self._waiting is not None and (
                survey is None or survey.blocks is not None or survey.problem):
            shown, self._waiting = self._waiting, None
            self._solve(shown)

    def _tell_the_mesh(self):
        survey, said, wrong = self._survey, "", False
        if survey is not None and survey.problem:
            said, wrong = "The mesh cannot be used. " + survey.problem.replace(
                str(Path(self.mesh.path()).expanduser()), Path(self.mesh.path()).name), True
        elif survey is not None and survey.blocks is not None:
            unit = UNIT_ABBREVIATIONS.get(self.units.currentData(), "units of the mesh")
            said = (f"{survey.count:,} triangles, "
                    + " \u00d7 ".join(f"{size:,.0f}" if size >= 1000.0 else f"{size:.3g}"
                                   for size in survey.size) + f" {unit} (width, length, height).")
            if survey.open_parts:
                said += " It has holes. A closed mesh is safer."
                wrong = True
        elif survey is not None:
            said = "Reading the mesh\u2026"
        elif self.mesh.path():
            said, wrong = "There is no such file.", True
        self.mesh_hint.setText(said)
        self.mesh_hint.setStyleSheet(_WARNING if wrong else "")
        self._show_row(self.mesh_hint, bool(said))
        self._show_row(self.flip_normals, bool(survey is not None and survey.open_parts)
                       or self.flip_normals.isChecked())

    def _tell_the_looks(self):
        survey, rules = self._survey, self._rules
        said, step, coarse, takes = "", 0.0, False, ""
        frequencies, azimuths = self._entered("frequencies_ghz"), self._entered("azimuths_deg")
        elevations = self._entered("elevations_deg")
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
        coated = any(self.blocks.materials().values()) if self._has_blocks() else self.coating.path()
        speed = survey is not None and (survey.coated_speed if coated else survey.speed)
        if speed and frequencies and azimuths and elevations:
            looks = len(azimuths) * len(elevations)
            seconds = speed.seconds(looks, len(frequencies))
            words = rules.in_words(seconds)
            takes = (f"Takes {'about ' if words[0].isdigit() else ''}{words} for {looks:,} "
                     f"look{'s' if looks > 1 else ''}.")
        elif survey is not None and survey.running():
            takes = "Looking at the mesh\u2026"
        self.advice.setText(said)
        self.advice.setVisible(bool(said))
        self.advice.setStyleSheet(_WARNING if coarse else "")
        self.use_step.setText(f"Use {step:g}\u00b0")
        self.use_step.setProperty("step", step)
        self.use_step.setVisible(bool(step))
        self.run_time.setText(takes)

    def _has_blocks(self):
        """Whether the mesh, as far as it is read, has blocks to choose between."""
        return len(self._block_names()) > 1

    def _block_names(self):
        return tuple((self._survey is not None and self._survey.blocks) or ())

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
                self._show_row(row, wanted)
        survey, wrong = self._area_survey, False
        said = ("To coat a part only, export that skin as a mesh of its own, in the units and at "
                "the place of the body's.")
        if survey is not None and survey.problem:
            said, wrong = survey.problem, True
        elif survey is not None and survey.share is not None:
            said = " ".join((f"Covers {100.0 * survey.share:.3g}% of the skin, "
                             f"{survey.square_meters:.3g} m\u00b2.", *survey.warnings))
            wrong = bool(survey.warnings)
        elif survey is not None:
            said = "Looking for it on the body\u2026"
        self.area_hint.setText(said)
        self.area_hint.setStyleSheet(_WARNING if wrong else "")

    def _use_advised_step(self):
        """Keep the entered range, and close a full turn without its first look again."""
        step, field = float(self.use_step.property("step")), self.axes["azimuths_deg"]
        azimuths = self._entered("azimuths_deg")
        start, stop = (azimuths[0], azimuths[-1]) if azimuths else (0.0, 360.0 - step)
        if len(azimuths) > 1 and stop + azimuths[-1] - azimuths[-2] >= start + 360.0 - 1e-6:
            stop = start + 360.0 - step
        stop = start + step * math.floor((stop - start) / step + 1e-6)
        field.setText(f"{start:.12g}:{stop:.12g}:{step:.12g}")

    # ---- the shape ---------------------------------------------------------

    def _materials_changed(self):
        self.error.hide()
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
                else "Choose a surface mesh to see its shape")
            return
        colors, area = {}, ()
        if self._has_blocks():
            colors = self.blocks.colors()
        elif self.coating.path() and self.coated_area.path():
            area = self._area_survey.shown if self._area_survey is not None else ()
        elif self.coating.path():
            colors = dict.fromkeys(survey.blocks, _COLORS[0])
        # The surveys themselves, not their ids: a new one could get the id of the last.
        drawn = (survey, units, tuple(colors.items()), self._area_survey if len(area) else None)
        if drawn == self._drawn:
            return
        same = self._drawn is not None and self._drawn[:2] == drawn[:2]
        self._drawn, scale = drawn, UNIT_SCALE_M.get(units, 1.0)
        canvas = self.canvas
        canvas.begin_scene_updates()
        try:
            canvas.clear()
            for name, triangles in zip(survey.blocks, survey.shown):
                if len(triangles):
                    canvas.add_body_triangles(
                        f"block/{name}", triangles * scale, alpha=1.0, label=name,
                        color=colors.get(name, _METAL_COLOR))
            if len(area):
                canvas.add_body_triangles(
                    "coated area", area * scale, alpha=1.0, color=_COLORS[0], layer=0.5)
            canvas.set_display_units(units or "meters")
            if not same:
                canvas.fit_visible()
        finally:
            canvas.end_scene_updates()

    def _mark_block(self, name):
        self.canvas.mark_group(f"block/{name}" if name else None)

    def _choose_block_at(self, x, y, _twice=False):
        """Select the row of the block that was clicked in the view."""
        axes, model, seen = self.canvas.axes, self.canvas.model, []
        for row in range(self.blocks.rowCount() if self._has_blocks() else 0):
            group = f"block/{self.blocks.item(row, 0).text()}"
            if group in model.group_ids:
                depth = surface_depth(
                    on_screen(axes, model.group(group).master_geometry), np.array([x, y], float), 0.0)
                if depth is not None:
                    seen.append((depth, row))
        if seen:
            self.blocks.selectRow(min(seen)[1])

    # ---- entries -----------------------------------------------------------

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
        mesh, survey = Path(self.mesh.path()).expanduser(), self._survey
        if not self.mesh.path() or not mesh.is_file():
            raise ValueError("Choose the surface mesh of the body.")
        if survey is not None and survey.problem and survey.blocks is None:
            raise ValueError(survey.problem)
        if not self.units.currentData():
            raise ValueError("Choose the units of the mesh.")
        found = dict(mesh=str(mesh), units=str(self.units.currentData()), coating="",
                     coated_area="", block_coatings={}, flip_normals=self.flip_normals.isChecked())
        for key, _label, name in AXES:
            try:
                found[key] = parse_study_samples(self.axes[key].text())
            except ValueError as exc:
                raise ValueError(f"The {name} cannot be read. {exc}") from exc
            if not found[key]:
                raise ValueError(f"Enter the {name}.")
        load_ghost_module("ghost_backend.assembly.mesh_estimate").check_estimate_grid(
            *(found[key] for key, _label, _name in AXES))
        if self._has_blocks():
            found["block_coatings"] = self.blocks.materials()
            for block, file in found["block_coatings"].items():
                if file:
                    self._check_coating(file, found["frequencies_ghz"], block)
        else:
            found.update(self._checked_coating(mesh, found))
        if not self.output.path():
            raise ValueError("Choose where to save the result.")
        output = Path(self.output.path()).expanduser()
        if output.suffix.lower() != ".grim":
            output = output.with_name(output.name + ".grim")
        if not output.is_absolute():
            output = mesh.parent / output
        if not output.parent.is_dir():
            raise ValueError(f"The folder {output.parent} does not exist.")
        found["output_grim"] = str(output)
        return found

    # ---- solving -----------------------------------------------------------

    def solve(self):
        """Check the entries and solve in the background."""
        if not self.job_is_running():
            self._solve(self._block_names())

    def _solve(self, shown):
        """Solve, if the blocks of the mesh are those that were ``shown`` with their materials."""
        self._look_at_files()
        survey = self._survey
        if survey is not None and survey.blocks is None and not survey.problem:
            self._waiting = shown                   # a moment, until the mesh is read
            return
        try:
            if self._has_blocks() and self._block_names() != shown:
                raise ValueError("The mesh has new blocks. Check the material of each.")
            settings = self.settings()
        except ValueError as exc:
            self._tell_error(str(exc))
            return
        self.error.hide()
        output = Path(settings["output_grim"])
        if output.exists() and self.output.path() != self._may_replace and QMessageBox.question(
                self, "Replace the file?", f"{output.name} exists already. Replace it?",
        ) != QMessageBox.StandardButton.Yes:
            return
        self._may_replace = ""
        self._start(settings)

    def _tell_error(self, text):
        self.error.setText(text)
        self.error.show()

    def _start(self, settings):
        for each in (self._survey, self._area_survey):
            if each is not None and each.running():
                each.stop()                         # its trial looks would take turns with the run

        def operation(cancel_check, progress_callback):
            result = load_ghost_module("ghost_backend.assembly.mesh_estimate").estimate_body_from_mesh(
                **settings, cancel_check=cancel_check, progress_callback=progress_callback)
            return {**result, "settings": settings}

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
        self._thread, self._worker = thread, worker
        self._show_running(True)
        self.status_changed.emit("Solving the body from its mesh\u2026")
        thread.start()

    def _show_running(self, running):
        self._entries.setEnabled(not running)
        self.progress.setValue(0)
        self.progress.setFormat("Reading the mesh")
        self.cancel_button.setEnabled(running)
        for widget in (self.progress, self.cancel_button):
            widget.setVisible(running)
        for widget in (self.run_time, self.open_button, self.solve_button):
            widget.setVisible(not running)

    @Slot(int, str)
    def _progressed(self, percent, message):
        if self.cancel_button.isEnabled():
            self.progress.setValue(percent)
            self.progress.setFormat(f"{percent}% \u00b7 {message}")

    @Slot(object)
    def _solved(self, result):
        settings = result["settings"]
        self._show_result(result["output"], settings["mesh"], settings["flip_normals"])
        self.views.setCurrentIndex(1)
        count = len(result["warnings"])
        self.status_changed.emit(
            f"Solved the body and saved {Path(result['output']).name}." + (
                f" {count} thing{'s' if count > 1 else ''} to check, listed under the plot."
                if count else ""))

    @Slot(str)
    def _failed(self, text):
        self._tell_error(text)
        self.status_changed.emit("The body was not solved.")

    @Slot(str)
    def _canceled(self, _text):
        self.status_changed.emit("Canceled. No file was changed.")

    @Slot()
    def _ended(self):
        self._thread = self._worker = None
        self._show_running(False)
        self._look_at_files()

    def job_is_running(self):
        return self._thread is not None

    @Slot()
    def request_cancel(self):
        if self._worker is not None:
            self._worker.request_cancel()
            self.cancel_button.setEnabled(False)
            self.progress.setFormat("Canceling\u2026")

    # ---- results -----------------------------------------------------------

    def _show_result(self, path, mesh="", flip=False):
        """Show a result that the solver wrote; none for an empty path."""
        self.views.setTabVisible(1, bool(path))
        self.result = path
        if not path:
            return
        record, _axes = result_record(path)
        counted = load_ghost_module("ghost_backend.assembly.mesh_estimate").what_is_counted(record)
        self.plot.load(path)
        self._result_body = dict(response=path, mesh=mesh, units=record.get("mesh_units", ""),
                                 flip_normals=bool(flip))
        self.result_title.setText(f"<b>{escape(Path(path).name)}</b>: {escape(record['mesh'])}, "
                                  f"{escape(counted)}")
        self.result_title.setToolTip(path)
        self.result_checks.setText("\n".join(f"Check: {text}" for text in record.get("warnings", ())))
        self.result_checks.setVisible(bool(record.get("warnings")))
        self.result_limits.setText(str(record.get("limits") or ""))

    def _choose_result(self):
        path, _kind = QFileDialog.getOpenFileName(
            self, "Open a result of the PO solver", self.result or self.output.path(),
            "GRIM response (*.grim);;All files (*)")
        if path:
            self.open_result(path)

    def open_result(self, path):
        """Show a saved result, and enter what it was solved with."""
        try:
            record, axes = result_record(path)
        except ValueError as exc:
            self._tell_error(str(exc))
            return
        folders = [Path(path).parent, *(
            Path(picker.path()).parent for picker in (self.mesh, self.coating) if picker.path())]
        odd = []

        def found(entry, kind):
            """The file, looked for beside the result, the mesh and the last coating."""
            name, contents = str(entry.get(kind) or ""), entry.get(kind + "_sha256")
            files = [folder / name for folder in folders if name and (folder / name).is_file()]
            same = [file for file in files if sha256(file.read_bytes()).hexdigest() == contents]
            if name and not same:
                odd.append(f"{name} has changed since" if files else f"{name} was not found")
            return str((same + files + [name])[0])

        mesh = found(record, "mesh")
        folders.append(Path(mesh).parent)
        self.mesh.set_path(mesh)
        self.units.setCurrentIndex(max(0, self.units.findData(record.get("mesh_units"))))
        self.flip_normals.setChecked(bool(record.get("flip_normals")))
        self.coating.set_path(found(record, "coating"))
        self.coated_area.set_path(found(record, "coated_area"))
        self.blocks.use({str(block["name"]): found(block, "coating")
                         for block in record.get("blocks") or ()})
        for key, text in axes.items():
            self.axes[key].setText(text)
        self.output.set_path(path)
        self._suggested = self._may_replace = ""
        self._show_result(path, mesh if Path(mesh).is_file() else "", record.get("flip_normals"))
        self.views.setCurrentIndex(1)
        self._look_at_files()
        if odd:
            self._tell_error("Before you solve again: " + ", ".join(dict.fromkeys(odd)) + ".")
