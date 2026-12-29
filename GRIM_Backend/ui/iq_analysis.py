"""Compact, native-sample I/Q exploration on the existing plotting canvas."""
from __future__ import annotations

import json
import os
import re
import textwrap
from functools import lru_cache
from itertools import islice
from types import SimpleNamespace
import numpy as np
from matplotlib import colormaps
from matplotlib.collections import LineCollection
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.layout_engine import ConstrainedLayoutEngine
from matplotlib.patches import Circle, PathPatch
from matplotlib.path import Path
from matplotlib.transforms import IdentityTransform
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QGridLayout, QHBoxLayout, QLabel,
    QSizePolicy, QSlider, QWidget,
)

from GRIM_Backend.datasets.metadata import canonical_time_convention
from GRIM_Backend.plotting.engineering_tools import nothing_in_common, nothing_to_show, nothing_usable
from GRIM_Backend.plotting.modes.common import NativeSamples, decimate_line, legend_label
from GRIM_Backend.plotting.iq_tools import (
    compare_iq, compensate_iq, iq_series, prepare_repeat_iq, sample_repeat_iq,
)


class _NumberSpin(QDoubleSpinBox):
    def textFromValue(self, value):
        return f"{value:.10g}"


def own_place(legend, placed):
    """Whether a legend stands where the layout has put it, or put nothing yet, and not where the user dragged it."""
    # A click ends with the place of the legend rounded, a drag with another one.
    return not legend.get_animated() and not (isinstance(legend._loc, tuple) and (
        placed is None or not np.allclose(legend._loc, placed, rtol=0., atol=1e-6)))


class _LegendBesideLayout(ConstrainedLayoutEngine):
    """Keeps the legend of the I/Q plot beside it, where it covers no sample, and the axis label below the offset.

    A plot with equal scales is a narrow box in a wide canvas. A legend that the user dragged stays where it is.
    """

    axes = fit_legend = None
    _placed = _label_pad = fitted_height = None

    def execute(self, figure):
        axes, renderer = self.axes, figure._get_renderer()
        axis, offset = axes.xaxis, axes.xaxis.get_offset_text()
        if self._label_pad is None:
            self._label_pad = axis.labelpad
        axis.get_tightbbox(renderer)     # Sets the offset, such as "1e−6+1.32".
        room = offset.get_window_extent(renderer).height * 72. / figure.dpi if offset.get_text() else 0.
        axis.labelpad = self._label_pad + room
        legend = axes.get_legend()
        shown = legend is not None and legend.get_visible()
        own = shown and own_place(legend, self._placed)
        gap, full, height = .06 * figure.dpi, figure.bbox.width, figure.bbox.height / figure.dpi
        if own and height != self.fitted_height:
            self.fitted_height = height
            legend = self.fit_legend()
        if shown:
            legend.set_in_layout(False)
            box = legend.get_window_extent(renderer)
        room = min(.6, (box.width + 2. * gap) / full) if shown else 0.
        for attempt in range(2):
            self.set(rect=(0., 0., 1. - room, 1.))
            super().execute(figure)
            if not own:
                return
            parts = [ax.get_tightbbox(renderer, for_layout_only=True) for ax in figure.axes]
            parts.append(axis.label.get_window_extent(renderer))
            plot = axes.get_window_extent(renderer)
            bottom = plot.y1 - box.height
            if bottom >= gap:
                break
            # A long one reaches up beside the title, which can be wider than the plot under it.
            bottom = min(gap, figure.bbox.height - gap - box.height)
            title = axes.title.get_window_extent(renderer)
            parts.append(title)
            missing = title.x1 + 2. * gap + box.width - full
            if missing < 1. or attempt:
                break
            room = min(.6, room + 2. * missing / full)     # The plot moves by half of it.
        left = max(0., min(max(part.x1 for part in parts) + gap, full - gap - box.width))
        self._placed = ((left - plot.x0) / plot.width, (bottom - plot.y0) / plot.height)
        legend.set_loc(self._placed)


class _GuideCircle(Circle):
    """A dotted circle that draws only its part in the plot once it is much larger than the plot.

    Matplotlib places every dot of the whole circle. After a strong zoom that takes minutes.
    """

    def draw(self, renderer):
        if not self.get_visible():
            return
        corners = self.axes.bbox.get_points()
        center, right, top = self.get_transform().transform(((0., 0.), (1., 0.), (0., 1.)))
        radii, plot = np.array((right[0] - center[0], top[1] - center[1])), corners.mean(axis=0)
        # The middle and the half diagonal of the plot, in radii of the circle.
        middle, reach = (plot - center) / radii, np.hypot(*((corners[1] - corners[0]) / 2. / radii))
        distance = np.hypot(*middle)
        if not reach < .3:
            super().draw(renderer)
        elif abs(distance - 1.) <= reach:
            outward = middle / distance
            angle = np.linspace(-1.1 * reach, 1.1 * reach, 201)[:, None]
            # Relative to the middle of the plot, because the full coordinates have too few digits.
            points = (outward * (1. - distance - 2. * np.sin(angle / 2.) ** 2)
                      + np.array((-outward[1], outward[0])) * np.sin(angle))
            arc = PathPatch(Path(points * radii + plot))
            arc.update_from(self)
            arc.set_transform(IdentityTransform())
            arc.set_figure(self.get_figure())
            arc.draw(renderer)
        self.stale = False


