"""Statistical report panels on exact common azimuth samples, without Qt.

Every panel describes one frequency, elevation, and polarization. Overlay
populations use the same directions, count one stored twice as
``periodic_azimuth`` does, and preserve physical zero power separately from
invalid samples.
"""
from __future__ import annotations

import math
import numpy as np

from GRIM_Backend.datasets.periodic_azimuth import (
    azimuth_period, distinct_directions, repeated_directions, tolerance)
from GRIM_Backend.plotting import distribution_analysis as distribution
from GRIM_Backend.plotting.sweep_analysis import reduce_power
from GRIM_Backend.reports import plot_data as cuts
from GRIM_Backend.reports.report import PlotSeries, PlotSpec


STATISTICAL_KINDS = frozenset({"cdf", "exceedance", "sector_stats"})
DISTRIBUTION_KINDS = frozenset({"cdf", "exceedance"})
# A warning tells of uneven steps if a part of the azimuths has this much more of
# the samples than of the angle, and is this much denser than the whole.
UNEVEN_SHARE, UNEVEN_DENSITY = .02, 1.1


def _directions(values, period, tol):
    """Return sorted azimuths within one turn, counting each direction once."""
    turned = np.mod(np.asarray(values, dtype=float), period)
    turned[turned >= period - tol] = 0.
    turned.sort()
    return turned[np.r_[True, np.diff(turned) > tol]] if turned.size else turned


def _shared_directions(values, other, period, tol):
    """Report which directions in ``values`` also occur in ``other``."""
    around = np.concatenate((other - period, other, other + period))
    # Stored axes match within ``tol``; turning them adds rounding error.
    return np.searchsorted(around, values + 2 * tol, side="right") > np.searchsorted(
        around, values - 2 * tol, side="left")


def _azimuth_range_text(degrees):
    """Describe covered azimuths without claiming the gaps between them."""
    ordered = np.sort(np.asarray(degrees, dtype=float))
    steps = np.diff(ordered)
    # A gap is a step far wider than those beside it, so an axis that is only
    # sampled more finely in one region still reads as one range.
    beside = np.maximum(np.r_[0., steps[:-1]], np.r_[steps[1:], 0.])
    gaps = np.flatnonzero(steps > 2 * beside) if steps.size > 1 else ()
    if len(gaps) != 1:
        return f"{ordered[0]:g} to {ordered[-1]:g} deg" + (" with gaps" if len(gaps) else "")
    parts = ordered[:gaps[0] + 1], ordered[gaps[0] + 1:]
    return " and ".join(
        f"{part[0]:g} to {part[-1]:g}" if part.size > 1 else f"{part[0]:g}"
        for part in parts) + " deg"


def azimuth_coverage_warnings(datasets, *, tol=1e-6):
    """Report overlays with directions that the others lack.

    Statistics use only azimuths common to every overlay. Different steps or
    partial sweeps would otherwise shrink the population without any visible sign.
    """
    selected = cuts._coerce_named_grids(datasets)
    available = cuts.get_plot_availability(selected, tol=tol, evaluate_phase=False)
    if not available.azimuths:
        return ()
    period, tol = azimuth_period(selected[0].grid), available.azimuth_tolerance
    used = _directions(available.swept_azimuths, period, tol)
    partial = []
    for item in selected:
        values = _directions(item.grid.azimuths, period, tol)
        lost = int(np.count_nonzero(~_shared_directions(values, used, period, tol)))
        if lost:
            partial.append(f"{lost} of {values.size} from {item.name!r}")
    if not partial:
        return ()
    listed = ", ".join(partial[:3]) + (f" and {len(partial) - 3} more" if len(partial) > 3 else "")
    covered = _azimuth_range_text(
        cuts._convert_angles(available.swept_azimuths, available.azimuth_unit, "deg"))
    return (f"Statistics use only the {used.size} azimuths every dataset shares, {covered}. "
            f"Directions left out: {listed}.",)


