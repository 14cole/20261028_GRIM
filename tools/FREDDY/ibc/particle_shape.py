"""Particle shape in the inclusion-based mixing rules: flakes and fibers.

Particles are spheroids. A field polarizes a spheroid by an amount set by its
depolarization factor N along the field: 1/3 for a sphere, near 0 along a long
fiber or across a thin flake's face, near 1 through a flake. The same factors
apply to permittivity and permeability (where N is the demagnetization factor).
Particles must be small against the wavelength and, for conductors, thinner
than about a skin depth.

This module is Qt-free and does not depend on the solver.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

SPHERE, FLAKE, FIBER = 'sphere', 'flake', 'fiber'
RANDOM, IN_PLANE = 'random', 'in-plane'
MAX_ASPECT = 10_000.0
TRACE_LOSS = 1e-9  # relative loss that stands for the limit of zero loss
BRUGGEMAN_ALIGNED = ('Bruggeman cannot use particles aligned in the layer plane: the surrounding mixture would be '
                     'directional. Choose Maxwell-Garnett or random orientation.')


def depolarization_factor(ratio: float) -> float:
    """Factor along the symmetry axis of a spheroid.

    ``ratio`` is the symmetry axis divided by the equatorial diameter: below 1
    for a flake, above 1 for a fiber. The other two axes share the remainder.
    """
    if not math.isfinite(ratio) or ratio <= 0:
        raise ValueError('Particle axis ratio must be finite and > 0.')
    delta = ratio - 1.0
    if abs(delta) < 1e-2:
        # The closed forms subtract nearly equal numbers here.
        return 1/3 - delta*(4/15 - delta*(6/35 - delta*(32/315 - delta*(40/693))))
    root = math.sqrt(abs(ratio*ratio - 1.0))
    if ratio < 1.0:
        return (1.0 - ratio*math.acos(ratio)/root)/(root*root)
    return (ratio*math.acosh(ratio)/root - 1.0)/(root*root)


@dataclass(frozen=True)
class ParticleShape:
    """One material's particles. ``aspect`` is the long over the short dimension."""

    kind: str = SPHERE
    aspect: float = 1.0
    orientation: str = RANDOM

    def __post_init__(self):
        if self.kind not in (SPHERE, FLAKE, FIBER):
            raise ValueError(f'Unknown particle shape: {self.kind}')
        if self.orientation not in (RANDOM, IN_PLANE):
            raise ValueError(f'Unknown particle orientation: {self.orientation}')
        if self.kind != SPHERE and not 1.0 <= self.aspect <= MAX_ASPECT:
            raise ValueError(f'Particle aspect ratio must be between 1 and {MAX_ASPECT:,.0f}.')

    @property
    def spherical(self) -> bool:
        return self.kind == SPHERE or self.aspect == 1.0

    @property
    def in_plane(self) -> bool:
        return not self.spherical and self.orientation == IN_PLANE

    def factors(self) -> tuple[tuple[float, float], ...]:
        """``(weight, depolarization factor)`` seen by a field in the layer plane."""
        if self.spherical:
            return ((1.0, 1/3),)
        along = depolarization_factor(1/self.aspect if self.kind == FLAKE else self.aspect)
        across = (1.0 - along)/2
        if self.orientation == RANDOM:
            return ((1/3, along), (2/3, across))
        if self.kind == FLAKE:  # symmetry axis normal to the layer
            return ((1.0, across),)
        return ((0.5, along), (0.5, across))  # fibers lie flat at random azimuth

    @property
    def overlap_fraction(self) -> float | None:
        """Volume fraction with one randomly oriented particle per swept sphere."""
        if self.spherical or self.orientation != RANDOM:
            return None
        return 1.5/self.aspect**(1 if self.kind == FLAKE else 2)

    def label(self) -> str:
        if self.spherical:
            return 'spheres'
        name = 'flakes' if self.kind == FLAKE else 'fibers'
        where = 'random' if self.orientation == RANDOM else 'in the layer plane'
        return f'{name} {self.aspect:g}:1, {where}'


