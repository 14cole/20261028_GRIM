"""The one azimuth rule shared by crop, Align, Overlap, Join, statistics, comparison and ISAR.

Azimuth is a direction, so angles one turn apart are the same direction.

* An interval runs from start up to stop. A stop below start therefore passes
  through the seam (±180 or 0/360), and so does -10 to 10 on a 0-359 axis.
* A difference is the shortest way around.
* A direction stored twice, such as 0 and 360, counts once. The first stored
  sample is used; the repeat only fills cells that the first one is missing.
  Maximum and minimum look at both samples, so neither can hide an extreme.
* An axis longer than one turn is a sweep that passes directions again. Every
  look counts there.

Stored coordinates are never changed. Values, bounds and ``period`` share one
unit: 360 for degrees or 2 pi for radians.
"""
from __future__ import annotations

import numpy as np

from .result_storage import select_result


def azimuth_period(dataset) -> float:
    """One turn in the dataset's own azimuth unit."""
    return dataset._angle_value_from_degrees(360., 'azimuth')


def tolerance(period: float) -> float:
    """1e-6 rad in either unit, so a closing 6.283185 rad is one full turn."""
    return 1e-6 / (2 * np.pi) * period


def unwrap(values, center, period=360.):
    """Move each angle by whole turns to within half a turn of ``center``."""
    return center + np.mod(np.asarray(values, float) - center + period / 2, period) - period / 2


def separation(first, second, period=360.):
    """``first - second`` the shortest way around, from -period/2 up to period/2."""
    return unwrap(np.asarray(first, float) - second, 0., period)


def interval_width(start, stop, period=360.) -> float:
    """Extent of start-to-stop; bounds a full turn or more apart cover the circle."""
    if stop - start >= period - tolerance(period) or start - stop >= period - tolerance(period):
        return period
    return float(np.mod(stop - start, period))


def in_interval(values, start, stop, period=360., *, closed=True, tol=None, by_position=False):
    """Mask the angles whose direction lies from ``start`` up to ``stop``.

    Both samples of a repeated direction are selected: 0 to 10 has 0 and 360.
    Whoever reduces them counts the direction once.

    A crop cuts out a stretch of the sweep. With ``by_position``, increasing
    bounds leave out ``copies_outside``, and on an axis longer than one turn
    they select stored coordinates, so 370 to 380 does not also return 10 to 20.
    """
    values = np.asarray(values, float)
    tol = tolerance(period) if tol is None else tol
    finite = np.isfinite(values)
    if by_position and start <= stop and finite.any() and np.ptp(values[finite]) > period + tol:
        return finite & _from_start_to_stop(values - start, stop - start, closed, tol)
    width = interval_width(start, stop, period)
    if width >= period:
        return finite
    selected = finite & _from_start_to_stop(np.mod(values - start + tol, period) - tol, width, closed, tol)
    if by_position:
        selected[copies_outside(values, start, stop, period, closed=closed, tol=tol)] = False
    return selected


def _from_start_to_stop(offsets, width, closed, tol):
    return (offsets >= -tol) & (offsets <= width + tol if closed else offsets < width - tol)


def copies_outside(values, start, stop, period=360., *, closed=True, tol=None):
    """Positions whose repeated direction is stored inside increasing bounds, but they are not.

    For 0 to 10 this is a stored 360: it lies in that direction, far from the
    stretch between the bounds.
    """
    values = np.asarray(values, float)
    tol = tolerance(period) if tol is None else tol
    repeats, firsts = _pairs(values, period, tol)
    if stop < start:
        return repeats[:0]
    inside = _from_start_to_stop(values - start, stop - start, closed, tol)
    return np.r_[repeats[inside[firsts] & ~inside[repeats]], firsts[inside[repeats] & ~inside[firsts]]]


def _pairs(values, period, tol=None, every_turn=False):
    """Positions of (repeat, first) samples that share one direction."""
    values = np.asarray(values, float)
    tol = tolerance(period) if tol is None else tol
    none = np.empty(0, int), np.empty(0, int)
    positions = np.flatnonzero(np.isfinite(values))
    span = np.ptp(values[positions]) if positions.size else 0.
    if span < period - tol or (span > period + tol and not every_turn):
        return none
    angle = np.mod(values[positions] - values[positions].min() + tol, period)
    order = np.argsort(angle, kind='stable')
    group = np.r_[0, np.cumsum(np.diff(angle[order]) > 2 * tol)]
    ordered = positions[order]
    first = np.full(group[-1] + 1, len(values))
    np.minimum.at(first, group, ordered)
    repeat = ordered != first[group]
    return ordered[repeat], first[group][repeat]


