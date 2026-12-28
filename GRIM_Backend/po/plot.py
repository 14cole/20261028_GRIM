"""The plot of the solved levels in the PO solver tab, for one run or several."""
from __future__ import annotations

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from GRIM_Backend.datasets.periodic_azimuth import numbered_like
from GRIM_Backend.ui.no_wheel import NoWheelComboBox
from GRIM_Backend.ui.palette import APPLICATION_PALETTES, DEFAULT_APPLICATION_PALETTE

# Of the runs, in this order, on a dark and on a light background. Color-blind people can tell
# neighbors apart; the patterns of the lines tell all of them apart.
RUN_COLORS = {True: ("#338ced", "#e76624", "#00a888", "#d28e05", "#9887ef"),
              False: ("#1b64be", "#c2410c", "#007a1a", "#6a4ce2", "#8a5a00")}
_PATTERNS = ("-", "--", "-.", ":", (0, (6, 1.5, 1, 1.5, 1, 1.5)))
_MARKERS = "os^vD"
_LONGEST = 40           # letters of a name in the plot
_DRAG = 4               # pixels that the pointer goes in a drag, and not in a click


class _Angles(MaxNLocator):
    """Steps that divide 90 degrees, or a degree where a zoom shows only a few."""

    def __init__(self):
        super().__init__(nbins=9)

    def tick_values(self, first, last):
        self.set_params(steps=[1, 1.5, 3, 4.5, 9, 10] if abs(last - first) > 12.0 else [1, 2, 5, 10])
        return super().tick_values(first, last)


def shortened(name):
    return name if len(name) <= _LONGEST else f"{name[:_LONGEST // 2]}\u2026{name[1 - _LONGEST // 2:]}"


def _as_written(name):
    """A name for Matplotlib, which takes $ for a formula and leaves out names that start with _."""
    name = shortened(name).replace("$", r"\$")
    return f" {name}" if name.startswith("_") else name


def at_sample(samples, value):
    """The place of this value among the samples, or None."""
    nearest = int(np.argmin(np.abs(np.asarray(samples) - value)))
    return nearest if np.isclose(samples[nearest], value, rtol=1e-6, atol=1e-6) else None


def _in_words(values, unit):
    """A text for each of these values, with as many digits as it takes to tell them apart."""
    for digits in range(6, 13):
        texts = [f"{value:.{digits}g}{unit}" for value in values]
        if len(set(texts)) == len(texts):
            break
    return texts


