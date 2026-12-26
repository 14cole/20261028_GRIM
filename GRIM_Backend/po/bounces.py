"""How many bounces the PO solver follows, and the rays of one look, shown from bounce to bounce."""
from __future__ import annotations

import math
import threading

import numpy as np
from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QFormLayout, QHBoxLayout, QLabel, QSizePolicy, QToolButton, QVBoxLayout, QWidget,
)

from GRIM_Backend.integrations.ghost import load_ghost_module
from GRIM_Backend.po.surveys import Survey
from GRIM_Backend.ui.no_wheel import NoWheelComboBox, NoWheelDoubleSpinBox

# Numbers of bounces to choose from. Any other one, from a file, joins them.
_NUMBERS = (*range(1, 11), 12, 15, 20, 30, 50)
# Colors of the rays after the first bounce, the second and so on; the last one is that of all
# later ones. One hue, in even steps away from the background of the dark themes, or the light.
_DARK, _LIGHT = ("#a34a12", "#f07b22", "#ffb67a", "#ffeedd"), ("#cc5a0e", "#8f3b08", "#5c2403", "#2b0f00")
_GRAY = "#8a8f98"       # of the way to the body, and of what a chosen number leaves out
_DRAWN = 60             # rays at most, so that single ones can be followed
_OUTSIDE = 0.12         # how long they are drawn before and after the body, per size of the body


def _percent(share):
    if 0.0 < share < 0.001 or 0.99 < share < 1.0:
        return "under 0.1%" if share < 0.5 else "over 99%"
    return "all" if share == 1.0 else f"{100.0 * share:.2g}%"


def _times(count):
    return {1: "once", 2: "twice"}.get(count, f"{count} times")


class BounceChoice(QWidget):
    """The part "Advanced" of the entries, folded away until its ``button`` is pressed.

    The button is no part of it, so it can stand in another place.
    """

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        self.button = QToolButton(self)
        self.button.setAutoRaise(True)
        self.button.setCheckable(True)
        self.button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.button.toggled.connect(self._tell)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.number = NoWheelComboBox(self)
        self.number.addItem("Automatic", None)
        for count in _NUMBERS:
            self.number.addItem(str(count), count)
        self.number.currentIndexChanged.connect(self._tell)
        self.number.currentIndexChanged.connect(self.changed)
        form.addRow("Bounces:", self.number)
        about = QLabel(
            "Automatic follows every ray until it leaves the body. A number leaves out what goes on "
            "after that many. Show bounces, below the shape, shows the rays.", self)
        about.setObjectName("featureHint")
        about.setWordWrap(True)
        form.addRow(about)
        column.addLayout(form)
        self._tell()

    def bounces(self):
        """The number chosen; None for automatic."""
        return self.number.currentData()

    def set_bounces(self, count):
        at = 0 if count is None else self.number.findData(count)
        if at < 0:
            at = next((row for row in range(1, self.number.count())
                       if self.number.itemData(row) > count), self.number.count())
            self.number.insertItem(at, str(count), count)
        self.number.setCurrentIndex(at)

    def _tell(self, *_changed):
        shown, count = self.button.isChecked(), self.bounces()
        self.setVisible(shown)
        self.button.setArrowType(Qt.ArrowType.DownArrow if shown else Qt.ArrowType.RightArrow)
        self.button.setText("Advanced" + (
            "" if shown or count is None else f": {count} bounce{'s' if count > 1 else ''}"))


class RaySurvey(Survey):
    """Follows the rays of one look on a mesh, always the look that was asked for last."""

    _turn = threading.Lock()
    look = paths = None                     # (azimuth, elevation) that ``paths`` are of
    _view = None

    def __init__(self, look, *files):
        self._wanted = look
        super().__init__(*files)

    def _read(self, mesh, flip):
        self._view = load_ghost_module("ghost_backend.assembly.ray_view").RayView(
            load_ghost_module("ghost_backend.geometry.surface").read_surface_mesh(mesh),
            flip_normals=bool(flip), cancel_check=self._stop.is_set)
        self._follow()

    def _follow(self):
        while self.look != self._wanted:
            look = self._wanted
            self.paths, self.look = self._view.paths(*look, cancel_check=self._stop.is_set), look

    def ask(self, look):
        """Follow the rays of this look, unless that is done. Returns whether it is."""
        self._wanted = look
        if self.look != look and not self.running() and not self.problem:
            self._start(self._follow)
        return self.look == look


