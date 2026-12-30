from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from GRIM_Backend.datasets import periodic_azimuth
from GRIM_Backend.plotting.spaced_ticks import SpacedLocator

from . import common


_SWEEP_PRIORITY = ("azimuth", "elevation", "frequency")
_MAX_COMPARISON_SECTORS = 6
_MIN_SAMPLES_PER_SECTOR = 3
# Concordance divides the error by how much the traces vary, so on a nearly
# constant pair (sphere, calibration cylinder) any error scores zero. Judge
# errors against at least this much pattern variation instead.
_REFERENCE_VARIATION_DB = 3.0


@dataclass(frozen=True)
class SectorAgreement:
    """Agreement over one contiguous portion of the selected RF sweep."""

    start: float
    stop: float
    sample_count: int
    score: float


@dataclass(frozen=True)
class RFAgreementStatistics:
    """RF agreement metrics computed on physical linear power.

    Pearson correlation only tests whether two centered traces have a linear
    relationship. It is therefore exactly one for traces with a serious gain
    or level error. The RF Agreement Index intentionally combines Lin's
    concordance (shape, scale, and location), log-domain concordance (nulls and
    sidelobes), normalized linear-power error, and local sector agreement. The
    global component is 45% linear CCC, 30% log CCC, and 25% normalized-error
    agreement. The final index is 75% global and 25% the lower quartile of
    contiguous sector scores.

    Both CCCs judge errors against at least ``_REFERENCE_VARIATION_DB`` of
    pattern variation. Patterns that vary more than that keep the standard
    CCC; flatter ones score by their level error instead of collapsing to zero.
    """

    score: float
    linear_ccc: float
    log_ccc: float
    linear_nrmse: float
    median_db_delta: float
    mae_db: float
    p95_db: float
    peak_offset: float
    sectors: tuple[SectorAgreement, ...]

@dataclass(frozen=True)
class PhaseAgreementStatistics:
    """Circular phase agreement without a false discontinuity at +/-180 deg."""

    score: float
    mean_error: float
    circular_rms: float
    phasor_agreement: float
    residual_coherence: float
    sectors: tuple[SectorAgreement, ...]

def _lin_concordance(left, right, *, minimum_variation=0.0) -> float:
    """Return Lin's concordance correlation coefficient.

    Unlike Pearson correlation, CCC penalizes both gain and offset errors. A
    pair of equal constant traces is defined as perfect concordance; unequal
    constant traces have zero concordance.

    CCC is one minus the mean squared error over its expected value for
    unrelated traces. ``minimum_variation`` (a standard deviation in the units
    of the inputs) bounds that expected value from below. The result is the
    standard CCC whenever the traces vary by more than the bound.
    """

    left = np.asarray(left, dtype=float)
    right = np.asarray(right, dtype=float)
    # Common scaling preserves CCC and keeps squared moments away from
    # overflow/underflow for both very small and very large physical powers.
    scale = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))))
    if scale == 0.0:
        return 1.0
    left = left / scale
    right = right / scale
    mean_left = float(np.mean(left))
    mean_right = float(np.mean(right))
    centered_left = left - mean_left
    centered_right = right - mean_right
    var_left = float(np.mean(centered_left ** 2))
    var_right = float(np.mean(centered_right ** 2))
    denominator = var_left + var_right + (mean_left - mean_right) ** 2
    floor = 2.0 * (float(minimum_variation) / scale) ** 2
    if denominator < floor:
        squared_error = float(np.mean((left - right) ** 2))
        return float(np.clip(1.0 - squared_error / floor, -1.0, 1.0))
    if denominator == 0.0:
        return 1.0 if np.array_equal(left, right) else 0.0
    covariance = float(np.mean(centered_left * centered_right))
    return float(np.clip(2.0 * covariance / denominator, -1.0, 1.0))


def _linear_nrmse(left, right) -> float:
    """RMS power error normalized by the pooled RMS power."""

    left = np.asarray(left, dtype=float)
    right = np.asarray(right, dtype=float)
    scale = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))))
    if scale == 0.0:
        return 0.0
    left = left / scale
    right = right / scale
    numerator = float(np.mean((left - right) ** 2))
    denominator = float(np.mean((left ** 2 + right ** 2) / 2.0))
    if denominator <= np.finfo(float).tiny:
        return 0.0 if numerator <= np.finfo(float).tiny else float("inf")
    return float(np.sqrt(numerator / denominator))