class IQControls(QWidget):
    """Advanced options and a separately placeable sample row."""
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0); grid.setSpacing(5)
        self.scale_combo = QComboBox()
        for label, value in (("Native field", "native"),
                             ("Common peak = 1", "common_peak"),
                             ("Phase only: radius = 1", "phase_only")):
            self.scale_combo.addItem(label, value)
        self.scale_combo.setToolTip("Native field retains physical amplitude. Common peak uses one denominator for all curves. Phase only removes amplitude differences.")
        self.linked_checkbox = QCheckBox("Linked magnitude / phase")
        self.guides_checkbox = QCheckBox("Phase / radius guides")
        self.guides_checkbox.setChecked(True)
        grid.addWidget(QLabel("I/Q scaling"), 0, 0)
        grid.addWidget(self.scale_combo, 0, 1)
        grid.addWidget(self.linked_checkbox, 0, 2)
        grid.addWidget(self.guides_checkbox, 0, 3)
        self.phase_offset, self.delay_ns = _NumberSpin(), _NumberSpin()
        self.phase_offset.setRange(-1e12, 1e12); self.phase_offset.setDecimals(8)
        self.phase_offset.setSuffix(" deg")
        self.delay_ns.setRange(-1e12, 1e12); self.delay_ns.setDecimals(9)
        self.delay_ns.setSuffix(" ns")
        self.phase_offset.setKeyboardTracking(False); self.delay_ns.setKeyboardTracking(False)
        self.phase_label, self.delay_label = QLabel("Remove phase offset"), QLabel("Remove delay")
        grid.addWidget(self.phase_label, 1, 0); grid.addWidget(self.phase_offset, 1, 1)
        grid.addWidget(self.delay_label, 1, 2); grid.addWidget(self.delay_ns, 1, 3)
        self.delay_ns.setToolTip("Frequency cuts only. Positive delay removes the phase slope for the selected time convention; reference frequency and the exact correction appear in Results.")
        self.cursor_widget = QWidget()
        cursor = QHBoxLayout(self.cursor_widget)
        cursor.setContentsMargins(0, 0, 0, 0); cursor.setSpacing(5)
        self.coordinate_label = QLabel("Sample")
        self.coordinate = _NumberSpin()
        self.coordinate.setDecimals(12); self.coordinate.setRange(-1e100, 1e100)
        self.coordinate.setKeyboardTracking(False); self.coordinate.setMinimumWidth(105)
        self.coordinate.setToolTip("Type a coordinate, then press Enter to snap to the nearest native sample.")
        self.coordinate_slider = QSlider(Qt.Horizontal)
        self.coordinate_slider.setMaximumWidth(150)
        self.coordinate_slider.setToolTip("Move through native sweep coordinates.")
        self.readout = QLabel()
        self.readout.setTextFormat(Qt.PlainText); self.readout.setWordWrap(True)
        self.readout.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        for widget in (self.coordinate_label, self.coordinate, self.coordinate_slider):
            cursor.addWidget(widget)
        cursor.addWidget(self.readout, 1)
        self.scale_combo.currentIndexChanged.connect(lambda *_: self.changed.emit())
        self.linked_checkbox.toggled.connect(lambda *_: self.changed.emit())
        self.phase_offset.editingFinished.connect(self.changed.emit)
        self.delay_ns.editingFinished.connect(self.changed.emit)
        self.configure("iq")

    def configure(self, mode):
        for widget in (self.phase_label, self.phase_offset, self.delay_label, self.delay_ns):
            widget.setVisible(mode == "iq_compensated")
        self.linked_checkbox.setEnabled(mode != "iq_repeat")


def _format(value):
    if np.isnan(value): return "undefined"
    if np.isneginf(value): return "−inf"
    if np.isposinf(value): return "+inf"
    return f"{value:.7g}"


def _scale_label(scaling, unit):
    return unit if scaling == "native" else ("fraction of common peak" if scaling == "common_peak" else "unit amplitude")


LEGEND_LINE = 30     # characters
_BETWEEN = r"[\s_,;/|-]"     # words


def _cut(text, start, most):
    """A text without its middle: whole words from about its first ``start`` characters, then its last words."""
    if len(text) <= most:
        return text
    head = re.match(rf"(.*(?!{_BETWEEN}).){_BETWEEN}", text[:start + 1])
    head = head[1] if head else text[:start]
    first = len(text) - (most - 3 - len(head))
    tail = re.search(rf"{_BETWEEN}((?!{_BETWEEN}).+)", text[first - 1:])
    return f"{head} … {tail[1] if tail else text[first:]}".replace("… …", "…")


def label_parts(label):
    """The parts of a label such as "name | HH | azimuth=0 deg, elevation=0 deg": the dataset, the channel, and each coordinate."""
    name, *rest = label.rsplit(" | ", 2)
    return [name, *rest[:1], *(rest[1].split(", ") if len(rest) == 2 else ())]


