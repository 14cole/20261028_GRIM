"""Settings of one wing or fin in the vehicle's parts list."""
from __future__ import annotations

import copy
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from .wings import CORNER_VECTORS, DIRECTIONS, format_vector, parse_vector

GEO_FILTER = "2-D section (*.geo);;All files (*)"
MISSING = QColor("#d97706")


def new_section(path: str) -> dict:
    return {"geometry": str(path), "root": None, "tip": None, "normal": [0.0, 0.0, 1.0]}


def nearest_direction(vector) -> str:
    """The CAD direction word closest to a vector, such as "aft"."""

    return max(DIRECTIONS, key=lambda word: float(np.dot(DIRECTIONS[word], vector)))


class WingPage(QWidget):
    """Edits a copy of one wing record; ``changed`` gives its old name and the new record."""

    changed = Signal(str, dict)
    message = Signal(str)

    def __init__(self, more_section, parent=None):
        super().__init__(parent)
        self._record = None
        self._loading = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.name_edit = QLineEdit(self)
        self.name_edit.setToolTip("The wing's name in the parts list and in the saved result.")
        form.addRow("Name:", self.name_edit)
        layout.addLayout(form)

        self.table = QTableWidget(0, 4, self)
        self.table.setHorizontalHeaderLabels(["Section file", "Root x, y, z", "Tip x, y, z", "Faces"])
        for column, text in enumerate((
            "The wing's 2-D cross-section (.geo). Double-click to choose another file.",
            "Where the section starts, in the vehicle's units: +x right, +y nose, +z up.",
            "Where the section ends, in the vehicle's units: +x right, +y nose, +z up.",
            "The way the top of the drawing points: up, down, left, right, forward, aft, "
            "or three numbers.",
        )):
            self.table.horizontalHeaderItem(column).setToolTip(text)
        self._style_table(self.table)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for column, width in ((1, 104), (2, 104), (3, 92)):
            header.setSectionResizeMode(column, QHeaderView.Interactive)
            self.table.setColumnWidth(column, width)
        layout.addWidget(self.table)
        self.orientation_label = QLabel(self)
        self.orientation_label.setWordWrap(True)
        self.orientation_label.setObjectName("featureHint")
        layout.addWidget(self.orientation_label)
        buttons = QHBoxLayout()
        self.add_section_button = QPushButton("Add section…", self)
        self.add_section_button.setToolTip(
            "Add another cross-section, for example where the wing changes shape.")
        self.remove_section_button = QPushButton("Remove section", self)
        buttons.addWidget(self.add_section_button)
        buttons.addWidget(self.remove_section_button)
        buttons.addStretch(1)
        layout.addLayout(buttons)

        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.geometry_units = QComboBox(self)
        for label, value in (("Inches", "inches"), ("Meters", "meters")):
            self.geometry_units.addItem(label, value)
        self.geometry_units.setToolTip("Units of the coordinates inside the section files.")
        form.addRow("Section files are in:", self.geometry_units)
        self.mirror = QCheckBox("Also on the other side (left ↔ right)", self)
        self.mirror.setToolTip("Adds the mirror image, x → −x, with its corner estimates.")
        form.addRow(self.mirror)
        layout.addLayout(form)

        more = more_section("More options", self, expanded=False)
        self.more_section = more
        host = QWidget(more)
        form = QFormLayout(host)
        form.setContentsMargins(0, 0, 0, 0)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.angle_step = QDoubleSpinBox(host)
        self.angle_step.setDecimals(3)
        self.angle_step.setRange(0.001, 90.0)
        self.angle_step.setValue(0.5)
        self.angle_step.setSuffix(" deg")
        self.angle_step.setKeyboardTracking(False)
        self.angle_step.setToolTip(
            "Step between the solved looks around each section. It must divide 180. The "
            "build says when it is too coarse for the section's size and frequency.")
        form.addRow("Section angle step:", self.angle_step)
        self.oblique = QCheckBox("Correct slanted looks (bare-metal sections)", host)
        self.oblique.setToolTip(
            "For looks slanted along the span, solve the section at the reduced frequency "
            "f·cos(slant). Exact for a long bare-metal section, not for a coated or "
            "dielectric one. Takes more 2-D solves.")
        form.addRow(self.oblique)
        more.addWidget(host)
        note = QLabel(
            "Corner estimates: the double bounce where the wing meets the body, by physical "
            "optics. The fold is the root line; the two normals point out of the wing and the "
            "body, into the corner; the width is how far the bounce reaches along each face. "
            "Both faces are taken as flat bare metal, so a curved body returns less. Best "
            "within 5° of square.", more)
        note.setWordWrap(True)
        note.setObjectName("featureHint")
        more.addWidget(note)
        self.corner_table = QTableWidget(0, 5, more)
        self.corner_table.setHorizontalHeaderLabels(
            ["Fold start", "Fold end", "Wing faces", "Body faces", "Width"])
        self._style_table(self.corner_table)
        self.corner_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        more.addWidget(self.corner_table)
        buttons = QHBoxLayout()
        self.add_corner_button = QPushButton("Add corner estimate", more)
        self.remove_corner_button = QPushButton("Remove corner estimate", more)
        buttons.addWidget(self.add_corner_button)
        buttons.addWidget(self.remove_corner_button)
        buttons.addStretch(1)
        more.addLayout(buttons)
        layout.addWidget(more)

        note = QLabel(
            "Each section is stretched in a straight line from its root to its tip and "
            "returns one bounce. Tips, the join with the body and bounces between wing and "
            "body are left out, apart from the corner estimates.", self)
        note.setWordWrap(True)
        note.setObjectName("featureHint")
        layout.addWidget(note)
        layout.addStretch(1)

        self.name_edit.editingFinished.connect(self._edited)
        self.geometry_units.currentIndexChanged.connect(self._edited)
        self.mirror.toggled.connect(self._edited)
        self.angle_step.valueChanged.connect(self._edited)
        self.oblique.toggled.connect(self._edited)
        self.table.itemChanged.connect(self._edited)
        self.corner_table.itemChanged.connect(self._edited)
        self.table.cellDoubleClicked.connect(self._choose_section_file)
        self.table.itemSelectionChanged.connect(self._sync_buttons)
        self.corner_table.itemSelectionChanged.connect(self._sync_buttons)
        self.add_section_button.clicked.connect(self._add_sections)
        self.remove_section_button.clicked.connect(self._remove_section)
        self.add_corner_button.clicked.connect(self._add_corner)
        self.remove_corner_button.clicked.connect(self._remove_corner)

    @staticmethod
    def _style_table(table):
        table.verticalHeader().hide()
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setAlternatingRowColors(True)

    # ---- record -> widgets -------------------------------------------------

    def set_wing(self, record) -> None:
        """Show one record; showing the same one again keeps what is being typed."""

        if record is None or record == self._record:
            return
        self._record = copy.deepcopy(record)
        self._loading = True
        try:
            self.name_edit.setText(record["name"])
            self.geometry_units.setCurrentIndex(self.geometry_units.findData(record["geometry_units"]))
            self.mirror.setChecked(record["mirror"])
            self.angle_step.setValue(record["section_angle_step_deg"])
            self.oblique.setChecked(record["oblique"])
            self.table.setRowCount(0)
            for section in record["sections"]:
                self._append_section(section)
            self.corner_table.setRowCount(0)
            for corner in record["corners"]:
                self._append_corner(corner)
        finally:
            self._loading = False
        self._after_change()

    def _append_section(self, section):
        row = self.table.rowCount()
        self.table.insertRow(row)
        path = section["geometry"]
        item = QTableWidgetItem(Path(path).name or "Choose file…")
        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
        item.setData(Qt.UserRole, path)
        item.setToolTip(path or "Double-click to choose the section file.")
        self.table.setItem(row, 0, item)
        self.table.setItem(row, 1, QTableWidgetItem(format_vector(section["root"])))
        self.table.setItem(row, 2, QTableWidgetItem(format_vector(section["tip"])))
        faces = QComboBox(self.table)
        faces.setEditable(True)
        faces.addItems(tuple(DIRECTIONS))
        faces.setCurrentText(format_vector(section["normal"], direction=True))
        faces.lineEdit().editingFinished.connect(self._edited)
        faces.activated.connect(self._edited)
        self.table.setCellWidget(row, 3, faces)

    def _append_corner(self, corner):
        row = self.corner_table.rowCount()
        self.corner_table.insertRow(row)
        for column, key in enumerate(CORNER_VECTORS):
            self.corner_table.setItem(row, column, QTableWidgetItem(
                format_vector(corner[key], direction=key.startswith("n_"))))
        width = corner["face_width"]
        self.corner_table.setItem(row, 4, QTableWidgetItem("" if width is None else f"{width:.12g}"))

    # ---- widgets -> record -------------------------------------------------

    def _read_vector(self, text, label, item=None):
        try:
            value, error = parse_vector(text, label), ""
        except ValueError as exc:
            value, error = None, str(exc)
        if item is not None:
            self.table.blockSignals(True)
            self.corner_table.blockSignals(True)
            item.setForeground(MISSING if error else self.palette().text())
            item.setToolTip(error)
            self.table.blockSignals(False)
            self.corner_table.blockSignals(False)
        if error:
            self.message.emit(error)
        return value

    def _edited(self, *_args):
        if self._loading or self._record is None:
            return
        record = copy.deepcopy(self._record)
        record["name"] = self.name_edit.text().strip() or record["name"]
        record["geometry_units"] = self.geometry_units.currentData()
        record["mirror"] = self.mirror.isChecked()
        record["section_angle_step_deg"] = self.angle_step.value()
        record["oblique"] = self.oblique.isChecked()
        record["sections"] = [
            {"geometry": self.table.item(row, 0).data(Qt.UserRole),
             "root": self._read_vector(self.table.item(row, 1).text(), "Root", self.table.item(row, 1)),
             "tip": self._read_vector(self.table.item(row, 2).text(), "Tip", self.table.item(row, 2)),
             "normal": self._read_vector(self.table.cellWidget(row, 3).currentText(), "Faces")}
            for row in range(self.table.rowCount())
        ]
        record["corners"] = []
        for row in range(self.corner_table.rowCount()):
            corner = {
                key: self._read_vector(self.corner_table.item(row, column).text(), "Corner estimate",
                                       self.corner_table.item(row, column))
                for column, key in enumerate(CORNER_VECTORS)}
            try:
                corner["face_width"] = float(self.corner_table.item(row, 4).text())
            except ValueError:
                corner["face_width"] = None
            record["corners"].append(corner)
        self._store(record)

    def _store(self, record):
        if record != self._record:
            name, self._record = self._record["name"], record
            self.changed.emit(name, copy.deepcopy(record))
        self._after_change()

    def _replace(self, record):
        """Adopt a record that needs its rows drawn again."""

        name, self._record = self._record["name"], None
        self.set_wing(record)
        self.changed.emit(name, copy.deepcopy(record))

    # ---- actions -----------------------------------------------------------

    def _add_sections(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Choose the 2-D section files", "", GEO_FILTER)
        if paths:
            record = copy.deepcopy(self._record)
            record["sections"] += [new_section(path) for path in paths]
            self._replace(record)
            self.table.selectRow(self.table.rowCount() - len(paths))

    def _remove_section(self):
        row = self.table.currentRow()
        if row >= 0:
            record = copy.deepcopy(self._record)
            del record["sections"][row]
            self._replace(record)

    def _add_corner(self):
        record = copy.deepcopy(self._record)
        record["corners"].append({**{key: None for key in CORNER_VECTORS}, "face_width": None})
        self._replace(record)

    def _remove_corner(self):
        row = self.corner_table.currentRow()
        if row >= 0:
            record = copy.deepcopy(self._record)
            del record["corners"][row]
            self._replace(record)

    def _choose_section_file(self, row, column):
        if column != 0:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose the 2-D section file", self.table.item(row, 0).data(Qt.UserRole), GEO_FILTER)
        if path:
            record = copy.deepcopy(self._record)
            record["sections"][row]["geometry"] = path
            self._replace(record)

    def focus_first_gap(self):
        """Put the cursor on the first cell that still has to be filled in."""

        for row, section in enumerate(self._record["sections"]):
            for column, key in ((0, "geometry"), (1, "root"), (2, "tip")):
                if not section[key]:
                    self.table.setCurrentCell(row, column)
                    if column:
                        self.table.editItem(self.table.item(row, column))
                    return
        self.table.setFocus()

    # ---- display -----------------------------------------------------------

    def _sync_buttons(self):
        self.remove_section_button.setEnabled(self.table.currentRow() >= 0)
        self.remove_corner_button.setEnabled(self.corner_table.currentRow() >= 0)

    def _after_change(self):
        for table, least in ((self.table, 1), (self.corner_table, 1)):
            rows = max(least, min(6, table.rowCount()))
            row_height = table.rowHeight(0) if table.rowCount() else table.verticalHeader().defaultSectionSize()
            table.setFixedHeight(table.horizontalHeader().sizeHint().height() + rows * row_height
                                 + 2 * table.frameWidth() + 2)
        self.corner_table.setVisible(self.corner_table.rowCount() > 0)
        self.remove_corner_button.setVisible(self.corner_table.rowCount() > 0)
        self._sync_buttons()
        lines = []
        for index, section in enumerate(self._record["sections"], 1):
            root, tip, normal = (section[key] for key in ("root", "tip", "normal"))
            if None in (root, tip, normal):
                continue
            across = np.cross(np.subtract(tip, root), normal)
            if not np.any(across) or not np.any(normal):
                continue
            which = "" if len(self._record["sections"]) == 1 else f"Section {index}: "
            lines.append(f"{which}The drawing's top faces {nearest_direction(normal)} and its "
                         f"right side faces {nearest_direction(across)}.")
        self.orientation_label.setText("\n".join(lines) or (
            "Draw each section with its origin on the line from root to tip."))
