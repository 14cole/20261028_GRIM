"""The part of the scene that the acquired azimuth and frequency steps support.

At a look ``psi`` away from the center of the sector, a point at cross-range
``x`` and range ``y`` lies at ``x cos psi - y sin psi`` across the line of
sight and ``x sin psi + y cos psi`` along it. The azimuth step limits the first
distance, the frequency step the second one. A point is supported if every look
keeps it within both limits. In a narrow sector that is a rectangle. In a wide
one its corners are missing, and its sides may lie closer.

One part of a sweep can have coarser steps than another, and a joined file can
lack samples at some azimuths or frequencies. The steps of each look therefore
come from the samples around it. An image shows what all its looks support.
"""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy.spatial import ConvexHull

C0 = 299_792_458.0
# A missing block of samples may have zero weight, but it must never be
# interpolated into apparently observed samples. A step over 2.5 times the robust
# local one means that at least two samples are missing, and still allows for
# steps that are merely uneven.
GAP_FACTOR = 2.5
# Successive steps are equal if they differ by less than this part of their mean.
# Two passes whose looks alternate that evenly repeat a target more than 20 dB down.
EQUAL_STEPS = 0.1
# So many successive steps make a part of the sweep: equal ones, and those of two
# or three passes whose looks alternate. Fewer can come about by chance.
_STEPS_OF_A_PART = {1: 3, 2: 10, 3: 15}
# Uneven steps are not alike one by one. The mean of so many still tells a coarser part.
_STEPS_OF_AN_UNEVEN_PART = 8
# Whether rounding explains uneven steps is seen in so many successive ones.
_STEPS_OF_ROUNDING = 10
# So many steps of two units among those of one are rounding and not missing samples.
_LARGER_STEPS = 4


