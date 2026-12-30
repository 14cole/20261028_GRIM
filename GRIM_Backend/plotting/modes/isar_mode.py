from __future__ import annotations

from collections import OrderedDict
import hashlib
import os
import re
import threading
import time
import weakref

import numpy as np
from scipy.ndimage import affine_transform

from . import common
from GRIM_Backend.datasets.periodic_azimuth import repeated_directions, unwrap as _unwrap_degrees
from GRIM_Backend.datasets.parallel_blocks import run_tiles, scaled_cells
from GRIM_Backend.isar.geometry import angular_bands, angular_sublooks, aperture_bands, aperture_indices
from GRIM_Backend.isar.interpolation import cartesian_pair, keystone_pair, plan_cache_bytes, resample_pair
from GRIM_Backend.isar.quality import (
    plan_isar, image_contract, psf_metrics, scene_extents, cartesian_support_scale, ENGINE_VERSION,
    COMPOSITE_LOOK_DEGREES, aperture_mode as normalize_aperture_mode,
)
from GRIM_Backend.isar.support import (is_supported, look_limits, missing_steps, rounding_note,
                                       selection_without_rounding, spacing_summary, supported_area,
                                       supported_half_extents, supported_outline)
from GRIM_Backend.isar.memory import (
    BATCH_BYTES, compute_memory_policy, current_memory_policy, resolve_memory_limit,
)
from GRIM_Backend.datasets.result_storage import (
    allocate_result, operation_result_storage, result_blocks,
)
from GRIM_Backend.datasets.storage import raw_coverage_scope
from GRIM_Backend.datasets.phase_conventions import (
    RANGE_PHASE_METADATA_KEYS as _ISAR_RANGE_PHASE_METADATA_KEYS,
    mirrored_range_note,
    mirrors_range,
    plot_phase_conventions,
    metadata_is_unspecified,
)

try:  # scipy.fft is multithreaded and preserves single precision
    from scipy import fft as _sp_fft
except ImportError:  # pragma: no cover - scipy is normally present
    _sp_fft = None


_FFT_WORKERS = int(os.environ.get("GRIM_FFT_WORKERS", "-1"))


def _ifft(a: np.ndarray, n: int, axis: int) -> np.ndarray:
    if _sp_fft is not None:
        return _sp_fft.ifft(a, n=n, axis=axis, workers=_FFT_WORKERS)
    return np.fft.ifft(a, n=n, axis=axis)


def _unit_to_hz_scale(unit: str) -> float:
    unit = unit.strip().lower()
    if unit == "hz":
        return 1.0
    if unit == "khz":
        return 1e3
    if unit == "mhz":
        return 1e6
    if unit == "ghz":
        return 1e9
    raise ValueError(
        f"unsupported frequency unit {unit!r}; expected Hz, kHz, MHz, or GHz"
    )


def _angle_values_to_degrees(dataset, axis: str, values) -> np.ndarray:
    """Normalize native degree/radian axes before ISAR trigonometry."""

    return common.convert_axis_values(
        values, axis, common.axis_unit(dataset, axis), "deg"
    )


_LENGTH_UNIT_FACTORS = {
    "m": 1.0,
    "in": 1.0 / 0.0254,
    "ft": 1.0 / 0.3048,
}

_ISAR_WINDOW_NAMES = (
    "Hanning",
    "Hamming",
    "Blackman",
    "Blackman-Harris",
    "Kaiser β=15",
    "Rectangular",
)
_ISAR_WINDOW_LOOKUP = {name.casefold(): name for name in _ISAR_WINDOW_NAMES}
_ISAR_WINDOW_LOOKUP["kaiser beta=15"] = "Kaiser β=15"

_MAX_INTERP_AZIMUTH_SAMPLES = 1_000_000
_MAX_INTERP_COMPLEX_CELLS = 16_000_000


def _length_unit(name: str | None) -> tuple[str, float]:
    key = str(name).strip().lower() if name is not None else ""
    if key not in _LENGTH_UNIT_FACTORS:
        expected = ", ".join(_LENGTH_UNIT_FACTORS)
        raise ValueError(
            f"unsupported ISAR length unit {name!r}; expected one of: {expected}"
        )
    return key, _LENGTH_UNIT_FACTORS[key]


def _window_name(name: str) -> str:
    """Return the canonical public ISAR taper name or reject a typo."""

    key = str(name).strip().casefold()
    if key not in _ISAR_WINDOW_LOOKUP:
        # Keep public exception text ASCII-safe for Windows batch/headless
        # consoles even though the GUI's canonical Kaiser label uses beta.
        expected = ", ".join(
            value.replace("β", "beta") for value in _ISAR_WINDOW_NAMES
        )
        raise ValueError(
            f"unsupported ISAR window {name!r}; expected one of: {expected}"
        )
    return _ISAR_WINDOW_LOOKUP[key]




def _interpolation_support(
    source: np.ndarray,
    target: np.ndarray,
    *,
    periodic_degrees: bool = False,
) -> tuple[np.ndarray, dict]:
    """Identify target samples supported by a nearby measured interval.

    Targets exactly coincident with a source sample are always supported.
    Intervals much wider than those around them (see ``missing_steps``)
    are holes, not interpolation support.  The returned mask is therefore a
    measurement-operator mask, not merely an interpolation-domain check.
    """

    source = np.asarray(source, dtype=float)
    target = np.asarray(target, dtype=float)
    if source.ndim != 1 or target.ndim != 1 or source.size < 2:
        raise ValueError("gap-aware interpolation requires 1-D axes with at least 2 samples")
    if not np.all(np.isfinite(source)) or np.any(np.diff(source) <= 0.0):
        raise ValueError("gap-aware interpolation source must be finite and strictly increasing")

    if periodic_degrees:
        source_eval = np.concatenate((
            [source[-1] - 360.0], source, [source[0] + 360.0],
        ))
        target_eval = source[0] + np.mod(target - source[0], 360.0)
    else:
        source_eval = source
        target_eval = target

    diffs = np.diff(source_eval)
    nominal, spread = spacing_summary(diffs)
    scale = max(float(np.max(np.abs(source_eval))), 1.0)
    gaps = missing_steps(diffs, scale)
    exact_tolerance = max(nominal * 1.0e-7, np.finfo(float).eps * scale * 32.0)

    right = np.searchsorted(source_eval, target_eval, side="left")
    right_clip = np.clip(right, 0, source_eval.size - 1)
    left_clip = np.clip(right - 1, 0, source_eval.size - 1)
    exact = (
        np.abs(target_eval - source_eval[right_clip]) <= exact_tolerance
    ) | (
        np.abs(target_eval - source_eval[left_clip]) <= exact_tolerance
    )
    between = (right > 0) & (right < source_eval.size)
    bridge = np.zeros(target.size, dtype=bool)
    bridge[between] = ~gaps[right[between] - 1]
    support = exact | (between & bridge)

    positive_diffs = diffs[diffs > exact_tolerance]
    largest_gap = float(np.max(positive_diffs)) if positive_diffs.size else 0.0
    info = {
        "non_uniformity": float(spread),
        "nominal_step": float(nominal),
        "largest_gap": largest_gap,
        "gap_count": int(np.count_nonzero(gaps)),
        "unsupported_fraction": float(np.mean(~support)) if support.size else 0.0,
    }
    return support, info


def _uniform_resample_plan(
    values: np.ndarray,
    *,
    max_output_samples: int | None = None,
    rel_tol: float = 1.0e-3,
) -> dict:
    """Build a uniform target axis and an honest measurement-support mask."""

    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or values.size < 2:
        raise ValueError("uniform ISAR resampling requires at least 2 axis samples")
    if not np.all(np.isfinite(values)) or np.any(np.diff(values) <= 0.0):
        raise ValueError("axis samples must be finite and strictly increasing")

    diffs = np.diff(values)
    nominal, spread = spacing_summary(diffs)
    gaps = missing_steps(diffs, np.abs(values).max())
    if spread < rel_tol and not np.any(gaps):
        target = values
    elif np.any(gaps):
        # Preserve the local acquired cadence so samples on either side of a
        # missing sector are retained.  The sector itself is zero-weighted by
        # the support mask below.
        required_intervals = float(values[-1] - values[0]) / nominal
        effective_limit = (
            _MAX_INTERP_AZIMUTH_SAMPLES
            if max_output_samples is None else int(max_output_samples)
        )
        if (
            not np.isfinite(required_intervals)
            or required_intervals + 1.0 > effective_limit
        ):
            largest = float(np.max(diffs))
            requested = (
                "an unbounded number of"
                if not np.isfinite(required_intervals)
                else f"approximately {int(np.ceil(required_intervals)) + 1:,}"
            )
            raise ValueError(
                f"disjoint samples contain a {largest:g} gap "
                f"({largest / nominal:.1f}x nominal {nominal:g}); preserving "
                f"the missing sector would require {requested} uniform "
                "samples. Select one contiguous band/aperture instead"
            )
        intervals = max(values.size - 1, int(np.rint(required_intervals)))
        target_count = intervals + 1
        if target_count > effective_limit and target_count > values.size:
            largest = float(np.max(diffs))
            raise ValueError(
                f"disjoint samples contain a {largest:g} gap "
                f"({largest / nominal:.1f}x nominal {nominal:g}); preserving "
                f"the missing sector would require {target_count:,} uniform "
                "samples. Select one contiguous band/aperture instead"
            )
        target = np.linspace(values[0], values[-1], target_count)
    else:
        target = np.linspace(values[0], values[-1], values.size)

    support, info = _interpolation_support(values, target)
    info["resampled"] = not (
        target.shape == values.shape and np.array_equal(target, values)
    )
    return {"target": target, "support": support, "info": info}




def _window_array(name: str, n: int) -> np.ndarray:
    """Aperture window by combo-box name. Module-level and Qt-free so the
    worker thread can build windows without touching widgets (the mixin's
    `_isar_window` delegates here after reading the combo on the GUI thread)."""
    name = _window_name(name)
    # Hann/Blackman evaluate to all zeros at n=2, which makes a perfectly
    # valid minimum-size aperture look like zero weighted coverage.  There is
    # no meaningful endpoint taper with only two samples, so use rectangular.
    if n <= 2:
        return np.ones(n)
    if name == "Hamming":
        return np.hamming(n)
    if name == "Blackman":
        return np.blackman(n)
    if name == "Blackman-Harris":
        # 4-term Blackman-Harris, peak sidelobe ~ -92 dB.
        x = 2.0 * np.pi * np.arange(n) / (n - 1)
        return (
            0.35875
            - 0.48829 * np.cos(x)
            + 0.14128 * np.cos(2.0 * x)
            - 0.01168 * np.cos(3.0 * x)
        )
    if name.startswith("Kaiser"):
        # Kaiser β=15 — peak sidelobe ~ -110 dB.
        return np.kaiser(n, 15.0)
    if name == "Rectangular":
        return np.ones(n)
    return np.hanning(n)


def _fft_size(n: int) -> int:
    """Four samples per native FFT bin, independent of image size."""
    return _next_fast_len(max(4 * int(n), 256))


def _next_fast_len(n: int) -> int:
    """Smallest 5-smooth number (2^a·3^b·5^c) >= n — the FFT sizes pocketfft
    computes fastest (numpy has no next_fast_len; scipy's isn't a dependency)."""
    if n <= 6:
        return max(n, 1)
    best = 1 << (n - 1).bit_length()          # next power of two always works
    p5 = 1
    while p5 < best:
        p35 = p5
        while p35 < best:
            q = p35
            while q < n:                       # smallest p35·2^k >= n
                q <<= 1
            best = min(best, q)
            p35 *= 3
        p5 *= 5
    return best