def repeated_directions(values, period=360., *, every_turn=False):
    """``(repeats, firsts)``: positions storing a direction that is stored earlier.

    An axis longer than one turn has none unless ``every_turn`` asks for them,
    as an image aperture does: it needs one sample per angle.
    """
    return _pairs(values, period, every_turn=every_turn)


def distinct_directions(values, period=360., *, every_turn=False):
    """Positions of the first sample stored for each direction, in stored order."""
    return np.setdiff1d(np.arange(len(values)), repeated_directions(values, period, every_turn=every_turn)[0])


def same_direction(stored, wanted, period=360., *, tol=None):
    """For each wanted angle the position whose direction it has, however it is numbered, or -1.

    The sample stored first stands for its direction. An axis longer than one
    turn has several looks in one direction, and none of them is chosen.
    """
    stored, wanted = np.asarray(stored, float), np.asarray(wanted, float)
    tol = tolerance(period) if tol is None else tol
    found, distance = np.full(len(wanted), -1), np.full(len(wanted), np.inf)
    if not len(stored) or np.ptp(stored) > period + tol:
        return found
    positions = distinct_directions(stored, period)
    angles = np.mod(stored[positions], period)
    order = np.argsort(angles, kind='stable')
    positions, angles = positions[order], angles[order]
    after = np.searchsorted(angles, np.mod(wanted, period)) % len(angles)
    for near in (after, after - 1):  # the one before the lowest angle is the highest
        gap = np.abs(separation(angles[near], wanted, period))
        nearer = (gap <= tol) & (gap < distance)
        found, distance = np.where(nearer, positions[near], found), np.where(nearer, gap, distance)
    return found


def numbered_like(stored, reference, period=360., *, wanted=None, empty=None):
    """``stored`` azimuths with the numbers that ``reference`` has for their directions.

    Beside 0 to 355, a stored -10 is 350, and 6.283185 rad is 360 degrees. A
    direction that the reference does not reach keeps its number. Of two samples in one direction, the one stored
    first gets the number and the other one lies outside the reference, unless
    that has two numbers for the direction as well. ``empty(position)`` may say
    that a sample has no data: then its repeat stands for the direction.

    A closed reference has two numbers for its seam, such as 0 and 360. A single
    sample there gets the one that is among the ``wanted`` azimuths.
    """
    stored, reference = np.asarray(stored, float), np.asarray(reference, float)
    tol = tolerance(period)
    if (not len(stored) or not len(reference) or not np.isfinite(stored).all() or not np.isfinite(reference).all()
            or np.any(np.diff(np.sort(stored)) <= 2 * tol)):  # neighbors would pass for one direction
        return stored
    low, high = reference.min(), reference.max()
    own = (stored >= low - tol) & (stored <= high + tol)
    numbers = np.where(own, stored, stored + period * np.ceil((low - tol - stored) / period))
    inside = np.flatnonzero(numbers <= high + tol)
    numbers[numbers > high + tol] = stored[numbers > high + tol]
    nearest = _nearest(reference, numbers[inside])
    close = np.abs(nearest - numbers[inside]) <= tol
    numbers[inside[close]] = nearest[close]  # the reference's own number, without rounding
    if not own[inside].all():
        one_turn = np.ptp(stored) <= period + tol
        order = inside[np.argsort(numbers[inside], kind='stable')]
        starts = np.flatnonzero(np.r_[True, np.diff(numbers[order]) > tol])
        # A longer sweep keeps the look that has the number already.
        rank = order if one_turn else order + len(stored) * ~own[order]
        first = np.repeat(np.minimum.reduceat(rank, starts) % len(stored), np.diff(np.r_[starts, len(order)]))
        for repeat, kept in zip(order[order != first], first[order != first]):
            if not one_turn:
                numbers[repeat] = stored[repeat]
                continue
            if empty is not None and empty(kept) and not empty(repeat):
                repeat, kept = kept, repeat
                numbers[kept] = numbers[repeat]
            numbers[repeat] = numbers[kept] + period
    if wanted is not None and abs(high - low - period) <= tol:
        for number, other in ((low, high), (high, low)):
            at = np.flatnonzero(np.abs(numbers - number) <= tol)
            if (len(at) == 1 and not np.any(np.abs(numbers - other) <= tol)
                    and np.any(np.abs(np.asarray(wanted) - other) <= tol)
                    and not np.any(np.abs(np.asarray(wanted) - number) <= tol)):
                numbers[at] = other
    return numbers