def _swept_degrees(available, period):
    """Return the swept azimuths in degrees, each direction with its first number, and their range."""
    azimuths = available.swept_azimuths
    degrees = np.array(cuts._convert_angles(azimuths, available.azimuth_unit, "deg"), dtype=float)
    low, high = degrees[0], degrees[-1]
    # A closing 360 is the direction of 0 and belongs to the sector starting there.
    repeats, firsts = repeated_directions(azimuths, period)
    degrees[repeats] = degrees[firsts]
    return degrees, low, high


def _sectors(degrees, low, high, width):
    """Return the start and stop of each sector and which azimuths it holds."""
    # Radians don't turn back into whole degrees, so edges need a tolerance.
    margin = tolerance(360.)
    edges = np.r_[np.arange(low, high - margin, width), high]
    reach = np.r_[np.full(len(edges) - 2, -margin), margin]
    return [(start, stop, (degrees >= start - margin) & (degrees < stop + more))
            for start, stop, more in zip(edges[:-1], edges[1:], reach)]


def _crowded_part(degrees):
    """Return the shares of the samples and of the angle where samples are crowded, and its ends in degrees.

    A sample stands for the angle halfway to its neighbors. A gap, as after a
    partial sweep, counts as the step beside it. Steps that vary but even out
    within a few samples crowd nothing.
    """
    margin = tolerance(360.)
    turned = np.mod(degrees, 360.)
    turned[turned >= 360. - margin] = 0.
    order = np.argsort(turned, kind="stable")
    order = order[np.r_[True, np.diff(turned[order]) > margin]]
    steps = np.diff(np.r_[turned[order], turned[order[0]] + 360.])
    beside = np.maximum(np.roll(steps, 1), np.roll(steps, -1))
    steps = np.where(steps > 2 * beside, beside, steps)
    angle = steps + np.roll(steps, 1)
    angle /= angle.sum()
    # Going around, the samples run ahead of the angle from the lowest to the highest point.
    ahead = np.cumsum(1. / order.size - angle)
    first = (int(np.argmin(ahead)) + 1) % order.size
    part = np.roll(np.arange(order.size), -first)[:(int(np.argmax(ahead)) - first) % order.size + 1]
    return part.size / order.size, float(angle[part].sum()), degrees[order[part[0]]], degrees[order[part[-1]]]


def uneven_azimuth_warnings(datasets, *, sector_width_deg=None, azimuth_band=None, tol=1e-6):
    """Report azimuths so unevenly spaced that equal sample weights favor a part of them.

    Steps that are finer around the nose, for instance, give the nose more
    weight than its angle. The statistics themselves count samples.
    """
    selected = cuts._coerce_named_grids(datasets)
    available = cuts.get_plot_availability(selected, tol=tol, evaluate_phase=False)
    if azimuth_band is not None:
        azimuths = cuts._rows_in_band(selected, available, azimuth_band)[0]
        degrees = np.array(cuts._convert_angles(azimuths, available.azimuth_unit, "deg"), dtype=float)
    else:
        degrees, low, high = _swept_degrees(available, azimuth_period(selected[0].grid))
    sectors = [(None, None, slice(None))] if sector_width_deg is None else _sectors(
        degrees, low, high, sector_width_deg)
    found = []
    for start, stop, members in sectors:
        part = degrees[members]
        if part.size:
            samples, angle, first, last = _crowded_part(part)
            if samples - angle >= UNEVEN_SHARE and samples >= UNEVEN_DENSITY * angle:
                found.append((samples - angle, start, stop, samples, angle, first, last))
    if not found:
        return ()
    _excess, start, stop, samples, angle, first, last = max(found)
    where = ": " if len(sectors) == 1 else (
        f" in {len(found)} of {len(sectors)} sectors. In the one from {start:.6g} to {stop:.6g} deg, ")
    return (f"The azimuths are unevenly spaced{where}{samples:.0%} of the samples lie between "
            f"{first:.6g} and {last:.6g} deg, which is {angle:.0%} of the covered angle. "
            "Every sample counts the same, so the part with finer steps weighs more.",)


