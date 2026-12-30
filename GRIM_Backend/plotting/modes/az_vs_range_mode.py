"""Azimuth vs Down-Range image — partial ISAR.

For each selected azimuth, sum over frequency to build a range profile;
stack the profiles side by side. Unlike the ISAR mode this does NOT FFT
across azimuth, so the X axis stays in degrees rather than collapsing to
a spatial cross-range coordinate.

Useful for spotting which look-angles a particular scatterer lights up at,
diagnosing range-walk before doing a full ISAR, or quickly seeing target
extent without committing to a small azimuth window.
"""
from __future__ import annotations

from functools import partial

import numpy as np
from scipy.sparse import csr_matrix

from GRIM_Backend.datasets.result_storage import allocate_result, operation_result_storage
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest, PlotResult, check_cancel
from GRIM_Backend.plotting.image_grid import native_sample_width
from GRIM_Backend.plotting.low_plots import colorbar_gap, need_height, panel_title

from GRIM_Backend.datasets.phase_conventions import mirrored_range_note, mirrors_range, plot_phase_conventions
from . import common
from .isar_mode import (
    _MAX_INTERP_COMPLEX_CELLS,
    _length_unit,
    _measured_samples,
    _next_fast_len,
    _uniform_resample_plan,
    _unit_to_hz_scale,
    _angle_values_to_degrees,
    _ifft,
    _window_array,
)
from .isar_render import set_own_limits_aside
from GRIM_Backend.isar.backprojection import _FourierAxis, _window_at
from GRIM_Backend.isar.support import C0, _spacing_table, look_steps, rounding_note, selection_without_rounding
from GRIM_Backend.datasets.periodic_azimuth import separation
from GRIM_Backend.isar.geometry import angular_bands, pool_image_peaks, attach_block_peak_probe


def _spin_band_bounds(lo_spin, hi_spin, lo: float, hi: float) -> tuple[float, float]:
    """Widen a spin-box band by half a display step and open it at range limits.

    The spins round their range and value to their display decimals, so an
    exact comparison can drop the dataset's endpoint frequency even when the
    band is left at its "full band" default.
    """
    tolerance = 0.0
    decimals = getattr(lo_spin, "decimals", None)
    if callable(decimals):
        tolerance = 0.5 * 10.0 ** -int(decimals())
    low, high = lo - tolerance, hi + tolerance
    minimum = getattr(lo_spin, "minimum", None)
    if callable(minimum) and lo <= float(minimum()):
        low = -np.inf
    maximum = getattr(hi_spin, "maximum", None)
    if callable(maximum) and hi >= float(maximum()):
        high = np.inf
    return low, high


# Padding never falls with dataset size: destinations can be disk-backed.
_RANGE_PAD_FACTOR = 4
# More frequencies than this would take seconds to move to even ones.
_MOST_EVENED_FREQUENCIES = 2001


def _range_fft_size(n_frequency: int) -> int:
    return _next_fast_len(_RANGE_PAD_FACTOR * max(int(n_frequency), 1))


def _range_scalloping_loss_db(taper, half_cell) -> float:
    """Worst loss of a peak between two range cells, where ``half_cell`` is the phase of each frequency over half a cell."""
    taper = np.asarray(taper, dtype=float)
    total = np.sum(taper, axis=-1)
    gain = abs(np.sum(taper * np.exp(1j * np.asarray(half_cell)), axis=-1)) / np.maximum(total, np.finfo(float).tiny)
    loss = np.where(total > 0, -20 * np.log10(np.maximum(gain, 1.e-12)), 0.)
    return float(np.max(loss))


class _EvenProfiles:
    """Range profiles of an even sweep by one zero-padded FFT, on ``delay`` (s, two ways)."""

    def __init__(self, frequency_hz):
        count = len(frequency_hz)
        self.size = _range_fft_size(count)
        self.delay = np.fft.fftshift(np.fft.fftfreq(self.size, d=float(np.mean(np.diff(frequency_hz)))))
        self.padding = self.size / count
        self.half_cell = np.pi * np.arange(count) / self.size

    def sum(self, samples):
        """``(sums, scale)``: the sum of each row at every delay, divided by ``scale``."""
        return np.fft.fftshift(_ifft(samples, n=self.size, axis=1), axes=1), self.size