def _nearest(values, wanted):
    ordered = np.sort(values)
    after = np.clip(np.searchsorted(ordered, wanted), 1, max(1, len(ordered) - 1))
    below, above = ordered[np.minimum(after - 1, len(ordered) - 1)], ordered[np.minimum(after, len(ordered) - 1)]
    return np.where(np.abs(above - wanted) < np.abs(below - wanted), above, below)


def common_directions(axes, period=360., *, tol=None):
    """``(azimuths, rows)``: the directions that all sweeps have, and where each sweep stores them.

    The numbers are those of one of the sweeps: the one that needs the shortest
    stretch for these directions, so that a sector across the seam stays in one
    piece, and among equals the lowest. The order of the sweeps does not matter.
    None if a sweep is longer than one turn (see ``same_direction``).
    """
    axes = [np.asarray(axis, float) for axis in axes]
    tol = tolerance(period) if tol is None else tol
    if any(len(axis) and np.ptp(axis) > period + tol for axis in axes):
        return None
    found = []
    for index, wanted in enumerate(axes):
        rows = [np.arange(len(wanted)) if other == index else same_direction(stored, wanted, period, tol=tol)
                for other, stored in enumerate(axes)]
        shared = np.flatnonzero(np.min(rows, axis=0) >= 0)
        shared = shared[np.argsort(wanted[shared], kind='stable')]
        found.append((wanted[shared], [row[shared] for row in rows]))
    lengths = [np.ptp(azimuths) if len(azimuths) else 0. for azimuths, _rows in found]
    # Rounded angles make equal stretches differ in the last digit.
    return min((item for item, length in zip(found, lengths) if length <= min(lengths) + 10 * tol),
               key=lambda item: item[0].tolist())


def in_one_turn(axes, period=360., *, tol=None):
    """The azimuths of several sweeps in one numbering, so that no direction has two numbers.

    None if the stored numbers are fine: together they span no more than one
    turn, or a sweep on its own is longer (see ``same_direction``). The turn
    starts with the lowest azimuth of one of the sweeps: the one that makes the
    result shortest, so that a sector across the seam stays in one piece, and
    among equals the lowest. 200 to 425 is written as -160 to 65. Only a closed
    sweep, such as -180 to 180, has its first look again at the end.
    """
    axes = [np.asarray(axis, float) for axis in axes]
    tol = tolerance(period) if tol is None else tol
    stored = np.concatenate(axes)
    if (not np.isfinite(stored).all() or np.ptp(stored) <= period + tol
            or any(np.ptp(axis) > period + tol or np.any(np.diff(np.sort(axis)) <= tol) for axis in axes)):
        return None
    found = []
    for start in sorted({float(axis.min()) for axis in axes}):
        turns = np.floor((stored - start + tol) / period)
        if any(axis.min() <= start + tol and axis.max() >= start + period - tol for axis in axes):
            turns[np.abs(stored - start - period) <= tol] = 0
        if start >= period / 2 - tol and np.max(stored - turns * period) > period + tol:
            turns += 1
        # 359.9 less a turn is -0.1 only to rounding.
        angles = np.where(turns == 0, stored, np.round(stored - turns * period, 10))
        numbered = np.split(angles, np.cumsum([len(axis) for axis in axes])[:-1])
        # A closed sweep that starts elsewhere gets one number for its first and its last look.
        doubled = sum(int(np.sum(np.diff(np.sort(axis)) <= tol)) for axis in numbered)
        found.append((doubled, float(np.ptp(angles)), numbered))
    fewest = min(item[0] for item in found)
    found = [item for item in found if item[0] == fewest]
    shortest = min(item[1] for item in found)
    return min((item[2] for item in found if item[1] <= shortest + 10 * tol),
               key=lambda numbered: min(axis.min() for axis in numbered))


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


