"""Shared, Qt-free sweep statistics for interactive plots and Python replay."""
from __future__ import annotations

import warnings
import numpy as np

from GRIM_Backend.datasets.periodic_azimuth import azimuth_period, count_once, distinct_directions, tolerance
from GRIM_Backend.datasets.reduction_workspace import (
    _vectorized_nan_rank, nan_free_median, nearest_rank, percentile_reducer,
)

from GRIM_Backend.isar.support import GAP_FACTOR

from .modes import common


def options(values=None):
    values = dict(values or {})
    mode = str(values.get("mode", "median"))
    if mode not in {"individual", "mean", "median", "percentile", "max"}:
        raise ValueError(f"Unknown sweep aggregation {mode!r}")
    percentile = float(values.get("percentile", 90.))
    if not np.isfinite(percentile) or not 0 <= percentile <= 100:
        raise ValueError("Sweep percentile must be between 0 and 100")
    return {"mode": mode, "percentile": percentile,
            "interpolate": bool(values.get("interpolate", False))}


def owner_options(owner):
    getter = getattr(getattr(owner, "analysis_controls", None), "sweep_aggregation", None)
    return options(getter() if callable(getter) else None)


def statistic_name(config, *, phase=False):
    mode, percentile = config["mode"], config["percentile"]
    if phase:
        return {"individual": "Individual phase", "mean": "Circular mean phase",
                "median": "P50 circular phase", "percentile": f"Phase of P{percentile:g} nearest-rank power sample",
                "max": "Phase of strongest return"}[mode]
    method = "interpolated" if config.get("interpolate", False) else "nearest rank"
    return {"individual": "Individual cut", "mean": "Mean linear power", "median": "P50",
            "percentile": f"P{percentile:g} linear power ({method})", "max": "Worst case (maximum power)"}[mode]


def short_statistic(config, *, phase=False):
    mode, percentile = config["mode"], config["percentile"]
    if phase:
        return {"individual": "Phase", "mean": "Circular mean", "median": "P50",
                "percentile": f"Phase@P{percentile:g} power", "max": "Phase@max power"}[mode]
    method = "" if config.get("interpolate", False) else " nearest rank"
    return {"individual": "Cut", "mean": "Mean power", "median": "P50",
            "percentile": f"P{percentile:g}{method}", "max": "Max"}[mode]


def axis_tag(config, *, phase=False):
    return "" if config["mode"] == "individual" else " " + short_statistic(config, phase=phase)


def sector_text(reference, azimuths):
    """The selected ``azimuths``, in the reference's unit, from one end to the other."""
    unit = common.axis_unit(reference, "azimuth")
    values, period = np.sort(np.asarray(azimuths, dtype=float)), azimuth_period(reference)
    start, stop = values[0], values[-1]
    # A file from 0 to 360 stores one direction twice.
    values = values[distinct_directions(values, period)]
    if len(values) == 1:
        stop = start
    else:
        gaps, closing = np.diff(values), period - (values[-1] - values[0])
        # A sector through the seam, such as 350 to 10, has its gap inside the axis.
        if 0. < closing < gaps.max() - tolerance(period):
            start, stop = values[gaps.argmax() + 1], values[gaps.argmax()]
        elif closing > max(gaps.max(), GAP_FACTOR * np.median(gaps)):
            stop = values[-1]  # 0 to 10 and the stored 360 is no full circle.
    ends = f"{start:.6g}" if start == stop else f"{start:.6g} to {stop:.6g}"
    return f"Az {ends} {unit}"


def name_sectors(curves, labels):
    """Legend texts, with the azimuth sector of each statistic if held curves differ in it."""
    sectors = [getattr(curve, "_grim_sector", None) for curve in curves]
    if len(set(sectors) - {None}) < 2:
        return labels
    named = []
    for label, sector in zip(labels, sectors):
        if sector is not None:
            cut, separator, statistic = label.rpartition(", ")
            label = f"{cut}{separator}{sector}, {statistic}"
        named.append(label)
    return named


