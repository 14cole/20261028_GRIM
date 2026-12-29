"""Static far-field ISAR planning, phase contracts, and origin PSF metrics."""
from __future__ import annotations

import numpy as np

from .support import C0, sampling_limits, supported_half_extents, supported_outline

ENGINE_VERSION = "2.7.0"
COMPOSITE_LOOK_DEGREES = 10.0


def cartesian_support_scale(theta, frequency_hz):
    """Fit a useful Cartesian rectangle inside a narrow polar annulus.

    Retain the original aperture when at least a quarter of the frequency
    bandwidth remains. Otherwise narrow U enough to retain half the bandwidth;
    this trades cross-range resolution for a nondegenerate coherent image.
    """
    theta, freq = np.asarray(theta, float), np.asarray(frequency_hz, float)
    psi = theta - theta.mean()
    maximum_u = float(freq[0] * np.max(abs(np.sin(psi))))
    width = float(freq[-1] - freq[0])
    available_sq = float(freq[-1]**2 - maximum_u**2)
    if available_sq >= (freq[0] + .25 * width)**2:
        return 1.0
    # Difference-of-squares form avoids loss of precision in narrow bands.
    retained_v = freq[0] + .5 * width
    limit_u = np.sqrt((freq[-1] - retained_v) * (freq[-1] + retained_v))
    return float(min(1.0, limit_u / max(maximum_u, np.finfo(float).tiny)))


def reconstruction_advisories(bands, unit_name="m", unit_scale=1.0):
    """Collect visible, nonblocking quality notes, including composite looks."""
    notes, limits = [], []
    for band in bands:
        limits.append(band.get('accuracy_plan', {}).get('fast_one_db_range_m'))
        for item in [band, *band.get('composite_look_diagnostics', [])]:
            notes.extend(item.get('isar_metadata_notes', []))
            notes.extend(item.get('accuracy_plan', {}).get('warnings', []))
    limits = [limit for limit in limits if limit is not None]
    if limits:
        notes.insert(0, f"Fast PFA reads targets more than 1 dB low beyond {min(limits) * unit_scale:.3g} {unit_name} "
                        "in range from the center. Choose Recommended to avoid this")
    return list(dict.fromkeys(notes))


def one_db_curvature_phase(window):
    """Range-curvature phase at the ends of a sector that costs a target 1 dB."""
    from GRIM_Backend.plotting.modes.isar_mode import _window_array
    taper, phase = np.asarray(_window_array(window, 129), float), np.linspace(0., 40., 801)
    left = abs(np.exp(1j * np.outer(phase, np.linspace(-1., 1., 129)**2)) @ taper) / taper.sum()
    return float(phase[np.argmax(left < 10**(-1 / 20))])



def scene_extents(value):
    if value is None:
        return None
    values = np.asarray(value, dtype=float)
    if values.shape != (2,) or not np.all(np.isfinite(values)) or np.any(values <= 0):
        raise ValueError("Scene half extents must be two finite positive distances in meters")
    return tuple(float(v) for v in values)


def aperture_mode(value):
    value = str(value).strip().lower()
    if value not in {"auto", "coherent", "composite"}:
        raise ValueError("aperture_mode must be 'auto', 'coherent', or 'composite'")
    return value


