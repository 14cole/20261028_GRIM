"""Physics-safe RCS cut extraction for GRIM PowerPoint reports.

This module deliberately has no Qt dependency.  The GUI supplies named
``RcsGrid`` objects and native-axis selector values; this layer validates the
datasets, extracts exact cuts without interpolation, and returns the
``PlotSpec`` objects shared by slide preview and PowerPoint export.

Selector values are always expressed in the selected datasets' stored units.
``angle_display_unit`` and ``frequency_display_unit`` affect only plot axes,
labels, and titles after the physical selections have been resolved.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import math
import re
from typing import Iterable, Literal, Sequence

import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.periodic_azimuth import (
    azimuth_period, count_once, distinct_directions, repeat_note, repeated_directions)
from GRIM_Backend.plotting.modes.common import numbered_axis, selection_breaks
from GRIM_Backend.plotting.sweep_analysis import reduce_power
from GRIM_Backend.reports.report import PlotSeries, PlotSpec


Quantity = Literal["magnitude", "phase"]
AzimuthKind = Literal["azimuth_rect", "azimuth_polar"]
PolarizationSelection = str | Sequence[str]

# User-facing shorthand used by the PowerPoint workspace.  Keeping the
# expansion here (rather than only in Qt code) gives previews, exports, and
# headless callers identical behavior.
DUAL_COPOLARIZATION = "VV and HH"

_ANGLE_UNITS = {
    "deg": "deg",
    "degree": "deg",
    "degrees": "deg",
    "rad": "rad",
    "radian": "rad",
    "radians": "rad",
}
_FREQUENCY_UNITS = {
    "hz": "Hz",
    "khz": "kHz",
    "mhz": "MHz",
    "ghz": "GHz",
}
_FREQUENCY_TO_HZ = {
    "Hz": 1.0,
    "kHz": 1.0e3,
    "MHz": 1.0e6,
    "GHz": 1.0e9,
}


@dataclass(frozen=True)
class NamedGrid:
    """One user-visible dataset name paired with its in-memory RCS grid."""

    name: str
    grid: RcsGrid

    def __post_init__(self) -> None:
        if not str(self.name).strip():
            raise ValueError("Every PowerPoint dataset needs a nonblank name.")
        if not isinstance(self.grid, RcsGrid):
            raise TypeError("PowerPoint datasets must contain RcsGrid objects.")


@dataclass(frozen=True)
class PlotAvailability:
    """Exact common selector values and presentation capabilities.

    Numeric selector tuples use the native units named alongside them.  The
    swept axis for an individual series need not be shared; these intersections
    are the safe fixed-axis choices needed by both report families.
    """

    azimuths: tuple[float, ...]
    elevations: tuple[float, ...]
    frequencies: tuple[float, ...]
    polarizations: tuple[str, ...]
    azimuth_unit: str
    elevation_unit: str
    frequency_unit: str
    rcs_unit: str
    phase_available: bool
    phase_reference: str
    phase_reason: str
    # For each dataset, all its frequencies and the rows of the common values.
    stored_frequencies: tuple[np.ndarray, ...] = field(repr=False, compare=False)
    # Azimuths have the numbers of the first dataset, as in Plotting: 350 for a stored -10.
    numbered_azimuths: tuple[np.ndarray, ...] = field(repr=False, compare=False)
    frequency_rows: tuple[np.ndarray, ...] = field(repr=False, compare=False)
    azimuth_rows: tuple[np.ndarray, ...] = field(repr=False, compare=False)
    # The part of ``azimuths`` that statistics, bands and their ranges use (see ``_common_azimuths``).
    azimuth_sweep: slice = field(repr=False, compare=False)
    frequency_tolerance: float
    azimuth_tolerance: float

    def frequency_positions(self, requested: Sequence[float]) -> tuple[int, ...]:
        """Return where each requested value stands in ``frequencies``, -1 if it isn't common.

        A value is looked up among all frequencies of every dataset. One that only
        some of them have is therefore not replaced by a common one beside it,
        whichever dataset comes first.
        """

        wanted = np.asarray(requested, dtype=float).reshape(-1)
        if not wanted.size or not self.frequencies:
            return (-1,) * wanted.size
        found = []
        for stored, rows in zip(self.stored_frequencies, self.frequency_rows):
            position_of_row = np.full(stored.size + 1, -1)  # The last one is for no row, -1.
            position_of_row[rows] = np.arange(rows.size)
            found.append(position_of_row[_closest_rows(stored, wanted, self.frequency_tolerance)])
        positions = np.where(np.ptp(found, axis=0) == 0, found[0], -1)
        # Of two different values, only the closer one can be this frequency.
        middle = np.mean([stored[rows] for stored, rows in
                          zip(self.stored_frequencies, self.frequency_rows)], axis=0)
        closest = _closest_rows(wanted, middle[positions], np.inf)
        return tuple(np.where((closest >= 0) & (wanted[closest] == wanted), positions, -1).tolist())

    def rows_of_frequencies(self, requested: Sequence[float]) -> tuple[np.ndarray, ...]:
        """Return the rows of common frequencies in each dataset, or refuse one that isn't common."""

        positions = self.frequency_positions(requested)
        if -1 in positions:
            raise ValueError(
                f"Frequency {_format_value(requested[positions.index(-1)])} {self.frequency_unit} "
                "is not in every selected dataset; no interpolation is performed."
            )
        return tuple(rows[list(positions)] for rows in self.frequency_rows)

    def frequency_texts(self, requested: Sequence[float], unit: str = "GHz") -> list[str]:
        """Return common frequencies for titles, with more digits where two would read the same."""

        shown = _convert_frequencies(self.frequencies, self.frequency_unit, unit)
        texts = [_format_value(value) for value in shown]
        count = Counter(texts)
        return [texts[position] if count[texts[position]] == 1 else f"{shown[position]:.12g}"
                for position in self.frequency_positions(requested)]

    @property
    def swept_azimuths(self) -> tuple[float, ...]:
        """The azimuths of a sweep. A cut can also be at the other number of its last one, -180 for 180."""

        return self.azimuths[self.azimuth_sweep]

    def azimuth_position(self, requested: float) -> int:
        """Return where an azimuth stands in ``azimuths``, -1 if it isn't common."""

        return int(_closest_rows(np.asarray(self.azimuths), np.array([float(requested)]), self.azimuth_tolerance)[0])

    def rows_of_azimuth(self, requested: float) -> tuple[int, ...]:
        """Return the row of a common azimuth in each dataset, or refuse one that isn't common."""

        position = self.azimuth_position(requested)
        if position < 0:
            raise ValueError(
                f"Azimuth {_format_value(requested)} {self.azimuth_unit} "
                "is not in every selected dataset; no interpolation is performed."
            )
        return tuple(int(rows[position]) for rows in self.azimuth_rows)


