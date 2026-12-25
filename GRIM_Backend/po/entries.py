"""Entries of the PO solver tab: the mesh, the samples of an axis, a material for each block, and
the name of the result."""
from __future__ import annotations

import math
import os
from pathlib import Path
import re

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSizePolicy,
    QToolButton, QWidget,
)

from GRIM_Backend.po.surveys import native_path
from GRIM_Backend.ui.no_wheel import NoWheelComboBox

METAL_COLOR = "#94a3b8"
COLORS = ("#e24d8b", "#d28e05", "#0aac23", "#9887ef", "#338ced", "#e76624", "#00a888", "#eb6263")
MATERIAL_TIP = ("A material file is the IBC file that FREDDY exports for a coating on metal.\n"
                "The mesh is the outer side of the coating.")
_MOST_SAMPLES = 100_000


def sweep(start, stop, step):
    """The samples from start to stop, which is always one of them, as on the GHOST tab."""
    if not all(map(math.isfinite, (start, stop, step))) or step == 0.0:
        raise ValueError("Start and stop must be numbers, and the step above 0.")
    count = math.floor(abs(stop - start) / abs(step) + 1e-9)
    if count >= _MOST_SAMPLES:
        raise ValueError(f"That is more than {_MOST_SAMPLES:,} samples. Use a larger step.")
    step = math.copysign(step, stop - start)
    # Twelve decimals take off what adding up leaves behind the last digit.
    found = {round(start + index * step, 12) + 0.0 for index in range(count + 1)}
    if count and abs(start + count * step - stop) <= 1e-9 * max(abs(step), abs(stop), abs(start)):
        found.discard(round(start + count * step, 12) + 0.0)
    return tuple(sorted(found | {round(stop, 12) + 0.0}))


class MeshChoice(QWidget):
    """The mesh of the body, by its name: one of the last ones, or another file.

    ``recent`` holds the last meshes, the latest first, as {path: units}. A mesh file does not
    say its units, so those that it was solved in come with it when it is chosen again.
    """

    changed = Signal()
    editing_finished = Signal()             # chosen by hand

    _MOST = 8

    def __init__(self, caption, file_filter, parent=None):
        super().__init__(parent)
        self.caption, self.file_filter = caption, file_filter
        self.recent, self._path = {}, ""
        self.choice, self.button = NoWheelComboBox(self), QPushButton("Browse\u2026", self)
        self.choice.setAccessibleName("Surface mesh")
        self.choice.setPlaceholderText("Choose a mesh, or drop one here")
        self.choice.setSizeAdjustPolicy(self.choice.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.choice.activated.connect(lambda index: self._choose(self.choice.itemData(index)))
        self.button.clicked.connect(self._browse)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.choice, 1)
        row.addWidget(self.button)
        self._list()

    def path(self):
        return self._path

    def set_path(self, path):
        path = native_path(str(path).strip().strip('"'))
        if path != self._path:
            self._path = path
            self._list()
            self.changed.emit()

    def remember(self, units=""):
        """Keep the mesh among the last ones, with the units once it is solved in them."""
        units = units or self.recent.get(self._path, "")
        if self._path and (next(iter(self.recent), None), self.recent.get(self._path)) != (self._path, units):
            self.recent.pop(self._path, None)
            self.use_recent({self._path: units, **self.recent})

    def use_recent(self, recent):
        self.recent = dict(list(recent.items())[:self._MOST])
        self._list()

    def _list(self):
        paths = list(dict.fromkeys(([self._path] if self._path else []) + list(self.recent)))
        names = [Path(path).name for path in paths]
        self.choice.clear()
        for path, name in zip(paths, names):
            folder = f"  ({Path(path).parent.name})" if names.count(name) > 1 else ""
            self.choice.addItem(name + folder, path)
            self.choice.setItemData(self.choice.count() - 1, path, Qt.ItemDataRole.ToolTipRole)
        self.choice.setCurrentIndex(0 if self._path else -1)
        self.choice.setToolTip(self._path)

    def _choose(self, path):
        self.set_path(path)
        self.editing_finished.emit()

    def _browse(self):
        path, _kind = QFileDialog.getOpenFileName(self, self.caption, self._path or next(
            iter(self.recent), ""), self.file_filter)
        if path:
            self._choose(path)