def _compute_band_polar_format(
    window_name: str,
    rcs_polar: np.ndarray,
    theta: np.ndarray,
    freq_hz: np.ndarray,
    df: float,
    unit_scale: float,
    *,
    sample_weights: np.ndarray | None = None,
    elevation_deg: float = 0.0,
    cancel_check=None,
    apply_sample_weights: bool = False,
):
    """Form the Fourier image from the caller's prepared sector grid.

    Fast PFA first aligns cross-range spatial frequency but retains a
    small-angle range-curvature approximation. Accurate PFA first regrids both
    Cartesian spatial-frequency axes. This IFFT stage alone does not make raw
    angle/frequency data Cartesian and is not a full-circle reconstruction.
    Wide coherent apertures are handled by the native backprojection path.

    Both axes are zero-padded to at least four times their sample counts (with a floor for display
    smoothness). Padding never changes the scene extent — only the pixel
    pitch — and the pad-ratio rescale below keeps amplitudes on the
    canonical unpadded `1 / (n_az · n_freq)` ifft2 convention, so absolute
    dB values line up with other FFT-based tools without an offset.

    np.fft.ifft's `exp(+j·2π·m·n/N)` kernel matches the physics convention
    `S(θ, f) ∝ exp(-j·2k·r)`, so peak positions land at +(x, y).
    """
    n_az = theta.size
    n_freq = freq_hz.size
    if _cancel_requested(cancel_check):
        return "ISAR computation superseded."

    # Single precision throughout: halves memory traffic on 0.01°-step files
    # (36000×1701 slices) and scipy's pocketfft keeps complex64 native.
    win_az = _window_array(window_name, n_az).astype(np.float32)
    win_freq = _window_array(window_name, n_freq).astype(np.float32)
    if sample_weights is None:
        coherent_gain = float(win_az.sum()) * float(win_freq.sum())
    else:
        weights = np.asarray(sample_weights, dtype=np.float32)
        if weights.shape != rcs_polar.shape:
            raise ValueError("ISAR sample weights must match the phase-history shape")
        # Row sums preserve the coherent normalization without allocating a
        # second full aperture-sized weights array.
        coherent_gain = 0.0
        rows = max(1, BATCH_BYTES // max(8 * n_freq, 1))
        for first in range(0, n_az, rows):
            coherent_gain += float(np.einsum("ij,i,j->", weights[first:first+rows],
                win_az[first:first+rows], win_freq, dtype=np.float64, optimize=False))
    if coherent_gain <= 0.0:
        return "ISAR selected data has zero weighted aperture coverage."

    # Pad to fast FFT lengths: primes (e.g. 1601 frequencies) fall back to
    # Bluestein and are several times slower; the display floor keeps small
    # selections from rendering as a handful of blocky pixels.
    n_az_fft = _fft_size(n_az)
    n_freq_fft = _fft_size(n_freq)

    if _cancel_requested(cancel_check):
        return "ISAR computation superseded."
    # Separability permits bounded batches of complete 1-D transforms. Each
    # staging/output destination uses the job's RAM/disk allocator; no 2-D
    # FFT or full image fftshift copy is required. One padded FFT vector and
    # the FFT library's per-vector workspace must still fit in RAM.
    fft_dtype = np.complex64 if _sp_fft is not None else np.complex128
    range_az = allocate_result((n_az, n_freq_fft), fft_dtype)
    rows_per_batch = max(1, BATCH_BYTES // max(1, 32 * (n_freq + n_freq_fft)))
    for start in range(0, n_az, rows_per_batch):
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."
        stop = min(n_az, start + rows_per_batch)
        tile = np.array(rcs_polar[start:stop], dtype=np.complex64, copy=True)
        if apply_sample_weights and sample_weights is not None:
            tile *= weights[start:stop]
        tile *= win_az[start:stop, None]
        tile *= win_freq[None, :]
        range_az[start:stop] = _ifft(tile, n=n_freq_fft, axis=1)
        del tile
    isar_complex = allocate_result((n_az_fft, n_freq_fft), fft_dtype)
    columns_per_batch = max(1, BATCH_BYTES // max(1, 48 * (n_az + n_az_fft)))
    for start in range(0, n_freq_fft, columns_per_batch):
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."
        stop = min(n_freq_fft, start + columns_per_batch)
        block = _ifft(range_az[:, start:stop], n=n_az_fft, axis=0)
        block = np.fft.fftshift(block, axes=0)
        block *= (n_az_fft * n_freq_fft) / coherent_gain
        columns = (np.arange(start, stop) + n_freq_fft // 2) % n_freq_fft
        isar_complex[:, columns] = block
        del block
    del range_az
    # Undo the padded 1/(n_az_fft·n_freq_fft) so amplitudes match the
    # canonical unpadded ifft2 normalization.
    # Normalize by the actual coherent aperture gain, not merely the number
    # of samples. This keeps a unit point target at 0 dB for every taper and
    # when gridding/missing-data masks reduce the usable k-space support.

    x_range, y_range = _scene_axes(
        n_az_fft, n_freq_fft, theta, freq_hz, df, unit_scale,
        elevation_deg=elevation_deg,
    )
    return isar_complex, x_range, y_range


def _scene_axes(
    n_az_fft: int,
    n_freq_fft: int,
    theta: np.ndarray,
    freq_hz: np.ndarray,
    df: float,
    unit_scale: float,
    *,
    elevation_deg: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Cross-range / range axes of the (padded, fftshifted) image grid —
    used by Fourier reconstruction to image onto the
    k-space geometry."""
    c0 = 299_792_458.0
    projection = abs(float(np.cos(np.deg2rad(elevation_deg))))
    if projection < 1.0e-6:
        raise ValueError(
            "Azimuth ISAR is degenerate at elevation ±90° for a horizontal 2-D image plane."
        )
    dtheta = float(np.mean(np.diff(theta)))
    f_c = float(np.mean(freq_hz))
    y_range = (
        np.fft.fftshift(np.fft.fftfreq(n_freq_fft, d=df))
        * (c0 / (2.0 * projection)) * unit_scale
    )
    cross_freq_grid_d = (np.arange(n_az_fft) - n_az_fft // 2) / (n_az_fft * dtheta)
    x_range = (
        cross_freq_grid_d
        * (c0 / (2.0 * max(f_c, 1.0) * projection)) * unit_scale
    )
    return x_range, y_range


def _cartesian_pfa_axes(
    theta: np.ndarray,
    freq_hz: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return interpolation q and exact output axes for Cartesian PFA."""

    theta = np.asarray(theta, dtype=float)
    freq_hz = np.asarray(freq_hz, dtype=float)
    if theta.size < 2 or freq_hz.size < 2:
        raise ValueError("Accurate PFA requires at least two azimuth and frequency samples")
    psi = theta - float(np.mean(theta))
    if float(psi[-1] - psi[0]) >= np.pi / 2.0:
        raise ValueError("This sector PFA implementation supports apertures below 90°; use coherent backprojection for wider apertures")
    fc = float(np.mean(freq_hz))
    ratio_min = float(freq_hz[0] / fc)
    q = np.linspace(
        ratio_min * np.sin(psi[0]), ratio_min * np.sin(psi[-1]), theta.size
    )
    q *= cartesian_support_scale(theta, freq_hz)
    u = fc * q
    max_abs_u = float(np.max(np.abs(u)))
    v_max_sq = float(freq_hz[-1] ** 2 - max_abs_u**2)
    if v_max_sq <= float(freq_hz[0] ** 2):
        raise ValueError("Selected aperture/band has no common Cartesian PFA support")
    v = np.linspace(float(freq_hz[0]), np.sqrt(v_max_sq), freq_hz.size)
    # _scene_axes derives cross-range spacing from mean(frequency)*dtheta.
    # Preserve the true U spacing when its returned frequency coordinate is V.
    axis_q = q * fc / float(np.mean(v))
    return q, axis_q, v


def _environment_mebibytes(name: str, default: int, minimum: int) -> int:
    """Read a bounded MiB setting without making a bad environment fatal."""

    try:
        value = int(os.environ.get(name, str(default)))
    except (TypeError, ValueError):
        value = default
    return max(value, minimum)


# Legacy private-call fallback. Public/GUI jobs enter a captured policy based
# on current available RAM or the engineer's custom limit. This conservative
# formation estimate includes mapped staging; it is not a process RSS claim.
# The preprocess cache has its own independent byte bound below.
_ISAR_WORKING_SET_LIMIT = (
    _environment_mebibytes("GRIM_ISAR_WORKING_SET_MB", 2048, 256) * 1024**2
)
_COMPOSITE_GRID_SIDE = 1024
_COMPOSITE_SCRATCH_BYTES = 64 * 1024**2


def _format_binary_bytes(value: int) -> str:
    value = max(int(value), 0)
    if value >= 1024**3:
        return f"{value / 1024**3:.2f} GiB"
    if value >= 1024**2:
        return f"{value / 1024**2:.1f} MiB"
    if value >= 1024:
        return f"{value / 1024:.1f} KiB"
    return f"{value} B"


def _estimate_band_working_set_bytes(
    n_azimuth: int,
    n_frequency: int,
    *,
    reconstruction: str,
    retain_complex: bool,
) -> int:
    """Conservative byte estimate for one coherent band formation.

    Coefficients account for simultaneously-live arrays, not file size. They
    include FFT-library scratch and staging. Fourier staging/remapping now
    spill to managed disk arrays, so this remains a conservative estimate of
    total work storage, rather than a prediction of resident RAM.
    """

    n_azimuth = max(int(n_azimuth), 1)
    n_frequency = max(int(n_frequency), 1)
    source_cells = n_azimuth * n_frequency
    n_az_fft = _fft_size(n_azimuth)
    n_freq_fft = _fft_size(n_frequency)
    image_cells = n_az_fft * n_freq_fft
    reconstruction = str(reconstruction).strip().lower()

    # Complex source, finite mask, weights, conversion and one simultaneous
    # regrid/PFA output.  Accurate PFA's block temporaries fit inside this
    # conservative per-source-cell allowance.
    preprocess_peak = 64 * source_cells
    retained_output = (12 if retain_complex else 4) * image_cells
    if retain_complex:
        retained_output += 16 * source_cells  # Native complex128 samples.
    if reconstruction in {"fft", "fast", "accurate"}:
        formation_peak = 32 * source_cells + 40 * image_cells
    else:
        raise ValueError(f"unsupported ISAR reconstruction {reconstruction!r}")
    return int(max(preprocess_peak, formation_peak + retained_output))


def _validate_isar_working_set(
    estimated_bytes: int,
    *,
    operation: str,
    resident_bytes: int = 0,
    limit_bytes: int | None = None,
) -> int:
    """Validate estimated peak bytes and return the total used for reporting."""

    estimated_bytes = max(int(estimated_bytes), 0)
    resident_bytes = max(int(resident_bytes), 0)
    total = estimated_bytes + resident_bytes
    policy = current_memory_policy()
    limit = (policy[0] if policy is not None else _ISAR_WORKING_SET_LIMIT) if limit_bytes is None else int(limit_bytes)
    if total > limit and not (policy is not None and policy[1]):
        raise ValueError(
            f"{operation} needs an estimated {_format_binary_bytes(total)} peak "
            f"working set ({_format_binary_bytes(resident_bytes)} already retained; "
            f"limit {_format_binary_bytes(limit)}). Narrow the aperture/frequency "
            "band, change the ISAR Memory budget, or select Allow computation "
            "above the memory budget. Headless callers can set memory_limit_bytes "
            "or GRIM_ISAR_WORKING_SET_MB"
        )
    return total


def _result_array_bytes(results) -> int:
    """Count distinct retained NumPy buffers across completed band results."""

    total = 0
    seen: set[int] = set()
    pending = list(results)
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            pending.extend(value.values())
            continue
        if not isinstance(value, np.ndarray):
            continue
        root = value
        while isinstance(getattr(root, "base", None), np.ndarray):
            root = root.base
        identity = id(root)
        if identity in seen:
            continue
        seen.add(identity)
        total += int(root.nbytes)
    return total


def _cancel_requested(cancel_check) -> bool:
    return bool(cancel_check is not None and cancel_check())

# Keep only reusable, post-gridding phase histories. The byte bound prevents
# cine mode from retaining several platform-sized arrays. Set to zero to
# disable, or tune for a workstation with GRIM_ISAR_CACHE_MB.
_PREPROCESS_CACHE: OrderedDict[tuple, dict] = OrderedDict()
_PREPROCESS_CACHE_LIMIT = max(int(os.environ.get("GRIM_ISAR_CACHE_MB", "256")), 0) * 1024**2
_PREPROCESS_CACHE_BYTES = 0
_PREPROCESS_CACHE_LOCK = threading.RLock()

_ISAR_TIME_CONVENTION = "+jwt"
_SENTRI_NATIVE_ELEVATION = "sentri_theta_top_zero"
_GRIM_ELEVATION = "grim_elevation_waterline_zero_top_positive"
_ISAR_GEOMETRY_IDENTITY_KEYS = (
    "measurement_geometry",
    "acquisition_geometry",
    "scattering_geometry",
    "radar_geometry",
)
_ISAR_PROPAGATION_METADATA_KEYS = (
    "measurement_domain",
    "field_domain",
    "range_type",
    "wavefront_geometry",
)
_ISAR_GEOMETRY_METADATA_KEYS = (
    *_ISAR_GEOMETRY_IDENTITY_KEYS,
    *_ISAR_PROPAGATION_METADATA_KEYS,
)
_ISAR_MOTION_METADATA_KEYS = (
    "motion_compensation",
    "motion_compensated",
    "phase_center_stability",
    "phase_center_motion",
    "range_alignment",
)


def _strict_scalar_metadata(dataset, key: str) -> str:
    """Read one convention declaration without guessing between containers."""

    declared = []
    for container_name in ("units", "extra"):
        container = getattr(dataset, container_name, None) or {}
        if key not in container:
            continue
        value = np.asarray(container[key])
        if value.size != 1:
            raise ValueError(f"metadata {key!r} must be scalar")
        scalar = value.reshape(-1)[0]
        text = "" if scalar is None else str(scalar).strip()
        if text and not metadata_is_unspecified(text):
            declared.append(text)
    if key == "time_convention":
        from GRIM_Backend.datasets.metadata import canonical_time_convention
        recognized = [(value, canonical_time_convention(value)) for value in declared]
        recognized = [(value, sign) for value, sign in recognized if sign in {"+jwt", "-jwt"}]
        declared = [value for value, sign in recognized]
        normalized = {sign for value, sign in recognized}
    else:
        normalized = {" ".join(value.split()).casefold() for value in declared}
    if len(normalized) > 1:
        raise ValueError(f"dataset contains contradictory {key} metadata")
    return declared[0] if declared else ""


def _declared_scalar_metadata(dataset, key: str, *, notes=None) -> str:
    """Read provenance without making malformed annotations a plot veto."""
    try:
        return _strict_scalar_metadata(dataset, key)
    except (TypeError, ValueError) as exc:
        if notes is not None:
            notes.append(f"{exc}; the declaration is not used for imaging")
        return ""


def _isar_preflight_error(
    dataset,
    *,
    legacy_metadata_attested=False,
    flip_x: bool = False,
    flip_y: bool = False,
    undeclared_out: list[str] | None = None,
    notes_out: list[str] | None = None,
) -> str | None:
    """Check numerical prerequisites and report nonblocking provenance notes.

    Formation uses the selected numeric azimuth/elevation values as supplied
    (after unit conversion), and the monostatic far-field model. Metadata does
    not veto the user's choice or automatically relabel SENTRi theta. An
    unambiguous negative-time declaration still normalizes samples to +jwt.
    ``legacy_metadata_attested`` is accepted for script compatibility only.
    ``undeclared_out`` records missing assumptions; ``notes_out`` records
    declarations that disagree with the imaging model or are unusable.
    """

    if not isinstance(legacy_metadata_attested, (bool, np.bool_)):
        raise TypeError("legacy_metadata_attested must be True or False")
    if undeclared_out is not None and not isinstance(undeclared_out, list):
        raise TypeError("undeclared_out must be a list or None")
    if not isinstance(flip_x, (bool, np.bool_)) or not isinstance(
        flip_y, (bool, np.bool_)
    ):
        raise TypeError("flip_x and flip_y must be True or False")

    if notes_out is not None and not isinstance(notes_out, list):
        raise TypeError("notes_out must be a list or None")
    notes = notes_out if notes_out is not None else []
    declared_time_key, range_phase_sign = plot_phase_conventions(dataset, notes=notes)

    units = getattr(dataset, "units", None) or {}
    extra = getattr(dataset, "extra", None) or {}

    coverage = getattr(dataset, "phase_coverage", None)
    if callable(coverage) and coverage() == "none":
        # Power-only data has no phase history. Its zero-power cells read as
        # known 0+0j fields, so the per-slice finite check alone can pass.
        return (
            "ISAR imaging requires phase-aware samples; this dataset stores "
            "power only (phase unknown)."
        )

    raw_frequency_unit = units.get("frequency")
    if raw_frequency_unit is None or not str(raw_frequency_unit).strip():
        return (
            "frequency units are missing. Declare Hz, kHz, MHz, or GHz; "
            "ISAR will not infer units from numeric magnitude"
        )
    try:
        _unit_to_hz_scale(str(raw_frequency_unit))
    except ValueError as exc:
        return str(exc)

    def normalized_semantics(value: str) -> str:
        return re.sub(
            r"[^a-z0-9]+", " ", str(value or "").strip().casefold()
        ).strip()

    def unsafe_semantics(value: str) -> bool:
        words = normalized_semantics(value).split()
        word_set = set(words)
        joined = " ".join(words)
        return bool(
            word_set.intersection({
                "unfixed", "unstable", "varying", "variable",
                "moving", "uncompensated",
            })
            or (
                any(word.startswith("drift") for word in words)
                and "no drift" not in joined
                and "without drift" not in joined
            )
            or any(
                phrase in joined
                for phrase in ("not fixed", "not compensated", "not aligned", "random phase", "uncorrelated phase")
            )
        )

    def placeholder_semantics(value: str) -> bool:
        """Treat common vendor placeholders as absent, not physical claims."""

        return metadata_is_unspecified(value)

    def recognized_far_field(value: str) -> bool:
        semantic = normalized_semantics(value)
        words = set(semantic.split())
        return bool(
            "far field" in semantic
            or "farfield" in words
            or "far zone" in semantic
            or "farzone" in words
            or "fraunhofer" in words
            or "plane wave" in semantic
            or "radiation zone" in semantic
            or semantic in {"far", "ff"}
        )

    def recognized_frequency_domain(value: str) -> bool:
        """Return whether a domain tag describes data representation only.

        ``measurement_domain=frequency-domain`` says that samples are indexed
        in frequency; it does not contradict, or establish, a separately
        declared near-/far-field propagation zone.
        """

        semantic = normalized_semantics(value)
        return bool(
            semantic in {"frequency", "frequency domain", "spectral domain"}
            or "frequency sweep" in semantic
            or "stepped frequency" in semantic
            or "frequency response" in semantic
        )

    def incompatible_geometry(value: str) -> bool:
        semantic = normalized_semantics(value)
        words = set(semantic.split())
        return bool(
            unsafe_semantics(value)
            or "not monostatic" in semantic
            or words.intersection(
                {
                    "bistatic",
                    "multistatic",
                    "fresnel",
                    "quasi",
                    "quasimonostatic",
                    "pseudo",
                    "pseudomonostatic",
                }
            )
            or "near field" in semantic
            or "nearfield" in words
            or "reactive near" in semantic
        )

    # Geometry annotations describe model suitability; they do not veto a plot.
    monostatic_declared = False
    far_field_declared = False
    for key in _ISAR_GEOMETRY_METADATA_KEYS:
        declared = _declared_scalar_metadata(dataset, key, notes=notes)
        if not declared:
            continue
        if placeholder_semantics(declared):
            continue
        semantic = normalized_semantics(declared)
        if incompatible_geometry(declared):
            notes.append(
                f"{key} is explicitly {declared!r}; formation still assumes "
                "far-field monostatic geometry"
            )
            continue
        geometry_identity_key = key in _ISAR_GEOMETRY_IDENTITY_KEYS
        if geometry_identity_key:
            if "monostatic" not in semantic.split():
                # Producer-specific, unknown, or otherwise unrecognized text
                # is ambiguous rather than a known physical contradiction.
                # Record the standard monostatic assumption below.
                continue
            monostatic_declared = True
            if recognized_far_field(declared):
                far_field_declared = True
        elif recognized_far_field(declared):
            far_field_declared = True
        elif recognized_frequency_domain(declared):
            # Neutral data-domain evidence. A separate declaration must still
            # establish far-field propagation below.
            continue
        else:
            # Unknown producer vocabulary is not proof of an incompatible
            # propagation domain. Treat it as undeclared and user-assumed.
            continue
    # ``complex_field_domain`` records the algebraic meaning of a complex
    # response (for example a support-referenced difference or a feature
    # delta), not necessarily its propagation zone.  Preserve those valid
    # downstream workflows while reporting a different propagation domain.
    complex_field_domain = _declared_scalar_metadata(
        dataset, "complex_field_domain", notes=notes
    )
    if complex_field_domain and incompatible_geometry(complex_field_domain):
        notes.append("complex_field_domain declares an incompatible or unverified "
            f"response {complex_field_domain!r}; formation still assumes a "
            "far-field response")
    if complex_field_domain and recognized_far_field(complex_field_domain):
        far_field_declared = True
    if any(
        key in extra and not metadata_is_unspecified(extra[key])
        for key in (
            "fixed_incident_azimuth_deg",
            "fixed_incident_elevation_deg",
            "fixed_observation_azimuth_deg",
            "fixed_observation_elevation_deg",
        )
    ):
        notes.append("dataset carries fixed incident/observation coordinates from a "
            "bistatic acquisition; formation still uses the monostatic model")

    stable_motion_declared = False
    for key in _ISAR_MOTION_METADATA_KEYS:
        declared = _declared_scalar_metadata(dataset, key, notes=notes)
        if not declared:
            continue
        if placeholder_semantics(declared):
            continue
        semantic = normalized_semantics(declared)
        # Most keys assert a positive safe state (compensated/stable/aligned),
        # while phase_center_motion asserts the opposite physical quantity.
        # Preserve that polarity: False/none means a fixed phase center, and
        # True means motion is present.
        inverse_polarity = key == "phase_center_motion"
        true_value = semantic in {"1", "true", "yes"}
        false_value = semantic in {"0", "false", "no", "none", "n a", "na"}
        if true_value or false_value:
            # Interpret a complete boolean declaration before generic text:
            # "none" denies motion but also denies compensation. Compound
            # declarations still take the unsafe free-text path below.
            explicitly_unsafe = true_value if inverse_polarity else false_value
        else:
            explicitly_unsafe = unsafe_semantics(declared)
        if explicitly_unsafe:
            notes.append(f"{key} declares {declared!r}; formation still assumes a stable, "
                "motion-compensated phase center")
            continue
        motion_words = set(semantic.split())
        explicitly_safe = bool(
            (false_value if inverse_polarity else true_value)
            or "no motion" in semantic
            or "without motion" in semantic
            or "no drift" in semantic
            or motion_words.intersection(
                {"compensated", "stable", "static", "fixed", "aligned", "corrected"}
            )
        )
        if not explicitly_safe:
            # Unknown producer vocabulary is not proof of actual motion.
            # Treat it as an undeclared stable-center assumption.
            continue
        stable_motion_declared = True

    elevation_declarations = {
        str(value).strip().lower()
        for value in (
            units.get("elevation_coordinate_convention", ""),
            extra.get("sentri_elevation_convention", ""),
        )
        if not metadata_is_unspecified(value)
    }
    def incompatible_elevation(value):
        words = normalized_semantics(value).split()
        return bool(set(words).intersection({"zenith", "colatitude", "theta"})
                    or "top negative" in " ".join(words))

    # Unrecognized producer labels do not establish a different coordinate
    # system. Only competing recognized systems are a physical contradiction.
    elevation_declarations = {value for value in elevation_declarations
                              if value in {_GRIM_ELEVATION, _SENTRI_NATIVE_ELEVATION}
                              or incompatible_elevation(value)}
    if len(elevation_declarations) > 1:
        notes.append("units and extra contain contradictory elevation conventions; "
                     "selected numeric elevations are used as supplied")
    elevation_convention = (next(iter(elevation_declarations))
                            if len(elevation_declarations) == 1 else "")
    if elevation_convention == _SENTRI_NATIVE_ELEVATION:
        notes.append("native SENTRi theta is declared; selected numeric elevations are used "
            "as supplied, without automatic SENTRi-to-GRIM conversion")
    elif elevation_convention != _GRIM_ELEVATION and incompatible_elevation(elevation_convention):
        notes.append(f"elevation convention {elevation_convention!r} differs from GRIM signed elevation; "
            "selected numeric elevations are used as supplied")

    phase_reference = _declared_scalar_metadata(dataset, "phase_reference", notes=notes)
    if placeholder_semantics(phase_reference):
        phase_reference = ""
    semantic_phase = normalized_semantics(phase_reference)
    phase_words = set(semantic_phase.split())
    phase_has_fixed_reference = bool(
        phase_words.intersection({"origin", "center", "centre"})
        or "fixed reference" in semantic_phase
        or "reference plane" in semantic_phase
        or "calibrated reference" in semantic_phase
    )

    if phase_reference and (
        semantic_phase in {
            "none", "na", "arbitrary", "n a",
        }
        or unsafe_semantics(phase_reference)
    ):
        notes.append(f"phase reference {phase_reference!r} is not a verified fixed "
            "phase center; formation proceeds without additional compensation")

    if mirrors_range(declared_time_key, range_phase_sign) and not (bool(flip_x) and bool(flip_y)):
        notes.append(mirrored_range_note(
            declared_time_key, range_phase_sign, "ISAR axes assume", "Flip X and Flip Y settings are"))

    missing = []
    if elevation_convention != _GRIM_ELEVATION:
        missing.append("GRIM signed elevation coordinates")
    if not monostatic_declared:
        missing.append("far-field monostatic acquisition geometry")
    elif not far_field_declared:
        missing.append("a far-field/Fraunhofer measurement domain")
    if not stable_motion_declared:
        missing.append("a stable or motion-compensated phase center")
    if not phase_has_fixed_reference:
        missing.append("a fixed phase reference/center")
    if declared_time_key is None:
        missing.append("the exp(+j*omega*t) time convention")
    if range_phase_sign is None:
        missing.append("the S~exp(-j*2*k*R) two-way range-phase convention")
    if undeclared_out is not None:
        undeclared_out.extend(missing)
    return None


def _isar_metadata_token(dataset, elevation_index: int, polarization_index: int) -> tuple:
    """Cache identity for physical conventions not encoded in numeric axes."""

    units = getattr(dataset, "units", None) or {}
    extra = getattr(dataset, "extra", None) or {}
    scalar_fields = tuple(
        _declared_scalar_metadata(dataset, key)
        for key in (
            "phase_reference", "time_convention", "polarization_basis",
            "imaging_coordinate_convention", "complex_field_domain",
            *_ISAR_GEOMETRY_METADATA_KEYS,
            *_ISAR_MOTION_METADATA_KEYS,
            *_ISAR_RANGE_PHASE_METADATA_KEYS,
        )
    )
    return (
        str(units.get("elevation_coordinate_convention", extra.get(
            "sentri_elevation_convention", ""
        ))),
        str(units.get("azimuth", "deg")),
        str(units.get("elevation", "deg")),
        plot_phase_conventions(dataset),
        scalar_fields,
        float(np.asarray(dataset.elevations)[int(elevation_index)]),
        str(np.asarray(dataset.polarizations)[int(polarization_index)]),
    )


def _array_token(values) -> tuple:
    arr = np.ascontiguousarray(values)
    digest = hashlib.blake2b(digest_size=16)
    digest.update(arr.dtype.str.encode("ascii"))
    digest.update(repr(arr.shape).encode("ascii"))
    digest.update(memoryview(arr).cast("B"))
    return (arr.dtype.str, arr.shape, digest.digest())


class _MergedRawPair:
    """Index a raw real/imaginary pair as the complex array a save would merge.

    Each read builds only the selected cells, with the same dtype and values as
    ``RcsGrid.native_sample_payload``'s merged ``rcs_complex``.
    """

    def __init__(self, pair):
        self.real, self.imag = pair
        self.shape = self.real.shape
        self.dtype = np.dtype(np.result_type(self.real.dtype, self.imag.dtype, np.complex64))

    def __getitem__(self, selection):
        real, imag = self.real[selection], self.imag[selection]
        merged = np.empty(np.shape(real), dtype=self.dtype)
        merged.real, merged.imag = real, imag
        return merged


def _native_sample_bytes(dataset) -> int:
    """Bytes of a dataset's native sample payload, without merging a raw pair."""

    payload = dataset.native_sample_payload(_raw_pair=True)
    if "rcs_raw_pair" in payload:
        merged = _MergedRawPair(payload["rcs_raw_pair"])
        return int(np.prod(merged.shape, dtype=np.int64)) * merged.dtype.itemsize
    return _result_array_bytes([payload])


def _selected_data_token(
    dataset,
    azimuth_indices,
    elevation_index: int,
    frequency_indices,
    polarization_index: int,
    *,
    cancel_check=None,
) -> bytes | None:
    """Exact digest of the selected authoritative complex source.

    RcsGrid arrays are intentionally public and may be changed in place, so an
    object id or axis-only cache key is not a safe data revision. Hashing one
    bounded blocks of frequency rows bounds temporary memory while detecting any selected
    sample change and also makes reuse across object-id recycling harmless. When
    a complete raw real/imaginary pair is authoritative, hash that pair instead
    of the display power/phase arrays; this mirrors ``RcsGrid.rcs_slice``.
    """

    digest = hashlib.blake2b(digest_size=20)
    if _cancel_requested(cancel_check):
        return None
    fillers = getattr(dataset, "fillers", {})
    azimuth_indices = np.asarray([*azimuth_indices, *(fillers[index] for index in azimuth_indices if index in fillers)],
                                 dtype=np.intp)
    frequency_indices = np.asarray(frequency_indices, dtype=np.intp)
    digest.update(b"grim-isar-selected-source-v2\0")

    def update_array(label: bytes, values) -> None:
        array = np.ascontiguousarray(values)
        digest.update(label + b"\0")
        digest.update(array.dtype.str.encode("ascii") + b"\0")
        digest.update(repr(array.shape).encode("ascii") + b"\0")
        digest.update(memoryview(array).cast("B"))

    update_array(
        b"azimuth-values-native",
        np.asarray(getattr(dataset, "stored", dataset).azimuths)[azimuth_indices],
    )
    update_array(
        b"frequency-values-native",
        np.asarray(dataset.frequencies)[frequency_indices],
    )
    update_array(
        b"elevation-value-native",
        np.asarray(dataset.elevations)[[int(elevation_index)]],
    )
    polarization = str(
        np.asarray(dataset.polarizations)[int(polarization_index)]
    ).encode("utf-8")
    digest.update(b"polarization\0" + len(polarization).to_bytes(8, "little"))
    digest.update(polarization)
    for key in (
        "azimuth",
        "elevation",
        "frequency",
        "rcs_linear_quantity",
        "rcs_log_unit",
        "phase_reference",
        "time_convention",
        "polarization_basis",
        "range_phase_convention",
        "phase_law",
        "amplitude_convention",
    ):
        if key in {"phase_reference", "time_convention", "polarization_basis"}:
            value = _declared_scalar_metadata(dataset, key)
        else:
            value = str((getattr(dataset, "units", None) or {}).get(key, ""))
        encoded = str(value).strip().encode("utf-8")
        digest.update(key.encode("ascii") + b"\0")
        digest.update(len(encoded).to_bytes(8, "little") + encoded)
    if _cancel_requested(cancel_check):
        return None
    # A retained raw pair is digested as the complex field a save would store,
    # without merging the whole pair into a grid-sized complex copy first.
    sample_payload = dataset.native_sample_payload(_raw_pair=True)
    if "rcs_raw_pair" in sample_payload:
        sources = ((b"complex", _MergedRawPair(sample_payload["rcs_raw_pair"])),)
        digest.update(str(sample_payload["storage_domain"]).encode("ascii"))
        digest.update(str(dataset.linear_quantity()).encode("utf-8"))
    elif sample_payload["storage_kind"] == "complex":
        sources = ((b"complex", sample_payload["rcs_complex"]),)
        digest.update(str(sample_payload["storage_domain"]).encode("ascii"))
        digest.update(str(dataset.linear_quantity()).encode("utf-8"))
    else:
        raw_pair = dataset._complete_authoritative_raw_arrays()
        if raw_pair is not None:
            sources = ((b"raw-real", raw_pair[0]), (b"raw-imag", raw_pair[1]))
            digest.update(b"authoritative-raw")
            digest.update(str(dataset.linear_quantity()).encode("utf-8"))
        else:
            sources = ((b"power", dataset.power), (b"phase", dataset.phase))
            digest.update(b"power-phase")

    # Only an immutable bytes owner proves sample identity is a revision.
    # Read-only ndarray flags can be reversed; mmap files can change through
    # another handle. Those ordinary/public sources retain the exact scan.
    def immutable_bytes_owner(values):
        seen = set()
        while id(values) not in seen:
            seen.add(id(values))
            if isinstance(values, bytes):
                return True
            if isinstance(values, np.ndarray):
                if values.flags.writeable:
                    return False
                values = values.base
            elif isinstance(values, memoryview) and values.readonly:
                values = values.obj
            else:
                return False
        return False

    cache_key = None
    if (not getattr(dataset, "_legacy_samples", False)
            and all(immutable_bytes_owner(source) for _label, source in sources)):
        cache_key = (digest.copy().digest(), tuple((label, id(source), source.dtype.str,
                     source.shape, source.strides, source.__array_interface__["data"][0])
                     for label, source in sources),
                     azimuth_indices.tobytes(), frequency_indices.tobytes(),
                     int(elevation_index), int(polarization_index))
        with _PREPROCESS_CACHE_LOCK:
            cache = getattr(dataset, "_isar_immutable_digests", {})
            cached = cache.get(cache_key)
            if cached is not None and all(ref() is source for ref, (_label, source) in zip(cached[0], sources)):
                return cached[1]

    for label, values in sources:
        if _cancel_requested(cancel_check):
            return None
        source = values
        digest.update(label)
        digest.update(source.dtype.str.encode("ascii"))
        digest.update(
            repr((len(azimuth_indices), len(frequency_indices))).encode("ascii")
        )
        rows_per_block = max(1, min(64, 1024**2 // max(1, len(frequency_indices) * source.dtype.itemsize)))
        for row_number in range(0, len(azimuth_indices), rows_per_block):
            if _cancel_requested(cancel_check):
                return None
            row = np.ascontiguousarray(
                source[
                    azimuth_indices[row_number:row_number + rows_per_block, None],
                    int(elevation_index),
                    frequency_indices[None, :],
                    int(polarization_index),
                ]
            )
            digest.update(memoryview(row).cast("B"))
    if _cancel_requested(cancel_check):
        return None
    token = digest.digest()
    if cache_key is not None:
        with _PREPROCESS_CACHE_LOCK:
            cache = getattr(dataset, "_isar_immutable_digests", None)
            if cache is None:
                cache = dataset._isar_immutable_digests = {}
            cache[cache_key] = (tuple(weakref.ref(source) for _label, source in sources), token)
            while len(cache) > 8:
                del cache[next(iter(cache))]
    return token


def clear_preprocess_cache():
    """Release retained preparation arrays when source datasets are closed."""
    global _PREPROCESS_CACHE_BYTES
    with _PREPROCESS_CACHE_LOCK:
        _PREPROCESS_CACHE.clear()
        _PREPROCESS_CACHE_BYTES = 0


def _preprocess_cache_get(key: tuple):
    # Headless callers may form independent images concurrently.  OrderedDict
    # mutation and the separate byte ledger must move as one critical section.
    with _PREPROCESS_CACHE_LOCK:
        value = _PREPROCESS_CACHE.get(key)
        if value is not None:
            _PREPROCESS_CACHE.move_to_end(key)
        return value


def _preprocess_cache_put(key: tuple, value: dict) -> None:
    global _PREPROCESS_CACHE_BYTES
    if _PREPROCESS_CACHE_LIMIT <= 0:
        return
    nbytes = sum(v.nbytes for v in value.values() if isinstance(v, np.ndarray))
    if nbytes > _PREPROCESS_CACHE_LIMIT // 2:
        return
    with _PREPROCESS_CACHE_LOCK:
        previous = _PREPROCESS_CACHE.pop(key, None)
        if previous is not None:
            _PREPROCESS_CACHE_BYTES -= int(previous.get("_cache_nbytes", 0))
        value["_cache_nbytes"] = nbytes
        _PREPROCESS_CACHE[key] = value
        _PREPROCESS_CACHE_BYTES += nbytes
        while _PREPROCESS_CACHE_BYTES > _PREPROCESS_CACHE_LIMIT and _PREPROCESS_CACHE:
            _, evicted = _PREPROCESS_CACHE.popitem(last=False)
            _PREPROCESS_CACHE_BYTES -= int(evicted.get("_cache_nbytes", 0))




def _compute_band(
    dataset,
    window_name: str,
    band_az_indices: list[int],
    freq_indices_sorted: list[int],
    elev_idx: int,
    pol_idx: int,
    freq_hz: np.ndarray,
    df: float,
    unit_scale: float,
    *,
    az_target_deg: np.ndarray | None = None,
    az_center_deg: float | None = None,
    recon: str = "fft",
    elevation_deg: float = 0.0,
    retain_complex: bool = False,
    resident_bytes: int = 0,
    measured: np.ndarray | None = None,
    progress=None,
    cancel_check=None,
):
    band_az_values = _angle_values_to_degrees(
        dataset, "azimuth", dataset.azimuths[band_az_indices]
    )
    if az_center_deg is not None:
        band_az_values = _unwrap_degrees(band_az_values, az_center_deg)
    order = np.argsort(band_az_values)
    sorted_band_indices = [band_az_indices[i] for i in order]
    az_values = band_az_values[order].astype(float)
    initial_azimuth_count = (
        int(np.asarray(az_target_deg).size)
        if az_target_deg is not None
        else len(sorted_band_indices)
    )
    try:
        _validate_isar_working_set(
            _estimate_band_working_set_bytes(
                initial_azimuth_count,
                len(freq_indices_sorted),
                reconstruction=recon,
                retain_complex=retain_complex,
            ),
            operation="ISAR band",
            resident_bytes=resident_bytes,
        )
    except ValueError as exc:
        return f"ISAR working-set preflight blocked: {exc}"
    if _cancel_requested(cancel_check):
        return "ISAR computation superseded."
    target_token = None if az_target_deg is None else _array_token(np.asarray(az_target_deg))
    preprocess_mode = "accurate" if recon == "accurate" else "fast"
    source_token = _selected_data_token(
        dataset,
        sorted_band_indices,
        elev_idx,
        freq_indices_sorted,
        pol_idx,
        cancel_check=cancel_check,
    )
    if source_token is None:
        return "ISAR computation superseded."
    cache_key = (
        _array_token(az_values),
        _array_token(np.asarray(freq_hz, dtype=float)),
        source_token,
        _isar_metadata_token(dataset, elev_idx, pol_idx),
        target_token,
        az_center_deg,
        preprocess_mode,
    )
    conjugate_time = plot_phase_conventions(dataset)[0] == "-jwt"
    prep = _preprocess_cache_get(cache_key)
    cache_hit = prep is not None
    if progress is not None:
        progress("Using prepared samples" if cache_hit else "Preparing measured support and regridding")
    if prep is None:
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."
        # Slice first; constructing the whole complex grid can require GBs.
        shape = (len(sorted_band_indices), len(freq_indices_sorted))
        rcs_slice = allocate_result(shape, np.complex64)
        weights = allocate_result(shape, np.float32)
        any_valid = False
        az_ids, freq_ids = np.asarray(sorted_band_indices), np.asarray(freq_indices_sorted)
        for block in result_blocks(shape):
            if _cancel_requested(cancel_check):
                return "ISAR computation superseded."
            sel = np.ix_(az_ids[block[0]], [elev_idx], freq_ids[block[1]], [pol_idx])
            tile = dataset.rcs_slice(sel)[:, 0, :, 0]
            valid = np.isfinite(tile)
            any_valid = any_valid or bool(np.any(valid))
            weights[block] = valid
            rcs_slice[block] = np.nan_to_num(tile, copy=True, nan=0., posinf=0., neginf=0.)
            if conjugate_time:
                np.conjugate(rcs_slice[block], out=rcs_slice[block])
        del tile, valid
        if not any_valid:
            return _NO_PHASE_HISTORY
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."

        if az_target_deg is not None:
            target = np.asarray(az_target_deg, dtype=float)
            if _cancel_requested(cancel_check):
                return "ISAR computation superseded."
            support, az_gap_info = _interpolation_support(az_values, target)
            az_uniform = target
            try:
                rcs_slice, weights = resample_pair(
                    az_values, rcs_slice, weights, target, axis=0, support=support,
                    cancel_check=cancel_check,
                )
            except InterruptedError:
                return "ISAR computation superseded."
            if _cancel_requested(cancel_check):
                return "ISAR computation superseded."
            if az_uniform.size < 2:
                return "ISAR azimuth target grid must have ≥2 samples."
            az_nonuniformity = float(az_gap_info["non_uniformity"])
        else:
            theta_native = np.deg2rad(az_values)
            if not np.all(np.isfinite(theta_native)) or np.any(np.diff(theta_native) <= 0):
                axis_name = common.angular_axis_name(dataset, "azimuth")
                return f"{axis_name} samples must be strictly increasing within a band."
            max_az_samples = max(
                az_values.size,
                _MAX_INTERP_COMPLEX_CELLS // max(freq_hz.size, 1),
            )
            try:
                az_plan = _uniform_resample_plan(
                    az_values, max_output_samples=max_az_samples
                )
            except ValueError as exc:
                return f"ISAR azimuth resampling blocked: {exc}."
            az_uniform = np.asarray(az_plan["target"], dtype=float)
            try:
                _validate_isar_working_set(
                    _estimate_band_working_set_bytes(
                        az_uniform.size,
                        freq_hz.size,
                        reconstruction=recon,
                        retain_complex=retain_complex,
                    ),
                    operation="ISAR azimuth regridding",
                    resident_bytes=resident_bytes,
                )
            except ValueError as exc:
                return f"ISAR working-set preflight blocked: {exc}"
            if _cancel_requested(cancel_check):
                return "ISAR computation superseded."
            try:
                rcs_slice, weights = resample_pair(
                    az_values, rcs_slice, weights, az_plan["target"],
                    axis=0, support=az_plan["support"], cancel_check=cancel_check,
                )
            except InterruptedError:
                return "ISAR computation superseded."
            if _cancel_requested(cancel_check):
                return "ISAR computation superseded."
            az_gap_info = az_plan["info"]
            az_nonuniformity = float(az_gap_info["non_uniformity"])

        try:
            _validate_isar_working_set(
                _estimate_band_working_set_bytes(
                    az_uniform.size,
                    freq_hz.size,
                    reconstruction=recon,
                    retain_complex=retain_complex,
                ),
                operation="ISAR azimuth regridding",
                resident_bytes=resident_bytes,
            )
        except ValueError as exc:
            return f"ISAR working-set preflight blocked: {exc}"
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."

        max_freq_samples = max(
            freq_hz.size,
            _MAX_INTERP_COMPLEX_CELLS // max(az_uniform.size, 1),
        )
        try:
            freq_plan = _uniform_resample_plan(
                freq_hz, max_output_samples=max_freq_samples
            )
        except ValueError as exc:
            return f"ISAR frequency resampling blocked: {exc}."
        freq_uniform = np.asarray(freq_plan["target"], dtype=float)
        try:
            _validate_isar_working_set(
                _estimate_band_working_set_bytes(
                    az_uniform.size,
                    freq_uniform.size,
                    reconstruction=recon,
                    retain_complex=retain_complex,
                ),
                operation="ISAR frequency regridding/formation",
                resident_bytes=resident_bytes,
            )
        except ValueError as exc:
            return f"ISAR working-set preflight blocked: {exc}"
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."
        try:
            rcs_slice, weights = resample_pair(
                freq_hz, rcs_slice, weights, freq_plan["target"],
                axis=1, support=freq_plan["support"], cancel_check=cancel_check,
            )
        except InterruptedError:
            return "ISAR computation superseded."
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."
        freq_gap_info = freq_plan["info"]
        fr_nonuniformity = float(freq_gap_info["non_uniformity"])
        theta = np.deg2rad(az_uniform)
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."

        if float(theta.max() - theta.min()) < np.pi / 2.0:
            try:
                if preprocess_mode == "accurate":
                    theta_input = theta.copy()
                    freq_input = np.asarray(freq_uniform, dtype=float).copy()
                    rcs_slice, weights, theta, freq_uniform = cartesian_pair(
                        rcs_slice, weights, theta_input, freq_input,
                        _cartesian_pfa_axes(theta_input, freq_input),
                        cancel_check=cancel_check,
                    )
                else:
                    # Without the keystone, a 20% bandwidth smears an
                    # off-center point over several pixels. Range curvature,
                    # O(psi^2), remains; Accurate PFA removes it as well.
                    rcs_slice, weights = keystone_pair(
                        rcs_slice, weights, theta, freq_uniform,
                        theta - np.mean(theta), cancel_check=cancel_check,
                    )
            except InterruptedError:
                return "ISAR computation superseded."
        elif preprocess_mode == "accurate":
            return "This sector PFA implementation supports apertures below 90°; use coherent backprojection for wider apertures."

        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."

        observed = rcs_slice  # already contains coverage-weighted numerator
        for block in result_blocks(rcs_slice.shape):
            if _cancel_requested(cancel_check):
                return "ISAR computation superseded."
            np.clip(weights[block], 0., 1., out=weights[block])
            observed[block][weights[block] <= 1.e-6] = 0
        del rcs_slice
        df_eff = float(np.mean(np.diff(freq_uniform)))
        prep = {
            "weighted_numerator": observed,
            "weights": weights,
            "theta": np.asarray(theta, dtype=float),
            "freq": np.asarray(freq_uniform, dtype=float),
            "df": df_eff,
            "az_values": np.asarray(az_uniform, dtype=float),
            "az_nonuniformity": float(az_nonuniformity),
            "freq_nonuniformity": float(fr_nonuniformity),
            "az_gap_count": int(az_gap_info["gap_count"]),
            "freq_gap_count": int(freq_gap_info["gap_count"]),
            "az_gap_fraction": float(az_gap_info["unsupported_fraction"]),
            "freq_gap_fraction": float(freq_gap_info["unsupported_fraction"]),
            "az_largest_gap": float(az_gap_info["largest_gap"]),
            "freq_largest_gap": float(freq_gap_info["largest_gap"]),
            "coverage": float(np.mean(weights)),
        }
        _preprocess_cache_put(cache_key, prep)

    observed = prep["weighted_numerator"]
    weights = prep["weights"]
    theta = prep["theta"]
    freq_uniform = prep["freq"]
    df_eff = float(prep["df"])
    az_values = prep["az_values"]
    az_nonuniformity = float(prep["az_nonuniformity"])
    fr_nonuniformity = float(prep["freq_nonuniformity"])
    try:
        _validate_isar_working_set(
            _estimate_band_working_set_bytes(
                observed.shape[0],
                observed.shape[1],
                reconstruction=recon,
                retain_complex=retain_complex,
            ),
            operation="ISAR formation",
            resident_bytes=resident_bytes,
        )
    except ValueError as exc:
        return f"ISAR working-set preflight blocked: {exc}"
    if _cancel_requested(cancel_check):
        return "ISAR computation superseded."
    projection = abs(float(np.cos(np.deg2rad(elevation_deg))))
    theta_span = float(theta[-1] - theta[0])
    dtheta_eff = float(np.mean(np.diff(theta)))
    bandwidth = float(freq_uniform[-1] - freq_uniform[0])
    fc_eff = float(np.mean(freq_uniform))
    # The image grid can reach farther than the samples support.
    grid_limits = [[299_792_458.0 / (4.0 * projection * fc_eff * dtheta_eff)],
                   [299_792_458.0 / (4.0 * projection * df_eff)]]
    limits, _repeat = look_limits(band_az_values, freq_hz, elevation_deg, measured)
    support = supported_area(supported_outline(np.minimum(grid_limits, limits), band_az_values - np.mean(az_values)),
                             unit_scale)
    sampling = {
        "range_resolution": 299_792_458.0 / (2.0 * projection * bandwidth) * unit_scale,
        "cross_resolution": 299_792_458.0 / (2.0 * projection * fc_eff * theta_span) * unit_scale,
        "range_half_extent": support["supported_half_extent"][1],
        "cross_half_extent": support["supported_half_extent"][0],
    }

    if progress is not None:
        progress("Forming Fourier image")
    if _cancel_requested(cancel_check):
        return "ISAR computation superseded."
    out = _compute_band_polar_format(
        window_name, observed, theta, freq_uniform, df_eff, unit_scale,
        sample_weights=weights, elevation_deg=elevation_deg,
        cancel_check=cancel_check, apply_sample_weights=False,
    )
    if isinstance(out, str):
        return out
    complex_image, x_range, y_range = out

    magnitude = allocate_result(complex_image.shape, np.float32)
    for block in result_blocks(complex_image.shape):
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."
        magnitude[block] = np.abs(complex_image[block])

    # Sanity-check the computed scene extent.
    x_max_m = (
        float(np.max(np.abs(x_range))) / unit_scale
        if np.all(np.isfinite(x_range)) and unit_scale > 0.0 else float("inf")
    )
    y_max_m = (
        float(np.max(np.abs(y_range))) / unit_scale
        if np.all(np.isfinite(y_range)) and unit_scale > 0.0 else float("inf")
    )
    if (
        not np.all(np.isfinite(x_range))
        or not np.all(np.isfinite(y_range))
        or x_max_m > 1.0e4
        or y_max_m > 1.0e4
    ):
        th_max_deg = float(np.rad2deg(np.max(np.abs(theta))))
        dth_deg = float(np.rad2deg(np.mean(np.diff(theta)))) if theta.size > 1 else 0.0
        f_min_ghz = float(np.min(freq_uniform)) / 1e9
        f_max_ghz = float(np.max(freq_uniform)) / 1e9
        return (
            f"ISAR produced a degenerate scene extent: "
            f"x≈±{x_max_m:.1e} m, y≈±{y_max_m:.1e} m. "
            f"Inputs: θ_max={th_max_deg:.4f}°, dθ={dth_deg:.6f}°, "
            f"f∈[{f_min_ghz:.3f}, {f_max_ghz:.3f}] GHz. "
            f"Likely a too-narrow azimuth selection or unit mismatch."
        )

    contract = image_contract(theta - np.mean(theta), freq_uniform, float(np.mean(az_values)), elevation_deg, unit_scale)
    psf_key = (window_name, elevation_deg, unit_scale)
    with _PREPROCESS_CACHE_LOCK:
        psf = prep.get("psf_metrics", {}).get(psf_key)
    if psf is None:
        psf = psf_metrics(weights, _window_array(window_name, len(theta)),
            _window_array(window_name, len(freq_uniform)), theta, freq_uniform, elevation_deg, unit_scale)
        from GRIM_Backend.isar.quality import sampled_peak_metrics
        psf['sampled_peak'] = sampled_peak_metrics(weights, _window_array(window_name, len(theta)),
            _window_array(window_name, len(freq_uniform)), magnitude.shape)
        psf['sampled_peak']['pixel_pitch'] = [float(x_range[1]-x_range[0]), float(y_range[1]-y_range[0])]
        with _PREPROCESS_CACHE_LOCK:
            cache = prep.setdefault("psf_metrics", {})
            if len(cache) >= 8:
                cache.clear()
            cache[psf_key] = psf
    psf = {key: dict(value) if isinstance(value, dict) else value for key, value in psf.items()}
    inverse_context = None
    if retain_complex:
        from GRIM_Backend.isar.masking import native_source
        try:
            inverse_context = native_source(
                dataset, sorted_band_indices, freq_indices_sorted, elev_idx, pol_idx,
                degrees=band_az_values[order], center=np.mean(az_values), frequency_hz=freq_hz,
                elevation_degrees=elevation_deg, scale=unit_scale, window=window_name, cancel=cancel_check)
        except InterruptedError as exc:
            return str(exc)
    return {
        "az_values": az_values,
        "magnitude": magnitude,
        "x_range": x_range,
        "y_range": y_range,
        "az_nonuniformity": az_nonuniformity,
        "freq_nonuniformity": fr_nonuniformity,
        "az_gap_count": int(prep.get("az_gap_count", 0)),
        "freq_gap_count": int(prep.get("freq_gap_count", 0)),
        "az_gap_fraction": float(prep.get("az_gap_fraction", 0.0)),
        "freq_gap_fraction": float(prep.get("freq_gap_fraction", 0.0)),
        "az_largest_gap": float(prep.get("az_largest_gap", 0.0)),
        "freq_largest_gap": float(prep.get("freq_largest_gap", 0.0)),
        "phase_coverage": float(prep["coverage"]),
        "preprocess_cache_hit": cache_hit,
        "source_selection_digest": source_token.hex(),
        "accurate_pfa": preprocess_mode == "accurate",
        "sampling": sampling,
        **support,
        "image_contract": contract,
        "psf": psf,
        "spatial_frequency_support": {
            "u_min_hz": contract["spatial_frequency_origin_hz"][0],
            "u_max_hz": float(np.mean(freq_uniform) * (theta[-1] - np.mean(theta))),
            "v_min_hz": float(freq_uniform[0]), "v_max_hz": float(freq_uniform[-1]),
            "coverage_interpolation": "windowed_sinc_on_complete_stencils_cubic_at_edges_positive_linear_near_holes",
        },
        **({"complex_image": complex_image} if retain_complex else {}),
        **({"mask_inverse": inverse_context} if inverse_context is not None else {}),
    }


# Legacy automatic display policy; physical validity also depends on scene
# size, sampling, and reconstruction. Wide coherent images use backprojection.
_COMPOSITE_SPAN_DEG = 20.0
_COMPOSITE_SUB_DEG = COMPOSITE_LOOK_DEGREES
_NO_PHASE_HISTORY = ("ISAR imaging requires phase-aware samples; selected data has no finite "
                     "complex phase history.")


def _bounded_uniform_azimuth_grid(
    start: float,
    stop: float,
    step: float,
    *,
    frequency_count: int,
) -> np.ndarray:
    """Build an inclusive-when-exact target grid after allocation preflight."""

    start = float(start)
    stop = float(stop)
    step = float(step)
    if not np.all(np.isfinite([start, stop, step])):
        raise ValueError("limits/step must be finite")
    if step <= 0.0:
        raise ValueError("step must be positive")
    if stop <= start:
        raise ValueError("max must exceed min")
    frequency_count = int(frequency_count)
    if frequency_count < 1:
        raise ValueError("at least one frequency sample is required")

    span = stop - start
    tolerance = np.finfo(float).eps * max(span, step, 1.0) * 16.0
    count = int(np.floor((span + tolerance) / step)) + 1
    cells = count * frequency_count
    if count > _MAX_INTERP_AZIMUTH_SAMPLES:
        raise ValueError(
            f"requested {count:,} azimuth samples exceeds the safety limit "
            f"{_MAX_INTERP_AZIMUTH_SAMPLES:,}; increase the azimuth step"
        )
    if cells > _MAX_INTERP_COMPLEX_CELLS:
        raise ValueError(
            f"requested {count:,} azimuth samples x {frequency_count:,} "
            f"frequencies ({cells:,} complex cells) exceeds the working-set "
            f"limit {_MAX_INTERP_COMPLEX_CELLS:,}; increase the azimuth step "
            "or select fewer frequencies"
        )
    return start + step * np.arange(count, dtype=float)


def _validated_azimuth_target(
    dataset,
    azimuth_indices,
    azimuth_target_degrees,
    *,
    aperture_center_degrees: float | None = None,
) -> np.ndarray | None:
    """Validate an explicit Fourier aperture against measured angular support.

    Both the GUI and headless API must pass through this function. Interpolation
    may regularize samples inside a measured aperture; it must never manufacture
    a wider coherent aperture from zeros.
    """

    if azimuth_target_degrees is None:
        return None
    target = np.array(azimuth_target_degrees, dtype=float, copy=True)
    if target.ndim != 1 or target.size < 2:
        raise ValueError(
            "azimuth_target_degrees must be a 1-D grid with at least two samples"
        )
    if not np.all(np.isfinite(target)) or np.any(np.diff(target) <= 0.0):
        raise ValueError(
            "azimuth_target_degrees must be finite and strictly increasing"
        )
    target_steps = np.diff(target)
    target_step = float(np.median(target_steps))
    if not np.allclose(
        target_steps,
        target_step,
        rtol=1.0e-6,
        atol=max(abs(target_step) * 1.0e-9, 1.0e-12),
    ):
        raise ValueError(
            "azimuth_target_degrees must be uniformly spaced for Fourier imaging"
        )

    indices = [int(index) for index in azimuth_indices]
    if len(indices) < 2:
        raise ValueError(
            "at least two measured azimuth samples are required to validate "
            "azimuth_target_degrees"
        )
    source = _angle_values_to_degrees(
        dataset,
        "azimuth",
        np.asarray(dataset.azimuths, dtype=float)[indices],
    )
    if aperture_center_degrees is not None:
        center = float(aperture_center_degrees)
        if not np.isfinite(center):
            raise ValueError("aperture_center_degrees must be finite")
        source = _unwrap_degrees(source, center)
        target = _unwrap_degrees(target, center)
        if np.any(np.diff(target) <= 0.0):
            raise ValueError(
                "azimuth_target_degrees crosses its aperture-center branch; "
                "supply one strictly increasing unwrapped aperture"
            )
    source = np.sort(np.asarray(source, dtype=float))
    if not np.all(np.isfinite(source)) or np.any(np.diff(source) <= 0.0):
        raise ValueError("selected measured azimuth samples must be finite and unique")

    source_span = float(source[-1] - source[0])
    target_span = float(target[-1] - target[0])
    if target_span >= 360.0 - 1.0e-9:
        raise ValueError(
            "azimuth_target_degrees must not include duplicate endpoints one "
            "full revolution apart"
        )
    if source_span < 359.0:
        tolerance = max(float(np.median(np.diff(source))) * 1.0e-6, 1.0e-9)
        if target[0] < source[0] - tolerance or target[-1] > source[-1] + tolerance:
            raise ValueError(
                "azimuth_target_degrees extends outside the measured aperture; "
                "GRIM will not turn unmeasured angles into a coherent image"
            )
    return target


def _predict_sublook_scene_axes(
    dataset,
    band_az_indices: list[int],
    freq_hz: np.ndarray,
    unit_scale: float,
    *,
    reconstruction: str,
    elevation_deg: float,
    az_center_deg: float | None,
    measured: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Predict the exact coherent image axes without slicing field data."""

    az_values = _angle_values_to_degrees(
        dataset,
        "azimuth",
        np.asarray(dataset.azimuths, dtype=float)[band_az_indices],
    )
    if az_center_deg is not None:
        az_values = _unwrap_degrees(az_values, az_center_deg)
    if reconstruction == "backprojection":
        from GRIM_Backend.isar.backprojection import geometry
        return tuple(axis * unit_scale for axis in geometry(
            az_values, freq_hz, elevation_deg, center=az_center_deg, measured=measured)[4])
    az_values = np.sort(np.asarray(az_values, dtype=float))
    max_az_samples = max(
        az_values.size,
        _MAX_INTERP_COMPLEX_CELLS // max(freq_hz.size, 1),
    )
    az_plan = _uniform_resample_plan(
        az_values, max_output_samples=max_az_samples
    )
    az_uniform = np.asarray(az_plan["target"], dtype=float)
    max_freq_samples = max(
        freq_hz.size,
        _MAX_INTERP_COMPLEX_CELLS // max(az_uniform.size, 1),
    )
    freq_plan = _uniform_resample_plan(
        freq_hz, max_output_samples=max_freq_samples
    )
    freq_uniform = np.asarray(freq_plan["target"], dtype=float)
    theta = np.deg2rad(az_uniform)
    if reconstruction == "accurate":
        _q, theta, freq_uniform = _cartesian_pfa_axes(theta, freq_uniform)
    df_eff = float(np.mean(np.diff(freq_uniform)))
    return _scene_axes(
        _fft_size(theta.size),
        _fft_size(freq_uniform.size),
        theta,
        freq_uniform,
        df_eff,
        unit_scale,
        elevation_deg=elevation_deg,
    )


def _composite_geometry(dataset, band_az_indices, freq_hz, unit_scale, *, recon,
                        elevation_deg, az_center_deg=None, composite_side=1024,
                        scene_half_extent_m=None, measured=None, cancel_check=None):
    """Shared GUI/worker output geometry, before allocating image pixels.

    ``measured`` tells which samples of ``band_az_indices`` exist. Without it, all count.
    """
    row_of = {} if measured is None else {index: row for row, index in enumerate(band_az_indices)}
    az_all = _angle_values_to_degrees(dataset, "azimuth", dataset.azimuths)
    az_vals = az_all[band_az_indices]
    if az_center_deg is not None:
        az_vals = _unwrap_degrees(az_vals, az_center_deg)
    order = np.argsort(az_vals)
    idx_sorted = [band_az_indices[i] for i in order]
    az_sorted = az_vals[order]
    physical_az = az_all.copy()
    physical_az[idx_sorted] = az_sorted
    try:
        chunks = angular_sublooks(idx_sorted, physical_az, maximum_span=_COMPOSITE_SUB_DEG)
    except ValueError as exc:
        return f"Wide-aperture composite: {exc}"
    chunk_specs: list[tuple[list[int], np.ndarray]] = []
    body_half = np.zeros(2)
    pixel_pitch = float("inf")
    for raw_chunk in chunks:
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."
        chunk = [int(value) for value in raw_chunk]
        # Continuous angles: a full-circle look may run through the seam.
        chunk_az = physical_az[chunk]
        chunk_az = chunk_az[0] + np.mod(chunk_az - chunk_az[0], 360.0)
        try:
            x_axis, y_axis = _predict_sublook_scene_axes(
                dataset,
                chunk,
                freq_hz,
                unit_scale,
                reconstruction=recon,
                elevation_deg=elevation_deg,
                az_center_deg=float(np.mean(chunk_az)),
                measured=None if measured is None else measured[[row_of[index] for index in chunk]],
            )
        except ValueError as exc:
            return f"Wide-aperture composite preflight failed: {exc}"
        center = np.deg2rad(float(np.mean(chunk_az)))
        ct, st = abs(np.cos(center)), abs(np.sin(center))
        hx, hy = float(np.max(abs(x_axis))), float(np.max(abs(y_axis)))
        body_half = np.maximum(body_half, [ct*hx + st*hy, st*hx + ct*hy])
        pixel_pitch = min(pixel_pitch, abs(float(x_axis[1]-x_axis[0])),
                          abs(float(y_axis[1]-y_axis[0])))
        chunk_specs.append((chunk, chunk_az))
    if not chunk_specs or not np.isfinite(pixel_pitch):
        return "Wide-aperture composite: no sub-aperture had ≥2 azimuth samples."

    # Cover the union of rotated sublook rectangles. Preserve their finest
    # pixel pitch and include the origin exactly; the requested side is a
    # minimum sampling density, never a ceiling that discards resolution.
    half = scene_extents(scene_half_extent_m)
    if half is not None:
        body_half = np.minimum(body_half, np.asarray(half) * unit_scale)
    pitch = min(pixel_pitch, 2 * min(body_half) / max(int(composite_side)-1, 1))
    counts = [2 * int(np.ceil(h / pitch)) + 1 for h in body_half]
    return chunk_specs, half, body_half, pitch, counts


def _max_rotated_look(comp, x_axis, y_axis, look, theta_c, outline):
    """Raise ``comp`` to one look, sampled bilinearly on the body-frame grid, inside ``outline`` (corners on that grid).

    Unknown body-grid cells are not measured zero returns. fmax keeps a
    previous contributing look when this look is unavailable, while an
    unknown-only cell stays NaN through display, artifacts, and ROI stats.
    """
    # body (x, y) -> this look's rotated-frame (cross-range, range) pixel
    rotation = np.array([[np.cos(theta_c), -np.sin(theta_c)], [np.sin(theta_c), np.cos(theta_c)]])
    first = np.array([look["x_range"][0], look["y_range"][0]])
    per_pixel = np.array([look["x_range"][1], look["y_range"][1]]) - first
    pitch = np.array([x_axis[1] - x_axis[0], y_axis[1] - y_axis[0]])
    # Each tile owns its rows; together the tiles share one scratch batch.
    count = max(1, scaled_cells(BATCH_BYTES // 8) // comp.shape[1])

    def update(start):
        rows = comp[start:start + count]
        corner = rotation @ [x_axis[start], y_axis[0]]
        turned = affine_transform(
            look["magnitude"], rotation * pitch / per_pixel[:, None], (corner - first) / per_pixel,
            output_shape=rows.shape, output=np.float32, order=1, cval=np.nan, prefilter=False)
        # Blank on this grid: a blank pixel of the look itself would take its neighbors with it.
        turned[~is_supported(x_axis[start:start + count], y_axis, outline)] = np.nan
        np.fmax(rows, turned, out=rows)

    run_tiles(update, range(0, comp.shape[0], count))


def _measured_samples(dataset, azimuth_indices, frequency_indices, elevation_index,
                      polarization_index, *, cancel_check=None):
    """Which complex samples of the band exist, by azimuth and frequency, or None if canceled."""
    ids, frequencies = np.asarray(azimuth_indices), np.asarray(frequency_indices)
    measured = np.zeros((len(ids), len(frequencies)), dtype=bool)
    for block in result_blocks(measured.shape):
        if _cancel_requested(cancel_check):
            return None
        measured[block] = np.isfinite(dataset.rcs_slice(np.ix_(
            ids[block[0]], [elevation_index], frequencies[block[1]], [polarization_index]))[:, 0, :, 0])
    return measured


class _LooksWithFillers:
    """``source``, in which each look of ``fillers`` gets the samples that it lacks from the look given there."""

    def __init__(self, source, fillers):
        self.source, self.fillers = source, fillers

    def __getattr__(self, name):
        return getattr(self.source, name)

    def rcs_slice(self, selection):
        samples = self.source.rcs_slice(selection)
        looks, *others = (np.ravel(axis) for axis in selection)
        for row, look in enumerate(looks.tolist()):
            if look in self.fillers:
                missing = ~np.isfinite(samples[row])
                samples[row][missing] = self.source.rcs_slice(np.ix_([self.fillers[look]], *others))[0][missing]
        return samples


def _each_direction_once(dataset, azimuth_indices, frequency_indices, elevation_index, polarization_index):
    """``(dataset, repeats)``: one sector in which each direction counts once, also if 0 and 360 are both stored.

    The look stored first stands for a direction, and the repeat only fills the
    samples that it lacks, also a repeat that is not selected. If the first look
    has none, a selected repeat takes its place. ``repeats`` holds the looks to
    leave out, each with the one that stands for it.
    """
    selected, repeats, fillers = set(map(int, azimuth_indices)), {}, {}

    def present(look):
        return np.isfinite(dataset.rcs_slice(np.ix_(
            [look], [elevation_index], frequency_indices, [polarization_index]))[0, 0, :, 0])

    degrees = _angle_values_to_degrees(dataset, "azimuth", dataset.azimuths)
    for repeat, first in zip(*(looks.tolist() for looks in repeated_directions(degrees))):
        if first not in selected:
            continue
        own, other = present(first), present(repeat)
        if repeat in selected and other.any() and not own.any():
            repeats[first] = repeat
            continue
        if repeat in selected:
            repeats[repeat] = first
        if np.any(other & ~own):
            fillers[first] = repeat
    return (_LooksWithFillers(dataset, fillers) if fillers else dataset), repeats


def _composite_azimuths(held, degrees, once):
    """``(positions, center, empty, stranded)``: the azimuths that form a composite.

    A look with little data gives a coarse image. At full level, it would
    cover the fine images of all others in the maximum. Two rules leave it out:

    * An azimuth with fewer than half the samples of the fullest one counts as
      empty. At a gap in one of two joined bands, only their shared edge
      frequency holds a sample.
    * Within a selected sector, a stretch between empty azimuths must span half
      a look, or half the longest stretch if that is shorter.

    ``held`` counts the samples of each azimuth, ``degrees`` increase, and the
    positions ``once`` hold each direction once. When azimuths are left out of a
    whole turn, ``center`` puts its cut into a gap. ``empty`` and ``stranded``
    count the azimuths left out by each rule.
    """
    usable = np.zeros(len(held), bool)
    usable[once] = held[once] >= max(1, held.max(initial=0) / 2)
    center, order, empty = None, once, int(np.count_nonzero(~usable[once]))
    if not empty or not usable.any():
        return np.flatnonzero(usable), None, empty, 0
    if degrees[-1] - degrees[0] <= 360. + 1e-6:
        center = _center_opposite_gap(degrees[usable])
        if center is not None:
            degrees = _unwrap_degrees(degrees, center)
            order = once[np.argsort(degrees[once])]
    stranded = np.count_nonzero(usable[order])
    try:
        for sector in angular_bands(order, degrees):
            stretches = angular_bands([i for i in sector if usable[i]], degrees)
            spans = [degrees[stretch[-1]] - degrees[stretch[0]] for stretch in stretches]
            for stretch, span in zip(stretches, spans):
                if span < min(_COMPOSITE_SUB_DEG, max(spans)) / 2:
                    usable[stretch] = False
    except ValueError:
        pass  # repeated angles: the look planner explains them
    positions = np.sort(order[usable[order]])
    return positions, center, empty, int(stranded - len(positions))


def _center_opposite_gap(degrees):
    """The center that puts a turn's cut inside its widest gap, or None if it is there.

    A circle with a gap still runs through 0/360, which must not become the
    end of a sector. ``degrees`` increase and span at most one turn.
    """
    gaps = np.diff(degrees, append=degrees[0] + 360.)
    widest = int(np.argmax(gaps))
    return None if widest == len(degrees) - 1 else float(degrees[widest] + gaps[widest] / 2 + 180.)


def _compute_band_composite(
    dataset,
    window_name: str,
    band_az_indices: list[int],
    freq_indices_sorted: list[int],
    elev_idx: int,
    pol_idx: int,
    freq_hz: np.ndarray,
    df: float,
    unit_scale: float,
    *,
    recon: str,
    elevation_deg: float,
    retain_complex: bool = False,
    resident_bytes: int = 0,
    az_center_deg: float | None = None,
    composite_side: int = 1024,
    scene_half_extent_m=None,
    progress=None,
    cancel_check=None,
    form: bool = True,
    repeats=(),
):
    """Stream a qualitative max-look composite of coherent narrow looks.

    Azimuths stored without phase in this band are left out before the looks
    are formed. As empty rows they would cut the taper of every look that
    spans them, which smears each point across the image. So are ``repeats``,
    the azimuth indices whose direction another one stands for.

    With ``retain_complex`` the result holds the measured samples of all looks,
    from which Mask Cut separates targets. It needs the image's axes only, so
    ``form=False`` leaves every pixel unknown.
    """
    az_values = _angle_values_to_degrees(dataset, "azimuth", np.asarray(dataset.azimuths)[band_az_indices])
    if az_center_deg is not None:
        az_values = _unwrap_degrees(az_values, az_center_deg)
    order = np.argsort(az_values)
    band_az_indices, az_values = [band_az_indices[i] for i in order], az_values[order]
    present = _measured_samples(dataset, band_az_indices, freq_indices_sorted,
                                elev_idx, pol_idx, cancel_check=cancel_check)
    if present is None:
        return "ISAR computation superseded."
    held = np.count_nonzero(present, axis=1)
    if not held.any():
        return _NO_PHASE_HISTORY
    once = np.array([row for row, index in enumerate(band_az_indices) if index not in repeats])
    positions, center, empty, stranded = _composite_azimuths(held, az_values, once)
    measured = [band_az_indices[i] for i in positions]
    if center is not None:
        az_center_deg = center
    geometry = _composite_geometry(dataset, measured, freq_hz, unit_scale,
        recon=recon, elevation_deg=elevation_deg, az_center_deg=az_center_deg,
        composite_side=composite_side, scene_half_extent_m=scene_half_extent_m,
        measured=present[positions], cancel_check=cancel_check)
    if isinstance(geometry, str):
        return geometry
    row_of = {index: row for row, index in enumerate(band_az_indices)}
    chunk_specs, half, body_half, pitch, counts = geometry
    full_source_token = _selected_data_token(
        dataset,
        band_az_indices,
        elev_idx,
        freq_indices_sorted,
        pol_idx,
        cancel_check=cancel_check,
    )
    if full_source_token is None:
        return "ISAR computation superseded."
    composite_bytes = BATCH_BYTES + (4 * counts[0] * counts[1] if form else 0)
    if retain_complex:
        composite_bytes += 16 * len(band_az_indices) * len(freq_indices_sorted)
    try:
        _validate_isar_working_set(composite_bytes, operation="wide-aperture composite",
                                  resident_bytes=resident_bytes)
    except ValueError as exc:
        return f"ISAR working-set preflight blocked: {exc}"
    axis, y_axis = [np.linspace(-h, h, n) for h, n in zip(body_half, counts)]
    axis[len(axis)//2] = y_axis[len(y_axis)//2] = 0.0
    comp = (allocate_result(tuple(counts), np.float32, fill=np.nan) if form
            else np.broadcast_to(np.float32(np.nan), counts))
    az_nonuni = 0.0
    fr_nonuni = 0.0
    az_gap_fraction = 0.0
    fr_gap_fraction = 0.0
    az_gap_count = 0
    fr_gap_count = 0
    az_largest_gap = 0.0
    fr_largest_gap = 0.0
    phase_coverage = 1.0
    look_diagnostics = []
    supported = np.zeros(2)

    # Form, rotate, and discard one sublook at a time. Only the final
    # float32 composite and bounded interpolation scratch remain resident.
    for number, (chunk, chunk_az) in enumerate(chunk_specs if form else (), 1):
        center_deg = float(np.mean(chunk_az))
        theta_c = np.deg2rad(center_deg)
        if progress is not None:
            progress(f"Forming composite look {number}/{len(chunk_specs)}")
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."
        ct, st = abs(np.cos(theta_c)), abs(np.sin(theta_c))
        look_half = None if half is None else (ct*half[0] + st*half[1], st*half[0] + ct*half[1])
        look_measured = present[[row_of[index] for index in chunk]]
        look_plan = plan_isar(chunk_az, freq_hz, elevation_degrees=elevation_deg, scene_half_extent_m=look_half,
            reconstruction=recon, mode='coherent', window=window_name, measured=look_measured)
        if recon == "backprojection":
            from GRIM_Backend.isar.backprojection import form_band
            seen = supported_half_extents(chunk_az, freq_hz, elevation_deg, look_measured, center_deg)
            r = form_band(dict(
                dataset=dataset, window_name=window_name, freq_indices_sorted=freq_indices_sorted,
                elev_idx=elev_idx, pol_idx=pol_idx, freq_hz=freq_hz, unit_scale=unit_scale,
                az_center_deg=center_deg, elevation_deg=elevation_deg, cancel_check=cancel_check,
                scene_half_extent_m=seen if look_half is None else np.minimum(seen, look_half),
                measured=look_measured,
            ), chunk, look_plan, resident_bytes + composite_bytes)
        else:
            r = _compute_band(
                dataset, window_name, chunk, freq_indices_sorted, elev_idx, pol_idx,
                freq_hz, df, unit_scale,
                az_target_deg=None, recon=recon,
                az_center_deg=center_deg, elevation_deg=elevation_deg,
                retain_complex=False,
                resident_bytes=resident_bytes + composite_bytes,
                measured=look_measured,
                cancel_check=cancel_check,
            )
        if isinstance(r, str):
            return r
        # If the steps change inside the look, PFA does not center it at the mean of its samples.
        theta_c = np.deg2rad(r["image_contract"]["look_center_degrees"])
        cos, sin = np.cos(theta_c), np.sin(theta_c)
        # What a look does not support, it would show at another place.
        outline = r["supported_area"] @ [[cos, -sin], [sin, cos]]
        supported = np.maximum(supported, np.abs(outline).max(axis=0))
        look_diagnostics.append({"sampling": r.get("sampling", {}), "psf": r.get("psf", {}),
            "phase_coverage": r.get("phase_coverage", 0.),
            "accuracy_plan": look_plan})
        az_nonuni = max(az_nonuni, r.get("az_nonuniformity", 0.0))
        fr_nonuni = max(fr_nonuni, r.get("freq_nonuniformity", 0.0))
        az_gap_fraction = max(az_gap_fraction, r.get("az_gap_fraction", 0.0))
        fr_gap_fraction = max(fr_gap_fraction, r.get("freq_gap_fraction", 0.0))
        az_gap_count = max(az_gap_count, r.get("az_gap_count", 0))
        fr_gap_count = max(fr_gap_count, r.get("freq_gap_count", 0))
        az_largest_gap = max(az_largest_gap, r.get("az_largest_gap", 0.0))
        fr_largest_gap = max(fr_largest_gap, r.get("freq_largest_gap", 0.0))
        phase_coverage = min(phase_coverage, r.get("phase_coverage", 1.0))

        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."
        _max_rotated_look(comp, axis, y_axis, r, theta_c, outline)
        del r
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."

    result = {
        "az_values": az_values,
        "magnitude": comp,
        "x_range": axis,
        "y_range": y_axis,
        "az_nonuniformity": az_nonuni,
        "freq_nonuniformity": fr_nonuni,
        "az_gap_fraction": az_gap_fraction,
        "freq_gap_fraction": fr_gap_fraction,
        "az_gap_count": az_gap_count,
        "freq_gap_count": fr_gap_count,
        "az_largest_gap": az_largest_gap,
        "freq_largest_gap": fr_largest_gap,
        "phase_coverage": phase_coverage,
        "supported_half_extent": [float(value) for value in supported],
        "source_selection_digest": full_source_token.hex(),
        "composite": len(chunk_specs),
        "composite_streamed": True,
        "composite_grid": {"extent": "union_of_rotated_sublook_coverage",
            "shape": counts, "pixel_pitch_limit": pitch, "origin_sampled": True},
        "composite_sublooks": [
            {"source_indices": chunk, "center_degrees": float(np.mean(chunk_az)),
             "span_degrees": float(np.ptp(chunk_az)), "sample_count": len(chunk)}
            for chunk, chunk_az in chunk_specs
        ],
        "composite_aggregation": "maximum_magnitude",
        "magnitude_missing_value": "nan_outside_sublook_coverage",
        "composite_look_diagnostics": look_diagnostics,
        "image_contract": {"version": 1, "engine_version": ENGINE_VERSION, "image_plane": "horizontal", "phase_convention": "unavailable",
            "phase_center": "dataset_fixed_origin", "amplitude_normalization": "maximum_unit_point_look_gain",
            "image_kind": "maximum_magnitude_composite", "distance_scale_per_metre": unit_scale,
            "cross_range_basis": [1., 0., 0.], "range_basis": [0., 1., 0.], "coordinate_signs": [1, 1]},
        "psf": {"definition": "nonlinear max-look composite; use individual sublook PSF diagnostics"},
    }
    if empty:
        result["isar_metadata_notes"] = [
            f"{empty} of {len(band_az_indices)} selected azimuths have little or no phase in this band "
            "and were left out of the composite" + (
                f", and so were {stranded} on short stretches between them, which would only give a coarse image"
                if stranded else "")]
    if retain_complex:
        result["complex_image_unavailable_reason"] = (
            "wide-aperture max-look composite is incoherent and has no "
            "physically defined complex image"
        )
        from GRIM_Backend.isar.masking import native_source
        middle = float(np.mean(az_values[once]))
        result["mask_inverse"] = native_source(
            dataset, np.asarray(band_az_indices)[once], freq_indices_sorted, elev_idx, pol_idx,
            degrees=az_values[once], center=middle, turn=middle, frequency_hz=freq_hz,
            elevation_degrees=elevation_deg, scale=unit_scale, window=window_name, cancel=cancel_check)
    return result


def compute_selection(params: dict):
    """Compute a captured multi-panel selection sequentially under one job."""
    requests = params.get('panel_requests')
    if requests is None:
        return compute_bands(params)
    results, elapsed = [], 0.
    for request in requests:
        check = params.get('cancel_check')
        if check is not None and check():
            return 'ISAR computation superseded.'
        captured = dict(request, cancel_check=check, progress=params.get('progress'))
        computed = compute_bands(captured)
        if isinstance(computed, str):
            return computed
        bands, duration = computed
        for index, band in enumerate(bands):
            results.append(dict(band, _panel_params=request, _panel_band_index=index))
        elapsed += duration
    return results, elapsed


def compute_bands(params: dict):
    """Capture one memory policy and bounded staging allocation per worker."""
    limit = resolve_memory_limit(params.get("memory_limit_bytes"))
    params = dict(params, memory_limit_bytes=limit)
    with compute_memory_policy(limit, allow_exceed=params.get("memory_allow_exceed", False)):
        # Retain only a modest fraction of the formation budget in ordinary
        # staging arrays. Larger destinations map directly to temporary disk.
        with operation_result_storage("auto", ram_budget_bytes=min(128 * 1024**2, limit // 8)):
            # Every band digests and slices the same source: validate a
            # retained raw pair once for the formation, not once per read.
            with raw_coverage_scope():
                from GRIM_Backend.isar.source_frame import processing_params, restore_source_contract
                return restore_source_contract(_compute_bands(processing_params(params)), params["dataset"])


class _EvenLooks:
    """``stored`` with the azimuths ``indices`` at the ``degrees`` that they had before they were rounded."""

    def __init__(self, stored, indices, degrees):
        self.stored = stored
        self.azimuths = np.array(stored.azimuths, dtype=float)
        self.azimuths[indices] = common.convert_axis_values(
            degrees, "azimuth", "deg", common.axis_unit(stored, "azimuth"))

    def __getattr__(self, name):
        return getattr(self.stored, name)


def _looks_without_rounding(dataset, indices, degrees):
    """The ``degrees`` of the looks ``indices`` before they were rounded. 0 and 360 stay one turn apart."""
    azimuths = np.array(_angle_values_to_degrees(dataset, "azimuth", dataset.azimuths), dtype=float)
    order = np.argsort(azimuths)
    steps = np.r_[np.diff(azimuths[order]), max(360.0 - np.ptp(azimuths), 0.0)]
    if steps.max() > 2.0 * steps[-1] > 0.0:  # The sweep crosses the seam and starts after its largest gap.
        azimuths[order[:steps.argmax() + 1]] += 360.0
    looks = azimuths[indices]
    even, unit = selection_without_rounding(azimuths, indices)
    if unit > 0.0 and abs(np.ptp(looks) - 360.0) <= 1e-6:
        start = even[looks.argmin()]
        even = start + (even - start) * 360.0 / (even[looks.argmax()] - start)
    return np.asarray(degrees, dtype=float) + (even - looks), unit


def _compute_bands(params: dict):
    """Heavy half of the ISAR render: slicing, resampling, FFTs, display
    decimation. Pure numpy over the arrays captured in `params` — no Qt
    access — so the mixin runs it on a worker thread and the GUI stays live.
    Returns (band_results, elapsed_seconds), or an error-message string."""
    t_start = time.perf_counter()
    if not params.get("bands"):
        return "ISAR selection has no angular bands with at least two samples."
    band_results = []
    cancel_check = params.get("cancel_check")
    mode = normalize_aperture_mode(params.get("aperture_mode", "auto"))
    half = scene_extents(params.get("scene_half_extent_m"))
    composite_side = params.get("composite_side", _COMPOSITE_GRID_SIDE)
    if isinstance(composite_side, bool) or int(composite_side) != composite_side or composite_side < 32:
        return "Composite grid side must be an integer of at least 32."
    progress = params.get("progress")
    centers = params.get("band_centers") or [None] * len(params["bands"])
    # Rounded frequencies and azimuths would show a target again at places that the samples support.
    source, frequency_notes = params["dataset"], []
    unit = common.axis_unit(source, "frequency")
    frequencies, rounding = selection_without_rounding(
        np.asarray(source.frequencies, dtype=float) * _unit_to_hz_scale(unit), params["freq_indices_sorted"])
    if rounding > 0.0:
        params = dict(params, freq_hz=frequencies, df=float(np.mean(np.diff(frequencies))))
        frequency_notes = [rounding_note("frequencies", rounding / _unit_to_hz_scale(unit), f" {unit}")]
    for band_az_indices, band_center in zip(params["bands"], centers):
        params = dict(params, dataset=source)
        if band_center is not None:  # this sector crosses the azimuth seam
            params = dict(params, az_center_deg=band_center)
        elif params.get("band_centers"):
            params = dict(params, az_center_deg=None)
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."
        resident_bytes = _result_array_bytes(band_results)
        az_band = _angle_values_to_degrees(
            params["dataset"],
            "azimuth",
            np.asarray(params["dataset"].azimuths, dtype=float)[band_az_indices],
        )
        if params.get("az_center_deg") is not None:
            az_band = _unwrap_degrees(az_band, params["az_center_deg"])
        stored_looks, (az_band, rounding) = az_band, _looks_without_rounding(
            params["dataset"], band_az_indices, az_band)
        rounding_notes = ([rounding_note("azimuths", rounding, "°")] if rounding > 0.0 else []) + frequency_notes
        once, repeats = _each_direction_once(
            source, band_az_indices, params["freq_indices_sorted"], params["elev_idx"], params["pol_idx"])
        params = dict(params, dataset=once if rounding == 0.0 else _EvenLooks(once, band_az_indices, az_band))
        span = float(az_band.max() - az_band.min())
        measured = _measured_samples(params["dataset"], band_az_indices, params["freq_indices_sorted"],
                                     params["elev_idx"], params["pol_idx"], cancel_check=cancel_check)
        if measured is None:
            return "ISAR computation superseded."
        if not measured.any():
            return _NO_PHASE_HISTORY
        row_of = {index: row for row, index in enumerate(band_az_indices)}
        for repeat, other in repeats.items():
            measured[row_of[repeat]] = measured[row_of[other]]
        try:
            plan = plan_isar(az_band, params["freq_hz"], elevation_degrees=params.get("elevation_deg", 0.),
                scene_half_extent_m=half, reconstruction=params.get("recon", "auto"), mode=mode,
                look_center_degrees=params.get("az_center_deg"), window=params["window_name"],
                azimuth_grid=params.get("az_target_deg") is not None, measured=measured)
        except ValueError as exc:
            return f"ISAR planning: {exc}"
        recon = plan["selected_reconstruction"]
        if repeats and plan["image_kind"] == "coherent":
            measured = measured[[row_of[index] for index in band_az_indices if index not in repeats]]
            band_az_indices = [index for index in band_az_indices if index not in repeats]
        if plan["image_kind"] == "maximum_magnitude_composite":
            try:
                result = _compute_band_composite(
                    params["dataset"],
                    params["window_name"],
                    band_az_indices,
                    params["freq_indices_sorted"],
                    params["elev_idx"],
                    params["pol_idx"],
                    params["freq_hz"],
                    params["df"],
                    params["unit_scale"],
                    recon=recon,
                    elevation_deg=params.get("elevation_deg", 0.0),
                    retain_complex=bool(params.get("retain_complex", False)),
                    resident_bytes=resident_bytes,
                    az_center_deg=params.get("az_center_deg"),
                    composite_side=int(composite_side), scene_half_extent_m=half,
                    progress=progress,
                    cancel_check=cancel_check,
                    form=params.get("form_composite", True),
                    repeats=repeats,
                )
            except (ValueError, InterruptedError) as exc:
                return str(exc)
        elif recon == "backprojection":
            from GRIM_Backend.isar.backprojection import form_band
            try:
                result = form_band(dict(params, measured=measured), band_az_indices, plan, resident_bytes)
            except (ValueError, InterruptedError) as exc:
                return str(exc)
        else:
            result = _compute_band(
                params["dataset"],
                params["window_name"],
                band_az_indices,
                params["freq_indices_sorted"],
                params["elev_idx"],
                params["pol_idx"],
                params["freq_hz"],
                params["df"],
                params["unit_scale"],
                az_target_deg=params["az_target_deg"],
                az_center_deg=params.get("az_center_deg"),
                recon=recon,
                elevation_deg=params.get("elevation_deg", 0.0),
                retain_complex=bool(params.get("retain_complex", False)),
                resident_bytes=resident_bytes,
                measured=measured,
                progress=progress,
                cancel_check=cancel_check,
            )
        if isinstance(result, str):
            return result
        if rounding > 0.0:  # The image is named after the stored azimuths.
            looks, stored = np.sort(az_band), np.sort(stored_looks)
            result["az_values"] = stored[np.searchsorted((looks[1:] + looks[:-1]) / 2.0, result["az_values"])]
        result["accuracy_plan"] = plan
        result["resolved_reconstruction"] = recon
        result["memory_budget"] = {
            # Keep the report key readable by older replay/report consumers.
            "source_power_phase_bytes": _native_sample_bytes(params["dataset"]),
            "retained_previous_results_bytes": resident_bytes,
            "preparation_cache_bytes": _PREPROCESS_CACHE_BYTES, "preparation_cache_limit_bytes": _PREPROCESS_CACHE_LIMIT,
            "geometry_plan_cache_bytes": plan_cache_bytes(), "geometry_plan_cache_limit_bytes": 8 * 1024**2,
            "formation_limit_bytes": params["memory_limit_bytes"],
            "allow_above_budget": params.get("memory_allow_exceed", False),
            "definition": "Conservative formation estimate includes scratch, RAM/disk staging and retained results; source and caches are reported separately, not total RSS. The engineer can allow computation above this budget.",
        }
        if _cancel_requested(cancel_check):
            return "ISAR computation superseded."
        # Convention flips, applied to the FINAL image so they are exactly
        # equivalent for single looks and composites (a global mirror commutes
        # through the sub-aperture rotations): Flip X mirrors about x=0
        # (opposite azimuth rotation direction), Flip Y about y=0 (opposite
        # down-range sign). Both checked = the e^{+j2kr} phase convention.
        if params.get("flip_x"):
            result["magnitude"] = result["magnitude"][::-1, :]
            if "complex_image" in result:
                result["complex_image"] = result["complex_image"][::-1, :]
            result["x_range"] = -np.asarray(result["x_range"])[::-1]
            if "supported_area" in result:
                result["supported_area"] = result["supported_area"] * [-1, 1]
            contract = result.get("image_contract", {})
            contract["cross_range_basis"] = [-v for v in contract.get("cross_range_basis", [1., 0., 0.])]
            contract["coordinate_signs"][0] = -1
            if "spatial_frequency_origin_hz" in contract:
                contract["spatial_frequency_origin_hz"][0] *= -1
        if params.get("flip_y"):
            result["magnitude"] = result["magnitude"][:, ::-1]
            if "complex_image" in result:
                result["complex_image"] = result["complex_image"][:, ::-1]
            result["y_range"] = -np.asarray(result["y_range"])[::-1]
            if "supported_area" in result:
                result["supported_area"] = result["supported_area"] * [1, -1]
            contract = result.get("image_contract", {})
            contract["range_basis"] = [-v for v in contract.get("range_basis", [0., 1., 0.])]
            contract["coordinate_signs"][1] = -1
            if "spatial_frequency_origin_hz" in contract:
                contract["spatial_frequency_origin_hz"][1] *= -1
        if half is not None and not result.get("composite"):
            ix = np.flatnonzero(abs(result["x_range"]) <= half[0] * params["unit_scale"])
            iy = np.flatnonzero(abs(result["y_range"]) <= half[1] * params["unit_scale"])
            if len(ix) < 2 or len(iy) < 2:
                return "Requested scene contains fewer than two image pixels on an axis; enlarge the scene extent."
            crop = (slice(ix[0], ix[-1] + 1), slice(iy[0], iy[-1] + 1))
            for key in ("magnitude", "complex_image"):
                if key in result:
                    source_crop = result[key][crop]
                    cropped = allocate_result(source_crop.shape, source_crop.dtype)
                    for block in result_blocks(cropped.shape):
                        if _cancel_requested(cancel_check):
                            return "ISAR computation superseded."
                        cropped[block] = source_crop[block]
                    result[key] = cropped
            del source_crop
            result["x_range"] = result["x_range"][ix].copy()
            result["y_range"] = result["y_range"][iy].copy()
            result["scene_cropped"] = True
        if params.get("retain_mask_source"):
            result["mask_magnitude"] = result["magnitude"]
        # Legacy, explicitly requested overview only. All application plots,
        # script replays and default headless calls retain the full grid.
        if params.get("decimate_display", False):
            if _cancel_requested(cancel_check):
                return "ISAR computation superseded."
            max_side = min(common.MAX_IMAGE_SIDE, int(np.sqrt(common.MAX_IMAGE_CELLS)))
            original_shape = result["magnitude"].shape
            if max(original_shape) > max_side:
                from GRIM_Backend.isar.geometry import pool_image_peaks
                x_stride = max(1, int(np.ceil(original_shape[0] / max_side)))
                y_stride = max(1, int(np.ceil(original_shape[1] / max_side)))
                blocks = [(start, min(start + x_stride, original_shape[0]))
                          for start in range(0, original_shape[0], x_stride)]
                reduced, iy, ix = pool_image_peaks(result["magnitude"].T, y_stride, blocks)
                result["magnitude"] = reduced.T
                result["display_peak_x_indices"] = ix
                result["display_peak_y_indices"] = iy
            result["display_decimated"] = result["magnitude"].shape != original_shape
            if result["display_decimated"]:
                from GRIM_Backend.isar.geometry import reduced_axis_edges
                result["display_x_edges"] = reduced_axis_edges(result["x_range"], max_side)
                result["display_y_edges"] = reduced_axis_edges(result["y_range"], max_side)
            if _cancel_requested(cancel_check):
                return "ISAR computation superseded."
        contract_assumptions = tuple(
            str(value) for value in params.get("isar_contract_assumptions", ())
        )
        metadata_notes = list(dict.fromkeys(
            [*params.get("isar_metadata_notes", ()), *result.get("isar_metadata_notes", ())]))
        result["isar_contract_user_assumed"] = bool(contract_assumptions or metadata_notes)
        result["isar_metadata_notes"] = metadata_notes + rounding_notes
        result["isar_contract_undeclared_fields"] = list(contract_assumptions)
        source_time = plot_phase_conventions(params["dataset"])[0]
        result["time_convention_conjugated"] = source_time == "-jwt"
        result["image_contract"].update(
            source_time_convention=source_time or "undeclared",
            processing_time_convention="+jwt",
            time_convention_conjugated=source_time == "-jwt",
        )
        band_results.append(result)
    return band_results, time.perf_counter() - t_start


def form_isar(
    dataset,
    *,
    azimuth_indices=None,
    frequency_indices=None,
    elevation_index: int = 0,
    polarization_index: int = 0,
    window: str = "Hanning",
    reconstruction: str = "auto",
    length_unit: str = "m",
    aperture_center_degrees: float | None = None,
    azimuth_target_degrees: np.ndarray | None = None,
    flip_x: bool = False,
    flip_y: bool = False,
    retain_complex: bool = False,
    decimate_display: bool = False,
    legacy_metadata_attested: bool = False,
    aperture_mode: str = "auto",
    scene_half_extent_m=None,
    composite_side: int = 1024,
    memory_limit_bytes: int | None = None,
    memory_allow_exceed: bool = False,
    cancel_check=None,
    progress=None,
):
    """Form ISAR images without Qt.

    Returns ``(band_results, elapsed_seconds)`` using the same physical path as
    the GUI. ``reconstruction`` accepts ``auto``, ``fast``, ``accurate``, or
    ``backprojection`` (native polar coherent imaging, including 360°).
    ``auto`` is backprojection, for composite looks as well. Only with an
    azimuth grid (``azimuth_target_degrees``) is it ``accurate``.
    ``aperture_mode`` is ``auto`` (legacy >20° max-look policy), ``coherent``
    (any aperture through 360°), or ``composite``. Each composite look is bounded to 10°; grid side
    specifies a minimum of 32 pixels on the shorter axis, growing to preserve
    sublook pixel spacing without a fixed upper pixel limit. Coherent apertures >=90° automatically use
    backprojection regardless of PFA preference. Without an entered scene, a backprojection
    image covers the area that the samples support. Full circles use the body
    frame at 0° unless a center is supplied, count a closing endpoint once, and
    use uniform angular weighting (the frequency window still applies).
    Backprojection uses native selected angles, ignoring azimuth resampling.
    Its complex image supports export and spatial masks with approximate
    native-polar radar reconstruction. ``scene_half_extent_m=(x,y)`` specifies the
    occupied horizontal scene for planning and crops the retained image.
    Native sampling diagnostics use acquired samples before interpolation.
    Support PSF cuts and a complex phase/frame contract accompany results.
    ``cancel_check`` is a callable returning true to stop at a processing block;
    ``progress`` receives stage text. Callbacks run on the calling thread.
    ``memory_limit_bytes`` defaults to half available RAM. Set
    ``memory_allow_exceed=True`` to continue above the conservative estimate.
    Fourier staging spills to disk; each complete padded 1-D FFT still requires RAM.
    ``retain_complex=True`` keeps each coherent band's complex image for
    scientific export, and the measured samples for a cut by place; the
    default returns magnitude only to limit memory.
    ``decimate_display=True`` explicitly requests a legacy pooled overview.
    Application plots, script replays and scientific exports use the full grid.
    ``legacy_metadata_attested`` is retained only for backward compatibility
    with older recorded scripts. Missing legacy convention metadata is now a
    recorded user assumption. Conflicting/unsupported metadata produces notes,
    not a formation veto; selected angles and flip settings remain user choices.
    """
    contract_assumptions: list[str] = []
    metadata_notes: list[str] = []
    preflight_error = _isar_preflight_error(
        dataset,
        legacy_metadata_attested=legacy_metadata_attested,
        flip_x=bool(flip_x),
        flip_y=bool(flip_y),
        undeclared_out=contract_assumptions,
        notes_out=metadata_notes,
    )
    if preflight_error is not None:
        raise ValueError(f"ISAR blocked: {preflight_error}")

    az_indices = list(range(len(dataset.azimuths))) if azimuth_indices is None else sorted(
        int(i) for i in azimuth_indices
    )
    freq_indices = list(range(len(dataset.frequencies))) if frequency_indices is None else sorted(
        int(i) for i in frequency_indices
    )
    if len(az_indices) < 2 or len(freq_indices) < 2:
        axis_name = common.angular_axis_name(dataset, "azimuth").lower()
        raise ValueError(
            f"ISAR requires at least two {axis_name} and two frequency samples"
        )
    if len(set(az_indices)) != len(az_indices):
        raise ValueError("azimuth_indices must not contain duplicates")
    if len(set(freq_indices)) != len(freq_indices):
        raise ValueError("frequency_indices must not contain duplicates")
    if any(index < 0 or index >= len(dataset.azimuths) for index in az_indices):
        raise IndexError("azimuth_indices contains an out-of-range index")
    if any(index < 0 or index >= len(dataset.frequencies) for index in freq_indices):
        raise IndexError("frequency_indices contains an out-of-range index")
    if not (0 <= elevation_index < len(dataset.elevations)):
        raise IndexError("elevation_index is out of range")
    if not (0 <= polarization_index < len(dataset.polarizations)):
        raise IndexError("polarization_index is out of range")

    frequency_values = np.asarray(dataset.frequencies, dtype=float)[freq_indices]
    order = np.argsort(frequency_values)
    freq_indices = [freq_indices[int(i)] for i in order]
    frequency_values = frequency_values[order]
    if not np.all(np.isfinite(frequency_values)) or np.any(np.diff(frequency_values) <= 0.0):
        raise ValueError("ISAR frequency samples must be finite and strictly increasing")
    frequency_hz = frequency_values * _unit_to_hz_scale(
        str((dataset.units or {}).get("frequency", ""))
    )
    window_name = _window_name(window)
    _, unit_scale = _length_unit(length_unit)
    recon_key = str(reconstruction).strip().lower()
    if recon_key in {"auto", "backprojection"}:
        pass
    elif recon_key in {"accurate", "cartesian", "pfa-accurate"}:
        recon_key = "accurate"
    elif recon_key in {"fast", "fft", "pfa", "fast-pfa"}:
        recon_key = "fft"
    else:
        raise ValueError("reconstruction must be 'auto', 'fast', 'accurate', or 'backprojection'")

    if aperture_center_degrees is not None:
        try:
            aperture_center_degrees = float(aperture_center_degrees)
        except (TypeError, ValueError) as exc:
            raise ValueError("aperture_center_degrees must be finite") from exc
        if not np.isfinite(aperture_center_degrees):
            raise ValueError("aperture_center_degrees must be finite")

    azimuth_degrees = _angle_values_to_degrees(dataset, "azimuth", dataset.azimuths)
    az_indices = aperture_indices(az_indices, azimuth_degrees, aperture_center_degrees)
    azimuth_target = _validated_azimuth_target(
        dataset,
        az_indices,
        azimuth_target_degrees,
        aperture_center_degrees=aperture_center_degrees,
    )

    if aperture_center_degrees is not None or azimuth_target_degrees is not None:
        bands, band_centers = [az_indices], None
    else:
        bands, band_centers = aperture_bands(az_indices, azimuth_degrees)
        if any(len(b) < 2 for b in bands):
            raise ValueError("An isolated azimuth sector has fewer than two samples; select a contiguous angular sector")
    result = compute_bands({
        "dataset": dataset,
        "bands": bands,
        "freq_indices_sorted": freq_indices,
        "elev_idx": int(elevation_index),
        "elevation_deg": float(
            _angle_values_to_degrees(
                dataset, "elevation", [dataset.elevations[elevation_index]]
            )[0]
        ),
        "pol_idx": int(polarization_index),
        "freq_hz": frequency_hz,
        "df": float(np.mean(np.diff(frequency_hz))),
        "unit_scale": unit_scale,
        "az_target_deg": azimuth_target,
        "az_center_deg": aperture_center_degrees,
        "band_centers": band_centers,
        "window_name": window_name,
        "recon": recon_key,
        "flip_x": bool(flip_x),
        "flip_y": bool(flip_y),
        "retain_complex": bool(retain_complex),
        "decimate_display": bool(decimate_display),
        "isar_contract_assumptions": contract_assumptions,
        "isar_metadata_notes": metadata_notes,
        "aperture_mode": aperture_mode, "scene_half_extent_m": scene_half_extent_m,
        "composite_side": composite_side,
        "memory_limit_bytes": memory_limit_bytes, "memory_allow_exceed": memory_allow_exceed,
        "cancel_check": cancel_check, "progress": progress,
    })
    if isinstance(result, str):
        raise ValueError(result)
    return result


def render(self, *, composite=False) -> None:
    """Compatibility entrypoint for the ISAR presentation adapter."""
    from .isar_render import render as implementation
    return implementation(self, composite=composite)


def display_results(self, params: dict, band_results: list, elapsed: float) -> None:
    """Compatibility entrypoint for the ISAR presentation adapter."""
    from .isar_render import display_results as implementation
    return implementation(self, params, band_results, elapsed)
