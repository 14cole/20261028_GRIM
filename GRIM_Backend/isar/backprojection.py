"""Coherent far-field backprojection on native polar measurements.

No angular interpolation or small-angle approximation is used. A nonuniform
FFT sums the acquired samples at their exact angles and frequencies, so uneven
frequency spacing needs no separate path. It retains the carrier phase and
missing-sample mask.
"""
from __future__ import annotations

from functools import partial

import numpy as np
from scipy.fft import ifft, next_fast_len

from GRIM_Backend.datasets.periodic_azimuth import distinct_directions, tolerance

from .quality import C0
from .support import (gap_summary, sampling_limits, spacing_weights, steps_without_gaps, supported_area,
                      supported_half_extents)


def geometry(azimuth_degrees, frequency_hz, elevation_degrees, half=None, center=None, measured=None):
    """Angles, image axes (m) and resolution of one coherent image.

    Without the scene's ``half`` extents, a sector covers the area that its
    samples support, and an aperture of 90 degrees or more the square inside
    the circle that every look supports. ``measured`` tells which samples
    exist, by azimuth and frequency; without it, all do.
    """
    selected, freq = np.asarray(azimuth_degrees, float), np.asarray(frequency_hz, float)
    az = np.unique(selected)
    if len(az) > 1 and abs(np.ptp(az) - 360.) <= tolerance(360.):
        measured = None if measured is None else measured[selected < az[-1]]
        selected, az = selected[selected < az[-1]], az[:-1]
    if len(az) < 2:
        raise ValueError('Backprojection requires at least two distinct look directions; 0° and 360° are the same look.')
    if np.ptp(az) > 360.:
        raise ValueError('Select at most one azimuth revolution for coherent imaging.')
    steps = np.diff(az)
    # The step that closes the circle is as large as those around it. One other gap there does not matter.
    usual = max(np.median(steps), *(np.sort(ends)[-2:][0] for ends in (steps[:6], steps[-6:]))) if len(steps) > 1 else 0.
    full_circle = len(az) >= 3 and 360 - np.ptp(az) <= 1.5 * usual + 1e-8
    center = float(center if center is not None else (0. if full_circle else np.mean(az)))
    theta = np.deg2rad(az - center)
    projection = abs(float(np.cos(np.deg2rad(elevation_degrees))))
    factor = 4 * np.pi * projection / C0
    if np.ptp(az) < 90.:
        support = supported_half_extents(selected, freq, elevation_degrees, measured)
    else:
        support = [min(sampling_limits(selected, freq, elevation_degrees, measured)) / np.sqrt(2)] * 2
    half = np.asarray(half if half is not None else support, float)
    u = np.outer(np.sin(theta), freq[[0, -1]])
    v = np.outer(np.cos(theta), freq[[0, -1]])
    resolution = 2 * np.pi / (factor * np.array([np.ptp(u), np.ptp(v)]))
    # The image leaves out the carrier in the middle of the measured support, so
    # its pixels only have to follow the envelope.
    origin = np.array([u.max() + u.min(), v.max() + v.min()]) / 2
    ratios = 4 * half / resolution
    if not np.all(np.isfinite(ratios)) or np.any(ratios <= 0):
        raise ValueError('Backprojection requires finite positive scene extents and pixel spacing.')
    counts = [max(1, int(np.ceil(value))) for value in ratios]
    from GRIM_Backend.plotting.modes.isar_mode import _validate_isar_working_set
    _validate_isar_working_set(working_set_bytes([range(2 * n + 1) for n in counts], len(freq)),
        operation='Coherent backprojection')
    axes = [np.linspace(-h, h, 2 * int(n) + 1) for h, n in zip(half, counts)]
    return theta, center, full_circle, factor, axes, resolution, origin, support


def working_set_bytes(axes, frequency_count):
    """Shared GUI/worker bound: 2x oversampled complex grid (32 bytes per pixel),
    its half-cropped copy (16), the output, and one block of kernel weights."""
    return 64 * len(axes[0]) * len(axes[1]) + 1024 * int(frequency_count) + 16*1024**2


