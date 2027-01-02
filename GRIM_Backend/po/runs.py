"""The runs of the PO Solver or the Full Wave tab: solved ones, the one that goes on, and those that wait."""
from __future__ import annotations

from html import escape
from pathlib import Path

import numpy as np
from PySide6.QtCore import QEvent, QPointF, QRectF, QSignalBlocker, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QGroupBox, QHBoxLayout, QHeaderView, QPushButton, QStyle,
    QStyledItemDelegate, QStyleOptionViewItem, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from GRIM_Backend.assembly.model import MESH_ESTIMATE_KEY, mesh_estimate_record
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.po.calculation.mesh_estimate import what_is_counted
from GRIM_Backend.po.plot import RUN_COLORS
from GRIM_Backend.po.surveys import last_saved, native_path

# Setting of the solver, axis of a response file, name, label, what is entered at first (as on
# the GHOST tab), and a full turn.
AXES = (("frequencies_ghz", "frequencies", "Frequencies", "Frequency (GHz)", range(1, 11), 0.0),
        ("azimuths_deg", "azimuths", "Azimuths", "Azimuth (\u00b0)", range(360), 360.0),
        ("elevations_deg", "elevations", "Elevations", "Elevation (\u00b0)", (0,), 0.0))
WAITING, RUNNING, STOPPING, DONE, FAILED = "Waiting", "Running", "Canceling\u2026", "Done", "Failed"
_ARROWS = (Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_PageUp, Qt.Key.Key_PageDown)
_LEAST_NAME = 0.22                          # of the width for the texts of the list


def result_record(path):
    """What the solver stored with a result; ValueError for any other file."""
    try:
        with np.load(path, allow_pickle=False) as payload:
            record = mesh_estimate_record(payload[MESH_ESTIMATE_KEY]) or {}
            axes = {key: np.asarray(payload[axis], float) for key, axis, *_ in AXES}
    except Exception:                       # a damaged file can raise nearly anything
        record = {}
    if not record.get("mesh_sha256"):       # a sum of results has none
        raise ValueError(f"{Path(path).name} is not a result of the PO Solver or Full Wave tab.")
    return record, axes


def is_result(path):
    try:
        return Path(path).suffix.casefold() == ".grim" and bool(result_record(path))
    except ValueError:
        return False


def coats(materials):
    """[(blocks, file)] of the coatings in {block: file, or nothing for metal}. The blocks are left
    out where one coating covers all of them."""
    files = list(dict.fromkeys(file for file in materials.values() if file))
    if len(files) == 1 and all(materials.values()):
        return [((), files[0])]
    return [(tuple(block for block, each in materials.items() if each == file), file) for file in files]


def _span(values, unit):
    """From the least to the most of these values, such as 8 to 12 GHz."""
    return " to ".join(f"{value:.6g}" for value in dict.fromkeys((min(values), max(values)))) + unit


def _is_full_turn(azimuths):
    """Whether these looks go all around the body, with no gap that is larger than their steps."""
    steps = np.diff(np.sort(azimuths))
    return len(steps) > 0 and steps.max() <= 45.0 and 360.0 - np.ptp(azimuths) <= steps.max() + 1e-6


def files_of(settings):
    """The mesh and the coatings of these settings, as they are saved now."""
    files = [settings.get("mesh"), settings.get("coated_area"), settings.get("coating"),
             *(settings.get("block_coatings") or {}).values()]
    return last_saved(dict.fromkeys(file for file in files if file))