def _coerce_named_grids(
    datasets: Sequence[NamedGrid | tuple[str, RcsGrid]],
) -> tuple[NamedGrid, ...]:
    values: list[NamedGrid] = []
    for item in datasets:
        if isinstance(item, NamedGrid):
            values.append(item)
            continue
        try:
            name, grid = item
        except (TypeError, ValueError) as exc:
            raise TypeError(
                "Each dataset must be NamedGrid(name, grid) or a (name, grid) pair."
            ) from exc
        values.append(NamedGrid(str(name), grid))
    if not values:
        raise ValueError("Select at least one dataset for the PowerPoint report.")
    return tuple(values)


def _angle_unit(grid: RcsGrid, axis: str) -> str:
    raw = str((grid.units or {}).get(axis, "deg")).strip().lower()
    try:
        return _ANGLE_UNITS[raw]
    except KeyError as exc:
        raise ValueError(
            f"{axis} uses unsupported unit {raw!r}; expected degrees or radians."
        ) from exc


def _frequency_unit(grid: RcsGrid) -> str:
    raw = str((grid.units or {}).get("frequency", "GHz")).strip().lower()
    try:
        return _FREQUENCY_UNITS[raw]
    except KeyError as exc:
        raise ValueError(
            f"frequency uses unsupported unit {raw!r}; expected Hz, kHz, MHz, or GHz."
        ) from exc


def _display_angle_unit(value: str) -> str:
    raw = str(value).strip().lower()
    try:
        return _ANGLE_UNITS[raw]
    except KeyError as exc:
        raise ValueError("Angle display unit must be 'deg' or 'rad'.") from exc


def _display_frequency_unit(value: str) -> str:
    raw = str(value).strip().lower()
    try:
        return _FREQUENCY_UNITS[raw]
    except KeyError as exc:
        raise ValueError(
            "Frequency display unit must be Hz, kHz, MHz, or GHz."
        ) from exc


def _convert_angles(values, source_unit: str, target_unit: str) -> np.ndarray:
    result = np.asarray(values, dtype=float)
    if source_unit == target_unit:
        return result.copy()
    if source_unit == "deg" and target_unit == "rad":
        return np.deg2rad(result)
    if source_unit == "rad" and target_unit == "deg":
        return np.rad2deg(result)
    raise ValueError(f"Unsupported angle conversion: {source_unit} to {target_unit}.")


def _convert_frequencies(values, source_unit: str, target_unit: str) -> np.ndarray:
    result = np.asarray(values, dtype=float)
    return result * (_FREQUENCY_TO_HZ[source_unit] / _FREQUENCY_TO_HZ[target_unit])


def _format_value(value: float) -> str:
    value = float(value)
    if value == 0.0:
        return "0"
    return f"{value:.8g}"


def _safe_id(value: str) -> str:
    text = re.sub(r"[^A-Za-z0-9._-]+", "_", str(value)).strip("._")
    return text or "plot"


def _requested_polarizations(
    selection: PolarizationSelection,
    available: Sequence[str],
) -> tuple[str, ...]:
    """Resolve one or more requested polarizations against the common axes.

    ``VV and HH`` is intentionally a presentation convenience, not a new
    electromagnetic polarization.  It expands to two independent plot specs,
    so no unlike polarization samples are combined in one curve.
    """

    if isinstance(selection, str):
        text = selection.strip()
        compact = re.sub(r"\s+", "", text).lower()
        if compact in {"vvandhh", "vv+hh"}:
            requested = ("VV", "HH")
        elif compact in {"hhandvv", "hh+vv"}:
            requested = ("HH", "VV")
        else:
            requested = (text,)
    else:
        requested = tuple(str(value).strip() for value in selection)

    if not requested or any(not value for value in requested):
        raise ValueError("Select at least one polarization for the PowerPoint report.")

    unique = tuple(dict.fromkeys(requested))
    available_values = tuple(str(value) for value in available)
    missing = tuple(value for value in unique if value not in available_values)
    if missing:
        missing_text = ", ".join(missing)
        available_text = ", ".join(available_values) or "none"
        raise ValueError(
            f"Requested polarization(s) {missing_text} are not common to every "
            f"selected dataset. Common polarizations: {available_text}."
        )
    return unique


def _assert_metadata_compatible(datasets: tuple[NamedGrid, ...]) -> None:
    reference = datasets[0]
    # Validate supported units even for a one-dataset report.
    _angle_unit(reference.grid, "azimuth")
    _angle_unit(reference.grid, "elevation")
    _frequency_unit(reference.grid)
    for dataset in datasets[1:]:
        try:
            # Report series remain independent visual overlays. They need
            # compatible selector coordinates, but may display unlike native
            # logarithmic quantities without converting or combining them.
            reference.grid._assert_axis_metadata_compatible(dataset.grid)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"Dataset {dataset.name!r} does not have compatible axes with "
                f"{reference.name!r}: {exc}"
            ) from exc
        _angle_unit(dataset.grid, "azimuth")
        _angle_unit(dataset.grid, "elevation")
        _frequency_unit(dataset.grid)


def _magnitude_unit(datasets: tuple[NamedGrid, ...]) -> str:
    quantities = {
        (item.grid.linear_quantity(), item.grid.default_log_unit())
        for item in datasets
    }
    return next(iter(quantities))[1] if len(quantities) == 1 else "Mixed dB"


def _quantity_axis_label(
    datasets: tuple[NamedGrid, ...], quantity: Quantity, availability: PlotAvailability
) -> str:
    if quantity == "phase":
        return "Phase (deg)"
    if availability.rcs_unit == "Mixed dB":
        return "Mixed dB"
    name = {
        "sigma_3d": "RCS",
        "sigma_2d": "Scattering Width",
        "power_ratio": "Power Ratio",
        "ratio": "Power Ratio",
    }.get(datasets[0].grid.linear_quantity(), "Value")
    return f"{name} ({availability.rcs_unit})"


def _series_label(
    dataset: NamedGrid, quantity: Quantity, availability: PlotAvailability
) -> str:
    if quantity == "magnitude" and availability.rcs_unit == "Mixed dB":
        return f"{dataset.name} [{dataset.grid.default_log_unit()}]"
    return dataset.name


def _exact_index(
    axis,
    value,
    *,
    tol: float,
    axis_name: str,
    dataset_name: str,
) -> int:
    values = np.asarray(axis)
    if np.issubdtype(values.dtype, np.number):
        matches = np.flatnonzero(
            np.isclose(values.astype(float, copy=False), float(value), atol=tol, rtol=0.0)
        )
    else:
        matches = np.flatnonzero(values == value)
    if matches.size == 0:
        raise ValueError(
            f"{axis_name} value {value!r} is not present in dataset "
            f"{dataset_name!r} within tolerance {tol:g}; no interpolation is performed."
        )
    if matches.size > 1:
        raise ValueError(
            f"{axis_name} value {value!r} is ambiguous in dataset {dataset_name!r}: "
            f"{matches.size} samples fall within tolerance {tol:g}."
        )
    return int(matches[0])