class _UnevenProfiles:
    """Range profiles of any other sweep on ``delay`` (s, two ways): the sum of the samples at their own frequencies.

    Samples interpolated onto even frequencies read too low far from the origin,
    where the phase turns fast from one sample to the next.
    """

    def __init__(self, frequency_hz, delay):
        turns = 2.0 * np.pi * (frequency_hz - (frequency_hz[0] + frequency_hz[-1]) / 2.0)
        self.delay = delay
        cell = float(delay[1] - delay[0])
        self.padding = 1.0 / (float(np.ptp(frequency_hz)) * cell)
        self.half_cell = turns * cell / 2.0
        self.axis = _FourierAxis(self.delay)
        self.size = self.axis.size
        points, weights = self.axis.stencil(turns)
        rows = np.arange(len(points) + 1) * points.shape[1]
        self.stencil = csr_matrix((weights.astype(np.float32).ravel(), points.ravel(), rows),
                                  shape=(len(points), self.size))

    def sum(self, samples):
        """``(sums, scale)`` as from ``_EvenProfiles``."""
        return self.axis.transform(np.asarray(samples @ self.stencil, dtype=np.complex64), 1), 1


def _uneven_delays(frequency_hz, limit):
    """Range cells up to the delay ``limit`` (s), as fine as those of an even sweep."""
    cells = max(1, int(np.ceil(_RANGE_PAD_FACTOR * limit * float(np.ptp(frequency_hz)))))
    return np.linspace(-limit, limit, 2 * cells + 1)


def _evening(frequency_hz):
    """``(even frequencies, matrix)`` if the frequencies scatter around even ones, else None.

    Summed as they are, such samples show each target weakly at all ranges. But they tell what
    an even sweep would have measured, for all places that its steps tell apart: the samples
    times the matrix. The farther they lie off, the more that raises their noise, 3 dB at most.
    """
    looks = np.arange(len(frequency_hz))
    if not 2 < len(looks) <= _MOST_EVENED_FREQUENCIES:
        return None
    step, start = np.polyfit(looks, frequency_hz - frequency_hz[0], 1)
    places = (frequency_hz - frequency_hz[0] - start) / step
    if np.abs(places - looks).max() >= 0.5:
        return None
    matrix = np.linalg.inv(np.sinc(places[:, None] - looks)).T
    if np.square(matrix).sum() > 2.0 * len(looks):
        return None
    return frequency_hz[0] + start + step * looks, matrix.astype(np.float32)


def _form_range_image(history, weights, profiles):
    """Windowed range profiles in single precision, with double-precision coherent-gain accumulation.

    ``history`` holds 0 where a sample is missing, and so does ``weights``. A unit
    point on a range cell reads 1, whatever the number of cells.
    """
    weights = np.asarray(weights, dtype=np.float32)
    weighted = np.asarray(history, dtype=np.complex64) * weights
    image, scale = profiles.sum(weighted)
    gain = np.sum(weights, axis=1, dtype=np.float64) / scale
    usable = gain > 0
    np.divide(image, gain[:, None], out=image, where=usable[:, None])
    image[~usable] = np.nan + 1j * np.nan
    return image, usable


_NO_PROFILE = "No azimuth row has finite, supported phase history for range processing."


def _resized(window, count):
    """The taper ``window`` with ``count`` values."""
    return np.interp(np.linspace(0.0, 1.0, count), np.linspace(0.0, 1.0, len(window)), window)


def _supported_delays(frequency_hz, measured):
    """The two-way delay (s) up to which the frequency steps of every look tell places apart. 0 without samples."""
    looks = np.arange(len(measured), dtype=float)
    return measured.any(axis=1) / (2.0 * look_steps(looks, frequency_hz, measured)[1][1])


def _range_display_values(dataset, magnitude: np.ndarray, *, linear: bool) -> np.ndarray:
    """Convert coherent range amplitude to generic image intensity.

    A frequency IFFT does not, by itself, preserve a calibrated physical RCS
    normalization. Keep the familiar amplitude-dB scaling without claiming
    the result is dBsm/dBke.
    """

    del dataset  # retained in the public helper signature for compatibility
    intensity = np.array(magnitude, dtype=np.float32, copy=True)
    np.square(intensity, out=intensity)
    intensity[~np.isfinite(intensity)] = np.nan
    if not linear:
        np.maximum(intensity, np.float32(1.e-12), out=intensity)
        np.log10(intensity, out=intensity)
        intensity *= np.float32(10.)
    return intensity