class FilledLooks:
    """Reads chosen looks of a sweep, with the gaps of a first look filled from its repeat.

    ``rows`` are the azimuths to read and ``others`` the indices of the other
    axes. A repeat that is read as well keeps its cells to itself, unless
    ``fill_all`` is set.
    """

    def __init__(self, dataset, rows, others, *, fill_all=False):
        self.dataset, self.patches = dataset, []
        self.selection = np.ix_(rows, *others)
        try:
            repeats, firsts = repeated_directions(dataset.azimuths, azimuth_period(dataset))
        except ValueError:
            return  # unknown angular unit: no period to compare with
        for repeat, first in zip(repeats, firsts):
            places = np.flatnonzero(np.asarray(rows) == first)
            if len(places) and (fill_all or repeat not in rows):
                looks = [np.ix_([look], *others) for look in (first, repeat)]
                gaps, filled = (missing_cells(dataset._sample_kwargs(look)) for look in looks)
                use = gaps & ~filled
                if use.any():
                    self.patches.extend((place, looks[1], use) for place in places)

    def samples(self, read):
        """``read(selection)``, a dictionary of new sample arrays, for these looks."""
        result = read(self.selection)
        for place, look, use in self.patches:
            for key, value in read(look).items():
                if key in result and getattr(value, "ndim", 0) == 4:
                    result[key][place:place + 1][use] = value[use]
        return result

    def select(self, values):
        """The same looks of another array that is shaped like the samples."""
        return self.samples(lambda selection: {"values": select_result(values, selection)})["values"]


def missing_cells(samples):
    """Mask of the cells without data in a dictionary of sample arrays."""
    if "rcs" in samples:
        return np.isnan(samples["rcs"].real) & np.isnan(samples["rcs"].imag)
    return ~np.isfinite(samples["rcs_power"])


def repeat_note(dataset, azimuths=slice(None), elevations=slice(None), frequencies=slice(None),
                polarizations=slice(None)) -> str:
    """Say when a direction stored twice holds two levels, otherwise ``""``.

    Selections are indices. In each polarization, levels more than 40 dB below
    the strongest sample of the two looks count as equal, and so do 0.1 dB.
    """
    try:
        period = azimuth_period(dataset)
    except ValueError:
        return ""  # unknown angular unit: no period to compare with
    rows = np.arange(len(dataset.azimuths))[azimuths]
    others = [np.arange(size)[chosen] for size, chosen in
              zip(dataset.shape[1:], (elevations, frequencies, polarizations))]
    worst, pair = 0.1, None
    for repeat, first in zip(*repeated_directions(np.asarray(dataset.azimuths, float)[rows], period)):
        for polarization in others[2]:
            power = np.asarray(dataset.power[np.ix_(rows[[first, repeat]], *others[:2], [polarization])], float)
            power = power[:, np.all(np.isfinite(power) & (power >= 0.), axis=0)]
            if power.size and power.max() > 0.:
                level = 10. * np.log10(np.maximum(power, 1e-4 * power.max()))
                difference = float(np.max(np.abs(level[1] - level[0])))
                if difference > worst:
                    worst, pair = difference, dataset.azimuths[rows[[first, repeat]]]
    if pair is None:
        return ""
    unit = str((dataset.units or {}).get("azimuth", "deg"))
    return (f"Azimuths {pair[0]:.7g} and {pair[1]:.7g} {unit} are one direction but differ by up to {worst:.2g} dB. "
            f"Averages and percentiles use {pair[0]:.7g}; maximum and minimum use both.")


def range_text(start, stop, looks, unit="deg") -> str:
    """Describe the looks that an azimuth range kept and the way it runs."""
    through = " through the seam" if stop < start else ""
    return f"{start:.7g} up to {stop:.7g} {unit}{through}, {looks} look{'' if looks == 1 else 's'}"


def interval_order(values, start, stop, period=360., *, tol=None, by_position=False):
    """Selected positions in travel order from ``start``, each direction once.

    The sample stored first stands for its direction. Also returns their
    angles continued through the seam from ``start``.
    """
    values = np.asarray(values, float)
    tol = tolerance(period) if tol is None else tol
    selected = np.flatnonzero(in_interval(values, start, stop, period, tol=tol, by_position=by_position))
    offsets = np.maximum(np.mod(values[selected] - start + tol, period) - tol, 0.)
    order = np.argsort(offsets, kind='stable')
    if order.size:
        # Rounding decides which copy of a direction sorts first, so take the lowest position.
        order = np.minimum.reduceat(order, np.flatnonzero(np.r_[True, np.diff(offsets[order]) > tol]))
    return selected[order], start + offsets[order]
