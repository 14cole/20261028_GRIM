"""Choose extra impedance rows so linear interpolation keeps the reflection.

IBC solvers interpolate the real and imaginary surface impedance linearly
between CSV rows. Near a parallel resonance (a coating about a quarter wave
thick) the impedance swings through thousands of ohms between two rows, and
the straight line between them describes a different surface. This module
splits only the intervals where that line changes the reflection coefficient,
and always keeps the requested rows. A lossless resonance has an infinite
impedance; the row there holds a large resistance, which reflects the same.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .compute import C0, ETA0, compute_stack_impedance_many, layer_properties_many

# Largest allowed |difference in normal-incidence reflection coefficient|
# between the interpolated rows and the exact stack.
ROW_TOLERANCE = 0.01
# Interior test points per interval. Odd, so the midpoint is tested and can be
# reused when the interval is split.
PROBES = 7
FINE = np.arange(1, 32) / 32  # test points of an interval just below the tolerance
# Stop splitting at this fraction of the frequency.
MIN_RELATIVE_INTERVAL = 1e-6
MAX_ADDED_ROWS = 20_000
# A row at a resonance stops here, where the reflection is within 0.0002 of an
# open circuit. The straight line from +jX to -jX would pass through a short.
OPEN_CIRCUIT = 1e4 * ETA0
# Phase through the stack between two test points, for layers matched to air.
PHASE_STEP = 0.2
MAX_TEST_POINTS = 200_000
RESONANT = 20 * ETA0  # reactance on both sides of a resonance that gets its own row


@dataclass(frozen=True)
class RefinedRows:
    frequencies: list[float]
    impedance: list[complex]
    requested: list[int]  # positions of the requested rows
    before: float  # worst tested reflection error with the requested rows only
    after: float  # worst tested reflection error with every row
    unresolved: int  # intervals still above the tolerance

    @property
    def added(self) -> int:
        return len(self.frequencies) - len(self.requested)

    def note(self) -> str:
        """Plain description for run summaries."""
        if not self.added and not self.unresolved:
            return ('Interpolation check: the requested rows are close enough '
                    f'(largest reflection-coefficient error {self.before:.3g}).')
        text = (f'Added {self.added:,} frequency row(s) where linear interpolation of the '
                'impedance would have changed the reflection. Largest reflection-coefficient '
                f'error between rows: {self.before:.3g} before, {self.after:.3g} after.')
        if self.unresolved:
            text += (f' {self.unresolved:,} interval(s) stay above {ROW_TOLERANCE:g}: a very sharp '
                     'resonance or the row limit. Solve at frequencies listed in the file there.')
        return text


def _reflection(impedance):
    with np.errstate(all='ignore'):
        value = (impedance - ETA0) / (impedance + ETA0)
    return np.where(np.isfinite(impedance), value, 1.)  # an open circuit reflects +1


def _rows(impedance):
    """The impedance as rows hold it, with a finite value at an open circuit."""
    return np.where(np.abs(impedance) >= OPEN_CIRCUIT, OPEN_CIRCUIT, impedance)


def _resonance(lo, hi, z_lo, z_hi, exact_at):
    """Frequency and impedance where the reactance changes from +X to -X.

    The admittance passes through zero there almost on a straight line.
    """
    b_lo, b_hi = (1 / z_lo).imag, (1 / z_hi).imag
    for _ in range(4):
        at = np.clip(lo + (hi - lo) * b_lo / (b_lo - b_hi), np.nextafter(lo, hi), np.nextafter(hi, lo))
        z = exact_at(at)
        with np.errstate(all='ignore'):
            b = np.where(np.isinf(z), 0., (1 / z).imag)
        done = ~(np.abs(z) < OPEN_CIRCUIT) | (b == 0)
        if done.all():
            break
        lo, b_lo = np.where(b < 0, at, lo), np.where(b < 0, b, b_lo)
        hi, b_hi = np.where(b < 0, hi, at), np.where(b < 0, b_hi, b)
    return at, _rows(z)


def stack_test_points(frequencies, layers):
    """Frequencies at which every stack is tested, however far apart its rows are.

    These are the rows of the material tables, where the slope of the impedance
    changes, and enough points to follow the phase through the stack.
    """
    first, last = float(frequencies[0]), float(frequencies[-1])
    bulk = [layer for layer in layers if not layer.is_sheet]
    rows = [getattr(table, 'freq_ghz', ()) for layer in bulk
            for table in (layer.table_0deg, layer.table_90deg if layer.anisotropic else None)]
    nodes = np.unique(np.concatenate([[first, last], *(np.asarray(row, dtype=float) for row in rows)]))
    nodes = nodes[(nodes >= first) & (nodes <= last)]
    if nodes.size < 2 or not bulk:
        return nodes[1:-1]
    phase, sharpness, impedance = np.zeros(nodes.size - 1), 1., 0.
    for layer in bulk:
        eps, mu = (np.abs(v) for v in layer_properties_many(layer, nodes.tolist()))
        turns = nodes * np.sqrt(eps * mu)
        phase += (np.abs(np.diff(turns)) + np.diff(nodes)) * 2e9 * np.pi / C0 * layer.thickness_m
        sharpness = max(sharpness, np.sqrt(np.max(np.maximum(eps / mu, mu / eps))))
        impedance = max(impedance, ETA0 * np.sqrt(np.max(mu / eps)))
    # A sheet of low resistance reflects too. The impedance behind it lies between 0 and its
    # resistance, which changes nothing below a resistance that the layers can't raise enough.
    felt = ETA0 * ROW_TOLERANCE / 2 / sharpness**2
    sharpness = max([sharpness, *(1 + impedance / layer.sheet_resistance for layer in layers
                                  if layer.is_sheet and layer.sheet_resistance > felt)])
    traveled = np.concatenate(([0.], np.cumsum(phase)))
    count = min(MAX_TEST_POINTS, int(np.ceil(traveled[-1] * sharpness / PHASE_STEP)) + 1)
    return np.union1d(nodes, np.interp(np.linspace(0, traveled[-1], count + 1), traveled, nodes))[1:-1]


def refine_stack_rows(frequencies, layers, **options) -> RefinedRows:
    """Rows of a PEC-backed stack, tested at its own features as well."""
    return refine_impedance_rows(
        frequencies, lambda f: compute_stack_impedance_many(f, layers, 'pec'),
        test_points=stack_test_points(frequencies, layers), **options)


def refine_impedance_rows(frequencies, solve, *, tolerance=ROW_TOLERANCE, test_points=(),
                          max_added=MAX_ADDED_ROWS, check_stop=lambda: None) -> RefinedRows:
    """Return the requested rows plus those needed to keep the reflection.

    ``solve(frequencies)`` returns the exact complex impedance. Each interval is
    tested at PROBES evenly spaced points, at the ``test_points`` inside it and
    where its straight line comes closest to a short. It is halved while the
    interpolated reflection coefficient is off by more than ``tolerance``.
    Worst intervals are split first when ``max_added`` is reached.
    """
    f = np.asarray(frequencies, dtype=float)
    if f.ndim != 1 or not f.size or not np.isfinite(f).all() or np.any(np.diff(f) <= 0):
        raise ValueError('Impedance rows need finite, increasing frequencies.')
    if not tolerance > 0:
        raise ValueError('Interpolation tolerance must be > 0.')
    z = np.asarray(solve(f.tolist()), dtype=complex)
    if z.shape != f.shape:
        raise ValueError('Impedance must match the frequency rows.')
    requested = f.copy()
    if f.size == 1:
        return RefinedRows(f.tolist(), z.tolist(), [0], 0., 0., 0)

    # The solver limits the size of one call, and it accepted the requested
    # sweep, so no later call is longer.
    chunk = max(f.size, 512)

    def exact_at(points):
        parts = [np.empty(0, dtype=complex)]
        for start in range(0, points.size, chunk):
            check_stop()
            parts.append(np.asarray(solve(points[start:start + chunk].tolist()), dtype=complex))
        return np.concatenate(parts)

    u = np.arange(1, PROBES + 1) / (PROBES + 1)
    middle = PROBES // 2
    z = _rows(z)
    all_f, all_z = [f], [z]
    lo, hi, z_lo, z_hi = f[:-1], f[1:], z[:-1], z[1:]
    budget = max(0, int(max_added))
    before, settled, unresolved = None, 0., 0
    fixed = np.asarray(test_points, dtype=float)
    z_fixed = exact_at(fixed)

    def compare(row, at, exact):
        """Error of the straight line of interval ``row`` at frequencies ``at``."""
        line = z_lo[row] + (z_hi - z_lo)[row] * ((at - lo[row]) / (hi - lo)[row])
        return np.abs(_reflection(line) - _reflection(exact))

    while lo.size:
        points = lo[:, None] + (hi - lo)[:, None] * u
        exact = exact_at(points.ravel()).reshape(points.shape)
        line = z_lo[:, None] + (z_hi - z_lo)[:, None] * u
        error = np.abs(_reflection(line) - _reflection(exact)).max(axis=1)
        row = np.searchsorted(lo, fixed, side='right') - 1
        inside = (row >= 0) & (fixed > lo[row]) & (fixed < hi[row])
        np.maximum.at(error, row[inside], compare(row[inside], fixed[inside], z_fixed[inside]))
        # A long line crosses the impedances near that of air between two probes.
        change = z_hi - z_lo
        long = np.flatnonzero(np.abs(change) > ETA0)
        nearest = -((z_lo[long] + ETA0) * np.conj(change[long])).real / np.abs(change[long])**2
        near = nearest[:, None] + ETA0 / np.abs(change[long])[:, None] * np.array([-1., 0., 1.])
        # The largest error can lie beside the probes, so look closer near the limit.
        close = np.flatnonzero((error > .8 * tolerance) & (error <= tolerance))
        for row, part in ((np.repeat(long, 3), near.ravel()),
                          (np.repeat(close, FINE.size), np.tile(FINE, close.size))):
            at = lo[row] + (hi - lo)[row] * part
            inside = (at > lo[row]) & (at < hi[row])
            row, at = row[inside], at[inside]
            np.maximum.at(error, row, compare(row, at, exact_at(at)))
        if before is None:
            before = float(error.max())
        miss = error > tolerance
        split = (miss & (hi - lo > MIN_RELATIVE_INTERVAL * hi)
                 & ~np.isnan(np.abs(exact[:, middle])))
        if np.count_nonzero(split) > budget:
            worst = np.flatnonzero(split)[np.argsort(-error[split], kind='stable')[:budget]]
            split = np.zeros_like(split)
            split[worst] = True
        budget -= int(np.count_nonzero(split))
        unresolved += int(np.count_nonzero(miss & ~split))
        settled = max(settled, float(error[~split].max(initial=0.)))
        mid, z_mid = points[split, middle], _rows(exact[split, middle])
        # Around a resonance the reactance jumps from +X to -X: put a row on it.
        jump = np.flatnonzero((z_lo[split].imag > RESONANT) & (z_hi[split].imag < -RESONANT))
        if jump.size:
            mid[jump], z_mid[jump] = _resonance(lo[split][jump], hi[split][jump], z_lo[split][jump],
                                                z_hi[split][jump], exact_at)
        all_f.append(mid)
        all_z.append(z_mid)
        # Interleave the halves: the solver takes increasing frequencies only.
        lo, hi, z_lo, z_hi = (np.stack(pair, axis=1).ravel() for pair in (
            (lo[split], mid), (mid, hi[split]), (z_lo[split], z_mid), (z_mid, z_hi[split])))
    f, z = np.concatenate(all_f), np.concatenate(all_z)
    order = np.argsort(f, kind='stable')
    f, z = f[order], z[order]
    return RefinedRows(f.tolist(), z.tolist(), np.searchsorted(f, requested).tolist(),
                       before, settled, unresolved)