SPHERES = ParticleShape()


def component_shape(component) -> ParticleShape:
    """Read the shape fields of a recipe component; absent fields mean spheres."""
    kind = str(component.get('shape', SPHERE)).strip().lower() or SPHERE
    if kind == SPHERE:
        return SPHERES
    if kind == 'fibre':  # the spelling in recipes saved earlier
        kind = FIBER
    return ParticleShape(kind, float(component.get('aspect', 1.0)),
                         str(component.get('orientation', RANDOM)).strip().lower())


def shape_fields(shape: ParticleShape) -> dict:
    """Recipe fields for a non-spherical shape; spheres keep the old format."""
    if shape.kind == SPHERE:
        return {}
    return dict(shape=shape.kind, aspect=shape.aspect, orientation=shape.orientation)


def _validated(columns, fractions, shapes):
    if not len(columns) == len(fractions) == len(shapes):
        raise ValueError('Particle shapes must match the number of components.')
    return [np.asarray(column, dtype=complex) for column in columns]


def maxwell_garnett(columns, fractions, shapes) -> np.ndarray:
    """Spheroids in the continuous first component, whose own shape is unused.

    Exact in the laminate limits: aligned N = 0 gives the arithmetic mean and
    N = 1 the harmonic mean. Spheres give the classical expression.
    """
    host, *inclusions = _validated(columns, fractions, shapes)
    induced = np.zeros_like(host)
    local = np.ones_like(host)
    for z, fraction, shape in zip(inclusions, fractions[1:], shapes[1:]):
        contrast = z - host
        for weight, factor in shape.factors():
            field = host + factor*contrast
            if np.any(np.abs(field) <= 1e-12*np.maximum(np.abs(host), np.abs(z))):
                raise ValueError('Maxwell-Garnett mixing encountered an inclusion/host '
                                 'polarizability singularity.')
            share = fraction*weight*contrast/field
            induced += share
            local -= factor*share
    if np.any(np.abs(local) <= 1e-9):
        raise ValueError('Maxwell-Garnett mixing is singular for this loading and '
                         'contrast; no effective property was fabricated numerically.')
    return host*(1.0 + induced/local)


def bruggeman(columns, fractions, shapes) -> np.ndarray:
    """Self-consistent mixture of randomly oriented spheroids.

    Solves sum f_i (z_i - e) <1/(e + N (z_i - e))> = 0. Among its several roots
    the physical one has a phase between those of the constituents, so the
    iteration never leaves that half-plane.

    With no loss at all and one negative constituent, real roots lie exactly on
    the edge of the half-plane. The physical root is then the limit of
    vanishing loss, so TRACE_LOSS is added to those samples to find it.
    """
    if any(shape.in_plane for shape in shapes):
        raise ValueError(BRUGGEMAN_ALIGNED)
    columns = _validated(columns, fractions, shapes)
    present = [(z, fraction, shape) for z, fraction, shape in zip(columns, fractions, shapes) if fraction > 0]
    values = np.stack([z for z, _fraction, _shape in present])

    def passive_phase():  # -180 to 0 degrees
        phase = np.angle(values)
        return np.where(phase > 1e-9, phase - 2*math.pi, phase)

    phase = passive_phase()
    edge = np.ptp(phase, axis=0) > math.pi - 10*TRACE_LOSS
    if edge.any():
        values = np.where(edge, values - 1j*TRACE_LOSS*np.abs(values), values)
        present = [(z, fraction, shape) for z, (_z, fraction, shape) in zip(values, present)]
        phase = passive_phase()
    middle = np.exp(-0.5j*(phase.min(axis=0) + phase.max(axis=0)))
    shares = [fraction for _z, fraction, _shape in present]
    with np.errstate(all='ignore'):
        # The series mean comes first: with lossless constituents Newton steps
        # from there cannot overshoot. The others only serve samples it misses.
        seeds = (1/sum(f/z for f, z in zip(shares, values)), sum(f*z for f, z in zip(shares, values)),
                 np.abs(values).max(axis=0)*np.conj(middle),
                 np.exp(np.log(np.abs(values)).mean(axis=0))*np.conj(middle), *values)
        result = np.full(values.shape[1], complex(math.nan, math.nan))
        # A false root at the edge is only about TRACE_LOSS outside the half-plane.
        tolerance = np.where(edge, 1e-4*TRACE_LOSS, 1e-8)
        missing = np.arange(result.size)
        for seed in seeds:
            terms = [(fraction*weight, factor, z[missing]) for z, fraction, shape in present
                     for weight, factor in shape.factors()]
            result[missing] = _bruggeman_root(terms, seed[missing], middle[missing], tolerance[missing])
            missing = np.flatnonzero(np.isnan(result))
            if not missing.size:
                if edge.any():
                    result[edge] = _without_trace_loss(
                        [(fraction*weight, factor, column[edge]) for column, fraction, shape
                         in zip(columns, fractions, shapes) if fraction > 0
                         for weight, factor in shape.factors()], result[edge])
                return result
    raise ValueError('Bruggeman solver did not converge to a passive physical root.')