def _numeric_intersection(axis_values: Sequence[np.ndarray], tol: float) -> tuple[float, ...]:
    if not axis_values:
        return ()
    sorted_axes = [
        np.sort(np.asarray(axis, dtype=float).reshape(-1))
        for axis in axis_values
    ]
    if any(np.any(~np.isfinite(axis)) for axis in sorted_axes):
        raise ValueError("PowerPoint selector axes must contain only finite values.")

    # Every fixed-axis selector must resolve to exactly one value in every
    # overlay, its own included, so nearly equal values are left out.
    candidates = sorted_axes[0]
    common = np.ones(candidates.size, dtype=bool)
    for axis in sorted_axes:
        common &= (
            np.searchsorted(axis, candidates + tol, side="right")
            - np.searchsorted(axis, candidates - tol, side="left")
        ) == 1
    return tuple(candidates[common].tolist())


def _closest_rows(axis: np.ndarray, wanted: np.ndarray, tol: float) -> np.ndarray:
    """Return the row of the closest value in ``axis`` for each wanted one.

    It is -1 if none lies within ``tol``, or if two different ones are equally close.
    """

    if not axis.size:
        return np.full(wanted.size, -1)
    order = np.argsort(axis, kind="stable")
    ordered = axis[order]
    above = np.searchsorted(ordered, wanted).clip(0, ordered.size - 1)
    below = (above - 1).clip(0)
    under, over = np.abs(ordered[below] - wanted), np.abs(ordered[above] - wanted)
    distance = np.minimum(under, over)
    roundoff = 4 * np.spacing(np.maximum(np.abs(wanted), 1.0))
    tied = (ordered[below] != ordered[above]) & (distance > 0) & (np.abs(under - over) <= roundoff)
    return np.where((distance <= tol) & ~tied, order[np.where(under < over, below, above)], -1)


def _common_values(
    axes: Sequence[np.ndarray], tol: float
) -> tuple[tuple[float, ...], tuple[np.ndarray, ...]]:
    """Return the values that all axes share, and their rows in each axis.

    A common value is one stored value of every axis. All of them lie within
    ``tol``, and each is the closest to every other one. The order of the axes
    therefore doesn't matter, and two values of one file never become one,
    however close they are. A value stored twice is left out.
    """

    if any(axis.size == 0 for axis in axes):
        return (), (np.empty(0, dtype=int),) * len(axes)
    first = np.sort(axes[0])
    common = np.ones(first.size, dtype=bool)
    distinct = {axis.tobytes(): axis for axis in axes}
    rows, matched = {}, {}
    for key, axis in distinct.items():
        rows[key] = _closest_rows(axis, first, tol)
        matched[key] = axis[rows[key]]
        values, counts = np.unique(axis, return_counts=True)
        common &= (rows[key] >= 0) & ~np.isin(matched[key], values[counts > 1])
    for key, axis in distinct.items():
        for other in matched.values():
            common &= _closest_rows(axis, other, tol) == rows[key]
    common &= np.ptp(list(matched.values()), axis=0) <= tol
    return tuple(first[common].tolist()), tuple(rows[axis.tobytes()][common] for axis in axes)


def _text_intersection(axis_values: Sequence[np.ndarray]) -> tuple[str, ...]:
    if not axis_values:
        return ()
    common: list[str] = []
    for value in np.asarray(axis_values[0]).reshape(-1):
        text = str(value)
        if text in common:
            continue
        if all(np.count_nonzero(np.asarray(axis).astype(str) == text) == 1 for axis in axis_values[1:]):
            common.append(text)
    return tuple(common)


def _phase_capability(datasets: tuple[NamedGrid, ...]) -> tuple[bool, str, str]:
    # Complex storage carries a phase for every finite sample and power-only
    # storage none, so this reads no sample unless a grid keeps an
    # exceptional power/phase pair, which is scanned in bounded blocks.
    missing_phase = [
        dataset.name
        for dataset in datasets
        if dataset.grid.phase_coverage() == "none"
    ]
    if missing_phase:
        return (
            False,
            "",
            "No finite stored phase is available for: " + ", ".join(missing_phase) + ".",
        )
    references = [dataset.grid._phase_reference() for dataset in datasets]
    missing_reference = [
        dataset.name
        for dataset, reference in zip(datasets, references)
        if not reference
    ]
    declared_references = {reference for reference in references if reference}
    notes = []
    if missing_reference:
        notes.append(
            "Phase reference is unspecified for " + ", ".join(missing_reference)
        )
    if len(declared_references) > 1:
        notes.append(
            "Selected datasets declare different phase references; phase is plotted "
            "as stored without reference conversion"
        )
    common_reference = (
        next(iter(declared_references))
        if len(declared_references) == 1 and not missing_reference
        else ""
    )
    return True, common_reference, ". ".join(notes) + ("." if notes else "")


def get_plot_availability(
    datasets: Sequence[NamedGrid | tuple[str, RcsGrid]],
    *,
    tol: float = 1.0e-6,
    evaluate_phase: bool = True,
) -> PlotAvailability:
    """Return exact common fixed-axis selectors for the selected overlays.

    Whatever the unit of the files, ``tol`` counts in GHz for frequencies and in
    radians for azimuths, by default 1 kHz and 1e-6 rad. For elevations it is in the
    stored unit. Aligning datasets uses the same.
    """

    if not math.isfinite(float(tol)) or tol < 0.0:
        raise ValueError("Axis matching tolerance must be a finite nonnegative value.")
    selected = _coerce_named_grids(datasets)
    _assert_metadata_compatible(selected)
    reference = selected[0].grid
    if evaluate_phase:
        phase_available, phase_reference, phase_reason = _phase_capability(selected)
    else:
        phase_available, phase_reference, phase_reason = (
            False,
            "",
            "Phase capability was not evaluated for this magnitude-only report.",
        )
    frequency_unit = _frequency_unit(reference)
    frequency_tolerance = float(_convert_frequencies([tol], "GHz", frequency_unit)[0])
    stored_frequencies = [np.asarray(item.grid.frequencies, dtype=float).reshape(-1) for item in selected]
    frequencies, frequency_rows = _common_values(stored_frequencies, frequency_tolerance)
    azimuth_unit = _angle_unit(reference, "azimuth")
    azimuth_tolerance = float(_convert_angles([tol], "rad", azimuth_unit)[0])
    numbered_azimuths = [numbered_axis(reference, item.grid, "azimuth") for item in selected]
    azimuths, azimuth_rows, azimuth_sweep = _common_azimuths(
        numbered_azimuths, [item.grid.azimuths for item in selected], azimuth_period(reference), azimuth_tolerance)
    return PlotAvailability(
        azimuths=azimuths,
        elevations=_numeric_intersection([item.grid.elevations for item in selected], tol),
        frequencies=frequencies,
        polarizations=_text_intersection([item.grid.polarizations for item in selected]),
        azimuth_unit=azimuth_unit,
        elevation_unit=_angle_unit(reference, "elevation"),
        frequency_unit=frequency_unit,
        rcs_unit=_magnitude_unit(selected),
        phase_available=phase_available,
        phase_reference=phase_reference,
        phase_reason=phase_reason,
        stored_frequencies=tuple(stored_frequencies),
        numbered_azimuths=tuple(numbered_azimuths),
        frequency_rows=frequency_rows,
        azimuth_rows=azimuth_rows,
        azimuth_sweep=azimuth_sweep,
        frequency_tolerance=frequency_tolerance,
        azimuth_tolerance=azimuth_tolerance,
    )