# A sample spreads over this many points of a 2x oversampled grid. Eight points
# reproduce the direct sum to about 1e-6 of the image peak.
_KERNEL_WIDTH = 8
_KERNEL_NODES, _KERNEL_NODE_WEIGHTS = np.polynomial.legendre.leggauss(64)


def _kernel(offset):
    inside = np.maximum(0., 1. - (2. * offset / _KERNEL_WIDTH)**2)
    return np.exp(2.3 * _KERNEL_WIDTH * (np.sqrt(inside) - 1.))


class _FourierAxis:
    """One uniform, origin-centered image axis of a nonuniform Fourier sum."""

    def __init__(self, axis):
        self.count = len(axis)
        self.size = next_fast_len(max(2 * self.count, 2 * _KERNEL_WIDTH))
        self.spacing = (axis[-1] - axis[0]) / (self.count - 1)
        pixels = np.arange(self.count) - self.count // 2
        self.pixels = pixels % self.size
        nodes = _KERNEL_NODES * _KERNEL_WIDTH / 2
        self.response = np.cos(2 * np.pi / self.size * pixels[:, None] * nodes) @ (
            _KERNEL_NODE_WEIGHTS * _KERNEL_WIDTH / 2 * _kernel(nodes))

    def stencil(self, wavenumber):
        """Grid points and weights for samples at ``wavenumber`` radians per meter."""
        position = wavenumber * self.spacing * self.size / (2 * np.pi)
        points = np.ceil(position - _KERNEL_WIDTH / 2).astype(np.int64)[:, None] + np.arange(_KERNEL_WIDTH)
        return points % self.size, _kernel(position[:, None] - points)

    def transform(self, grid, axis, workers=None):
        """Return the image pixels of ``grid`` along ``axis``, kernel removed."""
        grid = ifft(grid, axis=axis, norm='forward', overwrite_x=True, workers=workers)
        shape = [1] * grid.ndim
        shape[axis] = self.count
        pixels = np.take(grid, self.pixels, axis=axis)
        pixels /= self.response.reshape(shape)
        return pixels


class PolarSum:
    """Accumulate sum S(f, a) exp(+j factor (u x + v y)) on an image.

    ``u = f sin a`` and ``v = f cos a`` count from ``origin`` (Hz). This is a
    type-1 nonuniform FFT. The cost is one small stencil per sample plus one
    FFT, for any frequency spacing, instead of one interpolation per image
    pixel and look.
    """

    def __init__(self, x, y, factor, origin=(0., 0.)):
        self.x, self.y, self.factor, self.origin = _FourierAxis(x), _FourierAxis(y), factor, origin
        self.grid = np.zeros(self.x.size * self.y.size, np.complex64)

    def add(self, samples, theta, frequency_hz, cancel_check=None):
        looks, columns = np.nonzero(samples)
        for start in range(0, len(looks), 2048):
            if cancel_check is not None and cancel_check():
                raise InterruptedError('ISAR computation superseded.')
            look, column = looks[start:start+2048], columns[start:start+2048]
            frequency = frequency_hz[column]
            ix, wx = self.x.stencil(self.factor * (frequency * np.sin(theta[look]) - self.origin[0]))
            iy, wy = self.y.stencil(self.factor * (frequency * np.cos(theta[look]) - self.origin[1]))
            values = samples[look, column][:, None] * wx
            np.add.at(self.grid, (ix[:, :, None] * self.y.size + iy[:, None, :]).ravel(),
                      (values[:, :, None] * wy[:, None, :]).ravel().astype(np.complex64))

    def image(self, workers=None):
        """Transform the grid in place; the accumulator is empty afterward."""
        grid, self.grid = self.grid.reshape(self.x.size, self.y.size), None
        half = self.x.transform(grid, 0, workers)
        del grid
        return self.y.transform(half, 1, workers)


class _OriginCut:
    """Accumulate sum weight exp(+j wavenumber position) along one image axis."""

    def __init__(self, axis):
        self.axis = _FourierAxis(axis)
        self.grid = np.zeros(self.axis.size, complex)

    def add(self, wavenumber, weights):
        points, kernel = self.axis.stencil(wavenumber.ravel())
        np.add.at(self.grid, points.ravel(), (weights.ravel()[:, None] * kernel).ravel())

    def response(self):
        return self.axis.transform(self.grid, 0)