class Run:
    """One run: what it solves, how far it is, and its result once it is done.

    ``entries`` are those of the tab when it was added, ``settings`` what the solver gets. A result
    that was opened has neither, but a ``record`` of both. ``files`` and ``replaces`` are the
    ``files_of`` the settings and the file at the path when Solve was pressed.
    """

    def __init__(self, path, entries=None, settings=None, files=None, replaces=None):
        self.path, self.entries, self.settings = native_path(path), entries, settings
        self.state, self.said, self.percent, self.started = WAITING, "", 0, 0.0
        self.record, self.axes, self.samples, self.levels, self._counted = {}, {}, {}, {}, ""
        self.plotted, self.slot = False, None   # the slot stands for a color
        self._saved = files_of(settings or {}) if files is None else files
        self._replaces = last_saved([self.path]) if replaces is None else replaces
        self._read, self.seen = [], []          # the file of the result as it was read, and last looked at

    def changed_files(self):
        """The names of the mesh and the coatings that are not as they were when Solve was pressed."""
        changed = {*self._saved} ^ {*files_of(self.settings or {})}
        return sorted({Path(file).name for file, *_rest in changed})

    def may_be_saved(self):
        """Whether no one else has saved a file at the path since Solve was pressed."""
        return not {*last_saved([self.path])} - {*self._replaces}

    def changed_file(self):
        """The name of a file that keeps the run from being solved as it was added, or an empty text.

        That can be the output too: someone else may have saved a file there since.
        """
        return next(iter(self.changed_files() + [Path(self.path).name] * (not self.may_be_saved())), "")

    def solves(self, settings):
        """Whether it waits or goes on with these settings, whatever the name of the result."""
        same = lambda found: {key: value for key, value in found.items() if key != "output_grim"}
        return self.is_open() and same(self.settings) == same(settings) and not self.changed_file()

    @property
    def name(self):
        return Path(self.path).stem

    def is_open(self):
        """Whether it waits or goes on."""
        return self.state in (WAITING, RUNNING, STOPPING)

    def read(self):
        """Take the result from its file; ValueError when that cannot be read."""
        self.seen = last_saved([self.path])
        record, axes = result_record(self.path)
        try:
            grid = RcsGrid.load(self.path)
        except Exception as exc:
            raise ValueError(f"{Path(self.path).name} cannot be read. {exc}") from exc
        if self._read:                          # another result: what is entered here does not belong to it
            self.entries = self.settings = None
        self.record, self.axes, self._read = record, axes, self.seen
        self.samples = {axis: np.asarray(getattr(grid, axis), float) for _key, axis, *_ in AXES}
        with np.errstate(divide="ignore", invalid="ignore"):
            levels = 10.0 * np.log10(np.asarray(grid.rcs_power, float))
        self.levels = {str(name).upper(): levels[..., column] for column, name in enumerate(grid.polarizations)}
        self._counted = what_is_counted(self.record)    # the list tells it at each refresh
        self.state, self.percent = DONE, 100

    def is_as_read(self):
        """Whether the file of a finished run still holds what was read from it."""
        return self._read == last_saved([self.path])

    def about(self):
        """What a finished run was solved with."""
        return f"{self.record['mesh']}, {self._counted}"

    def materials(self):
        """{block: its coating, or an empty text for metal}, also of a coated part and, without a
        name, the rest or the whole body."""
        found = self.record or self.settings
        if found.get("blocks"):                 # two files of one name are told apart by what they hold
            return {str(block["name"]): f"{block['coating_sha256']}/{block['coating']}" if block["coating"] else ""
                    for block in found["blocks"]}
        if found.get("block_coatings"):
            return {block: file or "" for block, file in found["block_coatings"].items()}
        coating, area = found.get("coating") or "", found.get("coated_area")
        return {Path(area).stem: coating, "": ""} if area else {"": coating}

    def material(self):
        """The skin in a few words, such as ``nose: ram; fins, tail: foam``."""
        return "; ".join(f"{', '.join(blocks)}: {Path(file).stem}" if blocks else Path(file).stem
                         for blocks, file in coats(self.materials())) or "Metal"

    def _samples(self):
        """The frequencies, azimuths and elevations that are solved."""
        return [np.asarray((self.axes or self.settings)[key], float) for key, *_ in AXES]

    def looks(self):
        """What the radar sees in a few words. Azimuths are told unless they are a full turn, and so is
        what else is not as in most runs."""
        frequencies, azimuths, elevations = self._samples()
        found, words = self.record or self.settings, [_span(frequencies, " GHz"), "el " + _span(elevations, "\u00b0")]
        if not _is_full_turn(azimuths):
            words.append("az " + _span(azimuths, "\u00b0"))
        if found.get("bounces") and not found.get("all_bounces"):
            words.append(f"{found['bounces']} bounce{'s' if found['bounces'] > 1 else ''}")
        if found.get("round_body"):
            words.append("with GHOST")
        if found.get("full_wave"):
            words.append("full wave")
        return ", ".join(words)

    def _all_looks(self):
        """The samples of each axis, and how many there are."""
        return ", ".join(f"{name} {_span(values, unit)} ({len(values)})" for name, unit, values in zip(
            ("Frequency", "azimuth", "elevation"), (" GHz", "\u00b0", "\u00b0"), self._samples()))

    def checks(self):
        """What to check in the result of a finished run."""
        return list(self.record.get("warnings", ()))

    def tip(self):
        """What the list tells about the run when the pointer rests on it."""
        parts = [f"<b>{escape(self.path)}</b>"]
        if self.state == DONE:
            parts += [f"<b>Check:</b> {escape(str(text))}" for text in self.checks()] + [escape(self.about())]
        else:
            parts += [escape(self.said)] * bool(self.said) + [
                escape(f"{Path((self.record or self.settings)['mesh']).name}, {self.material()}")]
        parts.append(escape(self._all_looks()))
        return "".join(f"<p>{part}</p>" for part in parts)