def plan_isar(azimuth_degrees, frequency_hz, *, elevation_degrees=0.0,
              scene_half_extent_m=None, reconstruction="auto", mode="auto", look_center_degrees=None,
              window="Hanning", azimuth_grid=False, measured=None):
    """Choose the method and estimate phase errors from acquired samples, before interpolation.

    ``auto`` is backprojection: only that reads every target in the supported
    area at its level. Fast PFA leaves out range curvature, and both PFAs
    interpolate, which costs up to 2 dB toward the edges. If the user asked for
    an ``azimuth_grid``, ``auto`` is Accurate PFA, which can use one.
    ``measured`` tells which samples exist, by azimuth and increasing frequency.

    Per-step phase checks are local sampling diagnostics, not a proof of
    invertibility or an interpolation-accuracy certificate.
    """
    selected_az = az = np.asarray(azimuth_degrees, dtype=float)
    if az.ndim == 1:
        az = np.unique(az)
    freq = np.sort(np.asarray(frequency_hz, dtype=float))
    if az.ndim != 1 or freq.ndim != 1 or min(az.size, freq.size) < 2:
        raise ValueError("ISAR planning needs at least two azimuths and frequencies")
    if not np.all(np.isfinite(az)) or not np.all(np.isfinite(freq)) or np.any(freq <= 0):
        raise ValueError("Planning axes must be finite and frequencies positive")
    if np.any(np.diff(az) <= 0) or np.any(np.diff(freq) <= 0):
        raise ValueError("Planning axes must contain distinct samples")
    elevation = float(elevation_degrees)
    projection = abs(float(np.cos(np.deg2rad(elevation))))
    if not np.isfinite(elevation) or projection < 1e-6:
        raise ValueError("Azimuth ISAR is degenerate at elevation ±90°")
    mode = aperture_mode(mode)
    if reconstruction not in {'fast', 'fft', 'accurate', 'auto', 'backprojection'}:
        raise ValueError('Unknown ISAR reconstruction')
    span = float(np.ptp(az))
    composite = mode == "composite" or (mode == "auto" and span > 20 and reconstruction != "backprojection")
    wide = not composite and span >= 90
    recommended = "accurate" if azimuth_grid and not composite and not wide else "backprojection"
    selected = ("backprojection" if wide else recommended if reconstruction == "auto"
                else "fft" if reconstruction == "fast" else reconstruction)
    backproject = not composite and selected == "backprojection"
    # Composite crop bounds use the fixed body frame. Coherent bounds use
    # the mean-look frame; native phase steps must use the matching basis.
    theta = np.deg2rad(az if composite else az - np.mean(az))
    half = scene_extents(scene_half_extent_m)
    explicit = half is not None
    limits = sampling_limits(selected_az, freq, elevation, measured)
    look_span = min(span, COMPOSITE_LOOK_DEGREES) if composite else span
    if half is None:
        half = (tuple(supported_outline(limits, np.linspace(-look_span / 2, look_span / 2, 41)).max(axis=0).tolist())
                if composite else supported_half_extents(selected_az, freq, elevation, measured))
    if backproject:
        from .backprojection import geometry
        geom = geometry(selected_az, freq, elevation, scene_extents(scene_half_extent_m), look_center_degrees, measured)
        theta = geom[0]
        half = tuple(float(abs(axis).max()) for axis in geom[4])
    x, y = half
    factor = 4 * np.pi * projection / C0
    az_step = factor * freq[-1] * float(np.max(x * abs(np.diff(np.sin(theta))) + y * abs(np.diff(np.cos(theta)))))
    freq_step = factor * float(np.max(np.diff(freq))) * float(np.max(x * abs(np.sin(theta)) + y * abs(np.cos(theta))))
    range_half = y
    if composite and explicit:  # the scene as the looks see it
        range_half = float(np.max(abs(np.sin(theta)) * x + abs(np.cos(theta)) * y))
    range_half = min(range_half, limits[1])
    # Fast PFA leaves out this phase at both ends of a sector or look.
    curvature = factor * freq[-1] * range_half * (1 - np.cos(np.deg2rad(look_span / 2)))
    one_db_range = (range_half * one_db_curvature_phase(window) / curvature
                    if selected == "fft" and curvature > 0 else np.inf)
    step = max(az_step, freq_step)
    # Fast PFA resamples frequency only when the acquired axis is not uniform;
    # this mirrors the 1e-3 relative-spread rule of the formation resampler.
    # Otherwise only the >= pi aliasing check below applies to frequency.
    freq_steps = np.diff(freq)
    frequency_interpolated = (selected == "accurate"
        or bool(np.ptp(freq_steps) >= 1e-3 * float(np.median(freq_steps))))
    interpolated_step = step if frequency_interpolated else az_step
    warnings = []
    if explicit and step >= np.pi:
        # Without an entered scene the bounds are the sampling limit itself.
        warnings.append("The requested scene exceeds the native per-step sampling limit. Interpolation does not recover missing information.")
    elif explicit and selected in {"fft", "accurate"} and interpolated_step > np.pi / 2:
        warnings.append("Phase changes exceed π/2 per sample near the scene edge; interpolation amplitude loss can be significant.")
    if composite:
        warnings.append("This selection produces a qualitative maximum-magnitude composite with no coherent complex image.")
    if wide and reconstruction not in {"auto", "backprojection"}:
        warnings.append("Sectors of 90° or more use backprojection instead of the chosen method.")
    support_scale = 1.0
    if not composite and selected == 'accurate':
        support_scale = cartesian_support_scale(theta, freq)
        if support_scale < 1:
            warnings.append(f'Narrow-band Cartesian support reduces the cross-range spatial-frequency span '
                            f'to {support_scale:.1%} of the full-aperture value; cross-range resolution is reduced. '
                            'Use a wider frequency band or narrower aperture to retain full support.')
    return {
        "aperture_degrees": span, "center_degrees": geom[1] if backproject else float(np.mean(az)),
        "frequency_min_hz": float(freq[0]), "frequency_max_hz": float(freq[-1]),
        "elevation_degrees": elevation, "image_plane": "horizontal",
        "scene_half_extent_m": list(half), "scene_extent_source": "requested" if explicit else "supported_by_samples",
        "scene_frame": ("body_at_zero_azimuth" if geom[1] == 0 else "look_frame") if backproject else ("body_at_zero_azimuth" if composite else "mean_look"),
        "fast_range_curvature_edge_rad": float(curvature),
        "fast_one_db_range_m": float(one_db_range) if one_db_range < range_half else None,
        "max_native_azimuth_phase_step_rad": float(az_step),
        "max_native_frequency_phase_step_rad": float(freq_step),
        "native_step_check_passed": bool(max(az_step, freq_step) < np.pi),
        "max_interpolated_phase_step_rad": None if backproject else float(interpolated_step),
        "recommended_reconstruction": recommended, "selected_reconstruction": selected,
        "cartesian_support_scale": support_scale,
        "aperture_mode": mode, "image_kind": "maximum_magnitude_composite" if composite else "coherent",
        "warnings": warnings,
    }