def level_samples(plot, series):
    """Return a distribution curve's finite levels, one entry for each sample.

    The curve keeps each distinct level once, between two tail points. Its
    probability steps say how many samples share that level.
    """
    levels = np.asarray(series.x[1:-1], dtype=float)
    if series.sample_count is None or not levels.size:
        return levels
    percent = np.asarray(series.y, dtype=float)
    share = percent[1:-1] - (percent[2:] if plot.kind == "exceedance" else percent[:-2])
    return np.repeat(levels, np.rint(share * series.sample_count / 100.).astype(int))


def build_statistical_specs(datasets, *, frequencies, elevation, polarization,
                            kind="cdf", sector_width_deg=30., statistic="mean",
                            percentile=90., show_legend=True, tol=1e-6):
    """Build per-frequency distributions or equal-width azimuth sectors.

    CDFs rank displayed levels with equal sample weights. Sector statistics
    reduce linear power before converting to the dataset's displayed dB unit;
    percentile uses nearest rank. Empty sectors remain gaps.
    """
    if kind not in STATISTICAL_KINDS:
        raise ValueError(f"Unsupported statistical plot kind: {kind!r}")
    selected = cuts._coerce_named_grids(datasets)
    available = cuts.get_plot_availability(selected, tol=tol, evaluate_phase=False)
    frequencies = tuple(float(f) for f in frequencies)
    if not frequencies:
        raise ValueError("Select at least one frequency for statistical plots.")
    frequency_rows = available.rows_of_frequencies(frequencies)
    cuts._exact_index(available.elevations, elevation, tol=tol,
                      axis_name="common elevation", dataset_name="selected overlays")
    polarizations = cuts._requested_polarizations(polarization, available.polarizations)
    azimuths = available.swept_azimuths
    if len(azimuths) < 2:
        raise ValueError("Statistical reports require at least two common azimuth samples.")
    period = azimuth_period(selected[0].grid)
    directions = len(distinct_directions(azimuths, period))
    if directions < 2:
        raise ValueError("Statistical reports require at least two distinct common azimuth directions.")
    degrees, low, high = _swept_degrees(available, period)
    covered = _azimuth_range_text(cuts._convert_angles(azimuths, available.azimuth_unit, "deg"))
    if kind == "sector_stats":
        width = float(sector_width_deg)
        if not math.isfinite(width) or not 1 <= width <= 360:
            raise ValueError("Sector width must be between 1 and 360 degrees.")
        if statistic not in {"mean", "median", "max", "percentile"}:
            raise ValueError("Choose mean, median, maximum, or percentile sector statistics.")
        if not math.isfinite(float(percentile)) or not 0 <= percentile <= 100:
            raise ValueError("Sector percentile must be between 0 and 100.")
        config = dict(mode=statistic, percentile=float(percentile), interpolate=False)
        statistic_label = {"mean": "Mean power", "median": "Median power", "max": "Maximum",
                           "percentile": f"P{percentile:g} nearest rank"}[statistic]
    else:
        config = distribution.options(dict(exceedance=kind == "exceedance"))
    prepared = []
    for item, ai, fi in zip(selected, available.azimuth_rows, frequency_rows):
        grid = item.grid
        ai, place = cuts._all_looks(grid, ai[available.azimuth_sweep])
        ei = cuts._exact_index(grid.elevations, elevation, tol=tol,
                              axis_name="elevation", dataset_name=item.name)
        prepared.append((item, ai, degrees[place], ei, fi))
    result = []
    elevation_deg = cuts._convert_angles([elevation], available.elevation_unit, "deg")[0]
    for pol in polarizations:
        for panel, frequency_text in enumerate(available.frequency_texts(frequencies)):
            series, curves = [], []
            has_zero = has_invalid = False
            for item, ai, placed, ei, fi in prepared:
                grid = item.grid
                pi = cuts._exact_index(grid.polarizations, pol, tol=0.,
                                      axis_name="polarization", dataset_name=item.name)
                selection = (ai, np.array([ei]), np.array([fi[panel]]), np.array([pi]))
                if kind in DISTRIBUTION_KINDS:
                    curve = distribution.prepare_curve(item.name, grid, selection,
                        "All selected coordinates", config, scale="dbsm")
                    if curve is None:
                        raise ValueError(f"Dataset {item.name!r} has no valid statistical samples on this cut.")
                    curves.append(curve)
                    has_zero |= curve["population"]["counts"]["zero"] > 0
                    has_invalid |= curve["population"]["counts"]["excluded"] > 0
                else:
                    power = np.asarray(grid.power[np.ix_(*selection)], dtype=float).reshape(-1)
                    once = cuts._power_once(power, grid.azimuths[ai], period)
                    valid = int(np.count_nonzero(np.isfinite(once) & (once >= 0)))
                    if not valid:
                        raise ValueError(f"Dataset {item.name!r} has no valid statistical samples on this cut.")
                    has_invalid |= valid < directions
                    # Neither look of a direction may hide the strongest one.
                    looks = power if statistic == "max" else once
                    x, y = [], []
                    for start, stop, members in _sectors(placed, low, high, width):
                        values = looks[members]
                        if values.size:
                            reduced, _count = reduce_power(values, config)
                            level = float(grid.linear_to_default_db(np.asarray(reduced),
                                frequency_value=float(grid.frequencies[fi[panel]]), eps=0.))
                        else:
                            level = math.nan
                        has_zero |= bool(np.isneginf(level))
                        x.extend((float(start), float(stop), float(stop)))
                        y.extend((level, level, math.nan))
                    series.append(PlotSeries(tuple(x), tuple(y),
                        label=cuts._series_label(item, "magnitude", available)))
            if kind in DISTRIBUTION_KINDS:
                limits = distribution.bounds(curves)
                # A constant distribution still needs a readable level axis;
                # nanodecibel padding also collapses in the UI's spin boxes.
                if limits[1] - limits[0] < 1e-5:
                    center = (limits[0] + limits[1]) / 2
                    limits = (center - 1., center + 1.)
                for item, curve in zip(selected, curves):
                    x, y = distribution.draw_values(curve, limits, exceedance=kind == "exceedance")
                    # A share is a running sum, which can round to slightly more than everything.
                    np.minimum(y, 100., out=y)
                    series.append(PlotSeries(tuple(x), tuple(y),
                        label=cuts._series_label(item, "magnitude", available),
                        draw_style="steps-pre" if kind == "exceedance" else "steps-post",
                        sample_count=int(curve["population"]["counts"]["valid"])))
            title = (f"{frequency_text} GHz | "
                     f"Elevation {cuts._format_value(elevation_deg)} deg | {pol}")
            # The population is not visible on a level axis, so state it.
            note = [f"{directions} common azimuths, {covered}."]
            if has_zero:
                note.append("Zero power retained at −∞ dB." if kind in DISTRIBUTION_KINDS else "Zero-valued sectors: −∞ dB (not drawn).")
            if has_invalid:
                note.append("Invalid samples excluded.")
            distribution_kind = kind in DISTRIBUTION_KINDS
            result.append(PlotSpec(
                plot_id=f"{kind}_{cuts._safe_id(pol)}_{panel:03d}", kind=kind,
                title=title if distribution_kind else f"{title}\n{statistic_label} | {sector_width_deg:g}° sectors",
                x_label=cuts._quantity_axis_label(selected, "magnitude", available) if distribution_kind else "Azimuth (deg)",
                y_label=distribution.y_label(config) if distribution_kind else cuts._quantity_axis_label(selected, "magnitude", available),
                series=tuple(series), x_limits=limits if distribution_kind else (float(low), float(high)),
                y_limits=(0., 100.) if distribution_kind else None,
                show_legend=bool(show_legend), note="\n".join((note[0], " ".join(note[1:]))).strip()))
    return tuple(result)