class _CheckBoxes(QStyledItemDelegate):
    """Draws the boxes of the runs that can be plotted. The themes draw them without a frame."""

    colors = "#94a3b8", "#dbeafe", "#0b1222"    # of the frame, the check mark and the ground

    def paint(self, painter, option, index):
        shown = QStyleOptionViewItem(option)
        self.initStyleOption(shown, index)
        style = shown.widget.style()
        box = style.subElementRect(QStyle.SubElement.SE_ItemViewItemCheckIndicator, shown, shown.widget)
        shown.features &= ~QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, shown, painter, shown.widget)
        if not index.flags() & Qt.ItemFlag.ItemIsUserCheckable:
            return
        side = min(box.width(), box.height(), 14)
        box = QRectF(box.center().x() - side / 2.0, box.center().y() - side / 2.0, side, side)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(self.colors[0]), 1.2))
        painter.setBrush(QColor(self.colors[2]))
        painter.drawRoundedRect(box, 3.0, 3.0)
        if shown.checkState == Qt.CheckState.Checked:
            painter.setPen(QPen(QColor(self.colors[1]), 2.0))
            painter.drawPolyline([box.topLeft() + QPointF(x * side, y * side)
                                  for x, y in ((0.22, 0.52), (0.42, 0.74), (0.78, 0.28))])
        painter.restore()


class _CutAtTheEnd(QStyledItemDelegate):
    """Cuts a text that has no room at its end, as its first words tell the most."""

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.textElideMode = Qt.TextElideMode.ElideRight


class _Progress(QStyledItemDelegate):
    """Draws how far a run is as a line below its state."""

    colors = "#334155", "#60a5fa"           # of the whole and of the part that is done

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        percent = index.data(Qt.ItemDataRole.UserRole)
        if percent is None:
            return
        line = QRectF(option.rect).adjusted(4.0, option.rect.height() - 6.0, -8.0, -3.0)
        painter.fillRect(line, QColor(self.colors[0]))
        line.setWidth(line.width() * percent / 100.0)
        painter.fillRect(line, QColor(self.colors[1]))