def _power_db_pair(left, right) -> tuple[np.ndarray, np.ndarray]:
    """Unfloored logarithms of positive powers, as used by the plot.

    Callers exclude zero/missing pairs explicitly; no finite level is invented
    for a zero return and no valid positive sample is censored.
    """
    with np.errstate(divide="ignore", invalid="ignore"):
        return 10.0 * np.log10(left), 10.0 * np.log10(right)


def _sector_slices(sample_count: int) -> tuple[slice, ...]:
    """Partition a sweep into contiguous, sufficiently populated sectors."""

    count = min(
        _MAX_COMPARISON_SECTORS,
        max(1, sample_count // _MIN_SAMPLES_PER_SECTOR),
    )
    return tuple(
        slice(int(bounds[0]), int(bounds[-1]) + 1)
        for bounds in np.array_split(np.arange(sample_count), count)
        if bounds.size
    )


def _magnitude_component_score(left, right) -> tuple[float, float, float, float]:
    # The same reference variation in linear power, relative to the pooled RMS.
    peak = max(float(np.max(left)), float(np.max(right)))
    pooled_rms = peak * float(np.sqrt(np.mean((left / peak) ** 2 + (right / peak) ** 2) / 2.0))
    linear_ccc = _lin_concordance(
        left, right,
        minimum_variation=_REFERENCE_VARIATION_DB * np.log(10.0) / 10.0 * pooled_rms,
    )
    left_db, right_db = _power_db_pair(left, right)
    log_ccc = _lin_concordance(
        left_db, right_db, minimum_variation=_REFERENCE_VARIATION_DB
    )
    nrmse = _linear_nrmse(left, right)
    error_agreement = 0.0 if not np.isfinite(nrmse) else 1.0 - min(
        nrmse / np.sqrt(2.0), 1.0
    )
    # Negative concordance describes an inverted pattern, not RF agreement.
    score = 100.0 * (
        0.45 * max(linear_ccc, 0.0)
        + 0.30 * max(log_ccc, 0.0)
        + 0.25 * error_agreement
    )
    return float(score), linear_ccc, log_ccc, nrmse


def rf_agreement_statistics(x, left_power, right_power, *, period=None) -> RFAgreementStatistics:
    """Compute an RF-aware agreement summary for one selected sweep.

    ``period`` is one turn in the units of ``x`` for an azimuth sweep; the
    peak shift is then the shortest way around.

    Inputs must already be one-to-one coordinate matched. Statistics are
    always evaluated on physical linear power, independent of the plot scale.
    """

    x = np.asarray(x, dtype=float)
    left = np.asarray(left_power, dtype=float)
    right = np.asarray(right_power, dtype=float)
    valid = (
        np.isfinite(x)
        & np.isfinite(left)
        & np.isfinite(right)
        & (left > 0.0)
        & (right > 0.0)
    )
    x = x[valid]
    left = left[valid]
    right = right[valid]
    if x.size < 2:
        raise ValueError("RF agreement requires at least two positive finite matched samples")

    component_score, linear_ccc, log_ccc, nrmse = _magnitude_component_score(
        left, right
    )
    left_db, right_db = _power_db_pair(left, right)
    db_delta = left_db - right_db

    sectors = []
    for sector_slice in _sector_slices(x.size):
        sector_score, _linear, _log, _nrmse = _magnitude_component_score(
            left[sector_slice], right[sector_slice]
        )
        sectors.append(
            SectorAgreement(
                start=float(x[sector_slice.start]),
                stop=float(x[sector_slice.stop - 1]),
                sample_count=sector_slice.stop - sector_slice.start,
                score=sector_score,
            )
        )
    # Local agreement receives enough weight to expose a bad angular sector or
    # frequency band that a globally peak-dominated statistic can conceal.
    lower_quartile_sector = float(
        np.percentile([sector.score for sector in sectors], 25.0)
    )
    score = 0.75 * component_score + 0.25 * lower_quartile_sector
    peaks = float(x[int(np.argmax(left))]), float(x[int(np.argmax(right))])
    peak_offset = peaks[0] - peaks[1] if period is None else float(
        periodic_azimuth.separation(*peaks, period))
    return RFAgreementStatistics(
        score=float(np.clip(score, 0.0, 100.0)),
        linear_ccc=linear_ccc,
        log_ccc=log_ccc,
        linear_nrmse=nrmse,
        median_db_delta=float(np.median(db_delta)),
        mae_db=float(np.mean(np.abs(db_delta))),
        # The smallest bound that holds for at least 95% of the points.
        p95_db=float(np.sort(np.abs(db_delta))[(95 * x.size + 99) // 100 - 1]),
        peak_offset=peak_offset,
        sectors=tuple(sectors),
    )


def _phase_alignment_score(phasor_agreement) -> float:
    """Percentage alignment: 100 in phase, zero for unrelated or opposed phase."""
    return 100.0 * float(np.clip(phasor_agreement, 0.0, 1.0))


def phase_agreement_statistics(
    x, left_degrees, right_degrees
) -> PhaseAgreementStatistics:
    """Compute phase agreement using circular residuals and phasors."""

    x = np.asarray(x, dtype=float)
    left = np.asarray(left_degrees, dtype=float)
    right = np.asarray(right_degrees, dtype=float)
    valid = np.isfinite(x) & np.isfinite(left) & np.isfinite(right)
    x = x[valid]
    residual = common.wrap_phase_degrees(left[valid] - right[valid])
    if x.size < 2:
        raise ValueError("phase agreement requires at least two finite matched samples")
    radians = np.deg2rad(residual)
    mean_phasor = np.mean(np.exp(1j * radians))
    phasor_agreement = float(np.mean(np.cos(radians)))
    sectors = []
    for sector_slice in _sector_slices(x.size):
        local = radians[sector_slice]
        local_score = _phase_alignment_score(np.mean(np.cos(local)))
        sectors.append(
            SectorAgreement(
                start=float(x[sector_slice.start]),
                stop=float(x[sector_slice.stop - 1]),
                sample_count=sector_slice.stop - sector_slice.start,
                score=local_score,
            )
        )
    lower_quartile_sector = float(
        np.percentile([sector.score for sector in sectors], 25.0)
    )
    global_score = _phase_alignment_score(phasor_agreement)
    return PhaseAgreementStatistics(
        score=float(
            np.clip(
                0.75 * global_score + 0.25 * lower_quartile_sector,
                0.0,
                100.0,
            )
        ),
        # Phasors that cancel have no mean direction. The phase can be stored with 32 bits.
        mean_error=float(np.degrees(np.angle(mean_phasor))) if abs(mean_phasor) > 1e-6 else float("nan"),
        circular_rms=float(np.sqrt(np.mean(residual ** 2))),
        phasor_agreement=phasor_agreement,
        residual_coherence=float(np.abs(mean_phasor)),
        sectors=tuple(sectors),
    )


def _determine_sweep_axis(azimuths, elevations, frequencies) -> str | None:
    selections = {
        "azimuth": azimuths,
        "elevation": elevations,
        "frequency": frequencies,
    }
    for axis in _SWEEP_PRIORITY:
        if len(selections[axis]) >= 2:
            return axis
    return None


def _azimuth_sector(start: float, stop: float, period: float) -> common.Sector:
    """A start-to-end sector, advancing across the seam when end < start."""
    return common.Sector(
        start, periodic_azimuth.interval_width(start, stop, period), period, stop_value=stop)


def _sector_stop(sector):
    return sector.start + sector.width if sector.stop_value is None else sector.stop_value


def _in_sector(values, sector, *, tolerance, long_sweep=False):
    """Mask of a sector's samples, with both endpoints of a full revolution.

    Increasing bounds select the stretch between them: 300 to 360 has a stored
    360 but not a stored 0. On a sweep longer than one turn they select stored
    numbers, and bounds across the seam select every look in these directions.
    """
    values, stop = np.asarray(values, dtype=float), _sector_stop(sector)
    if long_sweep and stop >= sector.start:
        return (values >= sector.start - tolerance) & (values <= stop + tolerance)
    return periodic_azimuth.in_interval(
        values, sector.start, stop, sector.period, tol=tolerance, by_position=True)


def _sector_sample_order(values, sector, *, tolerance, stored=None, long_sweep=False):
    """Return existing samples in continuous sector order, counting a seam once.

    The two stored endpoints of a revolution (e.g. -180 and +180) describe
    the same direction. Keep the one with the lowest ``stored`` rank (by default
    the first), without averaging or inventing a sample, so its statistical
    weight is the same as any other measured direction. A sweep longer than one
    turn passes directions again, and there every look counts.
    """
    values = np.asarray(values, dtype=float)
    if not long_sweep:
        ranked = np.arange(values.size) if stored is None else np.argsort(stored, kind="stable")
        order, positions = periodic_azimuth.interval_order(
            values[ranked], sector.start, _sector_stop(sector), sector.period,
            tol=tolerance, by_position=True)
        return ranked[order], positions
    selected = np.flatnonzero(_in_sector(values, sector, tolerance=tolerance, long_sweep=True))
    offsets = values[selected] - sector.start
    if _sector_stop(sector) < sector.start:
        offsets = np.maximum(np.mod(offsets + tolerance, sector.period) - tolerance, 0.0)
    order = np.argsort(offsets, kind="stable")
    return selected[order], sector.start + offsets[order]


def _sector_pieces(sector, low, high, *, long_sweep=False):
    """Plot-x extents of the sector between the displayed ``low`` and ``high``."""
    if not long_sweep:
        return sector.display_pieces(low, high)
    width, turns = _sector_stop(sector) - sector.start, np.zeros(1)
    if width < 0:
        width = sector.width
        turns = np.arange(np.floor((low - sector.start) / sector.period) - 1, (high - sector.start) / sector.period + 1)
    starts = sector.start + sector.period * turns
    pieces = zip(np.maximum(starts, low), np.minimum(starts + width, high))
    return [(first, last) for first, last in pieces if last > first]


def _comparison_azimuth_sector(self, reference, selected_azimuths):
    """Initialize/read the interactive statistics-sector controls.

    Values are expressed in the active reference dataset's displayed angular
    unit. A changed parameter-list selection resets the bounds to that
    selection's actual minimum and maximum and resets Show all azimuths off.
    """

    selected = np.asarray(selected_azimuths, dtype=float)
    selected_display = self._plot_axis_values(
        reference, reference, "azimuth", selected
    )
    full_display = self._plot_axis_values(
        reference, reference, "azimuth", reference.azimuths
    )
    selected_min = float(np.min(selected_display))
    selected_max = float(np.max(selected_display))
    controls = getattr(self, "compare_sector_bar", None)
    minimum_control = getattr(self, "spin_compare_az_min", None)
    maximum_control = getattr(self, "spin_compare_az_max", None)
    show_all_control = getattr(
        self, "chk_compare_show_all_azimuths", None
    )
    if (
        controls is None
        or minimum_control is None
        or maximum_control is None
        or show_all_control is None
    ):
        return selected_min, selected_max, False

    controls.setVisible(True)
    unit = self._plot_axis_unit(reference, "azimuth")
    signature = (
        id(controls),
        unit,
        tuple(float(value) for value in selected_display),
    )
    if getattr(self, "_compare_sector_selection_signature", None) != signature:
        full_min = float(np.min(full_display))
        full_max = float(np.max(full_display))
        for control, value in (
            (minimum_control, selected_min),
            (maximum_control, selected_max),
        ):
            control.blockSignals(True)
            if hasattr(control, "setDecimals"):
                control.setDecimals(9 if unit == "rad" else 6)
            control.setRange(full_min, full_max)
            control.setSuffix(f" {unit}")
            control.setValue(value)
            control.blockSignals(False)
        show_all_control.blockSignals(True)
        show_all_control.setChecked(False)
        show_all_control.blockSignals(False)
        self._compare_sector_selection_signature = signature

    return (
        float(minimum_control.value()),
        float(maximum_control.value()),
        bool(show_all_control.isChecked()),
    )


def _collect_single_series(
    self,
    reference,
    dataset,
    name,
    sweep_axis,
    azimuths,
    elevations,
    frequencies,
    polarization,
):
    selections = {
        "azimuth": np.asarray(sorted(azimuths), dtype=float),
        "elevation": np.asarray(sorted(elevations), dtype=float),
        "frequency": np.asarray(sorted(frequencies), dtype=float),
    }
    indices = {
        axis: self._axis_selection_for_dataset(reference, dataset, axis, values)
        for axis, values in selections.items()
    }
    pol_indices = self._indices_for_values(dataset.polarizations, [polarization], tol=0.0)
    if any(value is None for value in indices.values()) or pol_indices is None:
        return None

    az_indices = indices["azimuth"]
    elev_indices = indices["elevation"]
    freq_indices = indices["frequency"]
    first_azimuth = float(common.selected_axis_values(
        reference, dataset, "azimuth", az_indices[:1], selections["azimuth"][:1])[0])
    pol_idx = pol_indices[0]
    if sweep_axis == "azimuth":
        x_values = common.selected_axis_values(reference, dataset, "azimuth", az_indices, selections["azimuth"])
        native_frequency = float(dataset.frequencies[freq_indices[0]])
        raw_selection = (az_indices, elev_indices[0], freq_indices[0], pol_idx)
        fixed = (
            f"Freq {float(self._plot_axis_values(reference, dataset, 'frequency', [native_frequency])[0]):g} "
            f"{self._plot_axis_unit(reference, 'frequency')}, "
            f"{self._plot_axis_name(reference, 'elevation')} "
            f"{float(self._plot_axis_values(reference, dataset, 'elevation', [dataset.elevations[elev_indices[0]]])[0]):g} "
            f"{self._plot_axis_unit(reference, 'elevation')}"
        )
        frequency_value = native_frequency
    elif sweep_axis == "elevation":
        x_values = self._plot_axis_values(reference, dataset, "elevation", dataset.elevations[elev_indices])
        native_frequency = float(dataset.frequencies[freq_indices[0]])
        raw_selection = (az_indices[0], elev_indices, freq_indices[0], pol_idx)
        fixed = (
            f"Freq {float(self._plot_axis_values(reference, dataset, 'frequency', [native_frequency])[0]):g} "
            f"{self._plot_axis_unit(reference, 'frequency')}, "
            f"{self._plot_axis_name(reference, 'azimuth')} {first_azimuth:g} "
            f"{self._plot_axis_unit(reference, 'azimuth')}"
        )
        frequency_value = native_frequency
    else:
        native_frequencies = np.asarray(dataset.frequencies[freq_indices], dtype=float)
        x_values = self._plot_axis_values(reference, dataset, "frequency", native_frequencies)
        raw_selection = (az_indices[0], elev_indices[0], freq_indices, pol_idx)
        fixed = (
            f"{self._plot_axis_name(reference, 'azimuth')} {first_azimuth:g} "
            f"{self._plot_axis_unit(reference, 'azimuth')}, "
            f"{self._plot_axis_name(reference, 'elevation')} "
            f"{float(self._plot_axis_values(reference, dataset, 'elevation', [dataset.elevations[elev_indices[0]]])[0]):g} "
            f"{self._plot_axis_unit(reference, 'elevation')}"
        )
        frequency_value = native_frequencies

    phase_mode = self._button_checked(self.btn_phase)
    if phase_mode:
        raw = dataset.rcs_slice(raw_selection)
        analysis = None
    else:
        raw = dataset.power[raw_selection]
        analysis = np.asarray(raw, dtype=float)
    display = self._display_from_values(
        dataset, raw, frequency_value=frequency_value
    )
    label = f"{name} | Pol {dataset.polarizations[pol_idx]}, {fixed}"
    return np.asarray(x_values), np.asarray(display), analysis, label


def render(self) -> None:
    self.last_plot_mode = "compare"
    self._start_plot_render()
    controls = getattr(self, "compare_sector_bar", None)
    if controls is not None:
        controls.setVisible(False)
    datasets = self._selected_datasets()
    if len(datasets) != 2:
        self.status.showMessage("Compare: select exactly 2 datasets.")
        return
    reference = self._preflight_plot_datasets(datasets)
    if reference is None:
        return
    if self._button_checked(self.btn_phase):
        missing_metadata = common.missing_coherent_metadata(datasets)
        if missing_metadata:
            rendered = ", ".join(value.replace("_", " ") for value in missing_metadata)
            self._note_plot_render(
                "Phase residual assumes a common reference because these declarations "
                f"are missing: {rendered}."
            )

    azimuths = self._selected_values(self.list_az)
    elevations = self._selected_values(self.list_elev)
    frequencies = self._selected_values(self.list_freq)
    if not azimuths:
        self.status.showMessage("Compare: select one or more azimuths.")
        return
    if not elevations:
        self.status.showMessage("Compare: select one or more elevations.")
        return
    if not frequencies:
        self.status.showMessage("Compare: select one or more frequencies.")
        return
    polarization = self._single_selection_value(self.list_pol, "polarization")
    if polarization is None:
        return

    sweep_axis = _determine_sweep_axis(azimuths, elevations, frequencies)
    if sweep_axis is None:
        self.status.showMessage(
            "Compare: select 2+ azimuths, elevations, or frequencies "
            "for the sweep."
        )
        return
    selections = {
        "azimuth": azimuths,
        "elevation": elevations,
        "frequency": frequencies,
    }
    extra_sweeps = [
        axis for axis, values in selections.items()
        if axis != sweep_axis and len(values) != 1
    ]
    if extra_sweeps:
        fixed_names = ", ".join(self._plot_axis_name(reference, axis) for axis in extra_sweeps)
        self.status.showMessage(
            f"Compare requires exactly one series per dataset. Select exactly one "
            f"{fixed_names} value, or make it the only sweep axis."
        )
        return

    statistics_bounds = None
    statistics_sector = None
    sector_wraps = False
    show_all_azimuths = False
    highlight_statistics_range = False
    if sweep_axis == "azimuth":
        sector_min, sector_max, show_all_azimuths = _comparison_azimuth_sector(
            self, reference, azimuths
        )
        period = 2.0 * np.pi if self._plot_axis_unit(reference, "azimuth") == "rad" else 360.0
        statistics_sector = _azimuth_sector(sector_min, sector_max, period)
        sector_wraps = sector_min > sector_max
        reference_azimuths = np.asarray(reference.azimuths, dtype=float)
        reference_display = self._plot_axis_values(
            reference, reference, "azimuth", reference_azimuths
        )
        tolerance = common.axis_matching_tolerance(reference, "azimuth")
        long_sweep = np.ptp(reference_display) > period + periodic_azimuth.tolerance(period)
        common_reference_mask = np.ones(reference_azimuths.shape, dtype=bool)
        for _name, dataset in datasets:
            numbers, _rows = common.matching_axis(reference, dataset, "azimuth", reference_azimuths)
            dataset_display = self._plot_axis_values(reference, dataset, "azimuth", numbers)
            reference_indices, _dataset_indices = common.common_axis_indices(
                reference_display,
                dataset_display,
                tolerance=tolerance,
            )
            dataset_common_mask = np.zeros(reference_azimuths.shape, dtype=bool)
            dataset_common_mask[reference_indices] = True
            common_reference_mask &= dataset_common_mask
        common_indices = np.flatnonzero(common_reference_mask)
        sector_order, _sector_positions = _sector_sample_order(
            reference_display[common_indices], statistics_sector,
            tolerance=tolerance, long_sweep=long_sweep,
        )
        if sector_order.size < 2:
            self.status.showMessage(
                "Compare: the start/end azimuth sector contains fewer than 2 "
                "distinct matched samples."
            )
            return
        common_display = reference_display[common_reference_mask]
        common_min = float(np.min(common_display))
        common_max = float(np.max(common_display))
        highlight_statistics_range = sector_wraps or not (
            sector_min <= common_min + tolerance
            and sector_max >= common_max - tolerance
        )
        shown = common_indices if show_all_azimuths else common_indices[_in_sector(
            reference_display[common_indices], statistics_sector,
            tolerance=tolerance, long_sweep=long_sweep)]
        stored_ranks = shown[np.argsort(reference_azimuths[shown], kind="stable")]
        azimuths = reference_azimuths[stored_ranks]
        statistics_bounds = (sector_min, sector_max)
    else:
        controls = getattr(self, "compare_sector_bar", None)
        if controls is not None:
            controls.setVisible(False)

    collected = []
    for name, dataset in datasets:
        series = _collect_single_series(
            self,
            reference,
            dataset,
            name,
            sweep_axis,
            azimuths,
            elevations,
            frequencies,
            polarization,
        )
        if series is None:
            self._show_plot_status(
                f"No compatible data in '{name}' for the selected comparison parameters."
            )
            return
        collected.append(series)
    if sector_wraps and not show_all_azimuths:
        # Of two looks in one direction, the first one that both datasets have is shown.
        missing = ~np.logical_and(*(np.isfinite(display) for _x, display, _analysis, _label in collected))
        order, continuous_x = _sector_sample_order(
            collected[0][0], statistics_sector, tolerance=tolerance,
            stored=stored_ranks + missing * reference_azimuths.size, long_sweep=long_sweep)
        stored_ranks = stored_ranks[order]
        collected = [
            (continuous_x, display[order], None if analysis is None else analysis[order], label)
            for _x, display, analysis, label in collected
        ]

    (x_a, y_a, analysis_a, label_a), (x_b, y_b, analysis_b, label_b) = collected
    left_indices, right_indices = common.common_axis_indices(
        x_a,
        x_b,
        tolerance=common.axis_matching_tolerance(reference, sweep_axis),
    )
    if left_indices.size < 2:
        self.status.showMessage(
            f"No compatible data: datasets have fewer than 2 common "
            f"{self._plot_axis_name(reference, sweep_axis).lower()} samples."
        )
        return
    x_common = x_a[left_indices]
    left_values = y_a[left_indices]
    right_values = y_b[right_indices]
    finite_common = np.isfinite(left_values) & np.isfinite(right_values)
    if not self._button_checked(self.btn_phase):
        finite_common &= (
            np.isfinite(analysis_a[left_indices])
            & np.isfinite(analysis_b[right_indices])
            & (analysis_a[left_indices] > 0.0)
            & (analysis_b[right_indices] > 0.0)
        )
        if np.any(~finite_common):
            self._note_plot_render(
                "RF agreement excludes zero, negative or missing power pairs; "
                "positive levels are not floored."
            )
    statistic_indices = np.flatnonzero(finite_common)
    statistic_x = x_common[statistic_indices]
    if statistics_sector is not None:
        order, statistic_x = _sector_sample_order(
            statistic_x, statistics_sector, tolerance=tolerance,
            stored=stored_ranks[left_indices][statistic_indices], long_sweep=long_sweep)
        statistic_indices = statistic_indices[order]
    if statistic_indices.size < 2:
        self.status.showMessage(
            "No compatible data: datasets have fewer than 2 usable matched samples "
            "(positive powers for RF agreement) "
            "inside the statistics sector."
        )
        return

    self._release_native_plot_samples()
    top_ax, residual_ax = self._ensure_compare_axes()
    self.plot_figure.set_layout_engine("constrained")
    self.plot_figure._grim_analysis_constrained_layout = True
    top_ax.clear()
    residual_ax.clear()
    self._style_axes(top_ax)
    self._style_axes(residual_ax)
    self._plot_bounded_line(
        top_ax, x_a, self._mark_zero_power(y_a, analysis_a), color="#4fc3f7", linewidth=1.5, label=label_a,
        dataset=datasets[0][1],
    )
    self._plot_bounded_line(
        top_ax, x_b, self._mark_zero_power(y_b, analysis_b), color="#ff8a65", linewidth=1.5,
        label=label_b, dataset=datasets[1][1],
    )
    top_ax.set_ylabel(self._display_axis_label(datasets))
    for axes in (top_ax, residual_ax):
        axes.yaxis.set_major_locator(SpacedLocator())
    self._update_legend_visibility()

    residual = left_values - right_values
    phase_mode = self._button_checked(self.btn_phase)
    if phase_mode:
        residual = common.wrap_phase_degrees(residual)
    x_display, residual_display, decimated = common.decimate_line(x_common, residual)
    if decimated:
        self._note_plot_render(
            f"Residual over {common.MAX_LINE_POINTS:,} samples was display-decimated; "
            "statistics still use all common samples."
        )
    grid_color = self._current_plot_grid()
    residual_ax.axhline(0, color=grid_color, linewidth=0.8, linestyle="--")
    residual_ax.plot(
        x_display,
        residual_display,
        color="#a5d6a7",
        linewidth=1.2,
        label=f"{datasets[0][0]} - {datasets[1][0]}",
    )
    residual_ax.fill_between(
        x_display, residual_display, 0, alpha=0.15, color="#a5d6a7"
    )
    residual_unit = (
        self._display_unit(datasets)
        if phase_mode or self._plot_scale_is_linear() else "dB"
    )
    residual_ax.set_ylabel(f"Difference ({residual_unit})", fontsize=8)
    self.plot_figure._grim_compare_axes = (top_ax, residual_ax)
    residual_ax._grim_low = False  # low_plots.fit_labels
    axis_label = self._plot_axis_label(reference, sweep_axis)
    if sector_wraps and not show_all_azimuths:
        axis_label += " (continuous across seam)"
    residual_ax.set_xlabel(axis_label)

    sector_title = ""
    if statistics_bounds is not None:
        sector_title = (
            f"Statistics range: {statistics_bounds[0]:g} to "
            f"{statistics_bounds[1]:g} "
            f"{self._plot_axis_unit(reference, 'azimuth')}"
        )
    if phase_mode:
        statistics = phase_agreement_statistics(
            statistic_x, left_values[statistic_indices], right_values[statistic_indices]
        )
        phase_alignment = _phase_alignment_score(statistics.phasor_agreement)
        mean_error = "not defined" if np.isnan(statistics.mean_error) else f"{statistics.mean_error:+.2f} deg"
        top_ax.set_title(
            f"Overall phase match: {statistics.score:.1f}/100   "
            f"Average phase alignment: {phase_alignment:.1f}%   "
            f"Difference consistency: "
            f"{100.0 * statistics.residual_coherence:.1f}%\n"
            f"Average phase difference (first minus second): "
            f"{mean_error}   "
            f"Typical phase error: {statistics.circular_rms:.2f} deg\n"
            + sector_title,
            fontsize=8,
            color=self._current_plot_text(),
            pad=4,
        )
    else:
        statistics = rf_agreement_statistics(
            statistic_x,
            analysis_a[left_indices][statistic_indices],
            analysis_b[right_indices][statistic_indices],
            period=None if statistics_sector is None else statistics_sector.period,
        )
        axis_unit = self._plot_axis_unit(reference, sweep_axis)
        strong_return_agreement = 100.0 * float(
            np.clip(statistics.linear_ccc, 0.0, 1.0)
        )
        full_pattern_agreement = 100.0 * float(
            np.clip(statistics.log_ccc, 0.0, 1.0)
        )
        top_ax.set_title(
            f"Overall match: {statistics.score:.1f}/100   "
            f"Strong-return agreement: {strong_return_agreement:.1f}%   "
            f"Full-pattern agreement: {full_pattern_agreement:.1f}%\n"
            f"Power error: {100.0 * statistics.linear_nrmse:.1f}%   "
            f"Typical level difference (first minus second): "
            f"{statistics.median_db_delta:+.2f} dB   "
            f"Average level error: {statistics.mae_db:.2f} dB\n"
            f"95% of points within: {statistics.p95_db:.2f} dB   "
            f"Peak shift: {statistics.peak_offset:+g} {axis_unit}"
            + (f"   {sector_title}" if sector_title else ""),
            fontsize=8,
            color=self._current_plot_text(),
            pad=4,
        )
    if statistics_bounds is not None and highlight_statistics_range:
        pieces = [(sector_min, sector_min + statistics_sector.width if sector_wraps else sector_max)]
        if show_all_azimuths:
            pieces = _sector_pieces(statistics_sector, float(x_common.min()), float(x_common.max()),
                                    long_sweep=long_sweep)
        for index, (start, stop) in enumerate(pieces):
            residual_ax.axvspan(
                start, stop, color="#ffb74d", alpha=0.12, linewidth=0,
                label="Statistics range" if index == 0 else "_nolegend_",
            )

    self.spin_plot_xmin.blockSignals(True)
    self.spin_plot_xmax.blockSignals(True)
    common.set_spin_value(self.spin_plot_xmin, float(min(np.min(x_a), np.min(x_b))))
    common.set_spin_value(self.spin_plot_xmax, float(max(np.max(x_a), np.max(x_b))))
    self.spin_plot_xmin.blockSignals(False)
    self.spin_plot_xmax.blockSignals(False)
    self._apply_plot_limits()
    if statistics_bounds is not None:
        display_note = "all azimuths shown" if show_all_azimuths else "sector shown"
        self._show_plot_status(
            f"Compare plot updated (azimuth statistics "
            f"{statistics_bounds[0]:g} to {statistics_bounds[1]:g}; "
            f"{display_note}).",
            drawn=True,
        )
    else:
        self._show_plot_status(f"Compare plot updated ({sweep_axis} sweep).", drawn=True)