def _without_trace_loss(terms, value):
    """Move roots found with TRACE_LOSS to the nearby roots of the real constituents.

    Where two roots meet, that loss alone shifts the result by its square root.
    """
    def balance(value):
        parts = [(share/(value + factor*(z - value)), share, z) for share, factor, z in terms]
        return sum(part*(z - value) for part, _share, z in parts), -sum(part*part*z/share for part, share, z in parts)

    start = value
    with np.errstate(all='ignore'):
        residual, slope = balance(value)
        for _ in range(60):
            trial = value - residual/slope
            after, trial_slope = balance(trial)
            good = ((np.abs(after) < np.abs(residual)) & (np.abs(trial - start) < 100*TRACE_LOSS**0.5*np.abs(start)))
            if not np.any(good & (np.abs(trial - value) > 1e-13*np.abs(value))):
                break
            value, residual, slope = (np.where(good, a, b) for a, b in (
                (trial, value), (after, residual), (trial_slope, slope)))
    return value.real + 1j*np.minimum(value.imag, 0.0)


def _bruggeman_root(terms, value, middle, tolerance):
    """Iterate one seed; return NaN where it does not reach the physical root."""
    def balance(value):
        """Return the residual, its derivative and the fixed-point update."""
        residual = slope = weighted = total = 0.0
        for share, factor, z in terms:
            part = share/(value + factor*(z - value))
            residual = residual + part*(z - value)
            slope = slope - part*part*z/share
            weighted = weighted + part*z
            total = total + part
        return residual, slope, weighted/total

    residual, slope, fixed = balance(value)
    for turn in range(500):
        newton = value - residual/slope
        trial = balance(newton)
        good = np.abs(newton - value) <= 1e-13*np.abs(value)
        good |= ((newton*middle).real > 0) & (np.abs(trial[0]) < np.abs(residual))
        if turn >= 30 and not np.all(good):
            # Newton stalls between two roots that nearly meet; a parabola has both.
            bend = sum(share*z*(1 - factor)/(value + factor*(z - value))**3 for share, factor, z in terms)
            spread = np.sqrt(slope*slope - 4*residual*bend)
            for sign in (1, -1):
                both = value - 2*residual/(slope + sign*spread)
                better = ~good & ((both*middle).real > 0) & (np.abs(balance(both)[0]) < np.abs(residual))
                newton, good = np.where(better, both, newton), good | better
            trial = balance(newton)
        following = np.where(good, newton, fixed)
        moved = np.abs(following - value) > 1e-13*np.abs(value)
        value = following
        if not np.any(moved):
            break
        residual, slope, fixed = trial if np.all(good) else balance(value)
    reached = (np.abs(balance(value)[0]) <= tolerance) & ((value*middle).real > 0)
    return np.where(np.isfinite(value) & reached, value, complex(math.nan, math.nan))