class RunList(QGroupBox):
    """The list of the runs, with a check mark for each one that is plotted. Hidden while it is empty."""

    plotted_changed = Signal()              # other runs are plotted
    selected = Signal()                     # another run is marked

    def __init__(self, parent=None):
        super().__init__("Runs", parent)
        self.runs, self._dark = [], True
        self.table = QTableWidget(0, 5, self)
        self.table.setHorizontalHeaderLabels(["Plot", "Name", "Material", "Looks", "State"])
        self.table.setAccessibleName("Runs")
        self.table.verticalHeader().hide()
        self._boxes = _CheckBoxes(self.table)
        self.table.setItemDelegateForColumn(0, self._boxes)
        self._cut = _CutAtTheEnd(self.table)
        for column in (2, 3):
            self.table.setItemDelegateForColumn(column, self._cut)
        self._progress = _Progress(self.table)
        self.table.setItemDelegateForColumn(4, self._progress)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.table.setWordWrap(False)
        self.table.setShowGrid(False)
        header = self.table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setMinimumSectionSize(1)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.table.viewport().installEventFilter(self)
        self.table.installEventFilter(self)
        self.table.cellClicked.connect(self._clicked)
        self.table.itemChanged.connect(self._box_changed)
        self.table.itemSelectionChanged.connect(self._tell)
        self.table.itemSelectionChanged.connect(self.selected)
        self.use_button = QPushButton("Use these settings", self)
        self.use_button.setToolTip("Enter the mesh, the materials and the looks of this run again.")
        self.remove_button = QPushButton("Remove", self)
        row = QHBoxLayout()
        for button in (self.use_button, self.remove_button):
            row.addWidget(button)
        row.addStretch(1)
        column = QVBoxLayout(self)
        column.addWidget(self.table, 1)
        column.addLayout(row)
        self._tell()

    def _tell(self):
        run = self.current()
        self.setVisible(bool(self.runs))
        for button in (self.use_button, self.remove_button):
            button.setEnabled(run is not None and run.state != STOPPING)
        going = run is not None and run.is_open()
        self.remove_button.setText("Cancel" if going else "Remove")
        self.remove_button.setToolTip("Stop this run. No file is changed." if going
                                      else "Take this run off the list. Its file stays.")

    def eventFilter(self, watched, event):
        if watched is self.table.viewport() and event.type() == QEvent.Type.Resize:
            self._share_out()
        elif watched is self.table and event.type() == QEvent.Type.KeyRelease and event.key() in _ARROWS:
            self.plot_marked()                 # as the clicks do
        return super().eventFilter(watched, event)

    def _clicked(self, _row, column):
        if column > 0:
            self.plot_marked()
        else:                                   # Qt marks the row again once its box has changed
            self.mark_what_is_seen()

    def plot_marked(self):
        """Plot the marked run alone, if it is done."""
        run = self.current()
        if run is not None and run.state == DONE and self.plotted() != [run]:
            self.set_plotted(run, alone=True)

    def _share_out(self):
        """Give the columns the width of the list. Where the texts do not fit, the names are cut first,
        as a proposed one says no more than the material, then the longer ones of the others."""
        table = self.table
        plot, name, material, looks, state = (
            max(table.sizeHintForColumn(column), table.horizontalHeader().sectionSizeHint(column))
            for column in range(5))
        room = max(table.viewport().width() - plot - state, 0)
        if (spare := (room - name - material - looks) // 3) >= 0:
            name, material, looks = name + spare, material + spare, looks + spare
        else:
            name = min(name, max(room - material - looks, int(_LEAST_NAME * room)))
            half = (room - name) // 2
            material, looks = (min(material, max(half, room - name - looks)),
                               min(looks, max(half, room - name - material)))
        for column, width in enumerate((plot, name, material, looks)):
            table.setColumnWidth(column, width)
        table.setColumnWidth(4, max(state, table.viewport().width() - plot - name - material - looks))

    def current(self):
        """The run that is marked, or None."""
        rows = self.table.selectionModel().selectedRows()
        return self.runs[rows[0].row()] if rows else None

    def select(self, run):
        self.table.selectRow(self.runs.index(run))
        self.table.scrollToItem(self.table.item(self.runs.index(run), 1))

    def plotted(self):
        return [run for run in self.runs if run.plotted]

    def add(self, run):
        with QSignalBlocker(self.table):
            self.runs.append(run)
            row = len(self.runs) - 1
            self.table.insertRow(row)
            for column in range(self.table.columnCount()):
                self.table.setItem(row, column, QTableWidgetItem())
        self.refresh(run)

    def remove(self, run):
        row, plotted, marked = self.runs.index(run), run.plotted, self.current()
        run.plotted = False
        with QSignalBlocker(self.table):
            self.runs.remove(run)
            self.table.removeRow(row)
            self._share_out()
            self.table.clearSelection()
            if self.runs:                       # the same one, or the next
                self.table.selectRow(min(row, len(self.runs) - 1) if marked is run or marked is None
                                     else self.runs.index(marked))
        self._tell()
        self.selected.emit()
        if plotted:
            self.plotted_changed.emit()

    def set_plotted(self, run, wanted=True, alone=False):
        """Plot this run, or not. The first one checked makes room when there are too many, and all
        others do for one that is plotted ``alone``."""
        if wanted:
            others = sorted((each for each in self.plotted() if each is not run), key=lambda each: each.plotted_at)
            while others and (alone or len(others) >= len(RUN_COLORS[True])):
                gone = others.pop(0)
                gone.plotted = False
                self.refresh(gone)
            taken = {each.slot for each in others}
            if run.slot is None or run.slot in taken:
                # If there is one, a color that no run in the list has had.
                had = {each.slot for each in self.runs}
                run.slot = min(set(range(len(RUN_COLORS[True]))) - taken, key=lambda slot: (slot in had, slot))
            run.plotted_at = max((each.plotted_at for each in others), default=0) + 1
        run.plotted = wanted
        self.refresh(run)
        self.plotted_changed.emit()

    def mark_what_is_seen(self):
        """Mark the last one plotted, if a finished run is marked that is not in the plot."""
        run, plotted = self.current(), self.plotted()
        if plotted and run is not None and run.state == DONE and not run.plotted:
            self.select(max(plotted, key=lambda each: each.plotted_at))

    def _box_changed(self, item):
        run = self.runs[item.row()]
        if item.column() == 0 and (item.checkState() == Qt.CheckState.Checked) != run.plotted:
            self.set_plotted(run, not run.plotted)
            self.mark_what_is_seen()

    def refresh(self, run):
        """Tell the state of a run in its row."""
        row = self.runs.index(run)
        with QSignalBlocker(self.table):
            items = box, name, material, looks, state = [
                self.table.item(row, column) for column in range(self.table.columnCount())]
            box.setCheckState(Qt.CheckState.Checked if run.plotted else Qt.CheckState.Unchecked)
            flags = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled
            box.setFlags(flags | Qt.ItemFlag.ItemIsUserCheckable if run.state == DONE else Qt.ItemFlag.ItemIsSelectable)
            for item in items[1:]:
                item.setFlags(flags)
            name.setText(run.name)
            name.setIcon(self._swatch(run))
            material.setText(run.material())
            looks.setText(run.looks())
            going = run.state == RUNNING
            state.setText(f"{run.percent}%" if going else run.state)
            state.setData(Qt.ItemDataRole.UserRole, run.percent if going else None)
            warned = run.state == DONE and bool(run.checks())
            state.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxWarning) if warned
                          else QIcon())
            tip = run.tip()
            for item in items:
                item.setToolTip(tip)
            if not going:                       # else only how much is done has changed
                self._share_out()
        self._tell()

    def _swatch(self, run):
        """The color of a run in the plot. One that is not plotted has an empty one, as wide."""
        swatch = QPixmap(12, 12)
        swatch.fill(QColor(RUN_COLORS[self._dark][run.slot]) if run.plotted else Qt.GlobalColor.transparent)
        icon = QIcon(swatch)
        icon.addPixmap(swatch, QIcon.Mode.Selected)     # the same color in the marked row
        return icon

    def apply_application_palette(self, palette):
        self._dark = bool(palette.get("is_dark", True))
        self._boxes.colors = tuple(str(palette[key]) for key in ("muted", "text", "panel_bg"))
        self._progress.colors = str(palette["border"]), str(palette["checked_border"])
        for run in self.runs:
            self.refresh(run)