class SamplesEntry(QWidget):
    """The samples of one axis: a list, or a range with start, stop and step, as on the GHOST tab.

    ``mode`` chooses between them. A sweep over a full ``turn`` leaves out its last look, which
    is the first one again.
    """

    changed = Signal()

    def __init__(self, name, samples, turn=0.0, parent=None):
        super().__init__(parent)
        self.name, self._turn = name, turn
        self.mode = NoWheelComboBox(self)
        self.mode.addItems(["List", "Range"])
        self.mode.setAccessibleName(f"{name}: list or range")
        self.list = QLineEdit(self)
        self.list.setAccessibleName(f"{name} list")
        self.list.setToolTip("Values separated by commas or spaces.")
        self._range = QWidget(self)
        row = QHBoxLayout(self._range)
        row.setContentsMargins(0, 0, 0, 0)
        self.fields = {}
        for part, before in (("Start", ""), ("Stop", "to"), ("Step", "step")):
            field = QLineEdit(self._range)
            field.setAccessibleName(f"{name} {part.lower()}")
            field.setPlaceholderText(part)
            field.setMinimumWidth(40)
            if before:
                row.addWidget(QLabel(before, self._range))
            row.addWidget(field, 1)
            self.fields[part] = field
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.mode)
        row.addWidget(self.list, 1)
        row.addWidget(self._range, 1)
        self.show_samples(samples)
        self._mode_changed()
        self.mode.currentIndexChanged.connect(self._mode_changed)
        for field in (self.list, *self.fields.values()):
            field.textChanged.connect(self.changed)

    def is_range(self):
        return self.mode.currentIndex() == 1

    def _mode_changed(self, _index=0):
        self.list.setVisible(not self.is_range())
        self._range.setVisible(self.is_range())
        self.changed.emit()

    def set_range(self, start, stop, step):
        for field, value in zip(self.fields.values(), (start, stop, step)):
            field.setText(f"{value:.12g}")
        self.mode.setCurrentIndex(1)

    def set_step(self, step):
        self.fields["Step"].setText(f"{step:.12g}")

    def entered(self):
        """What is entered, also while it cannot be read: list or range, the list, the range."""
        return [self.mode.currentIndex(), self.list.text(), *(field.text() for field in self.fields.values())]

    def enter(self, entered):
        mode, *texts = entered
        for field, text in zip((self.list, *self.fields.values()), texts):
            field.setText(str(text))
        self.mode.setCurrentIndex(1 if mode else 0)

    def show_samples(self, samples):
        """Enter these samples: as a range if they are one, else as a list."""
        samples = tuple(float(value) for value in samples)
        if len(samples) > 3:
            first, step = samples[0], round(samples[1] - samples[0], 12)
            for stop in ((first + self._turn,) if self._turn else ()) + (samples[-1],):
                if self._sweep(first, stop, step) == samples:
                    self.set_range(first, stop, step)
                    return
        self.list.setText(", ".join(f"{value:.12g}" for value in samples))
        self.mode.setCurrentIndex(0)

    def _sweep(self, start, stop, step):
        found = sweep(start, stop, step)
        if self._turn and len(found) > 1 and abs(found[-1] - found[0] - self._turn) < 1e-9:
            found = found[:-1]
        return found

    def samples(self):
        """What is entered, in increasing order; ValueError says what is missing."""
        name, numbers = self.name.lower(), []
        texts = ([field.text().strip() for field in self.fields.values()] if self.is_range()
                 else [text for text in re.split(r"[,;\s]+", self.list.text()) if text])
        if not texts or "" in texts:
            missing = ("start, stop and step" if self.is_range() else "values")
            raise ValueError(f"Enter the {missing} of the {name}.")
        for text in texts:
            try:
                numbers.append(float(text))
            except ValueError:
                raise ValueError(
                    f"The {name} cannot be read: \"{text}\" is not a number."
                    + (" Choose Range to enter start, stop and step." if ":" in text else "")) from None
        if not all(map(math.isfinite, numbers)):
            raise ValueError(f"The {name} must be finite numbers.")
        if not self.is_range():
            return tuple(sorted(set(numbers)))
        try:
            return self._sweep(*numbers)
        except ValueError as exc:
            raise ValueError(f"{self.name}: {exc}") from None