class BounceRow(QWidget):
    """The row under the shape that shows the rays of one look."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        column, row = QVBoxLayout(self), QHBoxLayout()
        column.setContentsMargins(4, 0, 4, 4)
        self.wanted = QCheckBox("Show bounces", self)
        self.wanted.setToolTip("Follow the rays of one look over the body, from bounce to bounce.\n"
                               "A click in the plot of a result takes the look from there.")
        row.addWidget(self.wanted)
        self._more = []                     # what is there only while the rays are shown

        def add(text, widget):
            label = QLabel(text, self)
            row.addWidget(label)
            row.addWidget(widget)
            self._more += [label, widget]

        self.azimuth, self.elevation = NoWheelDoubleSpinBox(self), NoWheelDoubleSpinBox(self)
        for entry, value, limit, name in ((self.azimuth, 45.0, 360.0, "azimuth"),
                                          (self.elevation, 20.0, 90.0, "elevation")):
            entry.setRange(-limit, limit)
            entry.setDecimals(1)
            entry.setSingleStep(5.0)
            entry.setSuffix("\u00b0")
            entry.setValue(value)
            entry.valueChanged.connect(self.changed)
            add(f"From {name}" if entry is self.azimuth else name, entry)
        self.least = NoWheelComboBox(self)
        self.least.setToolTip("Only rays that bounce at least this often are drawn.\n"
                              "In parentheses: how many of those that hit the body do.")
        self.least.setSizeAdjustPolicy(NoWheelComboBox.SizeAdjustPolicy.AdjustToContents)
        self.least.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)    # its texts are whole
        self.least.currentIndexChanged.connect(self._choose)
        add("Rays with", self.least)
        row.addStretch(1)
        column.addLayout(row)
        self.said = QLabel(self)
        self.said.setObjectName("featureHint")
        self.said.setWordWrap(True)
        self.said.setTextFormat(Qt.TextFormat.RichText)
        self._more.append(self.said)
        column.addWidget(self.said)
        self._chosen = 2                    # as long as the look has rays that bounce so often
        self.wanted.toggled.connect(self._show)
        self._show(False)

    def _show(self, shown):
        for widget in self._more:
            widget.setVisible(shown)
        self.changed.emit()

    def _choose(self, _row):
        self._chosen = self.least.currentData()
        self.changed.emit()

    def look(self):
        return self.azimuth.value(), self.elevation.value()

    def set_look(self, look):
        """Enter this very look: with all its decimals, and less than a turn away from 0."""
        azimuth, elevation = look
        if abs(azimuth) > self.azimuth.maximum():
            azimuth = math.fmod(azimuth, 360.0)
        with QSignalBlocker(self.azimuth), QSignalBlocker(self.elevation):
            for entry, angle in ((self.azimuth, azimuth), (self.elevation, elevation)):
                entry.setDecimals(next((count for count in range(1, 6) if abs(round(angle, count) - angle) < 1e-7), 6))
                entry.setValue(angle)
        self.changed.emit()

    def tell(self, paths, followed, dark):
        """Say how often the rays bounce. ``followed`` is the number chosen for the run, or None."""
        most = int(paths.bounces.max(initial=0))
        with QSignalBlocker(self.least):
            self.least.clear()
            for count in range(1, most + 1):
                self.least.addItem(f"{count} or more bounce{'s' if count > 1 else ''} "
                                   f"({_percent(paths.share(count))})", count)
            self.least.setCurrentIndex(min(self._chosen, most) - 1)
        if not most:
            self.said.setText("No ray hits the body.")
            return
        said = "Every ray that hits the body bounces once and leaves." if most == 1 else (
            f"Of the rays that hit the body, {_percent(paths.share(2))} bounce more than once, "
            f"at most {_times(most)}.")
        if followed is not None and followed < most:
            said += (f" After {followed} bounce{'s' if followed > 1 else ''}, as chosen under Advanced, "
                     f"{_percent(paths.share(followed + 1))} go on and are left out.")
        colors = _DARK if dark else _LIGHT
        names = ["to the body", "after bounce 1", *map(str, range(2, min(most, followed or most) + 1))]
        if len(names) > len(colors) + 1:
            names = [*names[:len(colors)], f"{names[len(colors)]} and later"]
        keys = [f"<span style='color:{color}'>\u25a0</span> {name}" for name, color in zip(names, (_GRAY, *colors))]
        if followed is not None and followed < most:
            keys.append(f"<span style='color:{_GRAY}'>- - -</span> left out")
        self.said.setText(said + "<br>" + "&nbsp;&nbsp; ".join(keys))

    def lines(self, paths, followed, dark):
        """(name, lines, look) of the rays to draw, in the units of the mesh."""
        some = np.flatnonzero(paths.bounces >= (self.least.currentData() or 1))
        some = np.sort(np.random.default_rng(0).permutation(some)[:_DRAWN])
        if not len(some):
            return []
        outside = _OUTSIDE * np.nanmax(np.ptp(paths.points[:, 0], axis=0))
        points, count, leaving = paths.points[some], paths.bounces[some], paths.leaving[some]
        # From each bounce to the next one, and from the last one away, unless the ray ends there.
        ray, step = np.nonzero(np.arange(points.shape[1] - 1) < count[:, None] - 1)
        goes = np.flatnonzero(np.any(leaving, axis=1))
        last = points[goes, count[goes] - 1]
        legs = np.concatenate([np.stack([points[ray, step], points[ray, step + 1]], axis=1),
                               np.stack([last, last + outside * leaving[goes]], axis=1)])
        after = np.concatenate([step + 1, count[goes]])
        # A chosen number leaves out the rest of a ray that goes on to bounce.
        out = np.zeros(len(legs), bool) if followed is None else (
            (after >= followed) & (count[np.concatenate([ray, goes])] > followed))
        found = [("to the body", np.stack([points[:, 0] + 2.0 * outside * paths.toward, points[:, 0]], axis=1),
                  dict(color=_GRAY)),
                 ("left out", legs[out], dict(color=_GRAY, linestyle="--"))]
        colors = _DARK if dark else _LIGHT
        for number, color in enumerate(colors, 1):
            these = after >= number if number == len(colors) else after == number
            found.append((f"after bounce {number}", legs[these & ~out], dict(color=color)))
        return [each for each in found if len(each[1])]
