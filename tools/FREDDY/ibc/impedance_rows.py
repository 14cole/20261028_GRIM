"""Choose extra impedance rows so linear interpolation keeps the reflection.

IBC solvers interpolate the real and imaginary surface impedance linearly
between CSV rows. Near a parallel resonance (a coating about a quarter wave
thick) the impedance swings through thousands of ohms between two rows, and
the straight line between them describes a different surface. This module
splits only the intervals where that line changes the reflection coefficient,
and always keeps the requested rows.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .compute import ETA0

# Largest allowed |difference in normal-incidence reflection coefficient|
# between the interpolated rows and the exact stack.
ROW_TOLERANCE = 0.01
# Interior test points per interval. Odd, so the midpoint is tested and can be
# reused when the interval is split.
PROBES = 7
# Stop splitting at this fraction of the frequency. A lossless resonance has an
# infinite impedance that no straight line can represent.
MIN_RELATIVE_INTERVAL = 1e-6
MAX_ADDED_ROWS = 20_000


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


def refine_impedance_rows(frequencies, solve, *, tolerance=ROW_TOLERANCE,
                          max_added=MAX_ADDED_ROWS, check_stop=lambda: None) -> RefinedRows:
    """Return the requested rows plus those needed to keep the reflection.

    ``solve(frequencies)`` returns the exact complex impedance. Each interval is
    tested at PROBES evenly spaced points and halved while the interpolated
    reflection coefficient is off by more than ``tolerance``. Worst intervals
    are split first when ``max_added`` is reached.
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
        parts = []
        for start in range(0, points.size, chunk):
            check_stop()
            parts.append(np.asarray(solve(points[start:start + chunk].tolist()), dtype=complex))
        return np.concatenate(parts)

    u = np.arange(1, PROBES + 1) / (PROBES + 1)
    middle = PROBES // 2
    all_f, all_z = [f], [z]
    lo, hi, z_lo, z_hi = f[:-1], f[1:], z[:-1], z[1:]
    budget = max(0, int(max_added))
    before, settled, unresolved = None, 0., 0
    while lo.size:
        points = lo[:, None] + (hi - lo)[:, None] * u
        exact = exact_at(points.ravel()).reshape(points.shape)
        line = z_lo[:, None] + (z_hi - z_lo)[:, None] * u
        error = np.abs(_reflection(line) - _reflection(exact)).max(axis=1)
        if before is None:
            before = float(error.max())
        miss = error > tolerance
        split = (miss & (hi - lo > MIN_RELATIVE_INTERVAL * hi)
                 & np.isfinite(exact[:, middle]))
        if np.count_nonzero(split) > budget:
            worst = np.flatnonzero(split)[np.argsort(-error[split], kind='stable')[:budget]]
            split = np.zeros_like(split)
            split[worst] = True
        budget -= int(np.count_nonzero(split))
        unresolved += int(np.count_nonzero(miss & ~split))
        settled = max(settled, float(error[~split].max(initial=0.)))
        mid, z_mid = points[split, middle], exact[split, middle]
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
