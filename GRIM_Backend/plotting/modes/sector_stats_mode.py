"""Azimuth sector statistics drawn as level segments over each sector.

Each dataset/frequency (or frequency band)/elevation cut becomes flat segments, one
per sector, on the same azimuth axis as Azimuth (Rect). Statistics use linear
power (a mean of dB values is not a mean level), including valid zero-power
samples. A direction stored twice, such as 0 and 360, counts once. Every
statistic is kept for Copy Sector Table; logarithmic zero is represented by
negative infinity, separately from missing data (NaN).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from . import common
from GRIM_Backend.datasets.periodic_azimuth import repeated_directions
from GRIM_Backend.datasets.reduction_workspace import rank_in_place, workspace_array
from GRIM_Backend.datasets.statistics_boxes import box_specs, normalize_boxes
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest, check_cancel

STATISTICS = (
    ("mean", "Mean"),
    ("median", "Median"),
    ("max", "Max"),
    ("min", "Min"),
    ("percentile", "Percentile"),
)


STATISTIC_KEYS = ("mean", "median", "max", "min", "percentile")


@dataclass(frozen=True)
class SectorCut:
    """One box on one dataset, polarization and elevation, by native index."""
    name: str
    dataset: Any
    azimuths: np.ndarray
    azimuth_indices: np.ndarray
    elevation_index: int
    frequency_indices: np.ndarray
    polarization_index: int
    bounds: tuple
    sector: common.Sector
    box_name: str


def _linear_power(cut, azimuth_indices):
    # Stored rcs_power is already linear. rcs_to_linear clamps negative real
    # inputs to zero, which would make invalid samples indistinguishable from
    # valid physical zeros here.
    power = np.asarray(cut.dataset.power[np.ix_(
        azimuth_indices, [cut.elevation_index], cut.frequency_indices, [cut.polarization_index])],
        dtype=float).reshape(len(azimuth_indices), len(cut.frequency_indices))
    return power, np.isfinite(power) & (power >= 0.0)


def cut_statistics(cut, percentile: float, interpolate: bool = False, cancel=None) -> dict[str, float]:
    """Exact statistics of one cut; a large population stays in the working folder."""
    width = len(cut.frequency_indices)
    values = workspace_array(len(cut.azimuth_indices) * width, float)
    first_sample = dict(zip(*repeated_directions(cut.azimuths, cut.sector.period)))
    count, rows = 0, max(1, common.REDUCTION_BLOCK_CELLS // width)
    low, high = np.inf, -np.inf  # over every look, including a repeated direction
    for start in range(0, len(cut.azimuth_indices), rows):
        check_cancel(cancel)
        power, valid = _linear_power(cut, cut.azimuth_indices[start:start + rows])
        low, high = np.min(power, where=valid, initial=low), np.max(power, where=valid, initial=high)
        for repeat in range(start, start + len(power)):
            if repeat in first_sample:
                valid[repeat - start] &= ~_linear_power(
                    cut, cut.azimuth_indices[[first_sample[repeat]]])[1][0]
        block = power[valid]
        values[count:count + block.size] = block
        count += block.size
    values = values[:count]
    if not count:
        return dict(dict.fromkeys(STATISTIC_KEYS, np.nan), count=0)
    result = dict(count=count, mean=float(np.mean(values)), max=float(high), min=float(low))
    check_cancel(cancel)
    result["median"] = float(rank_in_place(values, "median"))
    check_cancel(cancel)
    result["percentile"] = float(rank_in_place(values, "percentile", percentile, interpolate=interpolate))
    return result


def prepare(cuts, statistic, percentile, interpolate=False, *, linear=False, max_series=None, cancel=None):
    """``([(cut, statistics)], omitted)``, up to ``max_series`` cuts with a drawable level."""
    prepared, drawn = [], 0
    for position, cut in enumerate(cuts):
        if max_series is not None and drawn >= max_series:
            return prepared, len(cuts) - position
        stats = cut_statistics(cut, percentile, interpolate, cancel)
        prepared.append((cut, stats))
        drawn += bool(np.isfinite(stats[statistic]) and (linear or stats[statistic] > 0.0))
    return prepared, 0


def statistic_tag(statistic: str, percentile: float, interpolate: bool = False) -> str:
    if statistic != "percentile":
        return statistic
    suffix = "" if interpolate else " (nearest rank)"
    return f"P{percentile:g}{suffix}"


def render(self) -> None:
    self.last_plot_mode = "sector_stats"
    self._start_plot_render()
    datasets = self._selected_datasets()
    if not datasets:
        self.status.showMessage("Select a dataset before plotting.")
        return
    reference = self._preflight_plot_datasets(datasets)
    if reference is None:
        return
    if self._button_checked(self.btn_phase):
        self.status.showMessage(
            "Sector statistics summarize magnitude levels. Turn off Phase to plot them."
        )
        return

    controls = getattr(self, "analysis_controls", None)
    boxes = controls.sector_boxes() if controls is not None else []
    use_selected_azimuths = controls.sector_use_selected_azimuths() if controls is not None else False
    az_values = np.asarray(sorted(
        self._selected_values(self.list_az) if use_selected_azimuths else reference.azimuths
    ), dtype=float)
    freq_values = np.asarray(sorted(reference.frequencies), dtype=float)
    elev_values = np.asarray(sorted(self._selected_values(self.list_elev)), dtype=float)
    for values, axis in ((az_values, "azimuths"), (freq_values, "frequencies"),
                         (elev_values, "elevations")):
        if values.size == 0:
            self.status.showMessage(f"Select one or more {axis} to plot.")
            return
    polarization = self._overlay_polarizations()
    if polarization is None:
        return

    statistic = controls.sector_statistic() if controls is not None else "mean"
    percentile = controls.sector_percentile() if controls is not None else 90.0
    interpolate = controls.sector_interpolate() if controls is not None else False
    period = float(common.convert_axis_values(
        [360.0], "azimuth", "deg", self._plot_axis_unit(reference, "azimuth")
    )[0])
    try:
        boxes = normalize_boxes(boxes)
        sectors = []
        for spec in box_specs(boxes):
            start, stop = common.convert_axis_values(
                spec['azimuth_band'], 'azimuth', 'deg', self._plot_axis_unit(reference, 'azimuth'))
            sectors.append(common.parse_sectors(f'{start:.17g}:{stop:.17g}', az_values, period=period)[0])
    except ValueError as exc:
        self.status.showMessage(f"Sector Stats blocked: {exc}.")
        return

    plans, skipped = [], []
    for name, dataset in datasets:
        for pol in ([polarization] if isinstance(polarization, str) else polarization):
            selection = (
                self._overlay_axis_selection(reference, dataset, 'azimuth', az_values)
                if use_selected_azimuths else np.arange(len(dataset.azimuths)),
                self._axis_selection_for_dataset(reference, dataset, 'elevation', elev_values),
                np.arange(len(dataset.frequencies)),
                self._indices_for_values(dataset.polarizations, [pol], tol=0.0),
            )
            if any(indices is None or len(indices) == 0 for indices in selection):
                skipped.append(f'{name} | Pol {pol}')
            else:
                plans.append((name, dataset, selection))
    if not plans:
        self._show_plot_status("No compatible one-to-one coordinates for the selected plot.")
        return
    cuts, cells = [], 0
    for name, dataset, (az_indices, elev_indices, freq_indices, pol_indices) in plans:
        az_indices, freq_indices = np.asarray(az_indices), np.asarray(freq_indices)
        hz = common.convert_axis_values(dataset.frequencies[freq_indices], 'frequency',
                                        common.axis_unit(dataset, 'frequency'), 'Hz')
        azimuths = (common.selected_axis_values(reference, dataset, 'azimuth', az_indices, az_values)
                    if use_selected_azimuths else
                    common.values_for_display(reference, dataset, 'azimuth', dataset.azimuths[az_indices]))
        for box, sector in zip(boxes, sectors):
            lo, hi = box['frequency_band']
            eps = max(abs(lo), abs(hi), 1.) * 1e-12
            offsets = np.flatnonzero((hz >= lo - eps) & (hz <= hi + eps))
            members = np.flatnonzero(sector.contains(azimuths))
            if not len(offsets) or not len(members):
                skipped.append(f"{name} | {box['name']} (no samples inside box)")
                continue
            cuts.extend(SectorCut(name, dataset, azimuths[members], az_indices[members], int(elev_idx),
                                  freq_indices[offsets], int(pol_indices[0]), (lo, hi), sector, box['name'])
                        for elev_idx in elev_indices)
            cells += len(members) * len(offsets) * len(elev_indices)

    linear = self._plot_scale_is_linear()
    request = PlotRequest("sector_stats", reference, tuple(PlotPlan(*plan) for plan in plans),
                          scale=self._plot_scale_mode(),
                          options=dict(statistic=statistic, percentile=percentile, interpolate=interpolate))

    def publish(result):
        _display(self, *result, series_count=len(cuts), box_count=len(sectors), skipped=skipped,
                 datasets=datasets, reference=reference, az_values=az_values, **request.options)

    return self._submit_plot_preparation(
        request, lambda cancel: prepare(cuts, statistic, percentile, interpolate, linear=linear,
                                        max_series=common.MAX_LINE_SERIES, cancel=cancel),
        publish, cells=cells)


def _display(self, prepared, omitted, *, series_count, box_count, skipped, datasets, reference,
             az_values, statistic, percentile, interpolate):
    self._configure_line_budget(series_count)
    if not self._prepare_line_plot_axes("sector_stats", "rectilinear", reference, datasets):
        return
    self.plot_figure.set_layout_engine("constrained")
    self.plot_figure._grim_analysis_constrained_layout = True
    previous_zero_note = getattr(self.plot_ax, "_grim_sector_zero_note", None)
    if previous_zero_note is not None:
        if previous_zero_note in self.plot_ax.texts:
            previous_zero_note.remove()
        self.plot_ax._grim_sector_zero_note = None

    tag = statistic_tag(statistic, percentile, interpolate)
    freq_unit = self._plot_axis_unit(reference, "frequency")
    elev_unit = self._plot_axis_unit(reference, "elevation")
    elev_name = self._plot_axis_name(reference, "elevation")
    unit = self._display_unit(datasets)
    low, high = float(az_values[0]), float(az_values[-1])
    table = []
    row_units = []
    rendered = 0
    zero_levels = 0
    frequency_references = []
    row_box_names = []
    for cut, stats in prepared:
        dataset, sector = cut.dataset, cut.sector
        self._note_repeated_azimuth(cut.name, dataset, cut.azimuth_indices, [cut.elevation_index],
                                    cut.frequency_indices, [cut.polarization_index])
        native_unit = self._display_unit([(cut.name, dataset)])
        pol_value = dataset.polarizations[cut.polarization_index]
        # dBke needs a reference frequency even after reducing frequency.
        # Use the mean of the acquired frequencies and retain it in tables.
        native_frequency = float(np.mean(dataset.frequencies[cut.frequency_indices]))
        frequency = float(self._plot_axis_values(reference, dataset, "frequency", [native_frequency])[0])
        limits = common.convert_axis_values(cut.bounds, "frequency", "Hz", freq_unit)
        frequency_label = f"{np.min(limits):.12g}–{np.max(limits):.12g}"
        elevation = float(self._plot_axis_values(
            reference, dataset, "elevation", [float(dataset.elevations[cut.elevation_index])])[0])
        values = np.asarray([stats[key] for key in STATISTIC_KEYS])
        if not self._plot_scale_is_linear():
            # The shared line-display helper omits zero. Tables must instead
            # distinguish log(0)=-inf from missing statistics, and retain the
            # complete population.
            if np.any(values == 0.0):
                self._note_plot_render("Zero-power statistics are retained as -inf in the sector table.")
            values = dataset.linear_to_default_db(values, frequency_value=native_frequency, eps=0.0)
        shown = {key: float(value) for key, value in zip(STATISTIC_KEYS, values)}
        table.append((
            cut.name, str(pol_value), frequency_label, elevation, sector.label(), stats["count"],
            shown["mean"], shown["median"], shown["min"], shown["max"], shown["percentile"],
        ))
        row_units.append(native_unit)
        row_box_names.append(cut.box_name)
        frequency_references.append(frequency)
        level = shown[statistic]
        zero_levels += bool(np.isneginf(level))
        pieces = sector.display_pieces(low, high) if np.isfinite(level) else ()
        if not pieces:
            continue
        label = (
            f"{cut.box_name} | {cut.name} | Pol {pol_value}, Freq {frequency_label} {freq_unit}, "
            f"{elev_name} {elevation:.12g} {elev_unit}, sector {tag}"
        )
        if native_unit.lower() == "dbke":
            label += f", dBke ref {frequency:.12g} {freq_unit}"
        trace_key = (
            "sector", statistic, percentile,
            interpolate if statistic == "percentile" else None,
            (sector.start, sector.width), cut.box_name,
            tuple(float(v) for v in dataset.azimuths[cut.azimuth_indices]),
            cut.bounds, tuple(float(v) for v in dataset.frequencies[cut.frequency_indices]),
            float(dataset.elevations[cut.elevation_index]), str(pol_value),
        )
        self._plot_bounded_line(
            self.plot_ax, np.asarray([x for first, last in pieces for x in (first, last, np.nan)]),
            np.asarray([y for _piece in pieces for y in (level, level, np.nan)]),
            label=label, dataset=dataset, trace_key=trace_key,
            linewidth=2.5, solid_capstyle="butt",
        )
        rendered += 1

    self.plot_figure._grim_sector_table = {
        "unit": unit,
        "percentile": percentile,
        "interpolate": interpolate,
        "percentile_method": "linear" if interpolate else "inverted_cdf",
        "rows": table,
        "row_units": row_units,
        "frequency_unit": freq_unit,
        "frequency_references": frequency_references,
        "box_names": row_box_names,
    }
    if zero_levels:
        zero_message = (
            f"{zero_levels} zero-power sector level(s) (-inf on the dB scale). "
            "Use Linear to display these levels."
        )
        self._note_plot_render(zero_message)
        # Include the explanation in exported figures as well as the status
        # bar: there is no finite ordinate at which to draw these levels.
        self.plot_ax._grim_sector_zero_note = self.plot_ax.text(
            0.02, 0.02,
            f"{zero_levels} zero-power sector level(s): -inf on the dB scale\n"
            "Retained in the sector table; use Linear to display.",
            transform=self.plot_ax.transAxes, ha="left", va="bottom", fontsize="small",
        )
    if rendered == 0 and zero_levels == 0:
        detail = f" Skipped: {', '.join(skipped)}." if skipped else ""
        self._show_plot_status(f"No finite levels inside the sectors.{detail}")
        return
    if omitted:
        self._note_plot_render(
            f"Displayed {rendered} series; {omitted} further cuts were not drawn. "
            "Narrow frequency/elevation selections to show the rest."
        )

    self.plot_ax.set_xlabel(self._plot_axis_label(reference, "azimuth"))
    self.plot_ax.set_ylabel(self._display_axis_label(datasets, tag=f" {tag}"))
    self._update_legend_visibility()
    self.spin_plot_xmin.blockSignals(True)
    self.spin_plot_xmax.blockSignals(True)
    common.set_spin_value(self.spin_plot_xmin, low)
    common.set_spin_value(self.spin_plot_xmax, high)
    self.spin_plot_xmin.blockSignals(False)
    self.spin_plot_xmax.blockSignals(False)
    self._apply_plot_limits()
    status = f"Sector statistics ({box_count} boxes, {tag}) plot updated."
    if skipped:
        status = f"{status[:-1]} Skipped: {', '.join(skipped)}."
    self._show_plot_status(status, drawn=True)


def table_text(table) -> str:
    """Tab-separated sector table for the clipboard."""
    unit = table["unit"]
    row_units = table.get("row_units", [])
    mixed_units = len(set(row_units)) > 1
    suffix = "" if mixed_units else f" ({unit})"
    percentile_tag = statistic_tag(
        "percentile", table["percentile"], table.get("interpolate", False)
    )
    header = (
        "Dataset", "Pol", f"Frequency band ({table['frequency_unit']})", "Elevation", "Azimuth band", "Samples",
        f"Mean{suffix}", f"Median{suffix}", f"Min{suffix}", f"Max{suffix}",
        f"{percentile_tag}{suffix}",
    )
    if mixed_units:
        header += ("Unit",)
    show_reference = any(str(value).lower() == "dbke" for value in row_units)
    if show_reference:
        header += (f"dBke reference frequency ({table['frequency_unit']})",)
    header += ('Box',)
    lines = ["\t".join(header)]
    for row_index, row in enumerate(table["rows"]):
        cells = [str(value) if not isinstance(value, float) else f"{value:.6g}" for value in row]
        if mixed_units:
            cells.append(row_units[row_index])
        if show_reference:
            cells.append(f"{table['frequency_references'][row_index]:.12g}"
                         if row_units[row_index].lower() == "dbke" else "")
        cells.append(table['box_names'][row_index])
        lines.append("\t".join(cells))
    return "\n".join(lines)