def image_contract(theta, frequency_hz, center_degrees, elevation_degrees, unit_scale):
    angle = np.deg2rad(center_degrees)
    theta = np.asarray(theta, dtype=float)
    freq = np.asarray(frequency_hz, dtype=float)
    return {
        "version": 1, "engine_version": ENGINE_VERSION,
        "image_plane": "horizontal", "distance_scale_per_metre": float(unit_scale),
        "image_kind": "coherent",
        "phase_convention": "spatial_frequency_origin_demodulated",
        "range_phase_convention": "S~exp(-j*2*k*R)",
        "phase_center": "dataset_fixed_origin",
        "spatial_frequency_origin_hz": [float(freq.mean() * theta[0]), float(freq[0])],
        "spatial_frequency_step_hz": [float(freq.mean() * np.mean(np.diff(theta))), float(np.mean(np.diff(freq)))],
        "projection_cos_elevation": abs(float(np.cos(np.deg2rad(elevation_degrees)))),
        "look_center_degrees": float(center_degrees), "elevation_degrees": float(elevation_degrees),
        "cross_range_basis": [float(np.cos(angle)), float(-np.sin(angle)), 0.0],
        "range_basis": [float(np.sin(angle)), float(np.cos(angle)), 0.0],
        "coordinate_signs": [1, 1],
        "amplitude_normalization": "unit_point_coherent_gain",
    }


def physical_coefficients(image, x_axis, y_axis, contract):
    """Restore physical point-coefficient phases without changing magnitude."""
    if contract.get("phase_convention") != "spatial_frequency_origin_demodulated":
        raise ValueError("Unsupported or missing complex image phase convention")
    scale = float(contract["distance_scale_per_metre"])
    u0, v0 = contract["spatial_frequency_origin_hz"]
    factor = 4j * np.pi / C0 * contract["projection_cos_elevation"]
    phase_x = np.exp(factor * u0 * np.asarray(x_axis) / scale)
    phase_y = np.exp(factor * v0 * np.asarray(y_axis) / scale)
    return np.asarray(image) * phase_x[:, None] * phase_y[None, :]


