"""Search for the highest reflection inside the tolerances.

The fixed tolerance cases miss a peak that appears only when several scales
move together. Here every point of a sweep is climbed from its most promising
cases with all tolerances free. The result is a value that the stack really
reaches, so it never overstates. A narrow peak between the starting cases can
still be missed: this is a search, not a certified bound.

Positions in the tolerance box run from -1 to 1 along each tolerance, with the
nominal stack at 0.
"""
from __future__ import annotations

import itertools
import math

import numpy as np

from .compute import (C0, CANCEL_DECAY, EPS0, GHZ_TO_HZ, INCH_TO_M, MU0, _causal_kz_many,
                      _scaled_layer_matrix_many, ambient_wave_impedance, build_uncertainty_scales,
                      lossless_decay, prepare_layer_properties_many, refuse_cancelled_decay)

STARTS = 3  # climbs at every point
START_DISTANCE = 0.5  # between two starts, along at least one tolerance
FIRST_STEP, LAST_STEP = 1 / 4, 1 / 64
MAX_STEPS = 200
BLOCK_SAMPLES = 180_000  # evaluated at once: about 3 MB for each working array
MAX_PEAKS = 64
_RESCALE_LAYERS = 4  # as in inverse_kernel: keeps p and q of long stacks finite

# Power that makes each metric worse: (load over ambient impedance, share of the
# reflected power, share of the transmitted power). Absorption is lowest where
# the scattered power is highest.
SCATTERED = {'metal_loss_db': (0, 1, 0), 'metal_absorption_db': (0, 1, 0),
             'air_loss_db': (1, 1, 0), 'insertion_loss_db': (1, 0, 1), 'air_absorption_db': (1, 1, 1)}


class SharedBox:
    """One thickness, epsilon and mu scale for the whole stack."""

    def __init__(self, frequencies, layers, config, properties=None):
        self.layers = layers
        self.properties = _arrays(properties or prepare_layer_properties_many(frequencies, layers))
        half = np.array([config.thickness_pct, config.eps_pct, config.mu_pct]) / 100.0
        self.active = np.flatnonzero(half) if config.enabled else np.array([], dtype=int)
        self.half = half[self.active]
        size = len(self.active)
        cases = self.positions(np.array(build_uncertainty_scales(config)))
        # From the center to every corner: all scales move together, so the
        # electrical thickness covers its whole range.
        corners = np.array(list(itertools.product((-1.0, 1.0), repeat=size)))
        diagonals = [corners * step / 8 for step in range(1, 8)]
        self.starts = np.unique(np.vstack((cases, *diagonals)), axis=0)

    def scales(self, positions):
        """Thickness, epsilon and mu factors along the last axis."""
        scales = np.ones((*positions.shape[:-1], 3))
        scales[..., self.active] += positions * self.half
        return scales

    def positions(self, scales):
        return (scales[:, self.active] - 1.0) / self.half

    def stack(self, rows, positions):
        """From the backing: thickness, epsilon and mu of each layer, or a sheet's resistance."""
        thickness, eps, mu = np.moveaxis(self.scales(positions), -1, 0)
        for layer, properties in zip(reversed(self.layers), reversed(self.properties)):
            yield layer.sheet_resistance if layer.is_sheet else (
                layer.thickness_m * thickness, properties[0][rows] * eps, properties[1][rows] * mu)


class LayerBox:
    """The per-layer tolerances of a ``PreparedStudy``."""

    def __init__(self, study, starts):
        self.layers, self.properties, self.starts = study.layers, _arrays(study.properties), starts
        self.by_layer = {}
        for column, (parameter, width) in enumerate(zip(study.params, study.widths)):
            self.by_layer.setdefault(parameter.layer, []).append(
                (column, parameter.key, np.broadcast_to(width, len(study.freqs))))

    @staticmethod
    def scales(positions):
        """A per-layer study states its deviations, not scales."""
        return positions

    positions = scales

    def stack(self, rows, positions):
        for index in reversed(range(len(self.layers))):
            layer = self.layers[index]
            shifts = {key: width[rows] * positions[..., column]
                      for column, key, width in self.by_layer.get(index, ())}
            if layer.is_sheet:
                yield layer.sheet_resistance + shifts.get('sheet_resistance', 0.0)
                continue
            eps, mu = (values[rows] + shifts.get(f'{name}_real', 0.0) + 1j * shifts.get(f'{name}_imag', 0.0)
                       for name, values in zip(('eps', 'mu'), self.properties[index]))
            yield layer.thickness_m + shifts.get('thickness', 0.0) * INCH_TO_M, eps, mu