class ResultName(QWidget):
    """The name of a result and the folder that it goes to; together they are its ``path``.

    A name is proposed until another one is typed. Either gets a number once there is a file of
    that name, so that no result takes the place of an earlier one.
    """

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.edit, self.button = QLineEdit(self), QPushButton("Folder\u2026", self)
        self.edit.setAccessibleName("Name of the result")
        self.button.clicked.connect(self._choose_folder)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.edit, 1)
        row.addWidget(self.button)
        self._beside, self._chosen = "", ""     # the folder of the mesh, and one that was chosen
        self._proposed = self._typed = ""       # names without a number
        self.taken = tuple                      # gives the files that runs will still write
        self.edit.textEdited.connect(self._type)
        self.edit.textChanged.connect(self._tell)
        self.edit.textChanged.connect(self.changed)
        self._tell()

    def folder(self):
        return self._chosen or self._beside

    def chosen_folder(self):
        """The folder that was chosen by hand; empty while results go beside the mesh."""
        return self._chosen

    def path(self):
        """The file to write, or an empty text while there is no name."""
        name = self.edit.text().strip().strip('"')
        if not name:
            return ""
        return str(Path(self.folder(), name if name.lower().endswith(".grim") else name + ".grim").expanduser())

    def set_path(self, path):
        """Use this very file, as if its name was typed."""
        path = Path(path)
        self.set_folder(path.parent)
        self._typed = path.name.removesuffix(".grim")
        self.edit.setText(self._typed)

    def follow(self, path):
        """Go on from this result: its folder, and its name if that is not the proposed one."""
        path = Path(path)
        self.set_folder(path.parent)
        self._typed = "" if re.fullmatch(re.escape(self._proposed) + r"(_\d+)?", path.stem) else path.stem
        self.next()

    def set_folder(self, folder):
        self._chosen = "" if str(folder) == self._beside else str(folder)
        self._tell()
        self.changed.emit()

    def propose(self, name, beside):
        """Propose this name, beside the mesh unless another folder was chosen."""
        if (name, str(beside)) == (self._proposed, self._beside):
            return
        self._proposed, self._beside = name, str(beside)
        if not self._typed:
            self.next()
        self._tell()

    def next(self):
        """Go on to a name that no file has, nor any of ``taken``."""
        name = self._typed or self._proposed
        taken, number, free = {str(each).lower() for each in self.taken()}, 1, name
        while free and (str(path := Path(self.folder(), free + ".grim")).lower() in taken or os.path.exists(path)):
            number += 1
            free = f"{name}_{number}"
        self.edit.setText(free)

    def _type(self, text):
        self._typed = text.strip().removesuffix(".grim")
        if not self._typed:                     # what was typed is gone, so propose again
            self.next()
            self.edit.selectAll()

    def _choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose the folder of the results", self.folder())
        if folder:
            self.set_folder(Path(folder))
            self.next()

    def _tell(self, _text=""):
        self.edit.setToolTip(self.path() or "Choose a mesh first, and a name is proposed.")
        self.button.setToolTip(f"Results go to {self.folder()}" if self.folder() else "Where the results go")