def _profile_metrics(aperture, spatial_step, projection, scale):
    n = len(aperture)
    count = min(65536, max(512, 8 * n))
    if count < n:
        return {"status": "not_computed", "reason": "PSF profile exceeds bounded diagnostic grid"}
    response = abs(np.fft.fftshift(np.fft.ifft(aperture, n=count)))**2
    center = count // 2
    peak = float(response[center])
    if peak <= 0:
        return {"status": "not_computed", "reason": "zero support"}
    response /= peak
    right = response[center:]
    below = np.flatnonzero(right <= .5)
    fwhm = None
    step = C0 * scale / (2 * projection * spatial_step * count)
    if below.size and below[0] > 0:
        i = int(below[0])
        crossing = i - 1 + (right[i - 1] - .5) / max(right[i - 1] - right[i], 1e-30)
        fwhm = float(2 * crossing * step)
    minima = np.flatnonzero((right[1:-1] <= right[:-2]) & (right[1:-1] < right[2:])) + 1
    if not minima.size:
        return {"status": "partial", "power_fwhm": fwhm, "reason": "no first PSF minimum resolved"}
    half = int(minima[0])
    main = np.zeros(count, dtype=bool)
    main[max(0, center - half):min(count, center + half + 1)] = True
    sidelobe = response[~main]
    return {"status": "computed", "power_fwhm": fwhm,
            "pslr_db": float(10 * np.log10(max(float(sidelobe.max(initial=0)), 1e-30))),
            "islr_db": float(10 * np.log10(max(float(sidelobe.sum()), 1e-30) / float(response[main].sum()))),
            "mainlobe_definition": "between first minima about origin peak"}


def psf_metrics(weights, window_az, window_freq, theta, frequency_hz, elevation_degrees, scale):
    """Actual origin PSF cuts for the windowed, regridded measurement support.

    Cut metrics are one-dimensional. They are neither a full 2D integrated
    sidelobe metric nor a guarantee of off-center focus.
    """
    projection = abs(float(np.cos(np.deg2rad(elevation_degrees))))
    theta, freq = np.asarray(theta), np.asarray(frequency_hz)
    cross = np.einsum('ij,j->i', weights, window_freq) * window_az
    down = np.einsum('ij,i->j', weights, window_az) * window_freq
    return {"definition": "origin PSF cuts on realized gridded support",
            "cross_range": _profile_metrics(cross, freq.mean() * np.mean(np.diff(theta)), projection, scale),
            "range": _profile_metrics(down, np.mean(np.diff(freq)), projection, scale)}


def sampled_peak_metrics(weights, window_az, window_freq, output_shape):
    """Half-pixel point-peak loss on the actual tapered measurement support.

    This isolates sampling loss, not interpolation error, scene aliasing or
    physical resolution. Accumulate bounded rows without a padded PSF image.
    """
    from .memory import BATCH_BYTES
    na, nf = weights.shape
    wa, wf = np.asarray(window_az), np.asarray(window_freq)
    pa = np.exp(1j*np.pi*np.arange(na)/output_shape[0])
    pf = np.exp(1j*np.pi*np.arange(nf)/output_shape[1])
    total = 0.
    response = np.zeros(4, complex)
    rows = max(1, BATCH_BYTES // max(nf*16, 1))
    for start in range(0, na, rows):
        stop = min(na, start+rows)
        w = np.asarray(weights[start:stop], dtype=float)*wa[start:stop,None]*wf[None,:]
        total += float(w.sum())
        for k, (a, f) in enumerate(((pa, pf), (pa, pf.conj()), (pa, np.ones(nf)), (np.ones(na), pf))):
            response[k] += np.einsum('ij,i,j->',w,a[start:stop],f,optimize=False)
    loss = -20*np.log10(np.maximum(abs(response)/max(total,1.e-30),1.e-30))
    return dict(fft_shape=list(output_shape), padding_factors=[output_shape[0]/na,output_shape[1]/nf],
        half_pixel_peak_loss_db=float(max(loss)),
        definition='Point target half-pixel sampling loss from actual tapered support; excludes gridding error and aliasing')
