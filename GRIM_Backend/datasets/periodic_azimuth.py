"""The one azimuth rule shared by crop, statistics, comparison and ISAR.

Azimuth is a direction, so angles one turn apart are the same direction.

* An interval runs from start up to stop. A stop below start therefore passes
  through the seam (±180 or 0/360), and so does -10 to 10 on a 0-359 axis.
* A difference is the shortest way round.
* A direction stored twice, such as 0 and 360, counts once. The first stored
  sample is used; the repeat only fills cells that the first one is missing.

Stored coordinates are never changed. Values, bounds and ``period`` share one
unit: 360 for degrees or 2 pi for radians.
"""
from __future__ import annotations

import numpy as np


def azimuth_period(dataset) -> float:
    """One turn in the dataset's own azimuth unit."""
    return dataset._angle_value_from_degrees(360., 'azimuth')


def tolerance(period: float) -> float:
    return 1e-9 * period


def unwrap(values, center, period=360.):
    """Move each angle by whole turns to within half a turn of ``center``."""
    return center + np.mod(np.asarray(values, float) - center + period / 2, period) - period / 2


def separation(first, second, period=360.):
    """``first - second`` the shortest way round, from -period/2 up to period/2."""
    return unwrap(np.asarray(first, float) - second, 0., period)


def interval_width(start, stop, period=360.) -> float:
    """Extent of start-to-stop; bounds a full turn or more apart cover the circle."""
    if stop - start >= period - tolerance(period) or start - stop >= period - tolerance(period):
        return period
    return float(np.mod(stop - start, period))


def in_interval(values, start, stop, period=360., *, closed=True, tol=None):
    """Mask the angles whose direction lies from ``start`` up to ``stop``.

    The closing repeat of a revolution is a second copy of one direction. For
    0 to 10, a stored 0 is selected and a stored 360 is not. An axis longer
    than one turn holds positions, not directions; increasing bounds then
    select by coordinate.
    """
    values = np.asarray(values, float)
    tol = tolerance(period) if tol is None else tol
    finite = np.isfinite(values)
    before_stop = (lambda offset, width: offset <= width + tol) if closed else (
        lambda offset, width: offset < width - tol)
    literal = finite & (values >= start - tol) & before_stop(values - start, stop - start)
    if start <= stop and finite.any() and np.ptp(values[finite]) > period + tol:
        return literal
    width = interval_width(start, stop, period)
    if width >= period:
        return finite
    selected = finite & before_stop(np.mod(values - start + tol, period) - tol, width)
    if start <= stop:
        repeats, firsts = _pairs(values, period, tol)
        selected[repeats[literal[firsts] & ~literal[repeats]]] = False
        selected[firsts[literal[repeats] & ~literal[firsts]]] = False
    return selected


def _pairs(values, period, tol=None):
    """Positions of (repeat, first) samples that share one direction."""
    values = np.asarray(values, float)
    tol = tolerance(period) if tol is None else tol
    none = np.empty(0, int), np.empty(0, int)
    positions = np.flatnonzero(np.isfinite(values))
    if positions.size < 2 or np.ptp(values[positions]) < period - tol:
        return none
    angle = np.mod(values[positions] - values[positions].min() + tol, period)
    order = np.argsort(angle, kind='stable')
    group = np.r_[0, np.cumsum(np.diff(angle[order]) > 2 * tol)]
    ordered = positions[order]
    first = np.full(group[-1] + 1, len(values))
    np.minimum.at(first, group, ordered)
    repeat = ordered != first[group]
    return ordered[repeat], first[group][repeat]


def repeated_directions(values, period=360.):
    """``(repeats, firsts)``: positions storing a direction that is stored earlier."""
    return _pairs(values, period)


def distinct_directions(values, period=360.):
    """Positions of the first sample stored for each direction, in stored order."""
    return np.setdiff1d(np.arange(len(values)), repeated_directions(values, period)[0])


def count_once(samples, azimuths, period=360., *, valid=None):
    """Blank a repeated direction wherever its first sample is present.

    ``samples`` has azimuth on axis 0. The input is returned unchanged, without
    a copy, when no direction is repeated.
    """
    repeats, firsts = repeated_directions(azimuths, period)
    if not len(repeats):
        return samples
    samples = np.array(samples, dtype=np.result_type(samples, np.float32), copy=True)
    valid = (lambda row: ~np.isnan(row)) if valid is None else valid
    for repeat, first in zip(repeats, firsts):
        samples[repeat] = np.where(valid(samples[first]), np.nan, samples[repeat])
    return samples


def interval_order(values, start, stop, period=360., *, tol=None):
    """Selected positions in travel order from ``start``, each direction once.

    Also returns their angles continued through the seam from ``start``.
    """
    values = np.asarray(values, float)
    tol = tolerance(period) if tol is None else tol
    selected = np.flatnonzero(in_interval(values, start, stop, period, tol=tol))
    offsets = np.maximum(np.mod(values[selected] - start + tol, period) - tol, 0.)
    order = np.argsort(offsets, kind='stable')
    if order.size:
        order = order[np.r_[True, np.diff(offsets[order]) > tol]]
    return selected[order], start + offsets[order]
