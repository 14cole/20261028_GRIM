"""Reproducible spatial cuts fitted to original complex radar samples.

Arrays use (cross-range, down-range) order, independent of display resolution.
Native fitting avoids trying to undo tapered, interpolated display images.
Include is a spatial forward projection; Exclude retains the fit residual.
A cut image keeps the pixels of the plotted image, so its levels match the plot.
The fit (``mask_operator``) has cells of its own and only builds the radar
samples. It is not an image, because one scatterer is shared among many cells.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from copy import deepcopy
import json

import numpy as np
from matplotlib.path import Path
from matplotlib.transforms import Bbox

from GRIM_Backend.datasets.operations import keep_estimate_mark
from GRIM_Backend.datasets.result_storage import allocate_result, operation_result_storage, result_blocks
from GRIM_Backend.plotting.requests import PlotCancelled


RECONSTRUCTION_NOTE = (
    "Native-sample spatial decomposition: a minimum-norm complex least-squares image is fitted "
    "to the original samples before masking. It reaches beyond the plotted area, so noise and targets "
    "outside the plot do not end up inside the mask. Include is the forward projection of the "
    "selected coefficients; Exclude is original minus Include and retains the fit residual. "
    "A mask that covers all that the samples can tell apart is an exact pass-through. Missing samples stay unknown. "
    "The fit is checked on all finite native samples (relative complex error <=0.1%). "
    "A good data fit does not establish unique scattering attribution or calibrated component RCS."
)


@dataclass
class MaskImage:
    name: str
    x: np.ndarray
    y: np.ndarray
    magnitude: np.ndarray
    complex_image: np.ndarray | None = None
    inverse: dict | None = None
    metadata: dict = field(default_factory=dict)

    @property
    def reconstruction_reason(self):
        if self.inverse is not None:
            return RECONSTRUCTION_NOTE
        return "Image dataset only: plot the image again to retain the measured samples that a cut needs."


@dataclass
class MaskImageRequest:
    """Captured formation recipe for a lightweight playback frame."""
    name: str
    params: dict
    display: dict = field(default_factory=dict)
    source_digest: str | None = None
    metadata: dict = field(default_factory=dict)


def prepare_mask_source(request, cancel=None):
    from GRIM_Backend.plotting.modes.isar_mode import compute_bands
    options = dict(request.params, retain_complex=True, retain_mask_source=True, form_composite=False,
                   decimate_display=False, cancel_check=cancel)
    result = compute_bands(options)
    _check(cancel)
    if isinstance(result, str):
        raise ValueError(result)
    bands, _elapsed = result
    if request.source_digest is not None and bands[0].get('source_selection_digest') != request.source_digest:
        raise ValueError("The source data changed after this frame was plotted. Replot before making a cut.")
    image = image_from_band(bands[0], options)
    image.metadata['display'] = dict(request.display)
    return image


def native_source(dataset, azimuth_ids, frequency_ids, elevation_index, polarization_index, *,
                  degrees, center, frequency_hz, elevation_degrees, scale, window, turn=0., samples=None, cancel=None):
    """The measured samples behind an image, which a cut separates by place.

    ``degrees`` are the azimuths of ``azimuth_ids``. The samples are fitted in the
    frame of the look at ``center``, ``turn`` degrees from the frame of the image.
    """
    from GRIM_Backend.datasets.phase_conventions import plot_phase_conventions
    azimuth_ids, frequency_ids = np.asarray(azimuth_ids), np.asarray(frequency_ids)
    stored = getattr(dataset, 'stored', dataset)  # A cut keeps azimuths that were rounded.
    if samples is None:
        samples = allocate_result((len(azimuth_ids), len(frequency_ids)), np.complex128)
        for block in result_blocks(samples.shape):
            if cancel is not None and cancel():
                raise InterruptedError('ISAR computation superseded.')
            samples[block] = dataset.rcs_slice(np.ix_(
                azimuth_ids[block[0]], [elevation_index], frequency_ids[block[1]], [polarization_index]))[:, 0, :, 0]
    return dict(
        native_samples=samples, native_azimuth_degrees=np.array(degrees, float),
        native_frequency_hz=np.array(frequency_hz, float), look_center_degrees=float(center),
        image_turn_degrees=float(turn), elevation_degrees=elevation_degrees, distance_scale_per_metre=scale,
        conjugate_time=plot_phase_conventions(dataset)[0] == '-jwt',
        azimuths=np.asarray(stored.azimuths)[azimuth_ids], frequencies=np.asarray(dataset.frequencies)[frequency_ids],
        elevations=np.asarray(dataset.elevations)[[elevation_index]],
        polarizations=[str(dataset.polarizations[polarization_index])],
        units=dict(dataset.units or {}), extra=reconstruction_extra(dataset),
        history=str(dataset.history or ''), window=window)


def reconstruction_extra(dataset):
    """Retain coordinate/field lineage without claiming solver certification."""
    extra = dataset._safe_derived_scalar_extra(include_field_conventions=True)
    for key in ("phase_center_xyz_m", "phase_reference", "time_convention", "polarization_basis",
                "range_phase_convention", "imaging_coordinate_convention", "complex_field_domain", "measurement_geometry", "measurement_domain",
                "motion_compensation", "phase_center_motion"):
        if key in (dataset.extra or {}):
            extra[key] = deepcopy(dataset.extra[key])
    dataset._invalidate_assembly_sampling_hash(extra, "ISAR Mask Cut reconstruction")
    return keep_estimate_mark(extra, (dataset,))


def image_from_band(band, params):
    kind = "composite" if band.get("composite") else "isar"
    az = band["az_values"]
    inverse = band.get("mask_inverse") or {}
    dataset = params.get("dataset")
    polarization = (str(dataset.polarizations[params["pol_idx"]])
                    if dataset is not None and "pol_idx" in params else None)
    name = f"{'Composite' if kind == 'composite' else 'ISAR'} {az[0]:g}°–{az[-1]:g}°"
    return MaskImage(name, np.asarray(band["x_range"]).copy(), np.asarray(band["y_range"]).copy(),
                     band.get("mask_magnitude", band["magnitude"]), band.get("complex_image"),
                     band.get("mask_inverse"),
                     {"kind": kind, "unit": params.get("unit_name", "m"),
                      "contract": deepcopy(band.get("image_contract", {})),
                      "source_name": str(getattr(dataset, "source_path", "") or ""),
                      "source_dataset_id": params.get("source_dataset_id"),
                      "source_dataset_name": params.get("source_dataset_name"),
                      "source_selection_digest": band.get("source_selection_digest"),
                      "frequency_hz": np.asarray(params.get("freq_hz", inverse.get("native_frequency_hz", []))).tolist(),
                      "azimuth_degrees": np.asarray(az).tolist(),
                      "elevation_degrees": params.get("elevation_deg"), "polarization": polarization,
                      "window": params.get("window_name", inverse.get("window")),
                      "reconstruction": band.get("resolved_reconstruction"),
                      "notes": list(band.get("isar_metadata_notes", ())), "cuts": []})


def _check(cancel):
    if cancel is not None and cancel():
        raise PlotCancelled()


def cut_image(source, vertices, *, include, name, cancel=None):
    """Zero the discarded pixels on the original coordinate grid, preserving NaNs."""
    vertices = np.asarray(vertices, dtype=float)
    if vertices.ndim != 2 or vertices.shape[1] != 2 or len(vertices) < 3 or not np.isfinite(vertices).all():
        raise ValueError("Draw a rectangle or polygon with at least three finite vertices.")
    area = abs(np.sum(vertices[:, 0] * np.roll(vertices[:, 1], -1)
                      - vertices[:, 1] * np.roll(vertices[:, 0], -1)))
    if area <= 0:
        raise ValueError("The selected area is empty.")
    shape = (len(source.x), len(source.y))
    if source.magnitude.shape != shape:
        raise ValueError("This plot has no native mask source. Replot it before using Mask Cut.")
    # Positive radius includes the drawn boundary for counter-clockwise paths.
    signed = np.sum(vertices[:, 0] * np.roll(vertices[:, 1], -1)
                    - vertices[:, 1] * np.roll(vertices[:, 0], -1))
    if signed < 0:
        vertices = vertices[::-1]
    polygon = Path(np.vstack((vertices, vertices[0])))
    from .mask_geometry import BOUNDARY_TOLERANCE_METRES
    # Fixed physical tolerance keeps boundary membership invariant under units.
    scale = float(source.metadata.get('contract', {}).get('distance_scale_per_metre', 1.))
    tolerance = 2 * BOUNDARY_TOLERANCE_METRES * scale
    with operation_result_storage("auto"):
        magnitude = allocate_result(shape, source.magnitude.dtype)
        complex_image = (allocate_result(shape, source.complex_image.dtype)
                         if source.complex_image is not None else None)
        selected = 0
        for block in result_blocks(shape):
            _check(cancel)
            x, y = np.meshgrid(source.x[block[0]], source.y[block[1]], indexing="ij")
            inside = polygon.contains_points(np.column_stack((x.ravel(), y.ravel())),
                                             radius=tolerance).reshape(x.shape)
            selected += int(inside.sum())
            keep = inside if include else ~inside
            tile = source.magnitude[block]
            magnitude[block] = np.where(keep | ~np.isfinite(tile), tile, 0.)
            if complex_image is not None:
                tile = source.complex_image[block]
                complex_image[block] = np.where(keep | ~np.isfinite(tile), tile, 0.)
        if not selected:
            raise ValueError("The selected area contains no image pixel centers. Draw a larger area.")
    metadata = deepcopy(source.metadata)
    metadata.setdefault("cuts", []).append({"operation": "include" if include else "exclude",
                                            "vertices": vertices.tolist(), "source": source.name})
    return MaskImage(name.strip() or "Mask cut", source.x.copy(), source.y.copy(), magnitude,
                     complex_image, source.inverse, metadata)


def _fit_places(source, vertices):
    """Displayed positions in the frame of the fit (m)."""
    context = source.inverse
    signs = source.metadata.get('contract', {}).get('coordinate_signs', [1, 1])
    places = np.asarray(vertices, float) * signs / context['distance_scale_per_metre']
    turn = np.deg2rad(context['image_turn_degrees'])
    return places @ [[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]]


def _covers_the_fit(source, vertices):
    """Whether ``vertices`` contain everything that a fit of the samples can hold, also outside the image."""
    from .mask_operator import fit_half_extents
    context = source.inverse
    (x, y), _alike = fit_half_extents(
        context['native_azimuth_degrees'] - context['look_center_degrees'], context['native_frequency_hz'],
        context['elevation_degrees'], np.isfinite(context['native_samples']))
    places = _fit_places(source, vertices)
    mask = Path(np.vstack((places, places[:1])))
    return bool(mask.contains_point((x, y))) and not mask.intersects_bbox(Bbox([[-x, -y], [x, y]]), filled=False)


def support_note(source, vertices):
    """What to know before a cut if some look does not support the whole mask, or an empty text.

    A Composite shows every place that some look supports. All looks are fitted
    together, though, and Include loses level at those that do not support it.
    """
    from .support import look_limits
    context = source.inverse
    # What every look supports is convex, so the corners tell for the whole mask.
    x, y = _fit_places(source, vertices).T
    azimuth = np.asarray(context['native_azimuth_degrees'])
    measured = np.isfinite(context['native_samples'])
    filled = measured.any(axis=1)
    looks = np.deg2rad(azimuth[filled] - context['look_center_degrees'])
    sin, cos = np.sin(looks)[:, None], np.cos(looks)[:, None]
    limits, _repeat = look_limits(azimuth, context['native_frequency_hz'], context['elevation_degrees'], measured)
    text, supported = '', np.ones(len(looks), bool)
    for limit, distance, steps, where in ((limits[0, filled], x * cos - y * sin, 'azimuth', 'to the side of'),
                                          (limits[1, filled], x * sin + y * cos, 'frequency', 'ahead of and behind')):
        near = (np.abs(distance) <= limit[:, None] * (1. + 1e-9)).all(axis=1)
        if not near.all():
            shown = float(f"{limit[~near].min() * context['distance_scale_per_metre']:.3g}")
            text += f"The {steps} steps support only {shown:g} {source.metadata['unit']} {where} the center. "
        supported &= near
    if not text or _covers_the_fit(source, vertices):  # then the samples are passed on
        return ''
    if not supported.any():
        return text + 'Part of the mask lies farther out at every azimuth, so Include reads too low.'
    return text + ('Part of the mask lies farther out at some azimuths, where Include reads too low. '
                   'Plot only the other azimuths to cut it right.')


def _fit_inside(source, vertices, cancel=None):
    """Samples of everything inside ``vertices``, and how well the fit reproduces all samples."""
    from .mask_operator import PolarFit
    context = source.inverse
    measured = np.asarray(context['native_samples'], complex)
    valid = np.isfinite(measured)
    observed = measured[valid].conj() if context['conjugate_time'] else measured[valid]
    amplitude = float(np.max(abs(observed), initial=0.)) or 1.
    observed = observed / amplitude
    fit = PolarFit(context['native_azimuth_degrees'] - context['look_center_degrees'],
                   context['native_frequency_hz'], context['elevation_degrees'], valid=valid, cancel=cancel)
    solved = fit.solve(observed)
    residual = float(np.linalg.norm(fit.matvec(solved[0]) * fit.normalization - observed) /
                     max(np.linalg.norm(observed), np.finfo(float).tiny))
    if not np.isfinite(residual) or residual > .001 or solved[1] in (3, 6):
        raise ValueError(f'The samples could not be reproduced accurately enough (complex fit error {residual:.3%}). '
                         'No cut dataset was created. Try a narrower aperture.')
    share = fit.share_inside(_fit_places(source, vertices))
    predicted = fit.matvec(solved[0] * share.ravel()) * fit.normalization * amplitude
    inside = np.full(measured.shape, complex(np.nan, np.nan))
    inside[valid] = predicted.conj() if context['conjugate_time'] else predicted
    return inside, dict(
        method='native_polar_lsmr_v2', operator='nonuniform_fft_8_point_kernel', verification='all_finite_samples',
        relative_complex_residual=residual, maximum_relative_residual=.001,
        iterations=int(solved[2]), stop_code=int(solved[1]), condition_estimate=float(solved[6]),
        fit_shape=list(fit.grid_shape), fit_half_extent_m=[float(fit.x[-1]), float(fit.y[-1])],
        residual_policy='original_minus_include_retained_in_exclude')


def _radar_dataset(image, output):
    from GRIM_Backend.datasets.grid import RcsGrid
    context = image.inverse
    note = image.reconstruction_reason
    extra = dict(context['extra'])
    details = dict(version=1, image=image.metadata, reconstruction=note, window=context['window'])
    if 'native_fit' in context:
        details['native_fit'] = context['native_fit']
    extra['mask_cut_json'] = json.dumps(details, default=_json_value)
    extra['data_origin'] = 'ISAR mask reconstructed phase history'
    extra.pop('source_path', None)
    history = context['history'] + '\nMask Cut: ' + image.name + '. ' + note
    # An aperture through the azimuth seam is formed as 355..360, 0..5, and one in body axes backward.
    order = np.argsort(context['azimuths'], kind='stable')
    azimuths, output = np.asarray(context['azimuths'])[order], output[order]
    return RcsGrid(azimuths, context['elevations'], context['frequencies'],
                   context['polarizations'], rcs=output[:, None, :, None],
                   units=dict(context['units']), extra=extra, history=history)


def _cut_results(source, vertices, *, name, cancel=None, mask_definition=None):
    from .mask_geometry import define_mask, with_operation, validate_definition
    if source.inverse is None or 'native_samples' not in source.inverse:
        raise ValueError('Plot the image again before cutting: the original native samples are required.')
    if source.metadata.get('cuts'):
        raise ValueError('Plot the cut dataset before applying another mask.')
    # These also refuse a mask without any area or pixel, before the fit.
    images = [cut_image(source, vertices, include=suffix == 'include', name=f'{name}_{suffix}', cancel=cancel)
              for suffix in ('include', 'exclude')]
    measured = np.asarray(source.inverse['native_samples'], complex)
    valid = np.isfinite(measured)
    definition = (validate_definition(source, vertices, mask_definition) if mask_definition is not None
                  else define_mask(source, vertices))
    if _covers_the_fit(source, vertices):
        # A mask of the image alone still leaves out what lies beside it.
        report = dict(method='full_scene_identity_v1', relative_complex_residual=0.,
                      residual_policy='original_minus_include_retained_in_exclude')
        inside = np.array(measured, copy=True)
    else:
        inside, report = _fit_inside(source, vertices, cancel)
    inside[~valid] = complex(np.nan, np.nan)
    outside = measured - inside
    outside[~valid] = complex(np.nan, np.nan)
    results = []
    for include, result, samples in zip((True, False), images, (inside, outside)):
        _check(cancel)
        result.metadata['mask_definition'] = deepcopy(with_operation(definition, include))
        result.inverse = dict(source.inverse, native_fit=report, native_cut_samples=samples)
        results.append((result, _radar_dataset(result, samples)))
    return results


def finish_cut(source, vertices, *, include, name, cancel=None, mask_definition=None):
    results = _cut_results(source, vertices, name=name, cancel=cancel, mask_definition=mask_definition)
    image, radar = results[0 if include else 1]
    image.name = name
    # Use the final name in provenance as well as in the dataset table.
    return image, _radar_dataset(image, image.inverse['native_cut_samples'])


def comparison_cuts(source, vertices, *, name, cancel=None, mask_definition=None):
    """One fitted image and boundary; Include + Exclude equals the native data."""
    return _cut_results(source, vertices, name=name, cancel=cancel, mask_definition=mask_definition)


def _json_value(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(f"Unsupported image metadata: {type(value).__name__}")