def reduce_power(power, config):
    """Reduce finite nonnegative linear powers along axis 0, retaining zeros.

    Percentiles either interpolate powers or select the nearest-rank sample.
    Median always averages the middle two powers for an even population.
    """
    power = np.asarray(power, dtype=float)
    valid = np.isfinite(power) & (power >= 0.)
    clean = np.where(valid, power, np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        mode = config["mode"]
        if mode == "mean":
            value = np.nanmean(clean, axis=0)
        elif mode == "max":
            value = np.nanmax(clean, axis=0)
        elif mode == "median":
            value = _vectorized_nan_rank(clean, (0,), nan_free_median, ())[0]
        else:
            reducer = percentile_reducer(config.get("interpolate", False))
            value = _vectorized_nan_rank(clean, (0,), reducer, (config["percentile"],))[0]
    return value, np.sum(valid, axis=0)


def reduce_phase(field, config):
    """Circular reductions, or phase of a named power-ranked observation.

    Phase has no scalar worst-case or ordered percentile. For max/percentile
    we explicitly select the strongest/nearest-rank power observation and
    show its phase. The interpolation option only affects magnitude percentiles.
    """
    field = np.asarray(field)
    power = np.abs(field) ** 2
    valid = np.isfinite(field) & (power > 0.)
    angles = np.where(valid, np.degrees(np.angle(field)), np.nan)
    count = np.sum(valid, axis=0)
    mode = config["mode"]
    if mode == "median":
        result = common.circular_median_degrees(angles, axis=0)
    elif mode == "mean":
        phasors = np.where(valid, np.exp(1j * np.deg2rad(angles)), 0.)
        total = np.sum(phasors, axis=0)
        result = np.where(np.abs(total) > 1.e-12 * np.maximum(count, 1), np.degrees(np.angle(total)), np.nan)
    else:
        order = np.argsort(np.where(valid, power, np.inf), axis=0, kind="stable")
        q = 100. if mode == "max" else config["percentile"]
        rank = np.minimum(nearest_rank(q, count), len(field) - 1)
        chosen = np.take_along_axis(order, rank[None, :], axis=0)[0]
        result = np.take_along_axis(angles, chosen[None, :], axis=0)[0]
        result = np.where(count > 0, result, np.nan)
    return result, count


def display_values(dataset, values, *, phase, scale, frequency, preserve_zeros=False):
    values = np.asarray(values, dtype=float)
    if phase:
        if str((dataset.units or {}).get("phase_wrap", "-180_180")) == "0_360":
            return np.mod(values, 360.)
        return np.mod(values + 180., 360.) - 180.
    if scale == "linear":
        return values
    return dataset.linear_to_default_db(np.where((values > 0.) | (preserve_zeros & (values == 0.)), values, np.nan), frequency_value=frequency, eps=0.)


def iter_series(name, dataset, reference, selection, *, sweep_axis, config=None, phase=False, scale="dbsm", preserve_zeros=False, azimuths=None, cancel=None):
    """Yield x, y, informative label and semantic identity for each cut.

    ``azimuths`` holds the values selected on the reference; labels use its numbers.
    """
    config = options(config)
    az_idx, el_idx, fr_idx, pol_idx = selection
    pol_idx = int(np.asarray(pol_idx).ravel()[0])
    fixed_axis = "elevation" if sweep_axis == "frequency" else "frequency"
    sweep_idx = fr_idx if sweep_axis == "frequency" else el_idx
    fixed_indices = el_idx if sweep_axis == "frequency" else fr_idx
    native_sweep = np.asarray(getattr(dataset, "frequencies" if sweep_axis == "frequency" else "elevations"))[sweep_idx]
    x = common.values_for_display(reference, dataset, sweep_axis, native_sweep)
    az_native = np.asarray(dataset.azimuths)[az_idx]
    az_display = common.selected_axis_values(reference, dataset, "azimuth", az_idx, azimuths)
    az_name, az_unit = common.angular_axis_name(reference, "azimuth"), common.axis_unit(reference, "azimuth")
    individual = config["mode"] == "individual"
    period = azimuth_period(dataset)
    directions = len(distinct_directions(az_native, period))
    for fixed_index in fixed_indices:
        fixed_native = float(getattr(dataset, "elevations" if fixed_axis == "elevation" else "frequencies")[fixed_index])
        fixed_display = float(common.values_for_display(reference, dataset, fixed_axis, [fixed_native])[0])
        fixed_name = common.angular_axis_name(reference, "elevation") if fixed_axis == "elevation" else "Freq"
        fixed_name = "El" if fixed_name == "Elevation" else fixed_name
        frequency = native_sweep if sweep_axis == "frequency" else fixed_native
        # Yield individual cuts lazily so the existing visible-series limit
        # does not force calculation of every unused cut.
        az_groups = [(index, [native_index]) for index, native_index in enumerate(az_idx)] if individual else [(None, az_idx)]
        for az_position, group in az_groups:
            # Every reduced output coordinate is independent. Tile the sweep
            # dimension while retaining every azimuth contributing to its exact
            # statistic; this changes allocation size, never the population.
            from .requests import check_cancel
            width = max(1, common.REDUCTION_BLOCK_CELLS // max(1, len(group)))
            reduced, count = np.empty(len(sweep_idx)), np.empty(len(sweep_idx), dtype=np.intp)
            for start in range(0, len(sweep_idx), width):
                check_cancel(cancel)
                stop = min(len(sweep_idx), start + width)
                selected_sweep = np.asarray(sweep_idx)[start:stop]
                selection_key = np.ix_(group, [fixed_index], selected_sweep, [pol_idx]) if sweep_axis == "frequency" else np.ix_(group, selected_sweep, [fixed_index], [pol_idx])
                raw = dataset.rcs_slice(selection_key) if phase else dataset.power[selection_key]
                block = raw[:, 0, :, 0] if sweep_axis == "frequency" else raw[:, :, 0, 0]
                if individual:
                    if phase:
                        valid = np.isfinite(block[0]) & (np.abs(block[0]) > 0.)
                        values = np.where(valid, np.degrees(np.angle(block[0])), np.nan)
                    else:
                        valid = np.isfinite(block[0]) & (block[0] >= 0.)
                        values = np.where(valid, block[0], np.nan)
                    counts = valid.astype(int)
                else:
                    reduce = reduce_phase if phase else reduce_power
                    once = count_once(block, az_native, period, valid=(
                        (lambda row: np.isfinite(row) & (row != 0)) if phase
                        else (lambda row: np.isfinite(row) & (row >= 0.))))
                    values, counts = reduce(once, config)
                    if config["mode"] == "max" and once is not block:
                        values = reduce(block, config)[0]  # neither copy may hide the strongest look
                reduced[start:stop], count[start:stop] = values, counts
            if individual:
                description = f"{'Az' if az_name == 'Azimuth' else az_name} {az_display[az_position]:.6g} {az_unit}"
                az_identity = (float(az_native[az_position]),)
            else:
                description = short_statistic(config, phase=phase)
                az_identity = tuple(float(value) for value in az_native)
            display = display_values(dataset, reduced, phase=phase, scale=scale, frequency=frequency, preserve_zeros=preserve_zeros)
            low_count, high_count = int(np.min(count)), int(np.max(count))
            total = 1 if individual else directions
            coverage = f"n{low_count}/{total}" if low_count == high_count else f"n{low_count}–{high_count}/{total}"
            label = (f"{name} | Pol {dataset.polarizations[pol_idx]}, {fixed_name} {fixed_display:.6g} "
                     f"{common.axis_unit(reference, fixed_axis)}, {description}; {coverage}")
            method = ("linear" if config["interpolate"] else "inverted_cdf") if not phase and config["mode"] == "percentile" else None
            key = ("sweep", sweep_axis, config["mode"], config["percentile"], az_identity,
                   tuple(float(v) for v in native_sweep), fixed_native, str(dataset.polarizations[pol_idx]), method)
            yield np.asarray(x), np.asarray(display), label, key