@lru_cache(8)
def shared_and_own(labels, most=None):
    """What labels such as "name | HH | azimuth=0 deg, elevation=0 deg" have in common, and what each has of its own.

    Long names that begin or end alike, such as the runs of one day, share that. What is still long loses its middle,
    but only where labels that differ still do. ``most`` characters are kept if that is enough.
    """
    parts = [label_parts(label) for label in labels]
    shared, own = [], list(labels)
    if len({len(part) for part in parts}) == 1:
        same = [len(set(column)) == 1 for column in zip(*parts)]
        if all(same):
            same[0] = False
        shared = [text for text, common in zip(parts[0], same) if common]
        names = [part[0] for part in parts]
        if len(set(names)) > 1 and max(map(len, names)) > LEGEND_LINE:
            # All words but the last one, so that an entry reads "… run 2".
            beginning = "".join(re.findall(rf"(?:(?!{_BETWEEN}).)*{_BETWEEN}+", os.path.commonprefix(names))[:-1])
            beginning = beginning if len(beginning) > 8 else ""
            names = [name[len(beginning):] for name in names]
            ending = re.search(rf"{_BETWEEN}.*|$", os.path.commonprefix([name[::-1] for name in names])[::-1])[0]
            ending = ending if 12 < len(ending) < min(map(len, names)) else ""
            if beginning or ending:
                shared.insert(0, f"{beginning.rstrip()} … {re.sub(f'^{_BETWEEN}+', '', ending)}".strip())
            for part, name in zip(parts, names):
                part[0] = ("… " if beginning else "") + name[:len(name) - len(ending)] + (" …" if ending else "")
        own = [" | ".join(text for text, common in zip(part, same) if not common) or part[0] for part in parts]
    most = most or (LEGEND_LINE * 2 - 4 if len(labels) < 5 else LEGEND_LINE)
    while most < max(map(len, own)):
        for start in sorted(range(1, most - 3), key=lambda start: abs(start - most // 2 + 2)):
            cut = [_cut(text, start, most) for text in own]
            if len(set(cut)) == len(set(own)):
                return shared, cut
        most += LEGEND_LINE // 2
    return shared, own


def legend_head(shared):
    """The lines above the entries of a legend that name what these have in common."""
    lines = [""]
    for text in shared:
        if lines[-1] and len(lines[-1]) + len(text) < LEGEND_LINE - 1:
            lines[-1] += f", {text}"
        else:
            lines[-1] += "," if lines[-1] and not lines[-1].endswith("…") else ""
            lines.append(text)
    return "\n".join(line for text in lines for line in textwrap.wrap(text, LEGEND_LINE))


def _view_limits(field):
    """Limits with room for whole markers at the edge, and for the numbers of an axis with a small range."""
    low = np.array((field.real.min(), field.imag.min()), dtype=float)
    high = np.array((field.real.max(), field.imag.max()), dtype=float)
    middle, half = (low + high) / 2., (high - low) / 2.
    if not half.any():
        half[:] = .05 * (np.abs(middle).max() or 1.)
    half = half + .18 * half.max()
    half = np.maximum(half, (.8 * half[1], .35 * half[0]))
    (left, bottom), (right, top) = middle - half, middle + half
    return tuple(map(float, (left, right, bottom, top)))


def _overview_indices(run, field, budget):
    """Bound a parametric path while keeping both component extrema in order."""
    budget = max(6, int(budget))
    if len(run) <= budget: return run
    edges = np.linspace(0, len(run), max(1, (budget - 2) // 4) + 1, dtype=int)
    selected = [int(run[0]), int(run[-1])]
    for left, right in zip(edges[:-1], edges[1:]):
        bucket = run[left:right]
        if not len(bucket): continue
        for component in (field.real, field.imag):
            selected.extend((int(bucket[np.argmin(component[bucket])]), int(bucket[np.argmax(component[bucket])])))
    # Native run indices increase even when sweep coordinates decrease.
    return np.asarray(sorted(set(selected)), dtype=int)


def _overview_runs(runs, field, budget=20_000):
    """Share one overview budget across gaps, retaining each shown run's ends."""
    if not runs: return []
    total = sum(len(run) for run in runs)
    if total <= budget: return runs
    # At most two endpoints are added for each chosen candidate's native run.
    # This bounds highly fragmented cuts without ever connecting separate runs.
    candidates = _overview_indices(np.concatenate(runs), field, max(6, budget // 3))
    result = []
    for run in runs:
        first, last = np.searchsorted(candidates, [run[0], run[-1]], side="left")
        if last < len(candidates) and candidates[last] == run[-1]: last += 1
        selected = candidates[first:last]
        if len(selected): result.append(np.unique(np.r_[run[0], selected, run[-1]]))
    return result


class _SampleRows:
    """Repeatable lazy export: opening I/Q does not allocate a tuple per sample."""
    def __init__(self, controller): self.controller = controller
    def __len__(self): return sum(len(item["x"]) for item in self.controller.series)
    def __iter__(self): return self.controller._iter_rows()
    def __getitem__(self, index):
        if isinstance(index, slice): return list(islice(iter(self), index.start or 0, index.stop, index.step or 1))
        if index < 0: index += len(self)
        try: return next(islice(iter(self), index, index + 1))
        except StopIteration: raise IndexError(index) from None


class IQController:
    """Own linked cursors and their callbacks; computations remain in iq_tools."""
    headers = ("Series", "Native index", "Coordinate", "Coordinate unit", "I (native)",
               "Q (native)", "Amplitude (native)", "Field unit", "Log level", "Log unit",
               "Phase (deg)", "Phase status", "I (display)", "Q (display)", "Display scaling",
               "Polarization", "Fixed physical coordinates")

    def __init__(self, panel, cut, mode, *, prepared=None):
        self.panel, self.owner = panel, panel.owner
        self.figure, self.canvas, self.table, self.note = panel._panels["phase"]
        self.controls, self.cut, self.mode = panel.iq_controls, cut, mode
        self.scaling = str(self.controls.scale_combo.currentData())
        self.disconnected, self.cid = False, None
        self.series, self.rows, self.result_rows, self.axes = [], [], [], []
        self.sample_tuples = []
        self._cursor_artists, self._linked_cursors, self._guide_artists = [], [], []
        self._notes, self._repeat_cuts = [], None
        self._kwargs = dict(scaling=self.scaling, floor_db=panel.floor.value(),
                            maximum_gap=panel._maximum_gap(), region=panel._region())
        if prepared is None:
            self._prepare()
        else:
            for key, value in prepared.items():
                if key != '_held':
                    setattr(self, key, value)
            if '_held' in prepared:
                self.figure._grim_iq_held = prepared['_held']
        if mode == 'iq_compensated':
            self.controls.delay_ns.setEnabled(self.cut.axis == 'frequency')
        self._build()
        self._connect()

    def _prepare(self):
        self.result_rows = [("Source A", self.cut.label, f"{self.cut.axis} ({self.cut.x_unit})"),
                            ("Display scaling", self.scaling, "Copied I/Q and amplitude retain native units"),
                            ("Phase mask", f"{self.panel.floor.value():g}", "dB below each native cut peak; weak I/Q samples remain visible")]
        if self.mode == "iq":
            signature = (self.cut.axis, self.cut.x_unit, self.cut.level_unit, self.scaling)
            held = getattr(self.figure, "_grim_iq_held", None)
            cuts = list(held[1]) if (getattr(self.panel, "_iq_hold", False) and held and held[0] == signature) else []
            def same_cut(other):
                return (other.label == self.cut.label and np.array_equal(other.x, self.cut.x, equal_nan=True)
                        and np.array_equal(other.field, self.cut.field, equal_nan=True))
            # The slider replaces the cut that it added last. One that was held anyway is not its own.
            by_slider, slider_cut = getattr(self.panel, "_iq_slider_step", False), held[2] if cuts else None
            if by_slider:
                cuts = [other for other in cuts if other is not slider_cut]
                slider_cut = None if not cuts or any(map(same_cut, cuts)) else self.cut
            cuts = [other for other in cuts if not same_cut(other)]
            cuts.append(self.cut)
            if len(cuts) > 16:
                cuts = cuts[-16:]
                self._notes.append("Hold displays the 16 most recently added distinct cuts.")
            self.figure._grim_iq_held = (signature, cuts, slider_cut)
            def selected_peak(source):
                valid = np.isfinite(source.field) & np.isfinite(source.x)
                if self.panel._region() is not None:
                    low, high = sorted(self.panel._region())
                    valid &= (source.x >= low) & (source.x <= high)
                return float(np.max(np.abs(source.field[valid]))) if np.any(valid) else 0.
            peak = max(selected_peak(source) for source in cuts)
            self._cuts = cuts
            self.series = [iq_series(c, common_peak=peak, **self._kwargs) for c in cuts]
            self._labels = [c.label for c in cuts]
            self._primary = self.series[-1]
            self.summary = "Color follows the sweep. Circles start segments; squares end them. Click a point or enter a coordinate."
        elif self.mode in {"iq_compare", "iq_difference"}:
            other = self.panel._cut(reference=True)
            report = compare_iq(self.cut, other, **self._kwargs)
            if nothing := nothing_in_common(self.cut, other, report["left"]["x"], self.panel._region()):
                raise ValueError(nothing)
            self._cuts, self._labels = [self.cut, other], [self.cut.label, other.label]
            self.series = [report["left"], report["right"]] if self.mode == "iq_compare" else [report["difference"]]
            self._primary = self.series[0]
            self.result_rows.extend((("Reference B", other.label, "Shared physical coordinates; no interpolation"),
                                     ("Common samples", str(report["common_count"]), "Native coordinate matches")))
            self._notes.extend(report.get("notes", []))
            self._notes.append("A shared physical phase reference is needed to interpret rotation or a complex difference. Metadata notes do not block the comparison.")
            self.summary = "A is solid; B is dashed. The same color marks the same physical coordinate." if self.mode == "iq_compare" else "Complex A − B: agreement is near the origin. This is a field difference, not subtraction of dB values."
        elif self.mode == "iq_compensated":
            sign = self.panel.phase_sign.currentData()
            declared = canonical_time_convention(self.cut.time_convention)
            if sign == "auto": sign = "-jwt" if declared == "-jwt" else "+jwt"
            report = compensate_iq(self.cut, phase_offset_deg=self.controls.phase_offset.value(),
                                   delay_ns=self.controls.delay_ns.value() if self.cut.axis == "frequency" else 0.,
                                   time_sign=sign, **self._kwargs)
            self.series, self._primary = [report["original"], report["compensated"]], report["original"]
            self._cuts, self._labels = [self.cut], [self.cut.label]
            self.result_rows.extend((("Removed phase offset", f"{report['phase_offset_deg']:.9g}", "deg at reference frequency"),
                                     ("Removed delay", f"{report['delay_ns']:.9g}", "ns; frequency cuts only"),
                                     ("Reference frequency", str(report["reference_frequency"]), self.cut.x_unit if self.cut.axis == "frequency" else "Not applicable"),
                                     ("Time convention", f"exp({sign})", "User selection / declared convention; +jwt default when unspecified")))
            direction = "+" if sign == "+jwt" else "−"
            self._notes.append(f"Correction: z_corrected = z_original × exp(−j phase_offset {direction} j 2π(f−f_ref) delay). Frequency is in Hz and delay in seconds. Original samples are unchanged.")
            self.summary = "Original is solid; corrected is dashed. Removing a stated offset or delay can reveal the remaining structure."
        elif self.mode == "iq_repeat":
            self._repeat_cuts, notes = self.panel._iq_repeat_cuts()
            self._notes.extend(notes)
            self._cuts, self._labels = self._repeat_cuts, [cut.label for cut in self._repeat_cuts]
            self._repeat_prepared = prepare_repeat_iq(self._repeat_cuts, floor_db=self.panel.floor.value())
            self._primary = iq_series(self.cut, **self._kwargs)
            self.summary = "Each point is one selected run at the same physical coordinate. Cross = complex mean; spread describes repeatability."
        else:
            raise ValueError(f"Unknown I/Q view: {self.mode}")
        if self._repeat_cuts is None:
            for item in self.series:
                self._notes.extend(item.get("notes", []))
                self.result_rows.append(("Native I/Q samples", str(np.count_nonzero(item["valid"])), item["label"]))
            if self.scaling == "common_peak":
                self.result_rows.append(("Common amplitude divisor", str(self.series[0]["scale"]), self.series[0]["field_unit"]))
        if self.scaling == "phase_only":
            self.summary = ("Direction of A − B only: unit radius cannot show the size of the mismatch." if self.mode == "iq_difference"
                            else "Phase-only view: each nonzero return has unit radius. Amplitude differences are removed; readouts retain native values.")
        if self.mode in {"iq_compare", "iq_difference"}:
            # A difference of zero has no direction to show with phase only, but the fields were compared.
            difference = self.mode == "iq_difference"
            if not (report["compared_count"] if difference else all(np.any(item["valid"]) for item in self.series)):
                self.summary = nothing_usable(self.cut, other, self.panel._region(),
                                              zeros=difference or self.scaling != "phase_only")
        else:
            self.summary = nothing_to_show(self.cut, self.panel._region(), zeros=self.scaling != "phase_only",
                                           missing="point" if self.mode == "iq_repeat" else "curve") or self.summary
        self._indices = np.flatnonzero(np.isfinite(self._primary["x"]))
        if self.panel._region() is not None:
            lo, hi = sorted(self.panel._region())
            self._indices = self._indices[(self._primary["x"][self._indices] >= lo) & (self._primary["x"][self._indices] <= hi)]
        if not len(self._indices): raise ValueError("The selected cut contains no finite coordinates.")

    def _build(self):
        self.figure.clear()
        linked = self.controls.linked_checkbox.isChecked() and self.mode != "iq_repeat"
        # Keep the equal-scale I/Q axes, its colorbar and its legend centered together.
        # Linked sweep axes need their independent rectangular layout.
        self._layout = layout = _LegendBesideLayout(compress=not linked)
        layout.fit_legend = self._fit_legend
        self.figure.set_layout_engine(layout)
        self.figure._grim_independent_x = linked
        if linked:
            grid = self.figure.add_gridspec(2, 2, width_ratios=(1.35, 1))
            self.iq_axes = self.figure.add_subplot(grid[:, 0])
            magnitude = self.figure.add_subplot(grid[0, 1])
            phase = self.figure.add_subplot(grid[1, 1], sharex=magnitude)
            self.axes = [self.iq_axes, magnitude, phase]
        else:
            self.iq_axes = self.figure.add_subplot(111)
            self.axes = [self.iq_axes]
        self.iq_axes._grim_datasets = tuple(cut.mark for cut in self._cuts if cut.mark)
        for ax in self.axes[1:]:
            ax._grim_legend_from = np.inf     # None, unless ``_add_legend`` is called for it.
        layout.axes = self.iq_axes
        getter = getattr(self.owner, "_effective_colormap", None)
        self.cmap = colormaps.get_cmap(getter() if callable(getter) else "turbo")
        x = np.concatenate([np.asarray(item["x"])[np.isfinite(item["x"])] for item in self.series]) if self.series else self._primary["x"][self._indices]
        lo, hi = float(np.min(x)), float(np.max(x))
        self.norm = Normalize(lo, hi if hi > lo else lo + max(1., abs(lo)) * 1e-9)
        if self.mode != "iq_repeat":
            for index, item in enumerate(self.series):
                self._draw_series(item, index)
            self._finish_iq_axes()
            mappable = ScalarMappable(norm=self.norm, cmap=self.cmap)
            mappable._grim_colormap = True
            colorbar = self.figure.colorbar(mappable, ax=self.iq_axes, pad=.03, fraction=.04, panchor=False)
            colorbar.set_label(f"{self.cut.axis.capitalize()} ({self.cut.x_unit})")
            self.colorbar = colorbar
            if hasattr(self.owner, "plot_colorbars"): self.owner.plot_colorbars.append(colorbar)
            self._update_rows()
        else:
            self.colorbar = None
        self._set_control_range()
        self.select_coordinate(self.controls.coordinate.value())

    def _draw_series(self, item, index):
        ax, field, x = self.iq_axes, item["field"], item["x"]
        style = "solid" if index % 2 == 0 else "dashed"
        marker = "o" if index % 2 == 0 else "^"
        display_runs = _overview_runs(item["runs"], field)
        if display_runs:
            # The drawn curve is a collection. An invisible line along it retains valid
            # bounds for the app's relim/autoscale, takes the clicks, and shows their
            # highlight below the colors.
            path = np.concatenate([np.append(field[run], complex(np.nan, np.nan)) for run in display_runs])
            proxy, = ax.plot(path.real, path.imag, alpha=0, zorder=-9.5, label="_iq_bounds")
            native = np.where(item["valid"], field, complex(np.nan, np.nan))
            proxy._grim_native_samples = NativeSamples.curve(native.real, native.imag)
            proxy._grim_display_reduced = True
            self._register_marker_line(proxy, item, "iq")
        arrows = 0
        display_points, display_coords, start_points, end_points, segments, segment_coords = [], [], [], [], [], []
        if sum(len(run) for run in display_runs) < np.count_nonzero(item["valid"]):
            self._notes.append("The trajectory overview is reduced while preserving component extrema and gaps. Cursor lookup and exported values use all native samples.")
        for number, run in enumerate(display_runs):
            values, coords = field[run], x[run]
            points = np.column_stack((values.real, values.imag))
            display_points.append(points); display_coords.append(coords)
            start_points.append(points[0]); end_points.append(points[-1])
            if len(run) > 1:
                segments.append(np.stack((points[:-1], points[1:]), axis=1))
                segment_coords.append((coords[:-1] + coords[1:]) / 2)
                for j in np.unique(np.linspace(0, len(run) - 2, min(3, len(run) - 1)).astype(int)):
                    if arrows >= 8: break
                    if np.array_equal(points[j], points[j + 1]): continue
                    ax.annotate("", xy=points[j + 1], xytext=points[j],
                                arrowprops={"arrowstyle": "->", "color": "0.55", "lw": 1.1},
                                annotation_clip=True)
                    arrows += 1
        if segments:
            collection = LineCollection(np.concatenate(segments), cmap=self.cmap, norm=self.norm,
                                        linewidths=1.5, linestyles=style)
            collection.set_array(np.concatenate(segment_coords)); collection._grim_colormap = True
            ax.add_collection(collection)
        if display_points:
            points, coords = np.concatenate(display_points), np.concatenate(display_coords)
            ax.scatter(points[:, 0], points[:, 1], c=coords, cmap=self.cmap, norm=self.norm,
                       s=10, marker=marker, alpha=.8, zorder=3)
            starts, ends = np.asarray(start_points), np.asarray(end_points)
            ax.plot(starts[:, 0], starts[:, 1], marker, markersize=6, color="0.55", linestyle="none", label="_segment_start")
            ax.plot(ends[:, 0], ends[:, 1], "s", markersize=6, markerfacecolor="none",
                    markeredgecolor="0.55", linestyle="none", label="_segment_end")
        # Legend describes series without encoding a misleading fixed sweep color.
        label = legend_label(self._series_label(index, item))
        legend, = ax.plot([], [], linestyle=style, marker=marker, color="0.55", label=label)
        legend._grim_legend_text = legend_text = self._legend_text(index)
        self._register_marker_line(legend, item, "legend")
        cursor, = ax.plot([], [], "o", markersize=10, markerfacecolor="none",
                          markeredgecolor="#f4a261", markeredgewidth=2, zorder=10, label="_iq_cursor")
        self._cursor_artists.append(cursor)
        if len(self.axes) == 3:
            top, bottom = self.axes[1:]
            for target, values, validity in ((top, item["db"], item["valid"]),
                                             (bottom, item["phase_deg"], item["phase_valid"])):
                yy = np.where(validity & item["valid"] & np.isfinite(values), values, np.nan)
                # Source-index breaks survive selected sweeps and A/B matching;
                # finite coordinates alone do not establish native adjacency.
                breaks = [int(run[0]) for run in item["runs"] if len(run) and run[0] > 0]
                if target is bottom:
                    breaks.extend((np.flatnonzero(np.abs(np.diff(yy)) > 180) + 1).tolist())
                breaks = sorted(set(breaks))
                xx, yy = np.insert(x, breaks, np.nan), np.insert(yy, breaks, np.nan)
                dx, dy, reduced = decimate_line(xx, yy, max_points=20_000)
                panel_label = f"{label} ({item['level_unit']})" if target is top else label
                line, = target.plot(dx, dy, linestyle=style, linewidth=1.1,
                                    marker="." if len(item["runs"]) > np.count_nonzero(validity) / 2 else None,
                                    markersize=3, label=panel_label, color=f"C{index % 10}")
                line._grim_legend_text = f"{legend_text} ({item['level_unit']})" if target is top else legend_text
                if reduced:
                    line._grim_native_samples = NativeSamples.curve(xx, yy)
                    line._grim_display_reduced = True
                self._register_marker_line(line, item, "magnitude" if target is top else "phase")
            units = {entry["level_unit"] for entry in self.series}
            top.set(ylabel=self.cut.level_unit if len(units) == 1 else "Native log level (units in legend)", title="Native return strength")
            if len(units) > 1: self._add_legend(top)
            bottom.set(xlabel=f"{self.cut.axis.capitalize()} ({self.cut.x_unit})", ylabel="Phase (deg)")
            for target in (top, bottom): target.grid(True, alpha=.2)
            for target in (top, bottom):
                line = target.axvline(x[0], color="#f4a261", alpha=.7, linewidth=.9, label="_iq_linked_cursor")
                self._linked_cursors.append(line)

    def _register_marker_line(self, line, item, component):
        """Retain the existing Markers tool for collection-based trajectories."""
        dataset = next((dataset for name, dataset in getattr(self.panel, "_datasets", [])
                        if item["label"].startswith(name + " |")), None)
        # Registered under this key, a curve, its legend entry and its linked panels highlight together.
        line._grim_trace_key = ("iq", self.mode, item["label"])
        register = getattr(self.owner, "_register_dataset_line", None)
        register_other = getattr(self.owner, "_register_plot_line", None)
        if dataset is not None and callable(register): register(line, dataset)
        elif callable(register_other): register_other(line, ("iq", item["label"]))  # A − B is no dataset
        else: line._grim_dataset_key = ("iq", item["label"])
        line._grim_trace_key = ("iq", self.mode, item["label"], component, self.scaling,
                                json.dumps(item.get("fixed_coordinates", {}), sort_keys=True))

    def _series_label(self, index, item):
        if self.mode == "iq_compare": return ("A: " if index == 0 else "B: ") + item["label"]
        if self.mode == "iq_compensated": return "Original" if index == 0 else "Corrected"
        if self.mode == "iq_difference": return "A − B"
        return item["label"]

    def _legend_text(self, index):
        """Only what tells the entries apart. The head of the legend names what they have in common."""
        if self.mode == "iq_compensated": return "Original" if index == 0 else "Corrected"
        if self.mode == "iq_difference": return "A − B"
        text = shared_and_own(tuple(self._labels))[1][index]
        if self.mode == "iq_compare": text = ("A: " if index == 0 else "B: ") + text
        return "\n".join(textwrap.wrap(text, LEGEND_LINE))

    def _add_legend(self, ax, *, show=True):
        """Show the legend, or keep how it is to look for when the Legend button is switched on."""
        ax._grim_legend_from = 1
        options = ax._grim_legend_options = {"fontsize": "small"}
        if ax is self.iq_axes:
            # The layout moves it beside the plot. Without a place, Matplotlib first looks for the best one in the plot.
            # That takes minutes if the guide circles are much larger than the plot, as for runs that are almost equal.
            options["loc"] = "upper right"
        if ax is self.iq_axes and self.mode in {"iq", "iq_compare", "iq_repeat"}:
            head = legend_head(shared_and_own(tuple(self._labels))[0])
            options.update(title=head, title_fontsize="small", alignment="left")
        self._layout.fitted_height = None
        button = getattr(self.owner, "chk_plot_legend", None)
        if show and (button is None or button.isChecked()):
            self._make_legend(ax)
        elif ax.get_legend() is not None:
            ax.get_legend().remove()

    @staticmethod
    def _make_legend(ax):
        handles, labels = ax.get_legend_handles_labels()
        labels = [getattr(handle, "_grim_legend_text", label) for handle, label in zip(handles, labels)]
        return ax.legend(handles, labels, **ax._grim_legend_options)

    def _fit_legend(self):
        """Make the legend beside the plot as large as the height of the canvas allows."""
        ax = self.iq_axes
        for size, spacing, columns in (("small", .5, 1), ("small", .2, 1), (6.5, .2, 1), (6.5, .2, 2), (6.5, .2, 3)):
            ax._grim_legend_options.update(fontsize=size, title_fontsize=size, labelspacing=spacing, ncols=columns)
            legend = self._make_legend(ax)
            if legend.get_window_extent(self.figure._get_renderer()).height < .95 * self.figure.bbox.height:
                break
        if callable(getattr(self.owner, "_configure_legend", None)):
            self.owner._configure_legend(legend, ax)
            self.owner._sync_dataset_legend(ax)
        return legend

    def _finish_iq_axes(self):
        ax = self.iq_axes
        unit = _scale_label(self.scaling, self._primary["field_unit"])
        ax.set(xlabel=f"I: real field ({unit})", ylabel=f"Q: imaginary field ({unit})",
               title={"iq": "I/Q trajectory", "iq_compare": "I/Q comparison A / B",
                      "iq_difference": "Complex field difference A − B",
                      "iq_compensated": "Original / compensated I/Q", "iq_repeat": "Repeated-measurement I/Q"}[self.mode])
        ax.set_aspect("equal", adjustable="box"); ax.grid(True, alpha=.2)
        if self.mode == "iq_repeat":
            data = np.asarray(self.repeat_report["field"])
        else:
            data = np.concatenate([np.asarray(item["field"])[item["valid"]] for item in self.series])
        finite = data[np.isfinite(data)]
        if len(finite):
            ax._grim_data_limits = left, right, bottom, top = _view_limits(finite)
            ax.margins(0.)     # for Fit
            ax.set_xlim(left, right); ax.set_ylim(bottom, top)
        else:
            if hasattr(ax, "_grim_data_limits"):
                del ax._grim_data_limits
            ax.relim(visible_only=True); ax.autoscale_view()
        self._make_guides()
        self._add_legend(ax, show=self.mode != "iq" or len(self.series) > 1)

    def _make_guides(self):
        """Create display guides without changing any sample calculations."""
        ax = self.iq_axes
        radius = max(abs(v) for v in (*ax.get_xlim(), *ax.get_ylim()))
        text_color = getattr(self.owner, "_current_plot_text", None)
        text_color = text_color() if callable(text_color) else "0.55"
        if not self._guide_artists:
            for fraction in (.5, 1.):
                circle = _GuideCircle((0., 0.), radius * fraction, fill=False,
                                      edgecolor="0.55", alpha=.22, linestyle=":", linewidth=.7)
                ax.add_patch(circle); self._guide_artists.append(circle)
            self._guide_artists.extend((
                ax.axhline(0, color="0.5", alpha=.35, linewidth=.7, label="_phase_guide"),
                ax.axvline(0, color="0.5", alpha=.35, linewidth=.7, label="_phase_guide")))
            # Inside the edge, where the title and the numbers beside the plot stay readable.
            for label, position, dx, dy in (("0°", (radius, 0), -3, 3), ("+90°", (0, radius), 3, -3),
                                            ("±180°", (-radius, 0), 3, 3), ("−90°", (0, -radius), 3, 3)):
                annotation = ax.annotate(label, position, xytext=(dx, dy), textcoords="offset points",
                                         ha="right" if dx < 0 else "left", va="top" if dy < 0 else "baseline",
                                         color=text_color, alpha=.85, fontsize=8)
                annotation.set_label("_iq_guide"); self._guide_artists.append(annotation)
        else:
            for circle, fraction in zip(self._guide_artists[:2], (.5, 1.)):
                circle.set_radius(radius * fraction)
            for annotation, position in zip(self._guide_artists[4:],
                                             ((radius, 0), (0, radius), (-radius, 0), (0, -radius))):
                annotation.xy = position
        self.update_guides()

    def update_guides(self, *_args):
        if self.disconnected:
            return
        for artist in self._guide_artists:
            artist.set_visible(self.controls.guides_checkbox.isChecked())
        self.canvas.draw_idle()

    def _set_control_range(self):
        controls = self.controls
        values = self._primary["x"][self._indices]
        controls.coordinate_label.setText(self.cut.axis.capitalize())
        for widget in (controls.coordinate, controls.coordinate_slider): widget.blockSignals(True)
        try:
            controls.coordinate.setRange(float(values.min()), float(values.max()))
            controls.coordinate.setSuffix(f" {self.cut.x_unit}")
            steps = np.abs(np.diff(values)); steps = steps[steps > 0]
            controls.coordinate.setSingleStep(float(np.median(steps)) if len(steps) else 1.)
            controls.coordinate_slider.setRange(0, len(values) - 1)
        finally:
            for widget in (controls.coordinate, controls.coordinate_slider): widget.blockSignals(False)

    def _connect(self):
        self.cid = self.canvas.mpl_connect("button_press_event", self._click)
        self.controls.coordinate.editingFinished.connect(self._typed_coordinate)
        self.controls.coordinate_slider.valueChanged.connect(self._slider_coordinate)
        self.controls.guides_checkbox.toggled.connect(self.update_guides)

    def disconnect(self):
        if self.disconnected: return
        self.disconnected = True
        if self.cid is not None: self.canvas.mpl_disconnect(self.cid)
        for signal, slot in ((self.controls.coordinate.editingFinished, self._typed_coordinate),
                             (self.controls.coordinate_slider.valueChanged, self._slider_coordinate),
                             (self.controls.guides_checkbox.toggled, self.update_guides)):
            try: signal.disconnect(slot)
            except (RuntimeError, TypeError): pass

    def _typed_coordinate(self):
        if not self.disconnected: self.select_coordinate(self.controls.coordinate.value())

    def _slider_coordinate(self, index):
        if not self.disconnected: self.select_coordinate(self._primary["x"][self._indices[index]])

    def _inactive(self):
        if self.disconnected or self.panel.isHidden() or self.owner.plot_figure is not self.figure: return True
        for name in ("btn_zoom_box", "btn_pan", "btn_markers"):
            button = getattr(self.owner, name, None)
            if button is not None and button.isChecked(): return True
        overlay = getattr(self.owner, "spatial_overlays", None)
        if overlay is not None:
            if getattr(overlay, "drag", None) is not None: return True
            for name in ("draw_button", "measure_button"):
                button = getattr(overlay, name, None)
                if button is not None and button.isChecked(): return True
        return False

    def _click(self, event):
        if self._inactive() or event.button != 1 or event.inaxes not in self.axes: return
        if event.inaxes is not self.iq_axes:
            if event.xdata is not None: self.select_coordinate(event.xdata)
            return
        if self.mode == "iq_repeat": return
        best = None
        for item in self.series:
            valid = np.flatnonzero(item["valid"])
            if not len(valid): continue
            for start in range(0, len(valid), 65_536):
                indices = valid[start:start + 65_536]
                fields = item["field"][indices]
                positions = self.iq_axes.transData.transform(np.column_stack((fields.real, fields.imag)))
                distance = np.sum((positions - np.array([event.x, event.y])) ** 2, axis=1)
                selected = int(np.argmin(distance))
                candidate = (float(distance[selected]), float(item["x"][indices[selected]]))
                if best is None or candidate[0] < best[0]: best = candidate
        if best is not None: self.select_coordinate(best[1])

    def select_coordinate(self, coordinate):
        values = self._primary["x"][self._indices]
        offset = int(np.argmin(np.abs(values - coordinate)))
        self.selected_index = int(self._indices[offset]); coordinate = float(values[offset])
        self.selected_coordinate = coordinate
        for widget in (self.controls.coordinate, self.controls.coordinate_slider): widget.blockSignals(True)
        try:
            self.controls.coordinate.setValue(coordinate); self.controls.coordinate_slider.setValue(offset)
        finally:
            for widget in (self.controls.coordinate, self.controls.coordinate_slider): widget.blockSignals(False)
        if self.mode == "iq_repeat":
            self._draw_repeat(coordinate)
        else:
            readouts, cursor_rows = [], []
            for index, (item, marker) in enumerate(zip(self.series, self._cursor_artists)):
                finite = np.flatnonzero(np.isfinite(item["x"]))
                nearest = int(finite[np.argmin(np.abs(item["x"][finite] - coordinate))])
                # Held cuts can use another sampling grid; don't present nearest as matched.
                tolerance = np.finfo(float).eps * max(abs(coordinate), abs(float(item["x"][nearest])), np.finfo(float).tiny) * 32
                if abs(float(item["x"][nearest]) - coordinate) > tolerance:
                    marker.set_data([], []); readouts.append(f"{self._series_label(index, item)}: no sample at this coordinate")
                    continue
                displayed, field = item["field"][nearest], item["native_field"][nearest]
                marker.set_data([displayed.real], [displayed.imag]) if item["valid"][nearest] else marker.set_data([], [])
                phase = self._phase_status(item, nearest)
                prefix = "" if len(self.series) == 1 else f"{index + 1}: "
                text = f"{prefix}I {_format(field.real)} · Q {_format(field.imag)} · |field| {_format(abs(field))} {item['field_unit']} · {_format(item['db'][nearest])} {item['level_unit']} · phase {phase}"
                readouts.append(text)
                cursor_rows.append(("Selected sample", text, f"{coordinate:.12g} {self.cut.x_unit}; {self._series_label(index, item)}"))
            for line in self._linked_cursors: line.set_xdata([coordinate, coordinate])
            visible = readouts[-2:]
            if len(readouts) > 2: visible.append(f"{len(readouts) - 2} more held cuts in Results.")
            self.controls.readout.setText("\n".join(visible))
            self.controls.readout.setToolTip("\n".join(readouts))
            self.table.populate(self.result_rows + cursor_rows)
        self.note.setText(" ".join(dict.fromkeys(self._notes)))
        self.canvas.draw_idle()

    def _phase_status(self, item, index):
        field = item["native_field"][index]
        if not np.isfinite(field): return "undefined (missing field)"
        if abs(field) == 0: return "undefined (zero return)"
        if not item["phase_valid"][index]: return "weak / masked"
        return _format(item["phase_deg"][index]) + "°"

    def _update_rows(self):
        self.rows, self.sample_tuples = _SampleRows(self), []
        for index, item in enumerate(self.series):
            label = self._series_label(index, item)
            self.sample_tuples.extend(((label + " I", item["x"], item["native_field"].real, item["field_unit"]),
                                       (label + " Q", item["x"], item["native_field"].imag, item["field_unit"])))

    def _iter_rows(self):
        for index, item in enumerate(self.series):
            label = self._series_label(index, item)
            coordinates = json.dumps(item.get("fixed_coordinates", getattr(self.cut, "fixed_coordinates", {})))
            polarization = item.get("polarization", getattr(self.cut, "polarization", ""))
            for i in range(len(item["x"])):
                native, shown = item["native_field"][i], item["field"][i]
                yield (label, int(item["native_indices"][i]), item["x"][i], item["x_unit"],
                                  native.real, native.imag, abs(native), item["field_unit"], item["db"][i], item["level_unit"],
                                  item["phase_deg"][i], self._phase_status(item, i), shown.real, shown.imag, self.scaling,
                                  polarization, coordinates)

    def _draw_repeat(self, coordinate):
        already_drawn = getattr(self, "_repeat_initialized", False)
        previous_limits = (self.iq_axes.get_xlim(), self.iq_axes.get_ylim())
        auto_scale = getattr(self.owner, "btn_auto_scale", None)
        preserve_limits = already_drawn and auto_scale is not None and not auto_scale.isChecked()
        report = sample_repeat_iq(self._repeat_prepared, coordinate, scaling=self.scaling)
        self.repeat_report = report
        ax = self.iq_axes
        getter = getattr(self.owner, "_effective_colormap", None)
        if callable(getter): self.cmap = colormaps.get_cmap(getter())
        fields = np.asarray(report["field"])
        if not already_drawn:
            self._repeat_markers = []
            for cut in self._repeat_cuts:
                # The edge shows the dots whose color is close to the background.
                marker, = ax.plot([], [], "o", markersize=7, label="_run", markeredgecolor="0.5", markeredgewidth=.8)
                self._repeat_markers.append(marker)
            self._repeat_mean, = ax.plot([], [], "+", color="#f4a261", markersize=14,
                                        markeredgewidth=2, label="Complex mean")
        for marker in self._repeat_markers:
            marker.set_data([], []); marker.set_label("_run")
        for index in np.flatnonzero(np.isfinite(fields)):
            marker = self._repeat_markers[int(report["cut_indices"][index])]
            marker.set_data([fields[index].real], [fields[index].imag])
            marker.set_color(self.cmap(index / max(1, len(fields) - 1)))
            marker.set_label(legend_label(report["labels"][index]) if len(fields) <= 8 else "_run")
            marker._grim_legend_text = self._legend_text(int(report["cut_indices"][index]))
        mean = report["display_mean_field"]
        self._repeat_mean.set_data([np.real(mean)], [np.imag(mean)])
        # Hide guides during relim so yesterday's radius cannot enlarge today's
        # cloud. They are reused, then updated to the newly selected samples.
        for artist in self._guide_artists:
            artist.set_visible(False)
        self._finish_iq_axes()
        if preserve_limits:
            ax.set_xlim(previous_limits[0]); ax.set_ylim(previous_limits[1])
        if already_drawn:
            theme = getattr(self.owner, "_apply_plot_theme", None)
            if callable(theme): theme()
            sync = getattr(self.owner, "_sync_plot_limit_spins_from_axes", None)
            if callable(sync): sync(ax)
        self._repeat_initialized = True
        skipped = list(getattr(self.panel, "_iq_repeat_skipped", [])) + list(report.get("skipped", []))
        report["skipped"] = skipped
        native = np.asarray(report["native_field"])
        finite = np.isfinite(native)
        std_i = float(np.std(native.real[finite], ddof=1)) if np.count_nonzero(finite) > 1 else np.nan
        std_q = float(np.std(native.imag[finite], ddof=1)) if np.count_nonzero(finite) > 1 else np.nan
        native_mean = report["mean_field"]
        self.controls.readout.setText(f"{len(fields)} runs · native mean I {_format(np.real(native_mean))}, Q {_format(np.imag(native_mean))} · sample SD I {_format(std_i)}, Q {_format(std_q)} {report['field_unit']} · {len(skipped)} skipped")
        extras = [("Repeated coordinate", f"{report['coordinate']:.12g}", report["x_unit"]),
                  ("Matched runs", str(len(fields)), "Same physical cut and polarization"),
                  ("Native complex mean I / Q", f"{_format(np.real(native_mean))} / {_format(np.imag(native_mean))}", report["field_unit"]),
                  ("Native RMS distance from complex mean", _format(report["rms_distance"]), report["field_unit"]),
                  ("Displayed complex mean I / Q", f"{_format(np.real(mean))} / {_format(np.imag(mean))}", _scale_label(self.scaling, report["field_unit"])),
                  ("Native sample SD I / Q", f"{_format(std_i)} / {_format(std_q)}", report["field_unit"] + "; n−1 denominator, undefined for one run"),
                  ("Skipped runs", str(len(skipped)), "; ".join(str(value) for value in skipped))]
        self.table.populate(self.result_rows + extras)
        self.rows = []
        for i, value in enumerate(native):
            source = self._repeat_cuts[int(report["cut_indices"][i])]
            phase = report["phase_deg"][i]
            status = "valid" if report["phase_valid"][i] else "undefined or weak"
            self.rows.append((report["labels"][i], int(report["indices"][i]), report["coordinate"], report["x_unit"],
                              value.real, value.imag, abs(value), report["field_unit"], report["db"][i], source.level_unit,
                              phase, status, fields[i].real, fields[i].imag, self.scaling,
                              getattr(source, "polarization", ""), json.dumps(getattr(source, "fixed_coordinates", {}))))
        self.sample_tuples = [("Repeated I", np.arange(len(native)), native.real, report["field_unit"]),
                              ("Repeated Q", np.arange(len(native)), native.imag, report["field_unit"])]
        self._notes = list(dict.fromkeys(self._notes + report.get("notes", [])))


def render_iq(panel, cut, mode, *, prepared=None):
    """Render an I/Q view and return its disposable interaction controller."""
    return IQController(panel, cut, mode, prepared=prepared)


def prepare_iq(cut, mode, *, settings, reference=None, repeats=None, held=None, hold=False, slider_step=False):
    """Prepare numerical I/Q series using captured values, without Qt/Matplotlib access."""
    def value(item):
        return SimpleNamespace(value=lambda: item, currentData=lambda: item)
    controls = SimpleNamespace(phase_offset=value(settings['phase_offset']),
                               delay_ns=value(settings['delay_ns']))
    panel = SimpleNamespace(floor=value(settings['floor_db']), phase_sign=value(settings['time_sign']),
                            _region=lambda: settings['region'], _iq_hold=hold, _iq_slider_step=slider_step,
                            _cut=lambda **kwargs: reference,
                            _iq_repeat_cuts=lambda: repeats or ([cut], []))
    state = IQController.__new__(IQController)
    state.panel, state.controls, state.cut, state.mode = panel, controls, cut, mode
    state.figure = SimpleNamespace(_grim_iq_held=held)
    state.scaling = settings['scaling']
    state.series, state.result_rows, state._notes, state._repeat_cuts = [], [], [], None
    state._kwargs = dict(scaling=state.scaling, floor_db=settings['floor_db'],
                         maximum_gap=settings['maximum_gap'], region=settings['region'])
    state._prepare()
    result = {key: getattr(state, key) for key in
              ('series', 'result_rows', '_notes', '_repeat_cuts', '_kwargs', '_primary', 'summary', '_indices', '_labels',
               '_cuts')}
    if hasattr(state, '_repeat_prepared'):
        result['_repeat_prepared'] = state._repeat_prepared
    if hasattr(state.figure, '_grim_iq_held'):
        result['_held'] = state.figure._grim_iq_held
    return result