class ResultPlot(QWidget):
    """The levels of runs along one axis, at one sample of each other axis.

    The wheel zooms, a drag moves what is seen, and a double click shows all of it again.

    ``pointed`` tells the look, (azimuth, elevation), next to the pointer, or None; ``picked`` the
    one that was clicked. ``redrawn`` tells that other curves may be shown.
    """

    pointed = Signal(object)
    picked = Signal(object)
    redrawn = Signal()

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
        self.polarization = NoWheelComboBox(self)
        self.polarization.setAccessibleName("Polarization")
        self.polarization.currentIndexChanged.connect(self._draw)
        self.polarization.activated.connect(lambda _index: setattr(self, "_wanted", self.polarization.currentText()))
        row.addWidget(self.polarization)
        # They are empty when they are first shown, and grow with their texts, which are never cut off.
        for choice in (self.along, *(choice for _label, choice in self.at.values()), self.polarization):
            choice.setSizeAdjustPolicy(choice.SizeAdjustPolicy.AdjustToContents)
            choice.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.readout = QLabel("", self)
        self.readout.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        # A long text is cut off, and does not widen the window.
        self.readout.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        row.addWidget(self.readout, 1)
        layout.addLayout(row)
        self.figure = Figure(figsize=(6, 4), dpi=100, layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumHeight(170)
        self.canvas.mpl_connect("draw_event", self._drawn)
        self.canvas.mpl_connect("resize_event", lambda _event: self._columns != self._fitting() and self._draw())
        self.canvas.mpl_connect("motion_notify_event", self._pointer_moved)
        self.canvas.mpl_connect("axes_leave_event", lambda _event: self._point_out(None))
        self.canvas.mpl_connect("button_press_event", self._pressed)
        self.canvas.mpl_connect("button_release_event", self._released)
        self.canvas.mpl_connect("scroll_event", self._wheel_turned)
        layout.addWidget(self.canvas, 1)
        self._palette = dict(APPLICATION_PALETTES[DEFAULT_APPLICATION_PALETTE])
        self._runs, self._samples, self._cursor, self._note = [], {}, None, ""
        self._read = []                         # the samples of the runs, new ones once a file is read again
        self._picture = None                    # the plot without the line at the pointer
        self._keys, self._columns = [], 0       # of the legend
        self._look = None                       # next to the pointer
        self._wanted = None                     # the polarization that was chosen by hand
        self._part = None                       # what is zoomed to: the axis along, and the limits of both axes
        self._whole = self._reach = self._least = None      # limits: at first, at most, and their least distance
        self._grip = None                       # of the pressed button: its pixel, the limits then, if it is a drag
        # A click takes the look next to the pointer. The first one of a double click does not.
        self._clicked, self._click = None, QTimer(self)
        self._click.setSingleShot(True)
        self._click.timeout.connect(lambda: self.picked.emit(self._clicked))
        self.along.currentIndexChanged.connect(self._along_changed)

    # ---- what is plotted ---------------------------------------------------

    def show_runs(self, runs):
        """Plot these runs: each has a ``name``, a ``slot`` for its color, ``samples`` and ``levels``.

        One that was not plotted before is shown at a cut that it has, whatever was chosen for the others.
        """
        new = [run for run in runs if not any(run.samples is each for each in self._read)]
        self._runs, self._read = list(runs), [run.samples for run in runs]
        self._samples = {
            key: np.unique(np.round(np.concatenate([run.samples[key] for run in self._runs]), 9))
            if self._runs else np.zeros(0) for key, _name, _unit in self._AXES}
        swept = [each for each in self._AXES if len(self._samples[each[0]]) > 1] or [self._AXES[0]]
        self._fill(self.along, [(name, key) for key, name, _unit in swept])
        for widget in (self._along_label, self.along):
            widget.setVisible(len(swept) > 1)
        for key, _name, unit in self._AXES:
            choice = self.at[key][1]
            before, samples = choice.currentData(), self._samples[key]
            self._fill(choice, list(zip(_in_words(samples, unit), samples.tolist())))
            if before is not None and len(samples) and (kept := at_sample(samples, before)) is not None:
                self._choose(choice, kept)      # its text can have other digits now
            if new and at_sample(own := new[-1].samples[key], choice.currentData()) is None:
                nearest = own[np.argmin(np.abs(own - choice.currentData()))]
                self._choose(choice, at_sample(samples, nearest))
        names = list(dict.fromkeys(name for run in self._runs for name in run.levels))
        names = [name for name in ("VV", "HH") if name in names] or names
        both = [(" and ".join(names), tuple(names))] if len(names) == 2 else []
        self._fill(self.polarization, both + [(name, (name,)) for name in names])
        # One run is plotted in both, and several in one, until something else is chosen.
        texts = [self.polarization.itemText(row) for row in range(self.polarization.count())]
        first = 1 if both and len(self._runs) > 1 else 0
        self._choose(self.polarization, texts.index(self._wanted) if self._wanted in texts else first)
        self.polarization.setVisible(len(names) > 1)
        self._along_changed()

    @staticmethod
    def _fill(choice, entries):
        """Offer these (text, data), and keep what was chosen if it is still among them."""
        before = choice.currentText()
        blocked = choice.blockSignals(True)
        choice.clear()
        for text, data in entries:
            choice.addItem(text, data)
        choice.setCurrentIndex(max(0, choice.findText(before)) if entries else -1)
        choice.blockSignals(blocked)

    @staticmethod
    def _choose(choice, index):
        blocked = choice.blockSignals(True)
        choice.setCurrentIndex(index)
        choice.blockSignals(blocked)

    def _along_changed(self, _index=0):
        for key, (label, choice) in self.at.items():
            for widget in (label, choice):
                widget.setVisible(len(self._samples.get(key, ())) > 1 and key != self.along.currentData())
        self._draw()

    def _chosen(self):
        """{axis: the sample that is chosen}, without the axis that is plotted along."""
        return {key: choice.currentData() for key, (_label, choice) in self.at.items()
                if key != self.along.currentData()}

    def curves(self):
        """[(run, polarization, samples, levels)] as plotted, and the names of runs without this cut."""
        along, chosen, found, missing = self.along.currentData(), self._chosen(), [], []
        for run in self._runs:
            index = [slice(None) if key == along else at_sample(run.samples[key], chosen[key])
                     for key, _name, _unit in self._AXES]
            if None in index:
                missing.append(run.name)
                continue
            found += [(run, name, run.samples[along], run.levels[name][tuple(index)])
                      for name in self.polarization.currentData() or () if name in run.levels]
        return found, missing

    def for_plotting(self):
        """What is plotted, for Plotting: the runs, their cut, and which of them it cuts short.

        The cut has the axis that it runs ``along`` and the samples of every axis. Plotting takes
        those of the first run, and draws the others as far as these reach. So the run comes first
        that cuts off the least.
        """
        along, curves = self.along.currentData(), self.curves()[0]
        runs = list({id(run): run for run, *_rest in curves}.values())
        if not runs:
            return [], {}, ""

        def cut_off(first):
            """The runs with samples that this one does not reach."""
            reach, beyond = first.samples[along], []
            for run in runs:
                samples = run.samples[along]
                if along == "azimuths":         # beside 0 to 355, Plotting draws the look at -10 at 350
                    samples = numbered_like(samples, reach)
                count = np.count_nonzero((samples < reach.min() - 1e-6) | (samples > reach.max() + 1e-6))
                beyond += [(run, count)] if count else []
            return beyond

        first = min(runs, key=lambda run: sum(count for _run, count in cut_off(run)))
        runs.sort(key=lambda run: run is not first)
        cut = {"along": along, "samples": {
            "polarizations": list(self.polarization.currentData() or ()), along: first.samples[along],
            **{key: [value] for key, value in self._chosen().items()}}}
        short = [run.name for run, _count in cut_off(first)]
        name, unit = next((name, unit) for key, name, unit in self._AXES if key == along)
        reach = " to ".join(f"{value:.6g}{unit}" for value in dict.fromkeys(
            (first.samples[along].min(), first.samples[along].max())))
        return runs, cut, "" if not short else (
            f"Plotting can't show all of {' and '.join(short)}. It draws only {name.lower()} {reach}, as far as "
            f"{first.name} goes.")

    # ---- drawing -----------------------------------------------------------

    def apply_application_palette(self, palette):
        self._palette = dict(self._palette, **palette)
        self._draw()

    def _draw(self, _index=0):
        palette, text = self._palette, str(self._palette["text"])
        self.figure.clear()
        self._cursor, self._picture, self._note = None, None, ""
        self._keys, self._columns, last = [], 0, None
        self.figure.set_facecolor(palette["panel_bg"])
        self.redrawn.emit()
        curves, missing = self.curves()
        if missing:
            self._note = f"{', '.join(map(shortened, missing))}: not solved at this cut"
        self.readout.setText(self._note)
        self.readout.setToolTip(self._note)
        if not curves:
            if not self._runs:
                self.figure.text(0.5, 0.5, "Check a run in the list to plot it", color=text, ha="center", va="center")
            self.canvas.draw_idle()
            return
        axes = self.figure.add_subplot(111)
        axes.set_facecolor(palette["panel_bg"])
        colors, shown = RUN_COLORS[bool(palette["is_dark"])], list(self.polarization.currentData())
        few = max(len(samples) for _run, _name, samples, _levels in curves) < 8
        looks = lambda number: dict(
            linestyle="none" if few else _PATTERNS[number % len(_PATTERNS)], linewidth=1.8,
            marker=_MARKERS[number % len(_MARKERS)] if few else None, markersize=8,
            fillstyle="full" if number == 0 else "none")
        for run, name, samples, levels in curves:
            # Patterns tell the polarizations apart, or else the runs, which often lie on each other.
            number = shown.index(name) if len(shown) > 1 else run.slot
            values = np.where(np.isfinite(levels), levels, np.nan)
            style = looks(number)
            if len(samples) < 3:                # too few for a line that can be seen
                style["marker"] = _MARKERS[number % len(_MARKERS)]
            line, = axes.plot(samples, values, color=colors[run.slot], **style,
                              alpha=0.75 if len(shown) > 1 and number and not few else 1.0)
            line.set_label(_as_written(run.name) if len(self._runs) > 1 else name)
            if len(self._runs) == 1 or run is not last:
                self._keys.append(line)
            last = run
        if len(self._runs) > 1 and len(shown) > 1:      # one key for each run, and for each pattern
            self._keys += [Line2D([], [], color=text, label=name, **looks(k)) for k, name in enumerate(shown)]
        levels = np.concatenate([each for *_rest, each in curves])
        levels = levels[np.isfinite(levels)]
        if len(levels):
            # Deep nulls stay out of the scale, so that the rest is readable.
            top, low = levels.max(), max(np.percentile(levels, 2), levels.max() - 80.0)
            margin = max(1.0, 0.06 * (top - low))
            axes.set_ylim(low - margin, top + margin)
        key = self.along.currentData()
        samples = self._samples[key]
        if len(samples) > 1 and not few:
            axes.set_xlim(samples[0], samples[-1])
        self._set_zoom(axes, key, curves, samples, levels)
        name, unit = next((name, unit) for each, name, unit in self._AXES if each == key)
        axes.set_xlabel(f"{name} ({unit.strip()})", color=text)
        axes.set_ylabel(f"RCS {shown[0]} (dBsm)" if len(shown) == 1 else "RCS (dBsm)", color=text)
        if key != "frequencies":
            axes.xaxis.set_major_locator(_Angles())
        axes.ticklabel_format(useOffset=False)
        axes.grid(color=palette["grid"], linewidth=0.6, alpha=0.5)
        axes.set_axisbelow(True)
        axes.tick_params(colors=text, length=0)
        for side, spine in axes.spines.items():
            spine.set_color(palette["border"])
            spine.set_visible(side in ("left", "bottom"))
        self._columns = self._fitting()
        if self._columns:
            self.figure.legend(handles=self._keys, loc="outside upper left", ncols=self._columns, fontsize=10,
                               frameon=False, labelcolor=text, handlelength=2.6)
        self._cursor = axes.axvline(samples[0], color=palette["muted"], linewidth=1.0, visible=False, animated=True)
        self.canvas.draw_idle()

    # ---- zoom --------------------------------------------------------------

    def _set_zoom(self, axes, key, curves, samples, levels):
        """How far one can zoom, and the very part that was shown before if a curve still runs through it."""
        self._whole = np.array([axes.get_xlim(), axes.get_ylim()])
        self._reach, across = self._whole.copy(), np.ptp(self._whole, axis=1)
        if len(levels):                         # the deep nulls can be reached
            self._reach[1, 0] = min(self._reach[1, 0], levels.min() - 0.06 * across[1])
        step = np.diff(samples).min() if len(samples) > 1 else np.inf
        self._least = np.minimum(across, [max(2.0 * step, 1e-4 * across[0]), 0.5])
        part, self._part = self._part, None
        if part is None or part[0] != key:
            return
        (left, right), (low, high) = part[1]
        for *_run, own, each in curves:
            at = np.union1d(np.linspace(left, right, 200), own[(own >= left) & (own <= right)])
            seen = np.interp(at, own, np.where(np.isfinite(each), each, np.nan), left=np.nan, right=np.nan)
            if np.any((seen >= low) & (seen <= high)):
                self._reach = np.stack([np.minimum(self._reach[:, 0], part[1][:, 0]),
                                        np.maximum(self._reach[:, 1], part[1][:, 1])], axis=1)
                self._show_part(axes, part[1])
                return

    def _show_part(self, axes, limits):
        """Show what lies within these limits, or the next part to it that has something to show."""
        first, last = self._reach.T
        across = np.minimum(np.ptp(limits, axis=1), last - first)
        low = np.clip(np.asarray(limits)[:, 0], first, last - across)
        limits = np.stack([low, low + across], axis=1)
        # Once all of it is seen again, the next curves get limits of their own.
        all_of_it = np.allclose(np.clip(self._whole, limits[:, :1], limits[:, 1:]), self._whole)
        self._part = None if all_of_it else (self.along.currentData(), limits)
        axes.set_xlim(*limits[0])
        axes.set_ylim(*limits[1])
        self.canvas.draw_idle()

    def _is_over_the_plot(self, event):
        return self._cursor is not None and event.inaxes is self._cursor.axes

    def _wheel_turned(self, event):
        """Zoom in or out around the pointer, by as much as in the 3-D view."""
        # Matplotlib counts a trackpad's scrolling in pixels. Qt's angle is the same for it and a wheel.
        turned = getattr(event.guiEvent, "angleDelta", None)
        steps = event.step if turned is None else turned().y() / 120.0
        if self._is_over_the_plot(event) and steps:
            axes, at = event.inaxes, np.array([[event.xdata], [event.ydata]])
            limits, self._grip = np.array([axes.get_xlim(), axes.get_ylim()]), None
            factor = np.maximum(0.85 ** np.clip(steps, -4.0, 4.0), self._least / np.ptp(limits, axis=1))
            self._show_part(axes, at + factor[:, None] * (limits - at))

    def _pressed(self, event):
        if not self._is_over_the_plot(event) or event.button != 1:
            return
        axes = event.inaxes
        if event.dblclick:
            self._click.stop()
            self._part = None
            axes.set_xlim(*self._whole[0])
            axes.set_ylim(*self._whole[1])
            self.canvas.draw_idle()
        else:
            self._grip = (event.x, event.y), np.array([axes.get_xlim(), axes.get_ylim()]), False

    def _pointer_moved(self, event):
        """Move what is seen while the button is held, or tell the levels next to the pointer."""
        if self._grip is None or self._cursor is None or 1 not in event.buttons:    # let go in another window
            self._grip = None
            self._point_out(event)
            return
        start, limits, drags = self._grip
        moved = np.array([event.x, event.y]) - start
        if drags or np.hypot(*moved) > _DRAG * self.canvas.device_pixel_ratio:
            if not drags:
                self._grip = start, limits, True
                self._point_out(None)
            axes = self._cursor.axes
            self._show_part(axes, limits - (moved / axes.bbox.size * np.ptp(limits, axis=1))[:, None])

    def _released(self, event):
        grip, self._grip = self._grip, None
        if grip is None or event.button != 1:
            return
        self._point_out(event)
        if self._look and not grip[2]:
            self._clicked = self._look
            # A second click can follow where there is a zoom to undo.
            self._click.start(0 if np.allclose(grip[1], self._whole) else QApplication.doubleClickInterval())

    def _fitting(self):
        """The columns of a legend that fits, or 0: the colors are in the list of runs as well."""
        count, renderer, font = len(self._keys), self.canvas.get_renderer(), FontProperties(size=10)
        # Beside a name stand its line and the gaps, 5.4 times the size of the letters.
        wide = max((renderer.get_text_width_height_descent(key.get_label(), font, False)[0]
                    for key in self._keys), default=1.0) + renderer.points_to_pixels(5.4 * 10)
        room = self.canvas.width() * self.canvas.device_pixel_ratio - renderer.points_to_pixels(6)
        columns = min(count, int(room / wide))
        return columns if columns and 22.0 * -(-count // columns) < 0.35 * self.canvas.height() else 0

    def _drawn(self, _event):
        self._picture = self.canvas.copy_from_bbox(self.figure.bbox)
        if self._cursor is not None:
            self._cursor.axes.draw_artist(self._cursor)

    def _point_out(self, event):
        """Tell the levels at the sample next to the pointer."""
        if self._cursor is None:
            return
        shown, self._look = event is not None and event.inaxes is self._cursor.axes and event.xdata is not None, None
        if shown:
            key, chosen = self.along.currentData(), self._chosen()
            curves, _missing = self.curves()
            samples = np.unique(np.concatenate([each[2] for each in curves]))
            at = float(samples[np.argmin(np.abs(samples - event.xdata))])
            unit = next(unit for each, _name, unit in self._AXES if each == key)
            self._cursor.set_xdata([at] * 2)
            both, several, texts = len(self.polarization.currentData()) > 1, len(self._runs) > 1, {}
            for run, name, own, levels in curves:
                place = at_sample(own, at)
                texts.setdefault((shortened(run.name), run.slot), []).append(
                    (f"{name} " if both or not several else "")
                    + ("\u2013" if place is None else f"{levels[place]:.1f}"))
            text = lambda name: f"{at:.6g}{unit}: " + (";  " if both else ", ").join(
                f"{name(*run)}{', '.join(each)}" for run, each in texts.items()) + " dBsm"
            named = text(lambda name, _slot: f"{name} " if several else "")
            self.readout.setToolTip(named)
            if self.readout.fontMetrics().horizontalAdvance(named) > self.readout.width() and several:
                # The names do not fit: the colors of the legend stand for them, in the same order.
                colors = RUN_COLORS[bool(self._palette["is_dark"])]
                named = text(lambda _name, slot: f"<span style='color:{colors[slot]}'>\u25a0</span>&nbsp;")
            self.readout.setText(named)
            azimuth, elevation = (at if each == key else chosen[each] for each in ("azimuths", "elevations"))
            self._look = float(azimuth), float(elevation)
        else:
            self.readout.setText(self._note)
            self.readout.setToolTip(self._note)
        self._cursor.set_visible(shown)
        if self._picture is not None:           # over the finished plot, which takes long to draw again
            self.canvas.restore_region(self._picture)
            self._cursor.axes.draw_artist(self._cursor)
            self.canvas.blit(self.figure.bbox)
        self.pointed.emit(self._look)