def _cut_metrics(response, axis):
    power = abs(response)**2
    center = len(axis)//2
    if power[center] <= 0:
        return {'status': 'not_computed', 'reason': 'zero weighted support'}
    right = power[center:] / power[center]
    below = np.flatnonzero(right <= .5)
    fwhm = None
    if len(below) and below[0] > 0:
        i = below[0]
        fraction = (right[i-1]-.5)/(right[i-1]-right[i])
        fwhm = float(2*(axis[center+i-1] + fraction*(axis[center+i]-axis[center+i-1])))
    return {'status': 'partial', 'power_fwhm': fwhm,
            'reason': 'Origin cut on output grid; sidelobe metrics not evaluated'}


def _window_at(window, positions):
    """The aperture window at the increasing ``positions``, whatever their steps are. A gap takes no part of it."""
    count = len(positions)
    if count > 2:
        places = np.r_[0., np.cumsum(steps_without_gaps(positions))]
        unit = places[-1] / (count - 1)
        # In an even sweep the number of a sample is its place. Positions can have been stored with 32 bits.
        if np.abs(places / unit - np.arange(count)).max() > 1e-3 + 1e-6 * np.abs(positions).max() / unit:
            return np.interp(places / places[-1], np.linspace(0., 1., 4097), window(4097))
    return window(count)


