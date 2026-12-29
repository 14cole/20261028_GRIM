"""Reflection of one stack under repeated per-layer deviations.

One response grid is evaluated at a time and material interpolation is reused.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json

import numpy as np

from .compute import (INCH_TO_M, prepare_layer_properties_many, prepare_layer_wave_terms_many,
                      compute_metal_loss_db_many, validate_sweep_coverage)
from .io import MATERIAL_SINGULAR_TOL
from .sweep_admission import validate_grid
from .tolerance_config import (PARAMETERS, StopToleranceAnalysis, layer_parameters,
                               validate_tolerances)


# Bound on cached nominal wave terms; larger studies recompute them per trial.
WAVE_CACHE_BYTES = 64 * 1024 * 1024
_WAVE_TERM_BYTES = 64  # four complex values per layer and operating point


def effective_material_hash(layers, properties):
    """Fingerprint the inputs actually loaded, not files reread after loading."""
    digest = hashlib.sha256()
    for layer, props in zip(layers, properties):
        digest.update(repr((layer.thickness_m, layer.sheet_resistance,
                           layer.anisotropic, layer.polarization_deg)).encode())
        if props:
            for values in props:
                digest.update(np.asarray(values, dtype='<c16').tobytes())
    return digest.hexdigest()


@dataclass(frozen=True)
class Parameter:
    layer: int
    key: str
    bound: float
    units: str
    distribution: str
    group: str
    loading: float

    @property
    def label(self):
        return f'Layer {self.layer + 1} · {PARAMETERS[self.key]}'


def parameters_from_layers(layers):
    params = []
    for i, layer in enumerate(layers):
        specs = validate_tolerances(layer.tolerances, layer.is_sheet)
        # JSON key ordering must not change which Sobol coordinate drives an input.
        for key in layer_parameters(layer.is_sheet):
            spec = specs.get(key)
            if spec and spec['bound'] > 0:
                params.append(Parameter(i, key, **spec))
    if not params:
        raise ValueError('Set a nonzero tolerance bound for at least one layer parameter.')
    if len(params) > 128:
        raise ValueError('Use at most 128 active tolerance parameters per study.')
    return params


def sampled_deviations(parameters, samples, seed, batch_size=64):
    """Stream the entire scrambled Sobol sequence without skipping/thinning.

    The completed sequence has a power-of-two length. Gaussian one-factor
    groups give latent correlation loading_i * loading_j within each group.
    """
    from scipy.special import ndtr, ndtri
    from scipy.stats import qmc

    if samples < 16 or samples & (samples - 1) or samples > 65536:
        raise ValueError('Statistical samples must be a power of two from 16 to 65536.')
    if batch_size < 1 or batch_size & (batch_size - 1):
        raise ValueError('Sampling batch size must be a positive power of two.')
    groups = sorted({p.group for p in parameters if p.group})
    group_indices = {g: len(parameters) + i for i, g in enumerate(groups)}
    sampler = qmc.Sobol(d=len(parameters) + len(groups), scramble=True, seed=seed)
    lower, upper = ndtr(-3.), ndtr(3.)
    for start in range(0, samples, batch_size):
        count = min(batch_size, samples - start)
        u = sampler.random(count)
        z = ndtri(np.clip(u, np.finfo(float).eps, 1 - np.finfo(float).eps))
        for j, p in enumerate(parameters):
            if p.group:
                v = p.loading * z[:, group_indices[p.group]] + np.sqrt(1 - p.loading**2) * z[:, j]
                u[:, j] = ndtr(v)
            if p.distribution == 'Uniform':
                u[:, j] = 2 * u[:, j] - 1
            else:
                u[:, j] = ndtri(lower + u[:, j] * (upper - lower)) / 3
        yield u[:, :len(parameters)]


class PreparedStudy:
    """PEC reflection of one stack under repeated small changes.

    Material interpolation is done once, and so are the wave terms of every
    layer whose material stays nominal.
    """

    def __init__(self, layers, frequencies, angles, polarizations, parameters,
                 stop_requested=lambda: False):
        validate_grid(len(frequencies), len(angles), label="Tolerance study",
                      metric_count=2, retained_grids=2 * len(polarizations),
                      layer_count=len(layers),
                      extra_bytes=len(frequencies) * len(parameters) * 32)
        self.layers = layers
        self.freqs, self.angles, self.pols = frequencies, angles, polarizations
        self.params, self.stop_requested = parameters, stop_requested
        for layer in layers:
            if not layer.is_sheet:
                validate_sweep_coverage(frequencies, layer.table_0deg, 'Layer material')
                if layer.anisotropic:
                    validate_sweep_coverage(frequencies, layer.table_90deg, 'Layer 90° material')
        self.properties = [None if p is None else tuple(np.asarray(v, dtype=complex) for v in p)
                           for p in prepare_layer_properties_many(frequencies, layers)]
        self._waves = {}
        self._cache_waves = (_WAVE_TERM_BYTES * len(frequencies) * len(angles) * len(polarizations)
                             * len(layers) <= WAVE_CACHE_BYTES)
        self.widths = []
        for p in parameters:
            layer = layers[p.layer]
            if p.key == 'thickness':
                nominal = layer.thickness_m / INCH_TO_M
            elif p.key == 'sheet_resistance':
                nominal = layer.sheet_resistance
            else:
                material = self.properties[p.layer][0 if p.key.startswith('eps') else 1]
                nominal = material.real if p.key.endswith('real') else material.imag
            width = p.bound * np.abs(nominal) / 100 if p.units == '%' else p.bound
            self.widths.append(width)
            if not np.all(np.isfinite(width)):
                raise ValueError(f'{p.label}: tolerance produces non-finite values.')
            if not np.any(np.asarray(width) > 0):
                raise ValueError(f'{p.label}: percentage of a zero component has no effect. Set a physical nominal value or disable this tolerance.')
            if p.key in ('thickness', 'sheet_resistance') and np.any(nominal - width <= 0):
                raise ValueError(f'{p.label}: tolerance must keep thickness/resistance strictly positive.')
            if p.key.endswith('imag') and np.any(nominal + width > 0):
                raise ValueError(f'{p.label}: tolerance would introduce gain; signed imaginary components must stay ≤ 0.')
        # Validate the full rectangular material support, including simultaneous
        # real/imaginary deviations: neither epsilon nor mu may approach zero.
        for i, props in enumerate(self.properties):
            if props is None:
                continue
            for name, values in zip(('eps', 'mu'), props):
                wr = wi = 0.
                for p, width in zip(parameters, self.widths):
                    if p.layer == i and p.key == name + '_real': wr = width
                    if p.layer == i and p.key == name + '_imag': wi = width
                closest = np.hypot(np.maximum(0, np.abs(values.real) - wr), np.maximum(0, np.abs(values.imag) - wi))
                if np.any(closest <= MATERIAL_SINGULAR_TOL):
                    raise ValueError(f'Layer {i+1}: {name} tolerance support includes a singular medium; reduce its bounds.')

    def wave_terms(self, pol, angle, changed=()):
        """Prepared terms for nominal materials, except ``changed`` layers.

        ``changed`` maps a layer index to its property arrays. Thickness and
        sheet resistance are not part of the terms, so they may differ freely.
        """
        terms = self._waves.get((pol, angle))
        if terms is None:
            terms = prepare_layer_wave_terms_many(self.freqs, angle, self.layers, pol,
                                                  prepared_properties=self.properties)
            if self._cache_waves:
                self._waves[pol, angle] = terms
        if changed:
            terms = list(terms)
            for i, props in changed.items():
                terms[i], = prepare_layer_wave_terms_many(
                    self.freqs, angle, [self.layers[i]], pol, prepared_properties=[props])
        return terms

    def response(self, deviations):
        layers = [replace(layer) for layer in self.layers]
        changed = {}
        for p, width, delta in zip(self.params, self.widths, deviations):
            if delta == 0:
                continue
            shift = width * delta
            if p.key == 'thickness':
                layers[p.layer].thickness_m += shift * INCH_TO_M
            elif p.key == 'sheet_resistance':
                layers[p.layer].sheet_resistance += shift
            else:
                if p.layer not in changed:
                    changed[p.layer] = [v.copy() for v in self.properties[p.layer]]
                component = changed[p.layer][0 if p.key.startswith('eps') else 1]
                if p.key.endswith('real'): component.real += shift
                else: component.imag += shift
        props = [changed.get(i, values) for i, values in enumerate(self.properties)]
        response = np.empty((len(self.pols), len(self.angles), len(self.freqs)))
        for pi, pol in enumerate(self.pols):
            for ai, angle in enumerate(self.angles):
                if self.stop_requested():
                    raise StopToleranceAnalysis()
                response[pi, ai] = compute_metal_loss_db_many(
                    self.freqs, angle, layers, pol, prepared_properties=props,
                    prepared_wave_terms=self.wave_terms(pol, angle, changed))
        if not np.all(np.isfinite(response)):
            raise ValueError('A tolerance trial produced non-finite reflection.')
        return response


def export_tolerance_report(path, result):
    from .io import _atomic_text_file
    def encode(obj):
        if isinstance(obj, np.ndarray): return obj.tolist()
        if isinstance(obj, np.generic): return obj.item()
        raise TypeError(type(obj).__name__)
    with _atomic_text_file(path) as stream:
        json.dump(result, stream, default=encode, allow_nan=False, indent=2)
        stream.write('\n')


def repeatability(fractions):
    values = np.asarray(fractions, dtype=float)
    return dict(repeat_pass_pct=values.tolist(), mean_pass_pct=float(values.mean()),
                min_pass_pct=float(values.min()), max_pass_pct=float(values.max()),
                standard_error_percentage_points=float(values.std(ddof=1)/np.sqrt(len(values))) if len(values)>1 else None,
                interpretation='Between-scramble sampling variability only; not a guaranteed confidence bound. Zero observed failures or zero spread does not establish zero failure probability.')