def spacing_summary(differences: np.ndarray) -> tuple[float, float]:
    """Return robust nominal step and relative spread."""

    positive = np.asarray(differences, dtype=float)
    positive = positive[np.isfinite(positive) & (positive > 0.0)]
    if positive.size == 0:
        return 0.0, 0.0
    median = float(np.median(positive))
    spread = (
        float(np.max(positive) - np.min(positive)) / median
        if positive.size > 1 and median > 0.0
        else 0.0
    )
    # A single missing sector pushes the ordinary median toward the gap when
    # only three or four samples are selected.  Estimate the acquired cadence
    # from the lower half of the spacings instead.
    ordered = np.sort(positive)
    lower_count = max(1, (ordered.size + 1) // 2)
    nominal = float(np.median(ordered[:lower_count]))
    return nominal, spread


def _median(rows) -> np.ndarray:
    """Median of the known values in each row, NaN if there are none."""
    known, index = np.isfinite(rows).sum(axis=1), np.arange(len(rows))
    ordered = np.sort(rows, axis=1)  # NaN last
    return (ordered[index, np.maximum(known - 1, 0) // 2] + ordered[index, known // 2]) / 2.0


def missing_steps(steps, largest=0.0) -> np.ndarray:
    """Which of the successive ``steps`` between samples span missing samples.

    Every step is compared with its neighbors on both sides. Three or more
    coarse steps in a row are a coarser part of the sweep and not gaps, and
    neither are the steps between two or three passes whose looks alternate.
    Rounding, which can make a step look too large, does not count. ``largest``
    is the size of the positions, on which their error depends.
    """
    steps = np.asarray(steps, dtype=float)
    count = len(steps)
    if np.isfinite(steps).all():
        steps = np.diff(without_rounding(np.r_[0.0, np.cumsum(steps)], largest)[0])
    if count < 2:
        return np.zeros(count, bool)
    windows = sliding_window_view(np.r_[np.full(6, np.nan), steps, np.full(6, np.nan)], 6)
    before, after = windows[:count, ::-1], windows[7:7 + count]
    usual, known = [], []
    for near in (before, after):
        # Another gap among the neighbors does not matter. In a jittered sweep, and
        # with two passes that alternate, pairs of steps are more alike than steps.
        pairs = near[:, ::2] + near[:, 1::2]
        pairs = np.where(np.isfinite(near[:, 3]), np.fmin.reduce(pairs, axis=1), np.nan)
        usual.append(np.fmax(_median(near[:, :3]), pairs / 2.0))
        known.append(np.isfinite(near).sum(axis=1))
    # One neighbor at an end of the sweep says little if there are more on the other side.
    for side, other in ((0, 1), (1, 0)):
        usual[side] = np.where((known[side] < 2) & (known[other] >= 2), np.nan, usual[side])
    middle = np.minimum(before[:, 0], after[:, 0])  # the middle one of three coarse steps
    # With three passes, every third step is alike.
    third = np.column_stack((before[:, 2::3], after[:, 2::3]))
    recurs = (np.abs(third - steps[:, None]) <= EQUAL_STEPS * steps[:, None]).sum(axis=1) >= 2
    return (steps > GAP_FACTOR * np.fmax(np.fmax(*usual), middle)) & ~recurs


def _rounding_units(steps, error) -> np.ndarray:
    """For each window of successive ``steps``, the unit of their rounding if that explains them, otherwise 0.

    An even sweep with steps of 0.0333 reads 0.03, 0.03, 0.04 if two decimals are
    stored: n and n + 1 units, so the unit is their difference. Rounding explains
    such steps if an even sweep stays within half a unit of every position. Each
    step can be off by ``error``.
    """
    length = min(_STEPS_OF_ROUNDING, len(steps))
    windows = sliding_window_view(steps, length)
    least = windows.min(axis=1)
    difference = windows.max(axis=1) - least
    units = np.zeros(len(windows))
    rows = np.flatnonzero(difference > least / 20.0)  # Finer rounding hardly shows.
    if not len(rows):
        return units
    windows = windows[rows]
    counts = np.round(windows / difference[rows, None])
    unit = windows.sum(axis=1) / counts.sum(axis=1)
    fewest = counts.min(axis=1)
    explained = (fewest >= 1.0) & (counts.max(axis=1) == fewest + 1.0)
    # A missing sample doubles the step, and a single step of two units among those of one can be that.
    explained &= (fewest >= 2.0) | ((counts > 1.0).sum(axis=1) > 1)
    allowed = np.minimum(1e-3 * unit + error, 0.05 * unit)
    explained &= (np.abs(windows - counts * unit[:, None]) <= allowed[:, None]).all(axis=1)
    # Any two positions limit the step that such an even sweep can have.
    places = np.cumsum(np.c_[np.zeros(len(counts)), counts], axis=1)
    lowest, highest = np.full(len(rows), -np.inf), np.full(len(rows), np.inf)
    for apart in range(1, length + 1):
        distances = places[:, apart:] - places[:, :-apart]
        lowest = np.maximum(lowest, (distances.max(axis=1) - 1.0) / apart)
        highest = np.minimum(highest, (distances.min(axis=1) + 1.0) / apart)
    units[rows] = np.where(explained & (lowest <= highest + 1e-9), unit, 0.0)
    return units


def _regular_sweep(positions, error) -> tuple[np.ndarray, float]:
    """``without_rounding`` if a few steps of two units lie among those of one as regularly as rounding places them.

    That is a sweep whose step is hardly larger than the unit. Samples that are
    missing at random hardly ever lie that regularly over a whole sweep. A step of
    three units is one of two beside a missing sample.
    """
    steps = np.diff(positions)
    unit = float(np.median(steps[steps < 1.5 * steps.min()]))
    counts = np.round(steps / unit)
    if (counts.max() > 3.0 or not _LARGER_STEPS <= np.count_nonzero(counts > 1.0) <= len(steps) / 8.0
            or np.abs(steps - counts * unit).max() > 0.1 * unit):
        return positions, 0.0
    numbers = np.cumsum(np.r_[0.0, np.maximum(counts - 1.0, 1.0)])
    if (not _is_even(numbers, positions, unit, _spread(unit, error))
            or _lacks_every_nth(counts, numbers, positions, unit, error)):
        return positions, 0.0
    return np.polyval(np.polyfit(numbers, positions, 1), numbers), unit


def _spread(unit, error) -> float:
    """By how much positions rounded to ``unit`` can spread around their even sweep."""
    return 1.002 * unit + 2.0 * min(error, 0.05 * unit)


def _is_even(numbers, positions, unit, allowed) -> bool:
    """Whether the ``positions`` with these ``numbers`` spread by no more than ``allowed`` around some even sweep."""
    step, reach = np.polyfit(numbers, positions, 1)[0], 2.0 * unit / np.ptp(numbers)
    for _ in range(8):
        steps = step + reach * np.linspace(-1.0, 1.0, 9)
        spreads = np.ptp(positions - steps[:, None] * numbers, axis=1)
        # Another step changes the spread by this much at most.
        if spreads.min() <= allowed or spreads.min() > allowed + reach / 4.0 * np.ptp(numbers):
            break
        step, reach = steps[spreads.argmin()], reach / 4.0
    return bool(spreads.min() <= allowed)


def _lacks_multiples(positions) -> bool:
    """Whether all that misses in an exact sweep are the multiples of some number, such as those of 100 MHz."""
    steps = np.diff(positions)
    unit = steps.min(initial=np.inf)
    larger = np.flatnonzero(steps > 1.5 * unit)
    if (len(larger) < _LARGER_STEPS or np.ptp(np.diff(larger))
            or np.abs(steps - unit * np.where(steps > 1.5 * unit, 2.0, 1.0)).max() > 0.1 * unit):
        return False
    missing = (positions[larger] + positions[larger + 1]) / 2.0
    apart = np.ptp(missing) / (len(missing) - 1)
    return bool(np.abs(missing - apart * np.round(missing / apart)).max() <= 0.1 * unit)


def _lacks_every_nth(counts, numbers, positions, unit, error) -> bool:
    """Whether the steps of ``counts`` units are rather those of an exact sweep that lacks every tenth sample, say.

    Rounding places the steps of two units at equal distances only if the step is
    1.1 units, 1.05 or the like. Such a sweep starts or ends at a position that
    rounding does not change, so only half as many samples lie before its first
    or after its last larger step.
    """
    if np.ptp(np.diff(np.flatnonzero(counts > 1.0))):
        return False
    if _lacks_multiples(positions):
        return True
    allowed = _spread(unit, error) / 2.0
    for number, position in ((numbers - numbers[0], positions - positions[0]),
                             (numbers[-1] - numbers[::-1], positions[-1] - positions[::-1])):
        lowest, highest = (position[1:] - allowed) / number[1:], (position[1:] + allowed) / number[1:]
        if lowest.max() <= highest.min():
            return False
    return True


def _even_sweep(positions, start, unit, error, lowest) -> tuple[int, int, np.ndarray]:
    """``(first, stop, values)``: the even sweep behind the rounded ``positions[first:stop]``.

    Rounding explains the ten steps from ``start`` on. Whatever continues their
    sweep belongs to it, also after one or two missing samples, down to the
    position ``lowest``. Steps of one and two units can also come from missing
    samples. They count as rounding if there are several of two, and if the sweep
    explains all such steps around it. If they strictly take turns and the unit
    is not that of a decimal, they are those of two passes a third of a step apart.
    A single step of another size, or a few that explain only a part of the steps
    like them, can be the joints of exact sweeps. In all these cases the positions
    stay as they are.
    """
    first, stop = start, min(start + _STEPS_OF_ROUNDING + 1, len(positions))
    numbers, steps = np.arange(stop - first), np.diff(positions)
    usual = steps[first:stop - 1].max() + 0.1 * unit  # one sample further
    allowed = _spread(unit, error)
    more = {True: len(positions), False: len(positions)}
    while any(more.values()):
        for forward in more:
            size = min(more[forward], max(3, len(numbers) // 2), len(positions) - stop if forward else first - lowest)
            more[forward] = size // 2
            if not size:
                continue
            ends = (first, stop + size) if forward else (first - size, stop)
            beside = steps[stop - 1:ends[1] - 1] if forward else steps[ends[0]:first]
            ratios = beside * (len(numbers) - 1) / (positions[stop - 1] - positions[first])
            hops = np.where(beside <= usual, 1, np.maximum(np.round(ratios), 1)).astype(int)
            # Rounding can hide how many samples are missing at a single step.
            for hop in (hops, hops + np.sign(ratios - hops).astype(int))[:1 + (size == 1)]:
                grown = np.cumsum(np.r_[0, np.diff(numbers), hop] if forward else np.r_[0, hop, np.diff(numbers)])
                if 1 <= hop.min() and hop.max() <= 3 and _is_even(grown, positions[slice(*ends)], unit, allowed):
                    numbers, (first, stop), more[forward] = grown, ends, 2 * size
                    break
    values, steps = np.polyval(np.polyfit(numbers, positions[first:stop], 1), numbers), steps / unit
    own, beside = np.round(steps[first:stop - 1]), np.r_[steps[max(first - 1, 0):first], steps[stop - 1:stop]]
    fewest = own.min()
    seldom = min(np.count_nonzero(own == fewest), np.count_nonzero(own == fewest + 1.0))
    decimal = abs(np.log10(unit) - np.round(np.log10(unit))) < 0.02
    if (seldom == 1 or (fewest == 1.0 or seldom < _LARGER_STEPS) and np.any(beside < fewest + 1.5)
            or fewest == 1.0 and np.count_nonzero(own > 1.0) < _LARGER_STEPS
            or fewest == 1.0 and not decimal and own.max() == 2.0 and np.all(own[1:] + own[:-1] == 3.0)
            or fewest == 1.0 and _lacks_every_nth(own, numbers, positions[first:stop], unit, error)):
        values = positions[first:stop]
    return first, stop, values


def without_rounding(positions, largest=0.0) -> tuple[np.ndarray, float]:
    """``(values, unit)``: increasing ``positions`` before they were rounded, and the unit of the rounding or 0.

    Where rounding explains uneven steps, the values are the even sweep that fits
    the positions best, also for each of two or three passes whose looks
    alternate. All other positions stay as they are. ``largest`` is the size that
    the positions had if they now count from another place.
    """
    positions = np.asarray(positions, dtype=float)
    # The positions can have been stored with 32 bits.
    error = 5e-7 * np.abs(positions).max(initial=largest)
    if len(positions) < 4 or _lacks_multiples(positions):
        return positions, 0.0
    units = _rounding_units(np.diff(positions), error)
    if not (units > 0.0).all():
        values, unit = _regular_sweep(positions, error)
        for passes in (2, 3):
            if unit == 0.0:
                values, unit = _passes_without_rounding(positions, passes, error)
        if unit > 0.0:
            return values, unit
    values, rounding, done = positions.copy(), 0.0, 0
    ends = np.flatnonzero(np.diff(np.r_[False, units > 0.0, False]))
    for start, stop in zip(ends[::2], ends[1::2]):
        unit = units[start:stop].max()
        last = stop + len(positions) - 1 - len(units)
        # One step of another size at either end belongs to the next part of the sweep.
        if np.ptp(np.diff(positions[start + 1:last])) <= unit / 2.0:
            continue
        start = max(start, done)
        while start < stop:
            first, done, even = _even_sweep(positions, start, unit, error, done)
            if np.any(even != positions[first:done]):
                values[first:done], rounding = even, max(rounding, unit)
            start = done
    return (values, rounding) if np.all(np.diff(values) > 0.0) else (positions, 0.0)


def selection_without_rounding(axis, chosen) -> tuple[np.ndarray, float]:
    """``without_rounding`` for the positions ``axis[chosen]``, on which all of the sweep around them decides.

    A few of its samples alone can look like those of another sweep. The ``axis``
    can be in any order.
    """
    axis, chosen = np.asarray(axis, dtype=float), np.asarray(chosen)
    order = np.argsort(axis, kind="stable")
    ordered, places = axis[order], np.empty(len(axis), dtype=int)
    places[order] = np.arange(len(axis))
    places = places[chosen]
    steps, first, last = np.diff(ordered), places.min(), places.max()
    if first == last or not steps.min() > 0.0 or _lacks_multiples(ordered[first:last + 1]):
        return axis[chosen], 0.0
    # Where the axis was joined from several sweeps, its part with these steps. Larger ones stand alone in it.
    unit = steps[first:last].min()
    larger = np.r_[False, steps > 1.5 * unit, False]
    ends = (steps < 0.9 * unit) | (steps > 3.1 * unit) | larger[1:-1] & (larger[:-2] | larger[2:])
    start = first - np.argmax(np.r_[ends[:first][::-1], True])
    stop = last + np.argmax(np.r_[ends[last:], True]) + 1
    parts = [slice(start, stop), slice(None)]
    # Another sweep with the same steps, joined without a gap, shows only by a longer run without a larger one.
    longest = np.diff(np.flatnonzero(np.r_[True, larger[1 + start:stop], True])).max()
    if longest > np.diff(np.flatnonzero(larger[1 + first:1 + last])).max(initial=0):
        parts.append(slice(first, last + 1))
    for part in parts:
        values, rounding = without_rounding(ordered[part], np.abs(ordered).max())
        own = values[places - (part.start or 0)]
        if rounding > 0.0 and np.any(own != axis[chosen]):
            return own, rounding
    return axis[chosen], 0.0


def rounding_note(positions, unit, unit_name) -> str:
    """What the plot says when it used ``without_rounding``. ``positions`` names what was rounded."""
    unit = np.format_float_positional(unit, 3, fractional=False, trim="-")
    return f"{positions} treated as even steps rounded to {unit}{unit_name}"


def _passes_without_rounding(positions, passes, error) -> tuple[np.ndarray, float]:
    """``without_rounding`` if the looks of so many rounded even sweeps alternate, otherwise the unit is 0."""
    if len(positions) < 6 * passes:
        return positions, 0.0
    # An even sweep that only lacks a few looks. Uneven passes leave out more of them.
    ratios = np.diff(positions) / np.diff(positions).min()
    if (np.abs(ratios - np.round(ratios)).max() < 0.05
            and (np.count_nonzero(ratios > 1.5) < _LARGER_STEPS or ratios.mean() < 1.15)):
        return positions, 0.0
    count = len(positions) // passes
    offsets = [np.mean(positions[number::passes][:count] - positions[::passes][:count]) for number in range(passes)]
    step = (positions[(count - 1) * passes] - positions[0]) / (count - 1)
    # Looks that lie evenly between each other are those of one sweep.
    if np.abs(np.array(offsets) / step - np.arange(passes) / passes).max() <= 1.5 * EQUAL_STEPS / passes:
        return positions, 0.0
    values, rounding = positions.copy(), 0.0
    for number in range(passes):
        own = positions[number::passes]
        steps = np.diff(own)
        if np.ptp(steps) <= 4.0 * error:
            continue
        units = _rounding_units(steps, error)
        first, stop = 0, 0
        if units.any():
            first, stop, even = _even_sweep(own, int(np.flatnonzero(units)[0]), units.max(), error, 0)
        if stop - first < len(own):
            if np.ptp(steps) <= EQUAL_STEPS * steps.mean():
                continue
            return positions, 0.0
        if np.any(even != own):
            values[number::passes], rounding = even, max(rounding, units.max())
    return (values, rounding) if np.all(np.diff(values) > 0.0) else (positions, 0.0)


def _local_steps(positions) -> tuple[np.ndarray, np.ndarray]:
    """``(finest, coarsest)`` step around each of the increasing ``positions``.

    An even or merely uneven sweep has one step, its mean. If one part of it has
    coarser equal steps, every part has its own. Where the looks of two or three
    passes alternate, a target repeats, only weaker, at the distance that the
    step of one pass gives, and the samples can hold something else at each look.
    Gaps do not count, and neither does rounding (see ``without_rounding``).
    """
    count = len(positions)
    if count < 2:
        return np.full(count, np.nan), np.full(count, np.nan)
    positions, rounding = without_rounding(positions)
    steps = np.diff(positions)
    kept = ~missing_steps(steps, np.abs(positions).max())
    mean = float(np.mean(steps[kept]))
    finest, coarsest = np.full(count - 1, mean), np.full(count - 1, mean)
    known = np.where(kept, steps, np.nan)
    parts, repeats, neighbors_differ = [], [], 0.0
    for passes, length in _STEPS_OF_A_PART.items():
        if len(steps) < length:
            continue
        change = np.abs(known[passes:] - known[:-passes])
        unevenness = float(np.median(change[np.isfinite(change)])) / mean if np.isfinite(change).any() else np.inf
        if passes == 1:
            neighbors_differ = unevenness
        elif unevenness > neighbors_differ / 4.0:
            continue  # in a jittered sweep, steps farther apart are no more alike than neighbors
        largest = sliding_window_view(change, length - passes).max(axis=1)
        window = sliding_window_view(known, length)
        average = window.mean(axis=1)
        alike = largest <= EQUAL_STEPS * average
        if passes > 1:
            contrast = np.ptp(window, axis=1)
            alike &= (contrast > EQUAL_STEPS * average) & (largest <= contrast / 4.0)
        ends = np.flatnonzero(np.diff(np.r_[False, alike, False]))
        for start, stop in zip(ends[::2], ends[1::2]):
            stop += length - 1
            whole = start + (stop - start) // passes * passes
            step = float(np.mean(steps[start:whole]))
            # Two looks close together can only differ, as with noise, by what lies far out.
            closest = float(steps[start:whole].reshape(-1, passes).mean(axis=0).min())
            parts.append((start, stop, max(closest, step / passes), passes * step))
            # Three steps of twice the size can also be three single missing samples, and more if they are rounded.
            if passes > 1 or stop - start > (length if rounding == 0.0 else 2 * length) or step > GAP_FACTOR * mean:
                # Rounding moves the first and the last position by up to half a unit.
                repeats.append((passes * (step - rounding / (stop - start)), (1.01 + unevenness) * mean))
    # In a rounded sweep, missing samples can look like steps that are a little larger.
    usual = 1.25 * min((step for _start, _stop, step, _repeat in parts), default=mean) if rounding > 0.0 else 0.0
    uneven = kept
    if any(repeat > max(limit, usual) for repeat, limit in repeats):
        finest[:], coarsest[:] = np.inf, 0.0
        for start, stop, step, repeat in parts:
            finest[start:stop] = np.minimum(finest[start:stop], step)
            coarsest[start:stop] = np.maximum(coarsest[start:stop], repeat)
        limit = coarsest.max()
        # What lies between two parts. A single step, which can be tiny, leaves its looks with the parts.
        uneven = kept & (coarsest == 0.0)
        ends = np.flatnonzero(np.diff(np.r_[False, uneven, False]))
        for start, stop in zip(ends[::2], ends[1::2]):
            if stop - start > 1:
                finest[start:stop] = np.mean(steps[start:stop])
                coarsest[start:stop] = np.minimum(finest[start:stop], limit)
    if len(steps) > 2 * _STEPS_OF_AN_UNEVEN_PART:
        window = sliding_window_view(np.where(uneven, known, np.nan), _STEPS_OF_AN_UNEVEN_PART)
        average = window.mean(axis=1)
        # With more spread, the part repeats a target only weakly.
        coarser = (average > (1.0 + 2.0 * EQUAL_STEPS) * mean) & (window.std(axis=1) <= average / 4.0)
        for start in np.flatnonzero(coarser):
            part = np.s_[start:start + _STEPS_OF_AN_UNEVEN_PART]
            coarsest[part] = np.maximum(coarsest[part], average[start])
    finest[~kept], coarsest[~kept] = np.inf, 0.0
    finest = np.minimum(np.r_[np.inf, finest], np.r_[finest, np.inf])
    coarsest = np.maximum(np.r_[0.0, coarsest], np.r_[coarsest, 0.0])
    alone = coarsest == 0.0  # a single sample between two gaps
    finest[alone] = coarsest[alone] = mean
    return finest, coarsest


# So many parts whose looks all lack different samples are told apart.
_MOST_UNEVEN_PARTS = 20


def _patterns(measured):
    """The parts of a joined sweep: the samples that each holds, and which rows of ``measured`` belong to it.

    Three rows alike that hold 1% of the samples come from a sweep of their own.
    Where samples are missing here and there, so do rows that lack hardly more
    of what they hold together than the fullest of them. Every row belongs to
    the part that it resembles most.
    """
    _rows, first, which, count = np.unique(np.packbits(measured, axis=1), axis=0,
                                           return_index=True, return_inverse=True, return_counts=True)
    rows = measured[first].astype(np.float32)
    held = rows.sum(axis=1)
    known, total = held > 1, (count * held).sum()

    def alike(part):
        """The share of all the samples of a row and ``part`` that both hold."""
        both = rows @ part
        return both / np.maximum(held + part.sum() - both, 1.0)

    def enough(chosen):
        return count[chosen].sum() >= 3 and (count * held)[chosen].sum() >= 0.01 * total

    def least(shares, near, samples):
        """The least share among the rows ``near`` if their samples are missing at random."""
        usual = min(np.sort(np.repeat(shares[near], count[near]))[-3], 1.0 - 1.0 / samples)
        return usual - 6.0 * np.sqrt(usual * (1.0 - usual) / samples)

    def common(chosen):
        return (count[chosen] @ rows[chosen] >= 0.25 * count[chosen].sum()).astype(np.float32)

    shares = [alike(rows[number]) for number in np.flatnonzero(known) if enough([number])]
    left = known & (np.max(shares, axis=0, initial=0.0) < 1.0)
    for _part in range(_MOST_UNEVEN_PARTS):
        if not left.any():
            break
        fullest = max(np.flatnonzero(left), key=lambda row: (count[row], held[row]))
        near = left & (alike(rows[fullest]) >= 0.6)
        if enough(near):
            near &= alike(rows[fullest]) >= least(alike(rows[fullest]), near, held[fullest])
        if not enough(near):
            left &= ~near
            continue
        part = common(near)
        shares.append(alike(part))
        left &= shares[-1] < least(shares[-1], near, part.sum())
    few = [None]
    while shares and few:
        nearest = np.where(known & (np.max(shares, axis=0) >= 0.6), np.argmax(shares, axis=0), -1)
        few = [number for number in range(len(shares)) if not enough(nearest == number)]
        if few:  # Its rows resemble another part, too.
            del shares[min(few, key=lambda number: count[nearest == number].sum())]
    for number in range(len(shares)):
        yield common(nearest == number) > 0.0, (nearest == number)[which.ravel()]


def look_steps(azimuth_degrees, frequency_hz, measured=None) -> tuple[np.ndarray, np.ndarray]:
    """``(finest, coarsest)`` azimuth and frequency step of every look, as arrays of shape (2, looks).

    ``measured`` tells which samples exist, by azimuth and increasing frequency.
    Without it, all do. A step then counts only between samples that one look
    has, or that the looks have at one frequency.
    """
    azimuth, which = np.unique(np.asarray(azimuth_degrees, dtype=float), return_inverse=True)
    frequency = np.asarray(frequency_hz, dtype=float)
    finest, coarsest = np.zeros((2, 2, len(azimuth)))
    if measured is None or np.all(measured):
        finest[0], coarsest[0] = _local_steps(azimuth)
        steps = _local_steps(np.unique(frequency))
        finest[1], coarsest[1] = steps[0].min(), steps[1].max()
        return finest[:, which], coarsest[:, which]
    found = np.zeros((len(azimuth), len(frequency)), bool)
    for row, samples in zip(which, measured):
        found[row] |= samples
    looks, columns = found.any(axis=1), found.any(axis=0)
    finest[0, looks], coarsest[0, looks] = _local_steps(azimuth[looks])
    steps = _local_steps(frequency[columns])
    finest[1], coarsest[1] = steps[0].min(), steps[1].max()
    if found[np.ix_(looks, columns)].all():
        finest[0, ~looks], coarsest[0, ~looks] = finest[0, looks].min(), coarsest[0, looks].max()
        return finest[:, which], coarsest[:, which]
    own = np.full((2, 2, len(azimuth)), np.nan)
    for present, alike in _patterns(found):
        steps = _local_steps(frequency[present])
        own[0, 1, alike], own[1, 1, alike] = steps[0].min(), steps[1].max()
    for present, _alike in _patterns(found.T):
        steps = _local_steps(azimuth[present])
        own[0, 0, present] = np.fmin(own[0, 0, present], steps[0])
        own[1, 0, present] = np.fmax(own[1, 0, present], steps[1])
    for steps, others in zip((finest, coarsest), own):
        # A few missing samples do not make a sweep coarser.
        differ = np.abs(others - steps) > 2.0 * EQUAL_STEPS * steps
        steps[differ] = others[differ]
    finest[0, ~looks], coarsest[0, ~looks] = finest[0, looks].min(), coarsest[0, looks].max()
    return finest[:, which], coarsest[:, which]


def steps_without_gaps(positions, full_circle=False) -> np.ndarray:
    """The steps between increasing ``positions``, where a gap counts as the smaller step beside it.

    So does a single larger step: larger weights around a missing sample would
    add to what it leaves far from the center of the image. In a ``full_circle``
    (degrees) the last step leads back to the first look.
    """
    steps = np.diff(positions)
    if full_circle:
        steps = np.tile(np.r_[steps, 360.0 - np.ptp(positions)], 3)
    steps = np.where(missing_steps(steps, np.abs(positions).max()), np.nan, steps)
    near = sliding_window_view(np.r_[np.full(3, np.nan), steps, np.full(3, np.nan)], 7)
    steps = np.fmin(steps, np.fmax.reduce(near[:, [0, 1, 2, 4, 5, 6]], axis=1))
    gaps, known = np.flatnonzero(np.isnan(steps)), np.flatnonzero(np.isfinite(steps))
    after = np.searchsorted(known, gaps)
    steps[gaps] = np.minimum(steps[known[np.maximum(after - 1, 0)]], steps[known[np.minimum(after, len(known) - 1)]])
    return steps[len(positions):2 * len(positions)] if full_circle else steps


def _sample_spacing(positions, full_circle) -> np.ndarray:
    """The part of a sweep that each of the increasing ``positions`` stands for: half the way to both neighbors."""
    steps = steps_without_gaps(positions, full_circle)
    return (np.r_[steps[-1 if full_circle else 0], steps] + np.r_[steps, steps[-1:]])[:len(positions)] / 2.0


def _spacing_table(positions, measured, full_circle=False) -> tuple[np.ndarray, np.ndarray]:
    """``(table, which)``: every row of ``measured`` has the weights ``table[which]`` along ``positions``."""
    table, which = [np.ones(len(positions))], np.zeros(len(measured), int)
    unit = float(_sample_spacing(positions[measured.any(axis=0)], full_circle).mean())
    # The positions can have been stored with 32 bits.
    allowed = 1e-3 + 1e-6 * np.abs(positions).max() / unit

    def add(present, alike):
        weights = np.ones(len(positions))
        weights[present] = _sample_spacing(positions[present], full_circle) / unit
        if np.abs(weights - 1.0).max() > allowed:
            which[alike] = len(table)
            table.append(weights)
    others = measured.any(axis=1)
    for present, alike in _patterns(measured):
        add(present, alike)
        others &= ~alike
    present = measured[others].any(axis=0)
    # Samples missing here and there do not matter. Rows that hold little of what they
    # have together come from several sweeps, which cannot be told apart.
    if np.count_nonzero(present) > 1 and measured[others][:, present].mean() >= 2.0 / 3.0:
        add(present, others)
    return np.array(table), which


def spacing_weights(azimuth_degrees, frequency_hz, measured=None, full_circle=False):
    """Weights that give each part of the samples its share whatever its steps are, as a function of the looks.

    A sample weighs as much as it stands for in the sweep of its look and among
    the looks at its frequency. ``measured`` tells which samples exist, by
    increasing azimuth and frequency; without it, all do. The weights of an even
    sweep are exactly 1, also if samples are missing.
    """
    azimuth, frequency = np.asarray(azimuth_degrees, dtype=float), np.asarray(frequency_hz, dtype=float)
    if measured is None:
        measured = np.ones((len(azimuth), len(frequency)), bool)
    along, look = _spacing_table(frequency, measured)
    across, column = _spacing_table(azimuth, measured.T, full_circle)
    return lambda rows: along[look[rows]] * across[:, rows][column].T


def _distances(steps, frequency_hz, elevation_deg):
    """Distances (m) across and along the line of sight that these azimuth and frequency steps support."""
    if np.isnan(steps).any():  # one position has no step
        raise ValueError("Samples with phase are needed at two or more azimuths and two or more frequencies")
    scale = C0 / (4.0 * abs(float(np.cos(np.deg2rad(elevation_deg)))))
    return scale / (float(np.max(frequency_hz)) * np.deg2rad(steps[0])), scale / steps[1]


def sampling_limits(azimuth_degrees, frequency_hz, elevation_deg=0.0, measured=None) -> tuple[float, float]:
    """Distances (m) across and along the line of sight that every look supports.

    A point farther out aliases at least at the highest frequencies: it reads
    too low at its own place and appears again on the other side. Resampling
    onto a finer grid does not change that, so the acquired steps count here,
    and the coarsest ones if they differ. Missing sectors and bands do not.
    """
    _finest, coarsest = look_steps(azimuth_degrees, frequency_hz, measured)
    across, along = _distances(coarsest.max(axis=1), frequency_hz, elevation_deg)
    return float(across), float(along)


def look_limits(azimuth_degrees, frequency_hz, elevation_deg=0.0, measured=None):
    """``(supported, repeat)``: distances (m) across and along the line of sight, for every look.

    Within the first ones a look tells all places apart. Twice the second ones
    is the distance after which its samples repeat and can hold nothing new.
    """
    finest, coarsest = look_steps(azimuth_degrees, frequency_hz, measured)
    return (np.array(_distances(coarsest, frequency_hz, elevation_deg)),
            np.array(_distances(finest, frequency_hz, elevation_deg)))


def supported_outline(limits, looks_degrees) -> np.ndarray:
    """Corners (x, y), in any order, of the area around the origin that every look supports.

    ``limits`` are the distances across and along the line of sight that hold for
    each look, or for all, and ``looks_degrees`` their angles from the range axis.
    """
    looks = np.deg2rad(looks_degrees)
    across, along = np.broadcast_to(np.reshape(limits, (2, -1)), (2, len(looks)))
    sin, cos = np.sin(looks), np.cos(looks)
    # Each limit is a line where side . (x, y) = 1. The lines that bound the area
    # are the corners of the hull around all sides, and the other way around.
    sides = np.concatenate((np.column_stack((cos, -sin)) / across[:, None], np.column_stack((sin, cos)) / along[:, None]))
    edges = ConvexHull(np.concatenate((sides, -sides))).equations
    return -edges[:, :2] / edges[:, 2:]


def image_outline(azimuth_degrees, frequency_hz, elevation_deg=0.0, measured=None, center=None) -> np.ndarray:
    """Corners (m) of the area that the samples support in an image whose range axis lies at the azimuth ``center``."""
    azimuth = np.asarray(azimuth_degrees, dtype=float)
    limits, _repeat = look_limits(azimuth, frequency_hz, elevation_deg, measured)
    return supported_outline(limits, azimuth - (np.unique(azimuth).mean() if center is None else center))


def supported_half_extents(azimuth_degrees, frequency_hz, elevation_deg=0.0, measured=None,
                           center=None) -> tuple[float, float]:
    """Largest cross-range and range (m) of the area that the samples support."""
    outline = image_outline(azimuth_degrees, frequency_hz, elevation_deg, measured, center)
    return tuple(float(value) for value in np.abs(outline).max(axis=0))


def is_supported(x, y, outline) -> np.ndarray:
    """Which places of the grid ``x`` by ``y`` lie inside the outline."""
    corners = np.asarray(outline, dtype=float) * (1.0 + 1e-9)
    corners = corners[np.argsort(np.arctan2(corners[:, 1], corners[:, 0]))]  # counterclockwise
    corners = np.roll(corners, -np.argmax(corners[:, 0]), axis=0)
    upper = corners[np.argmin(corners[:, 0])::-1]

    def highest(x):
        return np.interp(x, upper[:, 0], upper[:, 1], left=-np.inf, right=-np.inf)[:, None]
    # The lower edge is the upper one turned by half a turn.
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    return (y <= highest(x)) & (-y <= highest(-x))


def supported_share(x, y, azimuth_degrees, frequency_hz, elevation_deg=0.0, measured=None) -> np.ndarray:
    """Part of the samples whose steps support each place of the grid ``x`` by ``y``.

    It is 1 inside the outline. Farther out, the lower frequencies still support
    a place that the highest one doubles, and some looks one that others don't.
    If parts of the sweep have different steps, the part with the least share counts.
    """
    azimuth = np.asarray(azimuth_degrees, dtype=float)
    _finest, coarsest = look_steps(azimuth, frequency_hz, measured)
    # Steps within about a fifth of each other are one kind.
    kinds, which = np.unique(np.round(4.0 * np.log2(coarsest / coarsest.max(axis=1)[:, None])), axis=1,
                             return_inverse=True)
    share = None
    for kind in range(kinds.shape[1]):
        looks = which.ravel() == kind
        limits = _distances(coarsest[:, looks].max(axis=1), frequency_hz, elevation_deg)
        part = _share_of_looks(x, y, azimuth[looks], frequency_hz, limits)
        share = part if share is None else np.minimum(share, part)
    return share


def _share_of_looks(x, y, azimuth_degrees, frequency_hz, limits):
    looks = np.deg2rad(azimuth_degrees)
    looks = looks[np.linspace(0, len(looks) - 1, min(len(looks), 41)).astype(int)]
    low, high = float(np.min(frequency_hz)), float(np.max(frequency_hz))
    x, y = np.asarray(x, np.float32)[:, None], np.asarray(y, np.float32)[None, :]
    share = np.zeros((x.size, y.size), np.float32)
    for sin, cos in zip(np.sin(looks).astype(np.float32), np.cos(looks).astype(np.float32)):
        across = np.maximum(np.abs(x * cos - y * sin), np.float32(1e-6 * limits[0]))
        band = np.clip((np.float32(high * limits[0]) / across - np.float32(low)) / np.float32(high - low), 0.0, 1.0)
        share += band * (np.abs(x * sin + y * cos) <= limits[1])
    return share / len(looks)


def supported_area(outline, unit_scale=1.0) -> dict:
    """What an image has to know about its supported area, in its own unit of length."""
    outline = np.asarray(outline) * unit_scale
    return {"supported_half_extent": np.abs(outline).max(axis=0).tolist(), "supported_area": outline}


def gap_summary(values) -> tuple[int, float, float]:
    """Number of missing stretches, the largest one, and their part of the whole axis."""
    values = np.unique(np.asarray(values, dtype=float))
    steps = np.diff(values)
    nominal, _relative_spread = spacing_summary(steps)
    gaps = steps[missing_steps(steps, np.abs(values).max(initial=0.0))]
    return len(gaps), float(gaps.max(initial=0.0)), float(np.sum(gaps - nominal) / max(np.sum(steps), 1e-300))