class MaterialList(QWidget):
    """One line for each block, ``name: material``: metal, or the file of its coating."""

    changed = Signal()
    chosen = Signal(str)                    # the key of the line whose name was clicked, or ""
    _METAL, _BROWSE = "Metal (PEC)", "Material file\u2026"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setColumnStretch(1, 1)
        self.files = {}                     # {key: file}; a key that is not here is metal
        self._lines, self._names, self._choices = (), {}, {}
        self._folder = ""

    def show_lines(self, lines):
        """List these lines, (key, name, what the name tells on hover, whether it can change).

        A line that was there before keeps its material.
        """
        lines = tuple(lines)
        if lines == self._lines:
            return
        for widget in (*self._names.values(), *self._choices.values()):
            widget.hide()
            self._grid.removeWidget(widget)
            widget.deleteLater()
        self._lines, self._names, self._choices = lines, {}, {}
        for row, (key, name, tip, free) in enumerate(lines):
            label = QToolButton(self)
            label.setAutoRaise(True)
            label.setCheckable(True)
            label.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            label.setMaximumWidth(190)
            label.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
            label.setText(label.fontMetrics().elidedText(
                name, Qt.TextElideMode.ElideMiddle, 140) + ":")
            label.setToolTip(tip or name)
            label.setAccessibleName(f"Show {name}")
            label.clicked.connect(lambda on, key=key: self.select(key if on else None))
            choice = NoWheelComboBox(self)
            choice.setSizeAdjustPolicy(choice.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            choice.setAccessibleName(f"Material of {name}")
            choice.setEnabled(free)
            choice.activated.connect(lambda _index, key=key: self._choose(key))
            self._names[key], self._choices[key] = label, choice
            self._grid.addWidget(label, row, 0)
            self._grid.addWidget(choice, row, 1)
        self._refresh()

    def use(self, files):
        """Take these materials, {key: file or an empty text for metal}."""
        self.files = dict(files)
        self._refresh()
        self.changed.emit()

    def choice(self, key):
        """The list of materials in the line of this key."""
        return self._choices[key]

    def lines(self):
        """{key: (name, material)} as they are shown."""
        return {key: (name, self._choices[key].currentText()) for key, name, _tip, _free in self._lines}

    def select(self, key):
        """Point out one line, or none for None."""
        for each, label in self._names.items():
            label.setChecked(each == key)
        self.chosen.emit("" if key is None else key)

    def is_selected(self, key):
        return key in self._names and self._names[key].isChecked()

    def _refresh(self):
        """Offer the files in use in every line, so a second one needs no search."""
        files = list(dict.fromkeys(file for file in self.files.values() if file))
        colors = self.colors()
        for key, _name, _tip, free in self._lines:
            choice, file = self._choices[key], self.files.get(key, "") if free else ""
            choice.clear()
            choice.addItem(self._METAL, "")
            for each in files:
                choice.addItem(Path(each).name, each)
                choice.setItemData(choice.count() - 1, each, Qt.ItemDataRole.ToolTipRole)
            choice.addItem(self._BROWSE, None)
            choice.setItemData(choice.count() - 1, MATERIAL_TIP, Qt.ItemDataRole.ToolTipRole)
            choice.setCurrentIndex(choice.findData(file or ""))
            choice.setToolTip((file or "Bare metal") + (f"\n\n{MATERIAL_TIP}" if free else ""))
            swatch = QPixmap(12, 12)
            swatch.fill(QColor(colors[key]))
            icon = QIcon(swatch)
            icon.addPixmap(swatch, QIcon.Mode.Disabled)     # the color of the view, not faded
            self._names[key].setIcon(icon)

    def _choose(self, key):
        file = self._choices[key].currentData()
        if file is None:
            name = next(name for each, name, _tip, _free in self._lines if each == key)
            file, _kind = QFileDialog.getOpenFileName(
                self, f"Choose the material of {name}", self._folder,
                "Surface impedance (*.csv);;All files (*)")
            if not file:                    # canceled: the line shows what it had
                self._refresh()
                return
            file = native_path(file)
            self._folder = str(Path(file).parent)
        self.files[key] = file
        self._refresh()
        self.changed.emit()

    def materials(self):
        """{key: file, or None for metal} of the lines."""
        return {key: (self.files.get(key) or None) if free else None
                for key, _name, _tip, free in self._lines}

    def colors(self):
        """The color of each line, here and in the 3-D view: one for each material."""
        materials = self.materials()
        files = list(dict.fromkeys(file for file in materials.values() if file))
        return {key: COLORS[files.index(file) % len(COLORS)] if file else METAL_COLOR
                for key, file in materials.items()}