def _arrays(properties):
    return [values and tuple(np.asarray(v, dtype=complex) for v in values) for values in properties]


class Scattering:
    """Scattered power in dB on a grid of angles and frequencies, higher being worse.

    Points count through the frequencies of the first angle, then of the next.
    """

    def __init__(self, frequencies, angles, wave_pol, box, metric='metal_loss_db'):
        self.box, self.wave_pol = box, wave_pol
        self.shape = len(angles), len(frequencies)
        self.frequencies = np.asarray(frequencies, dtype=float)
        # (kz/k0)^2 = (eps mu - a) + b, as in _relative_kz_squared.
        steep = [angle > 45.0 for angle in angles]
        self.a = np.array([1.0 if s else math.sin(math.radians(x)) ** 2 for x, s in zip(angles, steep)])
        self.b = np.array([math.cos(math.radians(x)) ** 2 if s else 0.0 for x, s in zip(angles, steep)])
        self.ambient = np.array([ambient_wave_impedance(angle, wave_pol) for angle in angles])
        self.load, self.reflected, self.transmitted = SCATTERED[metric]

    def __call__(self, points, positions):
        """Values for ``positions`` (case, point, tolerance) at grid ``points``."""
        angles, rows = np.divmod(points, self.shape[1])
        z0, a, b = self.ambient[angles], self.a[angles], self.b[angles]
        omega = 2.0 * math.pi * self.frequencies[rows] * GHZ_TO_HZ
        # The input impedance is z0*p/q, which stays finite at every resonance.
        p = np.full(positions.shape[:2], self.load, dtype=complex)
        q = np.ones(positions.shape[:2], dtype=complex)
        log_scale = np.zeros(positions.shape[:2])
        terms, resistances, decay = [], [], 0.0
        for layer in self.box.stack(rows, positions):
            if not isinstance(layer, tuple):
                q = p * (z0 / layer) + q
                terms.insert(0, None)
                resistances.insert(0, layer)
            else:
                thickness, eps, mu = layer
                kz = _causal_kz_many(omega / C0 * np.sqrt((eps * mu - a) + b), eps, mu, self.wave_pol, omega)
                if self.wave_pol == 'te':
                    upper = omega * MU0 * mu
                    lower = kz * kz / upper
                else:
                    lower = omega * EPS0 * eps
                    upper = kz * kz / lower
                matrix = _scaled_layer_matrix_many(upper, lower, kz, thickness)
                p, q = matrix[0] * p + matrix[1] / z0 * q, matrix[2] * z0 * p + matrix[0] * q
                log_scale += matrix[3]
                decay += lossless_decay(kz) * float(np.max(thickness))
                terms.insert(0, matrix)
                resistances.insert(0, 0.0)
            if len(terms) % _RESCALE_LAYERS == 0:
                size = np.maximum(np.abs(p), np.abs(q))
                p, q = p / size, q / size
                log_scale += np.log(size)
        if decay > CANCEL_DECAY:
            refuse_cancelled_decay(self.frequencies[rows], terms, resistances, (self.load * z0,), z0)
        incident = _power(p + q)
        scattered = self.reflected * _power(p - q)
        if self.transmitted:
            scattered = scattered + self.transmitted * 4.0 * np.exp(np.maximum(-700.0, -2.0 * log_scale))
        return 10.0 * np.log10(np.maximum(scattered / incident, 1e-30))


def _power(field):
    return field.real ** 2 + field.imag ** 2