def _validate_quantity(quantity: str, availability: PlotAvailability) -> Quantity:
    value = str(quantity).strip().lower()
    if value not in {"magnitude", "phase"}:
        raise ValueError("Plot quantity must be 'magnitude' or 'phase'.")
    if value == "phase" and not availability.phase_available:
        raise ValueError(
            "Phase plotting requires finite stored phase. "
            f"{availability.phase_reason}"
        )
    return value  # type: ignore[return-value]


def _normalize_y_limits(y_limits) -> tuple[float, float] | None:
    if y_limits is None:
        return None
    try:
        low, high = (float(y_limits[0]), float(y_limits[1]))
    except (TypeError, ValueError, IndexError) as exc:
        raise ValueError("Y-axis limits must contain exactly two numeric values.") from exc
    if not math.isfinite(low) or not math.isfinite(high) or low >= high:
        raise ValueError("Y-axis limits must be finite and increasing.")
    return low, high


class _PhaseSource:
    """Stored phase with the Plotting view's missing-sample rule.

    A zero-power (or missing-power) sample has no defined phase on screen;
    the report must not draw a retained or default zero-degree value there.
    """

    def __init__(self, grid: RcsGrid):
        self._grid = grid

    def __getitem__(self, key):
        phase = np.asarray(self._grid.phase[key], dtype=float)
        power = np.asarray(self._grid.power[key], dtype=float)
        return np.where(np.isfinite(power) & (power > 0.0), phase, np.nan)


def _series_y(
    dataset: NamedGrid,
    values: np.ndarray,
    *,
    quantity: Quantity,
    frequency_values,
) -> np.ndarray:
    if quantity == "phase":
        # Wrap stored phase (which may carry unwrapped turns) into the
        # dataset's declared phase_wrap interval, as the Plotting view does:
        # [0, 360) for "0_360", else the report's (-180, 180] (the same angle
        # as the view's -180 at the seam). Sources come from _PhaseSource,
        # so zero-power samples are already missing.
        degrees = np.rad2deg(np.asarray(values, dtype=float))
        finite = np.isfinite(degrees)
        result = np.full(degrees.shape, np.nan, dtype=float)
        if str((dataset.grid.units or {}).get("phase_wrap", "-180_180")).strip() == "0_360":
            result[finite] = np.mod(degrees[finite], 360.0)
        else:
            result[finite] = 180.0 - np.mod(180.0 - degrees[finite], 360.0)
    else:
        # The grid's stored power is already the physical linear RCS quantity.
        # Do not reconstruct a complex field just to display its magnitude.
        # eps=0 keeps real levels below -120 dB; zero power has no finite dB
        # value and is omitted (NaN) as on the interactive plots.
        result = dataset.grid.linear_to_default_db(
            np.asarray(values, dtype=float),
            frequency_value=frequency_values,
            eps=0.0,
        )
    result = np.asarray(result, dtype=float)
    result[~np.isfinite(result)] = np.nan
    if not np.any(np.isfinite(result)):
        raise ValueError(
            f"Dataset {dataset.name!r} has no finite {quantity} samples on the selected cut."
        )
    return result