def form_band(params, indices, plan, resident_bytes=0):
    """One coherent image. ``params['measured']`` tells which samples of ``indices`` exist, or is None if all do."""
    # Import lazily to share established source, units, storage and budget rules.
    from GRIM_Backend.plotting.modes import isar_mode as core
    dataset, freq = params['dataset'], np.asarray(params['freq_hz'])
    cancel, progress = params.get('cancel_check'), params.get('progress')
    # A closing endpoint is the look stored first, counted once. The body frame
    # turns azimuth around, so go by the stored positions.
    rows = np.argsort(np.asarray(indices))
    az = core._angle_values_to_degrees(dataset, 'azimuth', np.asarray(dataset.azimuths)[np.asarray(indices)[rows]])
    first = distinct_directions(az, every_turn=params.get('az_center_deg') is not None)
    az, rows = az[first], rows[first]
    if params.get('az_center_deg') is not None:
        az = core._unwrap_degrees(az, params['az_center_deg'])
    order = np.argsort(az, kind='stable')
    az, rows = az[order], rows[order]
    ids = np.asarray(indices)[rows]
    measured = None if params.get('measured') is None else params['measured'][rows]
    theta, center, circular, factor, axes, resolution, origin, support = geometry(
        az, freq, params.get('elevation_deg', 0.), params.get('scene_half_extent_m'), params.get('az_center_deg'), measured)
    x, y = axes
    native_bytes = 16 * len(ids) * len(freq) if params.get('retain_complex') else 0
    core._validate_isar_working_set(working_set_bytes(axes, len(freq)) + native_bytes,
        operation='Coherent backprojection', resident_bytes=resident_bytes)
    digest = core._selected_data_token(dataset, ids.tolist(), params['elev_idx'],
        params['freq_indices_sorted'], params['pol_idx'], cancel_check=cancel)
    if digest is None:
        raise InterruptedError('ISAR computation superseded.')
    # A full circle has no aperture endpoints to taper. Preserve all looks.
    window = partial(core._window_array, params['window_name'])
    wa, wf = np.ones(len(az)) if circular else _window_at(window, az), _window_at(window, freq)
    spacing = spacing_weights(az, freq, measured, circular)
    total = PolarSum(x, y, factor, origin)
    cuts = _OriginCut(x), _OriginCut(y)
    gain, valid_count = 0., 0
    conjugate = core.plot_phase_conventions(dataset)[0] == '-jwt'
    native_samples = (core.allocate_result((len(ids), len(freq)), np.complex128)
                      if params.get('retain_complex') else None)
    looks = max(1, 16384 // len(freq))
    for start in range(0, len(ids), looks):
        if cancel is not None and cancel():
            raise InterruptedError('ISAR computation superseded.')
        if progress is not None:
            progress(f'Coherent backprojection: look {start+1} of {len(ids)}')
        rows = slice(start, start + looks)
        samples = np.asarray(dataset.rcs_slice(np.ix_(ids[rows], [params['elev_idx']],
            params['freq_indices_sorted'], [params['pol_idx']])))[:, 0, :, 0]
        valid = np.isfinite(samples)
        if native_samples is not None:
            native_samples[rows] = samples
        valid_count += int(valid.sum())
        weights = valid * wa[rows, None] * wf * spacing(rows)
        gain += weights.sum()
        samples = np.where(valid, samples, 0.)
        if conjugate:
            samples = samples.conj()
        total.add(samples * weights, theta[rows], freq, cancel)
        for cut, direction in zip(cuts, (np.sin(theta[rows]), np.cos(theta[rows]))):
            cut.add(factor * direction[:, None] * freq, weights)
    if gain <= 0:
        raise ValueError('Backprojection requires finite complex samples with nonzero window weight.')
    if progress is not None:
        progress('Coherent backprojection: forming the image')
    image = core.allocate_result((len(x), len(y)), np.complex64)
    image[:] = total.image(core._FFT_WORKERS) / gain
    psf_x, psf_y = (cut.response() for cut in cuts)
    scale = params['unit_scale']
    contract = core.image_contract(theta, freq, center, params.get('elevation_deg', 0.), scale)
    contract.update(spatial_frequency_origin_hz=origin.tolist(), spatial_frequency_step_hz=None,
                    reconstruction='backprojection', scene_frame='body_at_zero_azimuth' if center == 0 else 'look_frame')
    plan.update(scene_half_extent_m=[float(abs(x).max()), float(abs(y).max())],
                scene_frame=contract['scene_frame'], center_degrees=center)
    if np.ptp(az) >= 90.:
        plan['warnings'].append('Backprojection coherently sums native looks; aspect-dependent scattering can interfere across a wide aperture.')
    if params.get('az_target_deg') is not None:
        plan['warnings'].append('Backprojection uses the selected native azimuth samples; the azimuth interpolation grid is not used.')
    magnitude = core.allocate_result(image.shape, np.float32)
    np.abs(image, out=magnitude)
    inverse = None
    if native_samples is not None:
        from .masking import native_source
        inverse = native_source(
            dataset, ids, params['freq_indices_sorted'], params['elev_idx'], params['pol_idx'],
            degrees=az, center=center, frequency_hz=freq, elevation_degrees=params.get('elevation_deg', 0.),
            scale=scale, window=params['window_name'], samples=native_samples)
    area = dict(supported_half_extent=[float(value) * scale for value in support])
    if np.ptp(az) < 90.:
        area = supported_area(sampling_limits(az, freq, params.get('elevation_deg', 0.), measured), np.ptp(az), scale)
    gaps = {f'{axis}_{key}': value for axis, values in (('az', az), ('freq', freq))
            for key, value in zip(('gap_count', 'largest_gap', 'gap_fraction'), gap_summary(values))}
    return dict(az_values=az, x_range=x*scale, y_range=y*scale, magnitude=magnitude, **area, **gaps,
        **({'complex_image': image} if params.get('retain_complex') else {}),
        **({'mask_inverse': inverse} if inverse is not None else {}),
        image_contract=contract, phase_coverage=valid_count/(len(ids)*len(freq)),
        source_selection_digest=digest.hex(), accurate_pfa=False,
        sampling=dict(cross_resolution=float(resolution[0]*scale), range_resolution=float(resolution[1]*scale),
            cross_half_extent=area['supported_half_extent'][0], range_half_extent=area['supported_half_extent'][1],
            definition='Inverse projected spatial-frequency spans; every look samples the stated extents finely enough.'),
        psf={'definition': 'Origin cuts from the actual tapered native polar support, sampled on the output grid',
             'cross_range': _cut_metrics(psf_x, x*scale),
             'range': _cut_metrics(psf_y, y*scale)},
        spatial_frequency_support={'coverage_interpolation': 'native angles and frequencies; nonuniform FFT with an 8-point kernel on a 2x oversampled grid',
            'angular_window': 'uniform over full circle' if circular else params['window_name'],
            'sample_weighting': 'acquired samples weighted by their spacing, with aperture taper; missing samples zero weighted'})