def highest(evaluate, points, starts, check_stop=lambda: None):
    """Search every point. Returns the highest values and their positions."""
    points = np.asarray(points)
    values = np.empty(len(points))
    positions = np.empty((len(points), starts.shape[1]))
    size = max(1, BLOCK_SAMPLES // max(len(starts), 2 * starts.shape[1]))
    for first in range(0, len(points), size):
        check_stop()
        block = slice(first, first + size)
        values[block], positions[block] = _highest_block(evaluate, points[block], starts, check_stop)
    return values, positions


def _highest_block(evaluate, points, starts, check_stop):
    own = np.arange(len(points))
    left = evaluate(points, np.broadcast_to(starts[:, None], (len(starts), len(points), starts.shape[1])))
    values, positions = np.full(len(points), -np.inf), np.zeros((len(points), starts.shape[1]))
    for _climb_number in range(STARTS):
        case = left.argmax(axis=0)
        value = left[case, own]
        usable = np.flatnonzero(np.isfinite(value))
        if not usable.size:
            break
        top, where = _climb(evaluate, points[usable], starts[case[usable]], value[usable], check_stop)
        better = top > values[usable]
        values[usable[better]], positions[usable[better]] = top[better], where[better]
        # The next climb starts somewhere else.
        left = np.where(np.abs(starts[:, None] - starts[case]).max(axis=2, initial=0.0) < START_DISTANCE, -np.inf, left)
    return values, positions


def _climb(evaluate, points, positions, values, check_stop):
    """Follow each point uphill, one tolerance or all improving ones at a time."""
    size = positions.shape[1]
    if not size:  # every tolerance is zero
        return values, positions
    axes = np.vstack((np.eye(size), -np.eye(size)))
    positions, values = positions.copy(), values.copy()
    step = np.full(len(points), FIRST_STEP)
    active = np.arange(len(points))
    for _step_number in range(MAX_STEPS):
        if not active.size:
            break
        check_stop()
        own = np.arange(active.size)
        tried = np.clip(positions[active] + axes[:, None] * step[active][:, None], -1.0, 1.0)
        found = evaluate(points[active], tried)
        choice = found.argmax(axis=0)
        best, best_at = found[choice, own], tried[choice, own]
        ahead, behind = found[:size], found[size:]
        side = np.where(np.maximum(ahead, behind) > values[active], np.where(ahead >= behind, 1.0, -1.0), 0.0)
        several = np.flatnonzero(np.count_nonzero(side, axis=0) > 1)
        if several.size:
            at = np.clip(positions[active[several]] + side[:, several].T * step[active[several]][:, None], -1.0, 1.0)
            joint = evaluate(points[active[several]], at[None])[0]
            better = joint > best[several]
            best[several[better]], best_at[several[better]] = joint[better], at[better]
        # A rise lost in rounding is none: a flat response would never settle.
        rises = best > values[active] + 1e-9
        values[active[rises]], positions[active[rises]] = best[rises], best_at[rises]
        step[active[~rises]] /= 2.0
        active = active[step[active] >= LAST_STEP]
    return values, positions


def peaks(grid):
    """Points not below their neighbors in frequency and angle, highest first.

    A search for the highest value of the whole grid needs no other points.
    """
    padded = np.pad(grid, 1, constant_values=-np.inf)
    inner = padded[1:-1, 1:-1]
    top = ((inner >= padded[2:, 1:-1]) & (inner >= padded[:-2, 1:-1])
           & (inner >= padded[1:-1, 2:]) & (inner >= padded[1:-1, :-2]))
    points = np.flatnonzero(top)
    return points[np.argsort(-grid.ravel()[points], kind='stable')[:MAX_PEAKS]]


def highest_scales(frequencies, angles, wave_pol, box, metric):
    """Thickness, epsilon and mu factors of the highest value, by angle and frequency."""
    evaluate = Scattering(frequencies, angles, wave_pol, box, metric)
    _values, positions = highest(evaluate, range(math.prod(evaluate.shape)), box.starts)
    return box.scales(positions).reshape(*evaluate.shape, 3)


def highest_of_grid(evaluate, starts, check_stop=lambda: None):
    """The highest value of the whole grid and where it stands: ``(value, point, position)``."""
    points = np.arange(math.prod(evaluate.shape))
    cases = np.empty(len(points))
    size = max(1, BLOCK_SAMPLES // len(starts))
    for first in range(0, len(points), size):
        check_stop()
        block = points[first:first + size]
        cases[block] = evaluate(block, np.broadcast_to(
            starts[:, None], (len(starts), len(block), starts.shape[1]))).max(axis=0)
    promising = peaks(cases.reshape(evaluate.shape))
    values, positions = highest(evaluate, promising, starts, check_stop)
    best = int(values.argmax())
    return float(values[best]), int(promising[best]), positions[best]