def _numbered_sweep(reference: RcsGrid, grid: RcsGrid, numbered: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the rows of an azimuth sweep in drawing order, and where its line breaks.

    With the numbers of the first dataset, a sector across the seam can come in two
    pieces. If a file repeats its first direction at its end, only one of the two
    looks can have that number. The other one would lie apart and is left out.
    """

    order = np.argsort(numbered, kind="stable")
    if np.allclose(numbered, np.asarray(grid.azimuths, dtype=float), rtol=0.0, atol=1.0):   # no whole turns
        return order, np.empty(0, dtype=int)
    inside = (numbered >= np.min(reference.azimuths)) & (numbered <= np.max(reference.azimuths))
    repeats, firsts = repeated_directions(grid.azimuths, azimuth_period(grid))
    apart = np.r_[repeats[inside[firsts] & ~inside[repeats]], firsts[inside[repeats] & ~inside[firsts]]]
    order = order[~np.isin(order, apart)]
    return order, selection_breaks(reference, grid, "azimuth", order, ())


def build_azimuth_specs(
    datasets: Sequence[NamedGrid | tuple[str, RcsGrid]],
    *,
    frequencies: Iterable[float],
    elevation: float,
    polarization: PolarizationSelection,
    kind: AzimuthKind = "azimuth_rect",
    quantity: Quantity = "magnitude",
    angle_display_unit: str = "deg",
    frequency_display_unit: str = "GHz",
    y_limits: tuple[float, float] | None = None,
    show_legend: bool = True,
    tol: float = 1.0e-6,
) -> tuple[PlotSpec, ...]:
    """Build exact azimuth panels for every requested polarization/frequency.

    Multiple polarizations are emitted as independent plot specs in
    polarization-major order.  For example, ``("VV", "HH")`` produces all VV
    frequency panels followed by all HH panels; no series combines unlike
    polarization samples.
    """

    selected = _coerce_named_grids(datasets)
    availability = get_plot_availability(
        selected,
        tol=tol,
        evaluate_phase=str(quantity).strip().lower() == "phase",
    )
    plot_kind = str(kind).strip().lower()
    if plot_kind not in {"azimuth_rect", "azimuth_polar"}:
        raise ValueError("Azimuth plot kind must be 'azimuth_rect' or 'azimuth_polar'.")
    plot_quantity = _validate_quantity(quantity, availability)
    angle_unit = _display_angle_unit(angle_display_unit)
    frequency_unit = _display_frequency_unit(frequency_display_unit)
    limits = _normalize_y_limits(y_limits)
    requested_frequencies = tuple(float(value) for value in frequencies)
    if not requested_frequencies:
        raise ValueError("Select at least one common frequency for azimuth slides.")
    frequency_rows = availability.rows_of_frequencies(requested_frequencies)
    frequency_texts = availability.frequency_texts(requested_frequencies, frequency_unit)

    _exact_index(
        availability.elevations,
        elevation,
        tol=tol,
        axis_name="common elevation",
        dataset_name="selected overlays",
    )
    requested_polarizations = _requested_polarizations(
        polarization,
        availability.polarizations,
    )

    reference = selected[0].grid
    native_angle_unit = _angle_unit(reference, "azimuth")
    native_elevation_unit = _angle_unit(reference, "elevation")
    elevation_display = float(
        _convert_angles([elevation], native_elevation_unit, angle_unit)[0]
    )
    swept_axis_label = "Azimuth"
    fixed_angle_label = "Elevation"
    y_label = _quantity_axis_label(selected, plot_quantity, availability)

    # The swept azimuth axis, fixed-axis indices, and stable sort order do not
    # change between frequency panels.  Prepare them once per dataset and
    # share the immutable x tuple across PlotSeries values.  This keeps a
    # multi-frequency report from repeatedly allocating the same Python-float
    # coordinate array for every slide.
    target_angle_unit = "deg" if plot_kind == "azimuth_polar" else angle_unit
    prepared_datasets: list[
        tuple[
            NamedGrid,
            int,
            dict[str, int],
            np.ndarray,
            np.ndarray,
            tuple[float, ...],
            np.ndarray,
            np.ndarray,
        ]
    ] = []
    for dataset, numbered, frequency_indices in zip(selected, availability.numbered_azimuths, frequency_rows):
        grid = dataset.grid
        elevation_index = _exact_index(
            grid.elevations,
            elevation,
            tol=tol,
            axis_name="elevation",
            dataset_name=dataset.name,
        )
        polarization_indices = {
            requested: _exact_index(
                grid.polarizations,
                requested,
                tol=0.0,
                axis_name="polarization",
                dataset_name=dataset.name,
            )
            for requested in requested_polarizations
        }
        if plot_kind == "azimuth_polar":    # A circle needs no common numbers.
            numbered = np.asarray(grid.azimuths, dtype=float)
        order, breaks = _numbered_sweep(reference, grid, numbered)
        native_x = numbered[order]
        native_x = np.insert(native_x, breaks, native_x[breaks - 1])
        x_values = tuple(
            float(value)
            for value in _convert_angles(native_x, native_angle_unit, target_angle_unit)
        )
        source = _PhaseSource(grid) if plot_quantity == "phase" else grid.power
        prepared_datasets.append(
            (
                dataset,
                elevation_index,
                polarization_indices,
                order,
                breaks,
                x_values,
                source,
                frequency_indices,
            )
        )

    specs: list[PlotSpec] = []
    for requested_polarization in requested_polarizations:
        for panel_index, frequency_text in enumerate(frequency_texts):
            series: list[PlotSeries] = []
            for (
                dataset,
                elevation_index,
                polarization_indices,
                order,
                breaks,
                x_values,
                source,
                frequency_indices,
            ) in prepared_datasets:
                grid = dataset.grid
                frequency_index = int(frequency_indices[panel_index])
                raw_y = np.asarray(
                    source[
                        :,
                        elevation_index,
                        frequency_index,
                        polarization_indices[requested_polarization],
                    ],
                    dtype=float,
                )[order]
                y = np.insert(_series_y(
                    dataset,
                    raw_y,
                    quantity=plot_quantity,
                    frequency_values=float(grid.frequencies[frequency_index]),
                ), breaks, np.nan)
                series.append(
                    PlotSeries(
                        x=x_values,
                        y=tuple(float(value) for value in y),
                        label=_series_label(dataset, plot_quantity, availability),
                    )
                )

            title = (
                f"{frequency_text} {frequency_unit} | "
                f"{fixed_angle_label} {_format_value(elevation_display)} "
                f"{angle_unit} | {requested_polarization}"
            )
            specs.append(
                PlotSpec(
                    plot_id=_safe_id(
                        f"az_{plot_kind}_{plot_quantity}_"
                        f"{requested_polarization}_{panel_index:03d}_"
                        f"{frequency_text}_{frequency_unit}"
                    ),
                    kind=plot_kind,  # type: ignore[arg-type]
                    title=title,
                    x_label=(
                        f"{swept_axis_label} "
                        f"({'deg' if plot_kind == 'azimuth_polar' else angle_unit})"
                    ),
                    y_label=y_label,
                    series=tuple(series),
                    y_limits=limits,
                    show_legend=bool(show_legend),
                )
            )
    return tuple(specs)


def build_elevation_specs(
    datasets: Sequence[NamedGrid | tuple[str, RcsGrid]],
    *,
    frequencies: Iterable[float],
    azimuth: float,
    polarization: PolarizationSelection,
    quantity: Quantity = "magnitude",
    angle_display_unit: str = "deg",
    frequency_display_unit: str = "GHz",
    y_limits: tuple[float, float] | None = None,
    show_legend: bool = True,
    tol: float = 1.0e-6,
) -> tuple[PlotSpec, ...]:
    """Build exact elevation/pitch sweeps at one stored azimuth/aspect cut.

    The fixed selectors must be common to every overlay and are resolved
    without interpolation.  Each dataset keeps its own swept elevation axis,
    allowing compatible grids with different elevation sampling densities to
    be compared without silently resampling either response.
    """

    selected = _coerce_named_grids(datasets)
    undersampled = [
        dataset.name
        for dataset in selected
        if np.asarray(dataset.grid.elevations).size < 2
    ]
    if undersampled:
        raise ValueError(
            "Elevation sweeps require at least two stored elevation samples in "
            "every selected dataset. Insufficient data: " + ", ".join(undersampled)
        )
    availability = get_plot_availability(
        selected,
        tol=tol,
        evaluate_phase=str(quantity).strip().lower() == "phase",
    )
    plot_quantity = _validate_quantity(quantity, availability)
    angle_unit = _display_angle_unit(angle_display_unit)
    frequency_unit = _display_frequency_unit(frequency_display_unit)
    limits = _normalize_y_limits(y_limits)
    requested_frequencies = tuple(float(value) for value in frequencies)
    if not requested_frequencies:
        raise ValueError("Select at least one common frequency for elevation slides.")
    frequency_rows = availability.rows_of_frequencies(requested_frequencies)
    frequency_texts = availability.frequency_texts(requested_frequencies, frequency_unit)
    azimuth_rows = availability.rows_of_azimuth(azimuth)
    requested_polarizations = _requested_polarizations(
        polarization,
        availability.polarizations,
    )

    reference = selected[0].grid
    native_azimuth_unit = _angle_unit(reference, "azimuth")
    native_elevation_unit = _angle_unit(reference, "elevation")
    azimuth_display = float(
        _convert_angles([azimuth], native_azimuth_unit, angle_unit)[0]
    )
    swept_axis_label = "Elevation"
    fixed_angle_label = "Azimuth"
    y_label = _quantity_axis_label(selected, plot_quantity, availability)

    prepared_datasets: list[
        tuple[
            NamedGrid,
            int,
            dict[str, int],
            np.ndarray,
            tuple[float, ...],
            np.ndarray,
            np.ndarray,
        ]
    ] = []
    for dataset, azimuth_index, frequency_indices in zip(selected, azimuth_rows, frequency_rows):
        grid = dataset.grid
        polarization_indices = {
            requested: _exact_index(
                grid.polarizations,
                requested,
                tol=0.0,
                axis_name="polarization",
                dataset_name=dataset.name,
            )
            for requested in requested_polarizations
        }
        order = np.argsort(np.asarray(grid.elevations, dtype=float), kind="stable")
        native_x = np.asarray(grid.elevations, dtype=float)[order]
        x_values = tuple(
            float(value)
            for value in _convert_angles(
                native_x,
                native_elevation_unit,
                angle_unit,
            )
        )
        source = _PhaseSource(grid) if plot_quantity == "phase" else grid.power
        prepared_datasets.append(
            (
                dataset,
                azimuth_index,
                polarization_indices,
                order,
                x_values,
                source,
                frequency_indices,
            )
        )

    specs: list[PlotSpec] = []
    for requested_polarization in requested_polarizations:
        for panel_index, frequency_text in enumerate(frequency_texts):
            series: list[PlotSeries] = []
            for (
                dataset,
                azimuth_index,
                polarization_indices,
                order,
                x_values,
                source,
                frequency_indices,
            ) in prepared_datasets:
                grid = dataset.grid
                frequency_index = int(frequency_indices[panel_index])
                raw_y = np.asarray(
                    source[
                        azimuth_index,
                        :,
                        frequency_index,
                        polarization_indices[requested_polarization],
                    ],
                    dtype=float,
                )[order]
                y = _series_y(
                    dataset,
                    raw_y,
                    quantity=plot_quantity,
                    frequency_values=float(grid.frequencies[frequency_index]),
                )
                series.append(
                    PlotSeries(
                        x=x_values,
                        y=tuple(float(value) for value in y),
                        label=_series_label(dataset, plot_quantity, availability),
                    )
                )

            title = (
                f"{frequency_text} {frequency_unit} | "
                f"{fixed_angle_label} {_format_value(azimuth_display)} "
                f"{angle_unit} | {requested_polarization}"
            )
            specs.append(
                PlotSpec(
                    plot_id=_safe_id(
                        f"el_{plot_quantity}_{requested_polarization}_"
                        f"{panel_index:03d}_{frequency_text}_"
                        f"{frequency_unit}"
                    ),
                    kind="elevation",
                    title=title,
                    x_label=f"{swept_axis_label} ({angle_unit})",
                    y_label=y_label,
                    series=tuple(series),
                    y_limits=limits,
                    show_legend=bool(show_legend),
                )
            )
    return tuple(specs)


def _normalize_azimuth_band(
    azimuth_band,
    azimuth_percentile,
) -> tuple[tuple[float, float], float] | None:
    if azimuth_band is None and azimuth_percentile is None:
        return None
    if azimuth_band is None or azimuth_percentile is None:
        raise ValueError(
            "Azimuth-band frequency plots require both band limits and a percentile."
        )
    try:
        band_values = tuple(azimuth_band)
        if len(band_values) != 2:
            raise ValueError
        low, high = float(band_values[0]), float(band_values[1])
        percentile = float(azimuth_percentile)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "Azimuth band must contain exactly two numeric limits and its "
            "percentile must be numeric."
        ) from exc
    if not math.isfinite(low) or not math.isfinite(high) or low == high:
        raise ValueError("Azimuth band limits must be finite and distinct.")
    if not math.isfinite(percentile) or not 0.0 <= percentile <= 100.0:
        raise ValueError("Azimuth percentile must be finite and between 0 and 100.")
    return (low, high), percentile


def _common_azimuths_in_band(
    common_azimuths: Sequence[float],
    band: tuple[float, float],
    *,
    angle_unit: str,
    tol: float,
) -> tuple[float, ...]:
    """Return common azimuths in an inclusive, optionally wrapped band, ascending.

    Band limits are expressed in the dataset's stored angular convention.  We
    deliberately reject limits outside that convention instead of silently
    interpreting, for example, 350 degrees on a -180..180 axis.  A direction
    stored twice (0/360 or -180/+180) returns both samples if the band covers
    it; ``periodic_azimuth`` then decides how each statistic uses them.
    """

    low, high = band
    values = np.asarray(common_azimuths, dtype=float)
    if values.size == 0:
        raise ValueError("The selected datasets have no common azimuth samples.")
    minimum = float(np.min(values))
    maximum = float(np.max(values))
    if low < minimum - tol or low > maximum + tol:
        raise ValueError(
            f"Azimuth-band start {_format_value(low)} is outside the stored "
            f"azimuth range [{_format_value(minimum)}, {_format_value(maximum)}] "
            f"{angle_unit}. Enter limits in the dataset's displayed convention."
        )
    if high < minimum - tol or high > maximum + tol:
        raise ValueError(
            f"Azimuth-band end {_format_value(high)} is outside the stored "
            f"azimuth range [{_format_value(minimum)}, {_format_value(maximum)}] "
            f"{angle_unit}. Enter limits in the dataset's displayed convention."
        )
    if low < high:
        mask = (values >= low - tol) & (values <= high + tol)
    else:
        # A descending pair intentionally crosses the periodic azimuth seam;
        # e.g. 170 to -170 selects the narrow aft-looking sector.
        mask = (values >= low - tol) | (values <= high + tol)
    period = 360.0 if angle_unit == "deg" else 2.0 * math.pi
    for repeat, first in zip(*repeated_directions(values, period)):
        mask[repeat] = mask[first] = mask[repeat] or mask[first]
    selected = np.sort(values[mask])
    if not selected.size:
        qualifier = "wrapped " if low > high else ""
        raise ValueError(
            f"The {qualifier}azimuth band [{_format_value(low)}, "
            f"{_format_value(high)}] contains no samples common to every "
            "selected dataset; band selection does not interpolate angles."
        )
    return tuple(float(value) for value in selected)


def _common_azimuths(
    numbered: Sequence[np.ndarray], stored: Sequence[np.ndarray], period: float, tol: float
) -> tuple[tuple[float, ...], tuple[np.ndarray, ...], slice]:
    """Return the shared azimuths, their rows in each dataset, and the part of them that is a sweep.

    A closed first file has two numbers for its seam, such as -180 and 180. A
    file with one look there has it at both, as in Plotting. If its sweep only
    ends there, as 90 to 180 does, the second number is good for a cut, but it
    would stretch the range of a sweep around the circle.
    """

    ends = (np.min(numbered[0]), np.max(numbered[0])) if numbered[0].size else (0.0, 0.0)
    if abs(ends[1] - ends[0] - period) > tol:
        return (*_common_values(numbered, tol), slice(None))
    axes, looks, goes_on = [], [], [True, True]
    for axis, own in zip(numbered, stored):
        at = [np.flatnonzero(np.abs(axis - end) <= tol) for end in ends]
        rows = np.arange(axis.size)
        if sorted(map(len, at)) == [0, 1]:
            missing = 1 if at[0].size else 0
            widest = np.max(np.diff(np.sort(own)), initial=0.0) + 2 * tol
            goes_on[missing] &= bool(np.min(np.abs(axis - ends[missing])) <= widest)
            axis = np.r_[axis, ends[missing]]
            rows = np.r_[rows, at[1 - missing]]
        axes.append(axis)
        looks.append(rows)
    azimuths, found = _common_values(axes, tol)
    closed = len(azimuths) > 1 and abs(azimuths[-1] - azimuths[0] - period) <= tol
    sweep = slice(None) if not closed or all(goes_on) else slice(1, None) if goes_on[1] else slice(None, -1)
    return azimuths, tuple(rows[chosen] for rows, chosen in zip(looks, found)), sweep


def _all_looks(grid: RcsGrid, rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return every look of the chosen directions in stored order, and its place among them.

    ``rows`` has one look for each direction. A file that stores one twice, such
    as 0 and 360, keeps both looks beside files with one, so that it gives the
    same statistics as alone. A look that has both numbers is listed once.
    """

    place = np.full(len(grid.azimuths), -1)
    place[rows[::-1]] = np.arange(rows.size)[::-1]
    repeats, firsts = repeated_directions(grid.azimuths, azimuth_period(grid))
    for look, other in ((repeats, firsts), (firsts, repeats)):
        place[look] = np.where(place[look] < 0, place[other], place[look])
    looks = np.flatnonzero(place >= 0)
    return looks, place[looks]


def _rows_in_band(
    selected: Sequence[NamedGrid], availability: PlotAvailability, band: tuple[float, float]
) -> tuple[tuple[float, ...], tuple[np.ndarray, ...]]:
    """Return the common azimuths in a band, and all looks at them in each dataset."""

    sweep = availability.swept_azimuths
    azimuths = _common_azimuths_in_band(
        sweep, band, angle_unit=availability.azimuth_unit, tol=availability.azimuth_tolerance)
    inside = np.isin(sweep, azimuths)
    return azimuths, tuple(_all_looks(item.grid, rows[availability.azimuth_sweep][inside])[0]
                           for item, rows in zip(selected, availability.azimuth_rows))


def _power_once(power: np.ndarray, azimuths: np.ndarray, period: float) -> np.ndarray:
    """Blank the second look of a direction wherever its first look is valid."""

    return count_once(power, azimuths, period,
                      valid=lambda look: np.isfinite(look) & (look >= 0.0))


def repeated_look_warnings(
    datasets: Sequence[NamedGrid | tuple[str, RcsGrid]],
    *,
    elevation: float,
    polarization: PolarizationSelection,
    frequencies: Sequence[float] | None = None,
    azimuth_band: tuple[float, float] | None = None,
    tol: float = 1.0e-6,
) -> tuple[str, ...]:
    """Report datasets whose two looks in one direction, 0 and 360, differ."""

    selected = _coerce_named_grids(datasets)
    available = get_plot_availability(selected, tol=tol, evaluate_phase=False)
    azimuth_rows = (
        [_all_looks(item.grid, rows)[0] for item, rows in zip(selected, available.azimuth_rows)]
        if azimuth_band is None else _rows_in_band(selected, available, azimuth_band)[1]
    )
    polarizations = _requested_polarizations(polarization, available.polarizations)
    rows = [slice(None)] * len(selected) if frequencies is None else available.rows_of_frequencies(frequencies)
    notes = []
    for item, azimuth_indices, frequency_indices in zip(selected, azimuth_rows, rows):
        grid = item.grid
        note = repeat_note(
            grid,
            azimuth_indices,
            [_exact_index(grid.elevations, elevation, tol=tol, axis_name="elevation", dataset_name=item.name)],
            frequency_indices,
            [_exact_index(grid.polarizations, value, tol=0.0, axis_name="polarization",
                          dataset_name=item.name) for value in polarizations],
        )
        if note:
            notes.append(f"{item.name}: {note}")
    if len(notes) > 3:
        notes[3:] = [f"The same is true of {len(notes) - 3} more dataset(s)."]
    return tuple(notes)


def _power_percentile_columns(
    values: np.ndarray, percentile: float, *, interpolate: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """Score valid linear powers, retaining zeros and all-missing frequencies.

    Also return how many samples of each frequency are valid.
    """

    matrix = np.asarray(values, dtype=float)
    if matrix.ndim != 2:
        raise ValueError("Azimuth-band percentile input must be a 2-D sample matrix.")
    return reduce_power(
        matrix,
        {"mode": "percentile", "percentile": percentile, "interpolate": interpolate},
    )


def build_frequency_spec(
    datasets: Sequence[NamedGrid | tuple[str, RcsGrid]],
    *,
    azimuth: float | None,
    elevation: float,
    polarization: str,
    quantity: Quantity = "magnitude",
    angle_display_unit: str = "deg",
    frequency_display_unit: str = "GHz",
    azimuth_band: tuple[float, float] | None = None,
    azimuth_percentile: float | None = None,
    azimuth_interpolate: bool = False,
    y_limits: tuple[float, float] | None = None,
    show_legend: bool = True,
    tol: float = 1.0e-6,
) -> PlotSpec:
    """Build one frequency sweep for one polarization.

    With no band arguments, the result is the historical exact azimuth cut.
    When ``azimuth_band`` and ``azimuth_percentile`` are supplied, each plotted
    point is that percentile across the identical common stored azimuth
    samples in the inclusive band.  A direction stored twice counts once: its
    first stored sample is used, and the repeat only replaces a missing one.
    Magnitude percentiles are sample-weighted and calculated in linear power
    before conversion to the displayed RCS unit. Valid zero power contributes
    to the score. The default selects the nearest-rank sample;
    ``azimuth_interpolate=True`` interpolates between sorted powers. Phase
    percentiles are rejected because ordinary percentiles are not meaningful
    for wrapped phase.
    """

    selected = _coerce_named_grids(datasets)
    availability = get_plot_availability(
        selected,
        tol=tol,
        evaluate_phase=str(quantity).strip().lower() == "phase",
    )
    plot_quantity = _validate_quantity(quantity, availability)
    angle_unit = _display_angle_unit(angle_display_unit)
    frequency_unit = _display_frequency_unit(frequency_display_unit)
    limits = _normalize_y_limits(y_limits)
    reference = selected[0].grid
    native_azimuth_unit = _angle_unit(reference, "azimuth")
    native_elevation_unit = _angle_unit(reference, "elevation")
    native_frequency_unit = _frequency_unit(reference)
    band_request = _normalize_azimuth_band(azimuth_band, azimuth_percentile)
    if band_request is None:
        if azimuth is None:
            raise ValueError("Select an exact azimuth or enable an azimuth band.")
        azimuth_rows = availability.rows_of_azimuth(azimuth)
        band_directions = 0
    else:
        if azimuth is not None:
            raise ValueError(
                "Choose either an exact azimuth or an azimuth percentile band, not both."
            )
        if plot_quantity == "phase":
            raise ValueError(
                "Azimuth-band percentiles are unavailable for wrapped phase; "
                "use an exact azimuth phase cut."
            )
        selected_band_azimuths, azimuth_rows = _rows_in_band(selected, availability, band_request[0])
        band_period = azimuth_period(reference)
        band_directions = len(distinct_directions(selected_band_azimuths, band_period))
    _exact_index(
        availability.elevations,
        elevation,
        tol=tol,
        axis_name="common elevation",
        dataset_name="selected overlays",
    )
    requested_polarizations = _requested_polarizations(
        polarization,
        availability.polarizations,
    )
    if len(requested_polarizations) != 1:
        raise ValueError(
            "build_frequency_spec creates one polarization plot; use "
            "build_frequency_specs for 'VV and HH'."
        )
    requested_polarization = requested_polarizations[0]

    azimuth_display = (
        None
        if azimuth is None
        else float(_convert_angles([azimuth], native_azimuth_unit, angle_unit)[0])
    )
    elevation_display = float(
        _convert_angles([elevation], native_elevation_unit, angle_unit)[0]
    )
    primary_angle_label = "Azimuth"
    secondary_angle_label = "Elevation"
    series: list[PlotSeries] = []
    valid_counts: set[int] = set()
    for dataset, azimuth_indices in zip(selected, azimuth_rows):
        grid = dataset.grid
        elevation_index = _exact_index(
            grid.elevations,
            elevation,
            tol=tol,
            axis_name="elevation",
            dataset_name=dataset.name,
        )
        polarization_index = _exact_index(
            grid.polarizations,
            requested_polarization,
            tol=0.0,
            axis_name="polarization",
            dataset_name=dataset.name,
        )
        order = np.argsort(np.asarray(grid.frequencies, dtype=float), kind="stable")
        native_frequencies = np.asarray(grid.frequencies, dtype=float)[order]
        x = _convert_frequencies(native_frequencies, native_frequency_unit, frequency_unit)
        source = _PhaseSource(grid) if plot_quantity == "phase" else grid.power
        if band_request is None:
            raw_y = np.asarray(
                source[azimuth_indices, elevation_index, :, polarization_index],
                dtype=float,
            )[order]
            # dBke normalization is frequency dependent, so pass the
            # correspondingly sorted native frequency vector rather than one
            # representative scalar.
            y = _series_y(
                dataset,
                raw_y,
                quantity=plot_quantity,
                frequency_values=native_frequencies,
            )
        else:
            raw_band = np.asarray(
                source[azimuth_indices, elevation_index, :, polarization_index],
                dtype=float,
            )[:, order]
            power_score, valid = _power_percentile_columns(
                _power_once(raw_band, grid.azimuths[azimuth_indices], band_period),
                band_request[1], interpolate=azimuth_interpolate
            )
            valid_counts.update(valid.tolist())
            if not np.any(np.isfinite(power_score)):
                raise ValueError(
                    f"Dataset {dataset.name!r} has no valid linear-power samples "
                    "in the selected azimuth band."
                )
            # Keep a genuine zero score as -inf in the numeric result; the
            # renderer omits coordinates with no finite dB representation.
            y = grid.linear_to_default_db(
                power_score, frequency_value=native_frequencies, eps=0.0
            )
        series.append(PlotSeries.from_values(
            x, y, label=_series_label(dataset, plot_quantity, availability)
        ))

    y_label = _quantity_axis_label(selected, plot_quantity, availability)
    if band_request is None:
        azimuth_title = (
            f"{primary_angle_label} {_format_value(azimuth_display)} {angle_unit}"
        )
        azimuth_id = _format_value(azimuth_display)
    else:
        native_band, percentile = band_request
        display_band = _convert_angles(native_band, native_azimuth_unit, angle_unit)
        wrap_label = " (wrap)" if native_band[0] > native_band[1] else ""
        method_label = "interpolated" if azimuth_interpolate else "nearest rank"
        fewest, most = min(valid_counts), max(valid_counts)
        valid_label = "" if fewest == band_directions else (
            f", {fewest} valid" if fewest == most else f", {fewest} to {most} valid"
        )
        azimuth_title = (
            f"P{_format_value(percentile)} across {primary_angle_label} "
            f"[{_format_value(display_band[0])}, {_format_value(display_band[1])}] "
            f"{angle_unit}{wrap_label} "
            f"({band_directions} common samples{valid_label}; linear power, {method_label})"
        )
        azimuth_id = (
            f"band_{_format_value(display_band[0])}_"
            f"{_format_value(display_band[1])}_p{_format_value(percentile)}"
            f"_{'interpolated' if azimuth_interpolate else 'nearest_rank'}"
        )
    title = (
        f"Frequency Sweep | {azimuth_title} | "
        f"{secondary_angle_label} {_format_value(elevation_display)} "
        f"{angle_unit} | {requested_polarization}"
    )
    return PlotSpec(
        plot_id=_safe_id(
            f"frequency_{plot_quantity}_{azimuth_id}_"
            f"{_format_value(elevation_display)}_{requested_polarization}"
        ),
        kind="frequency",
        title=title,
        x_label=f"Frequency ({frequency_unit})",
        y_label=y_label,
        series=tuple(series),
        y_limits=limits,
        show_legend=bool(show_legend),
    )


def build_frequency_specs(
    datasets: Sequence[NamedGrid | tuple[str, RcsGrid]],
    *,
    azimuth: float | None,
    elevation: float,
    polarization: PolarizationSelection,
    quantity: Quantity = "magnitude",
    angle_display_unit: str = "deg",
    frequency_display_unit: str = "GHz",
    azimuth_band: tuple[float, float] | None = None,
    azimuth_percentile: float | None = None,
    azimuth_interpolate: bool = False,
    y_limits: tuple[float, float] | None = None,
    show_legend: bool = True,
    tol: float = 1.0e-6,
) -> tuple[PlotSpec, ...]:
    """Build one independent frequency plot per requested polarization."""

    selected = _coerce_named_grids(datasets)
    availability = get_plot_availability(
        selected,
        tol=tol,
        evaluate_phase=str(quantity).strip().lower() == "phase",
    )
    requested = _requested_polarizations(polarization, availability.polarizations)
    return tuple(
        build_frequency_spec(
            selected,
            azimuth=azimuth,
            elevation=elevation,
            polarization=value,
            quantity=quantity,
            angle_display_unit=angle_display_unit,
            frequency_display_unit=frequency_display_unit,
            azimuth_band=azimuth_band,
            azimuth_percentile=azimuth_percentile,
            azimuth_interpolate=azimuth_interpolate,
            y_limits=y_limits,
            show_legend=show_legend,
            tol=tol,
        )
        for value in requested
    )


__all__ = [
    "DUAL_COPOLARIZATION",
    "NamedGrid",
    "PlotAvailability",
    "PolarizationSelection",
    "build_azimuth_specs",
    "build_elevation_specs",
    "build_frequency_spec",
    "build_frequency_specs",
    "get_plot_availability",
]