def _range_display_grid(azimuths, ranges, image, *, azimuth_width, max_side, return_peaks=False, cancel=None):
    """Draw contiguous selected samples with shared midpoint cell boundaries.

    Normal spacing changes and regular selection strides are not missing
    sectors. Use ISAR's local-cadence gap detection to split real sectors, and
    preserve their actual cell edges during peak pooling. Native sampling
    width is only a fallback for a sector containing one sample.
    """
    azimuths = np.asarray(azimuths, dtype=float)
    ranges = np.asarray(ranges, dtype=float)
    image = np.asarray(image)
    width = float(azimuth_width)
    if max_side is None:
        max_side = max(len(ranges), 2 * len(azimuths))
    if (azimuths.ndim != 1 or not azimuths.size or not np.all(np.isfinite(azimuths))
            or np.any(np.diff(azimuths) <= 0)):
        raise ValueError("azimuth samples must be finite and strictly increasing")
    if (ranges.ndim != 1 or ranges.size < 2 or not np.all(np.isfinite(ranges))
            or np.any(np.diff(ranges) <= 0) or image.shape != (len(ranges), len(azimuths))):
        raise ValueError("range image must match its increasing range and azimuth axes")
    if not np.isfinite(width) or width <= 0 or max_side < 1:
        raise ValueError("display sampling width and size limit must be positive")

    dy = float(ranges[1] - ranges[0])
    y_edges = np.r_[ranges - dy / 2.0, ranges[-1] + dy / 2.0]
    y_starts = np.arange(0, len(ranges), max(1, int(np.ceil(len(ranges) / max_side))))
    y_edges = y_edges[np.r_[y_starts, len(ranges)]]

    sectors = angular_bands(range(len(azimuths)), azimuths)
    bounds = []
    for sector in sectors:
        centers = azimuths[sector]
        if len(centers) == 1:
            cell_edges = np.array([centers[0] - width/2, centers[0] + width/2])
        else:
            steps = np.diff(centers)
            cell_edges = np.r_[centers[0] - steps[0]/2,
                               centers[:-1] + steps/2, centers[-1] + steps[-1]/2]
        bounds.append(cell_edges)
    # A singleton's fallback width must not overlap an adjacent sector or
    # hide a gap detected from the surrounding local acquisition cadence.
    for i in range(len(sectors) - 1):
        last = azimuths[sectors[i][-1]]
        first = azimuths[sectors[i+1][0]]
        gap = first - last
        bounds[i][-1] = min(bounds[i][-1], last + gap/4)
        bounds[i+1][0] = max(bounds[i+1][0], first - gap/4)

    max_blocks = max_side - (len(sectors) - 1)
    if len(sectors) > max_blocks:
        raise ValueError("too many disconnected azimuth samples; select fewer angles")
    stride = max(1, int(np.ceil(len(azimuths) / max_blocks)))
    while sum((len(sector) + stride - 1)//stride for sector in sectors) > max_blocks:
        stride *= 2
    edges = [float(bounds[0][0])]
    column_blocks = []
    block_count = 0
    for i, (sector, cell_edges) in enumerate(zip(sectors, bounds)):
        if i:
            column_blocks.append(None)
            edges.append(float(cell_edges[0]))
        for first in range(0, len(sector), stride):
            end = min(first + stride, len(sector))
            column_blocks.append((sector[0] + first, sector[0] + end))
            edges.append(float(cell_edges[end]))
            block_count += 1
    reduced = len(y_starts) < len(ranges) or block_count < len(azimuths)
    if not reduced and all(block is not None for block in column_blocks):
        result = (np.asarray(edges), y_edges, image, False)
        return (*result, None) if return_peaks else result
    if not reduced:
        # Insert missing-angle columns without allocating native-sized peak
        # index arrays. Each displayed measured column still has one source.
        values = allocate_result((len(ranges), len(column_blocks)), image.dtype, fill=np.nan)
        for column, block in enumerate(column_blocks):
            if cancel is not None:
                cancel()
            if block is not None:
                values[:, column] = image[:, block[0]]
        result = (np.asarray(edges), y_edges, values, False)
        return (*result, None) if return_peaks else result
    values, iy, ix = pool_image_peaks(image,
        max(1, int(np.ceil(len(ranges) / max_side))), column_blocks, cancel=cancel)
    result = (np.asarray(edges), y_edges, values, reduced)
    return (*result, (ix, iy) if reduced else None) if return_peaks else result


def _range_convention(dataset, *, flip_y=False, notes=None):
    """Resolve time normalization while leaving display flips to the user."""
    time_sign, range_sign = plot_phase_conventions(dataset, notes=notes)
    if mirrors_range(time_sign, range_sign) and not flip_y and notes is not None:
        notes.append(mirrored_range_note(time_sign, range_sign, "range axis assumes", "Flip Y setting is"))
    return time_sign


def render(self) -> None:
    self.last_plot_mode = "az_vs_range"
    self._start_plot_render()
    datasets = self._selected_datasets()
    if not datasets:
        self.status.showMessage("Select a dataset before plotting.")
        return
    reference = self._preflight_plot_datasets(datasets)
    if reference is None:
        return
    flip_y_widget = getattr(self, "chk_isar_flip_y", None)
    flip_y = bool(flip_y_widget.isChecked()) if flip_y_widget is not None else False
    flip_x_widget = getattr(self, "chk_isar_flip_x", None)
    if flip_x_widget is not None and hasattr(flip_x_widget, "setEnabled"):
        flip_x_widget.setEnabled(False)
    az_indices = sorted(self._selected_indices(self.list_az))
    aperture = getattr(self, "chk_isar_aperture", None)
    if aperture is not None and aperture.isChecked() and az_indices:
        center, width = float(self.spin_isar_ap_center.value()), float(self.spin_isar_ap_width.value())
        if not np.isfinite(center) or not np.isfinite(width) or width <= 0:
            self.status.showMessage("Aperture center/width must be finite and width positive.")
            return
        degrees = _angle_values_to_degrees(reference, 'azimuth', reference.azimuths[az_indices])
        az_indices = [i for i, distance in zip(az_indices, abs(separation(degrees, center))) if distance <= width/2+1e-9]
    if not az_indices:
        self.status.showMessage("Select one or more azimuths to plot.")
        return
    freq_indices = sorted(self._selected_indices(self.list_freq))
    band = getattr(self, "chk_isar_freq_band", None)
    if band is not None and band.isChecked():
        lo, hi = float(self.spin_isar_freq_min.value()), float(self.spin_isar_freq_max.value())
        if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
            self.status.showMessage("Frequency band max must exceed min; both must be finite.")
            return
        band_lo, band_hi = _spin_band_bounds(self.spin_isar_freq_min, self.spin_isar_freq_max, lo, hi)
        freq_indices = [i for i in freq_indices if band_lo <= reference.frequencies[i] <= band_hi]
    if not freq_indices:
        self.status.showMessage("Select one or more frequencies to plot.")
        return
    if len(freq_indices) < 2:
        self.status.showMessage("Select at least 2 frequency samples for range processing.")
        return

    pol_values = self._selected_values(self.list_pol)
    elev_values = self._selected_values(self.list_elev)
    if not len(pol_values) or not len(elev_values):
        self.status.showMessage("Select one or more elevations and polarizations to plot.")
        return

    selected = {"azimuth": reference.azimuths[az_indices],
                "frequency": reference.frequencies[freq_indices], "elevation": elev_values}
    plans, skipped = [], []
    for name, dataset in datasets:
        indices = {axis: self._axis_selection_for_dataset(reference, dataset, axis, values)
                   for axis, values in selected.items()}
        if any(ids is None for ids in indices.values()):
            skipped.append(name)
            continue
        for axis, attr in (("azimuth", "azimuths"), ("frequency", "frequencies")):
            values = common.selected_axis_values(reference, dataset, axis, indices[axis], selected[axis])
            order = np.argsort(values)
            if not np.all(np.isfinite(values)) or np.any(np.diff(values[order]) <= 0):
                self.status.showMessage(f"{name}: {axis} samples must be finite and strictly increasing.")
                return
            indices[axis] = np.asarray(indices[axis])[order]
        for pol in pol_values:
            pol_ids = self._indices_for_values(dataset.polarizations, [pol], tol=0.)
            if pol_ids is None:
                skipped.append(f"{name}/{pol}")
                continue
            for elev_idx in indices["elevation"]:
                plans.append(PlotPlan(name, dataset,
                    (indices["azimuth"], [elev_idx], indices["frequency"], pol_ids)))
    if not plans:
        self._show_plot_status("No compatible selected data for Az vs Down-Range. " + ", ".join(skipped))
        return
    if len(plans) > common.MAX_WATERFALL_PANELS:
        self.status.showMessage(f"Plot blocked: selection creates {len(plans)} panels; select fewer datasets, elevations, or polarizations.")
        return

    units_combo = getattr(self, "combo_isar_units", None)
    unit_name, unit_scale = _length_unit(units_combo.currentText() if units_combo else "in")
    window_control = getattr(self, "combo_isar_window", None)
    window_options = {"window": window_control.currentText()} if window_control is not None else {
        "window_arrays": [self._isar_window(len(_frequency_plan(plan)[-1]["target"])) for plan in plans]}
    request = PlotRequest("az_vs_range", reference, tuple(plans),
        scale=self._plot_scale_mode(), options={**window_options,
            "unit_name": unit_name, "unit_scale": unit_scale,
            "flip_y": flip_y, "skipped": skipped},
        selectors={"azimuth": selected["azimuth"]})

    def publish(result):
        _display(self, result)

    return self._submit_plot_preparation(request,
        lambda cancel: prepare_azimuth_range(request, cancel), publish,
        cells=sum(len(plan.selection[0]) * len(plan.selection[2]) for plan in plans))


def _stored_frequencies_hz(dataset):
    return np.asarray(dataset.frequencies, dtype=float) * _unit_to_hz_scale(str(dataset.units.get("frequency", "")))


def _frequency_plan(plan):
    azimuth, _, frequency, _ = plan.selection
    # An even sweep stored with few decimals was measured at the even frequencies.
    freq_hz, rounding = selection_without_rounding(_stored_frequencies_hz(plan.dataset), frequency)
    unit = common.axis_unit(plan.dataset, "frequency")
    notes = [rounding_note("frequencies", rounding / _unit_to_hz_scale(unit), f" {unit}")] if rounding > 0.0 else []
    return freq_hz, notes, _uniform_resample_plan(freq_hz,
        max_output_samples=max(len(frequency), _MAX_INTERP_COMPLEX_CELLS // max(len(azimuth), 1)))


def prepare_azimuth_range(request, cancel=None, *, batch_bytes=8 * 1024**2):
    """Prepare every selected dataset/elevation/polarization in bounded batches."""
    if len(request.plans) > common.MAX_WATERFALL_PANELS:
        raise ValueError("select fewer datasets, elevations, or polarizations")
    frequency_plans = []
    for plan in request.plans:
        check_cancel(cancel)
        sampling = _frequency_plan(plan)
        frequency_plans.append(sampling)
    panels = []
    for index, (plan, (freq_hz, notes, sampling)) in enumerate(zip(request.plans, frequency_plans)):
        check_cancel(cancel)
        panels.append(_prepare_panel(request, plan, freq_hz, notes, sampling, index, cancel, batch_bytes))
    return PlotResult(request, panels, skipped=request.options.get("skipped", []))


def _prepare_panel(request, plan, freq_hz, metadata_notes, frequency_plan, index, cancel, batch_bytes):
    """Form the range profiles of one panel."""
    dataset = plan.dataset
    flip_y = bool(request.options.get("flip_y", False))
    time_sign = _range_convention(dataset, flip_y=flip_y, notes=metadata_notes)
    if dataset.phase_coverage() == "none":
        # Zero-power cells of power-only data read as 0+0j and would pass the
        # usable-row check below without any real phase history.
        raise ValueError("Range processing requires phase; this dataset stores power only.")
    azimuth, elevation, frequency, polarization = plan.selection
    az_values = common.selected_axis_values(
        request.reference, dataset, "azimuth", azimuth, request.selectors.get("azimuth"))
    measured = _measured_samples(dataset, azimuth, frequency, elevation[0], polarization[0],
                                 cancel_check=lambda: bool(check_cancel(cancel)))
    if np.count_nonzero(measured.any(axis=0)) < 2:
        raise ValueError(_NO_PROFILE)
    limits = _supported_delays(freq_hz, measured)
    even = not frequency_plan["info"]["resampled"]
    evening = None if even else _evening(freq_hz)
    profiles = _EvenProfiles(freq_hz) if even else _UnevenProfiles(freq_hz, _uneven_delays(freq_hz, float(limits.max())))
    window = request.options.get("window_array")
    if "window_arrays" in request.options:
        window = request.options["window_arrays"][index]
    if even:
        window = _window_array(request.options["window"], len(freq_hz)) if window is None else np.asarray(window)
    else:
        taper = partial(_window_array, request.options["window"]) if window is None else partial(_resized, window)
        window = _window_at(taper, freq_hz)
    if evening is not None:
        evened_profiles, evened_window = _UnevenProfiles(evening[0], profiles.delay), taper(len(freq_hz))
    # Each part of the band has its share, whatever its steps are. In an even sweep, all weights are 1.
    spacing, which = _spacing_table(freq_hz, measured)
    # One full frequency vector is unavoidable; all additional azimuth rows
    # stay within this scratch target regardless of the total image size.
    rows = max(1, int(batch_bytes) // max(1, 128 * len(frequency) + 24 * profiles.size))
    any_usable, missing_profiles, scalloping_loss = False, 0, 0.0
    check_cancel(cancel)
    with operation_result_storage("auto", ram_budget_bytes=16 * 1024**2):
        display = allocate_result((len(azimuth), len(profiles.delay)), np.float32)
        for first in range(0, len(azimuth), rows):
            check_cancel(cancel)
            history = dataset.rcs_slice(np.ix_(azimuth[first:first + rows], elevation,
                                               frequency, polarization))[:, 0, :, 0]
            if time_sign == "-jwt":
                np.conjugate(history, out=history)
            valid = np.isfinite(history)
            history = np.where(valid, history, 0.0).astype(np.complex64)
            weights = valid * window
            if len(spacing) > 1:
                weights = weights * spacing[which[first:first + rows]]
            whole = valid.all(axis=1) if evening is not None else np.zeros(len(history), bool)
            if not whole.any():
                image, usable = _form_range_image(history, weights, profiles)
            else:
                evened = history.real @ evening[1] + 1j * (history.imag @ evening[1])
                image, usable = _form_range_image(evened, np.broadcast_to(evened_window, evened.shape), evened_profiles)
                if not whole.all():
                    image[~whole], usable[~whole] = _form_range_image(history[~whole], weights[~whole], profiles)
            scalloping_loss = max(scalloping_loss, _range_scalloping_loss_db(weights, profiles.half_cell))
            any_usable = any_usable or bool(np.any(usable))
            missing_profiles += int(np.count_nonzero(~usable))
            magnitude = np.abs(image)
            display[first:first + rows] = _range_display_values(dataset, magnitude, linear=request.scale == "linear")
            del history, valid, weights, image, magnitude
        if not any_usable:
            raise ValueError(_NO_PROFILE)
        delay = profiles.delay
        # Farther out than its steps support, a look would show a target again.
        distance, limits = np.abs(delay), limits + (delay[1] - delay[0]) / 2.0
        shown = np.flatnonzero(distance <= limits.max())
        for look in np.flatnonzero(limits < distance.max()):
            display[look, distance > limits[look]] = np.nan
        delay, display = delay[shown[0]:shown[-1] + 1], display[:, shown[0]:shown[-1] + 1]
        ranges = delay * (C0 / 2.0 * request.options["unit_scale"])
        if flip_y:
            display = display[:, ::-1]
            ranges = -ranges[::-1]
        xe, ye, drawn, reduced, peaks = _range_display_grid(az_values, ranges, display.T,
            azimuth_width=request.options.get("azimuth_width", native_sample_width(request.reference, dataset, "azimuth")), max_side=None,
            return_peaks=True, cancel=lambda: check_cancel(cancel))
        check_cancel(cancel)
        return dict(x_edges=xe, y_edges=ye, display_for_plot=drawn,
            display=display, decimated=reduced, peak_indices=peaks,
            range_axis=ranges, az_values=az_values, freq_hz=_stored_frequencies_hz(dataset)[frequency],
            frequency_sampling=dict(frequency_plan["info"]), range_fft_size=profiles.size,
            range_padding_factor=profiles.padding,
            azimuth_gap_count=len(angular_bands(range(len(az_values)), az_values)) - 1,
            missing_profile_count=missing_profiles,
            metadata_notes=metadata_notes,
            time_convention_conjugated=time_sign == "-jwt",
            source_coordinate_convention="canonical_slant",
            range_scalloping_loss_db=scalloping_loss)


def _display(self, result):
    request, panels = result.request, result.items
    self._remove_colorbar()
    release_native = getattr(self, "_release_native_plot_samples", None)
    if callable(release_native):
        release_native()
    self.plot_figure.clear()
    self.plot_figure.set_facecolor(self._current_plot_bg())
    self.plot_figure.set_layout_engine("constrained")
    columns = min(3, int(np.ceil(np.sqrt(len(panels)))))
    slots = self.plot_figure.subplots(int(np.ceil(len(panels) / columns)), columns, squeeze=False).ravel()
    axes = list(slots[:len(panels)])
    for extra in slots[len(panels):]:
        self.plot_figure.delaxes(extra)
    self.plot_axes, self.plot_ax = axes, axes[0]
    need_height(self.plot_figure, axes, 170)
    shared = self.chk_colorbar_shared.isChecked()
    set_own_limits_aside(self)
    zmin, zmax = self.spin_plot_zmin.value(), self.spin_plot_zmax.value()
    images = [p["display_for_plot"] for p in panels]
    automatic = [common.automatic_color_limits(chosen, linear=self._plot_scale_is_linear())
                 for chosen in ([images] if shared else [[image] for image in images])]
    meshes = []
    for index, (ax, plan, panel) in enumerate(zip(axes, request.plans, panels)):
        self._style_axes(ax)
        limits = (zmin, zmax) if zmin < zmax else automatic[0 if shared else index]
        meshes.append(_draw_panel(self, request, plan, panel, ax, *(limits or (None, None))))
    # Retain the first artist for existing callers; discover all artists from
    # the current axes when changing shared limits or image styling.
    self._az_vs_range_mesh = meshes[0]
    if self.chk_colorbar.isChecked():
        self.plot_colorbars = ([self.plot_figure.colorbar(meshes[-1], ax=axes, **colorbar_gap(axes))] if shared else
            [self.plot_figure.colorbar(mesh, ax=ax) for mesh, ax in zip(meshes, axes)])
        for colorbar in self.plot_colorbars:
            self._apply_colorbar_ticks(colorbar)
            colorbar.set_label("Range image intensity (linear, a.u.)" if self._plot_scale_is_linear()
                               else "Range image intensity (dB re 1 a.u.)", color=self._current_plot_text())
            colorbar.ax.tick_params(colors=self._current_plot_text())
    for spin, value in ((self.spin_plot_xmin, min(p["x_edges"][0] for p in panels)),
                        (self.spin_plot_xmax, max(p["x_edges"][-1] for p in panels)),
                        (self.spin_plot_ymin, min(p["y_edges"][0] for p in panels)),
                        (self.spin_plot_ymax, max(p["y_edges"][-1] for p in panels))):
        blocked = spin.blockSignals(True)
        common.set_spin_value(spin, float(value))
        spin.blockSignals(blocked)
    self._apply_plot_limits()
    if any(p["decimated"] for p in panels):
        self._note_plot_render("Large range image was peak-preserving display-decimated for responsive "
            "interaction; narrow the selected axes for full display resolution.")
    notes = []
    for plan, panel in zip(request.plans, panels):
        sampling = panel["frequency_sampling"]
        details = list(panel.get("metadata_notes", ()))
        details.append(f"full grid; FFT padding {panel['range_padding_factor']:.2f}×; "
                       f"sampled-peak loss ≤{panel['range_scalloping_loss_db']:.3f} dB for the weighted support")
        if sampling["resampled"]:
            details.append(f"uneven frequency steps (spread {sampling['non_uniformity']*100:.1f}%)")
        if sampling["gap_count"]:
            details.append(f"{sampling['gap_count']} missing frequency band(s) left out "
                           f"({100 * sampling['unsupported_fraction']:.1f}% of the band)")
        if panel["azimuth_gap_count"]:
            details.append(f"{panel['azimuth_gap_count']} detected azimuth gap(s) shown blank")
        if panel["missing_profile_count"]:
            details.append(f"{panel['missing_profile_count']} azimuth profile(s) without usable phase history shown blank")
        if details:
            notes.append(f"{plan.name}: " + "; ".join(details))
    if request.options.get("flip_y", False):
        notes.append("range mirrored (Flip Y)")
    if result.skipped:
        notes.append("Skipped: " + ", ".join(result.skipped))
    self._last_az_vs_range_generation = getattr(self, "_plot_render_generation", 0)
    self._show_plot_status(f"Az vs Down-Range updated ({len(panels)} panel(s))." +
                           (" — " + " | ".join(dict.fromkeys(notes)) if notes else ""), drawn=True)


def _draw_panel(self, request, plan, panel, ax, vmin, vmax):
    dataset, reference = plan.dataset, request.reference
    elev_idx, pol_idx = int(plan.selection[1][0]), int(plan.selection[3][0])
    unit_name = request.options["unit_name"]
    source_name = plan.name
    x_edges, y_edges = panel["x_edges"], panel["y_edges"]
    display, display_for_plot = panel["display"], panel["display_for_plot"]
    decimated, peak_indices = panel["decimated"], panel["peak_indices"]
    range_axis, az_values, freq_hz = panel["range_axis"], panel["az_values"], panel["freq_hz"]
    color_options = dict(cmap=self._effective_colormap(), vmin=vmin, vmax=vmax)
    uniform_edges = all(np.allclose(np.diff(edges), np.diff(edges)[0], rtol=1e-6, atol=0)
                        for edges in (x_edges, y_edges))
    if uniform_edges:
        mesh = ax.imshow(
            display_for_plot,
            extent=[x_edges[0], x_edges[-1], y_edges[0], y_edges[-1]],
            origin="lower", aspect="auto", interpolation="nearest", **color_options,
        )
    else:
        mesh = ax.pcolormesh(
            x_edges, y_edges, display_for_plot, shading="flat", rasterized=True,
            edgecolors="none", antialiased=False, snap=True,
            **color_options,
        )

    mesh._grim_rectilinear_data = (x_edges, y_edges, display_for_plot)
    self._mark_datasets(mesh, dataset)
    from GRIM_Backend.plotting.image_analysis import ImageRecord, compact_metadata
    mesh._grim_image_record = ImageRecord(
        f"{source_name} | Azimuth–Down-Range | {dataset.polarizations[pol_idx]} | El {dataset.elevations[elev_idx]:g}",
        (x_edges[:-1]+x_edges[1:])/2 if decimated else az_values,
        (y_edges[:-1]+y_edges[1:])/2 if decimated else range_axis,
        display_for_plot if decimated else display.T,
        "azimuth", "range", self._plot_axis_unit(reference,"azimuth"), unit_name,
        "range_profile_intensity", "linear" if self._plot_scale_is_linear() else "dB",
        logarithmic=not self._plot_scale_is_linear(),
        notes=tuple(panel.get("metadata_notes", ())) + (
            ("Overview block maxima: cuts/ROI/differences use displayed blocks.",) if decimated else ()),
        metadata={"kind":"az_vs_range", "source_name":source_name,
            "polarization":str(dataset.polarizations[pol_idx]),
            "frequency_values_hz":freq_hz.tolist(),
            "remaining_selection":("elevation",float(dataset.elevations[elev_idx]),common.axis_unit(dataset,"elevation")),
            "source_units":compact_metadata(dataset.units),
            "source_metadata":compact_metadata(dataset.extra),
            "azimuth_gap_count":panel["azimuth_gap_count"],
            "missing_profile_count":panel["missing_profile_count"],
            "range_fft_size":panel["range_fft_size"],
            "range_padding_factor":panel["range_padding_factor"],
            "range_pixel_pitch":float(range_axis[1]-range_axis[0]),
            "range_scalloping_loss_db":panel["range_scalloping_loss_db"],
            "range_geometry":"slant",
            "source_coordinate_convention":panel["source_coordinate_convention"],
            "range_mirrored":bool(request.options.get("flip_y", False)),
            "time_convention_conjugated":panel["time_convention_conjugated"],
            "metadata_notes":panel.get("metadata_notes", [])})
    if peak_indices is not None:
        attach_block_peak_probe(mesh, x_edges, y_edges, az_values, range_axis, *peak_indices)
    ax.set_xlabel(self._plot_axis_label(reference, "azimuth"))
    elevation_deg = float(_angle_values_to_degrees(dataset, "elevation", [dataset.elevations[elev_idx]])[0])
    range_label = "Slant Down-Range" if abs(elevation_deg) > 1.e-8 else "Down-Range"
    ax.set_ylabel(f"{range_label} ({unit_name})")
    elev_value = common.values_for_display(reference, dataset, "elevation", [dataset.elevations[elev_idx]])[0]
    elev_name = self._plot_axis_name(reference, "elevation")
    elev_unit = self._plot_axis_unit(reference, "elevation")
    pol_value = dataset.polarizations[pol_idx]
    details = f"{elev_name} {elev_value:g} {elev_unit}", f"Pol {pol_value}"
    title = f"{source_name}\n{' | '.join(details)}"
    if len(request.plans) > 1:
        ax._grim_panel_name, title = f"{source_name}, {details[0]}", panel_title(source_name, details)
    ax.set_title(title, color=self._current_plot_text())

    return mesh
