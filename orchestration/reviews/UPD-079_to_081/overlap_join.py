"""UPD-079 and UPD-080: Overlap and Join against the definition of a direction, on two or three files with axes drawn by lot.

    overlap_join.py CHECKOUT [ROUNDS [SEED]]

Every sample is a function of its direction, so that the right answer is known however the files number the direction; some files get samples
that are missing, or that differ from those of the others ("other looks").
Overlap: every result has exactly the directions that all files have, each once (the ends of a closed sweep only if every file is closed), in one
piece where that is possible, whatever the order of the files.
Join: the result has every direction of every file, each once, if the samples agree; if any sample in a direction that two files number a turn apart
differs, nothing is lost: every stored azimuth is there with its own sample. Two files with other samples at the same number are refused, as before.
"""
import itertools
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.operations import operation_notes

warnings.simplefilter('ignore')
rounds, seed = (int(x) for x in (sys.argv[2:4] + ['1500', '1'][len(sys.argv) - 2:]))
rng, wrong, seen = np.random.default_rng(seed), 0, {}
F = np.array([9., 10., 11.])
CHANNELS = ['HH', 'VV']


def bad(text):
    global wrong
    wrong += 1
    if wrong < 12:
        print('WRONG', text, flush=True)


def field(azimuth):
    a = np.deg2rad(azimuth)[:, None, None, None]
    f = F[None, None, :, None]
    c = np.arange(2)[None, None, None, :]
    return (2 + np.cos(a) + .5 * np.sin(2 * a)) * (1 + .1 * (f - 9)) * (1 + c) * np.exp(1j * (.4 * np.sin(a) + .3 * c + .1 * f))


def sweep(step):
    """A sweep of whole steps: where it starts, how it is numbered and how long it is; perhaps closed, with a hole, or longer than a turn."""
    n = round(360 / step)
    start = step * int(rng.integers(-n, n + 1))
    kind = str(rng.choice(['turn', 'closed', 'sector', 'hole', 'longer'], p=[.35, .2, .3, .1, .05]))
    length = dict(turn=n, closed=n + 1, longer=n + int(rng.integers(2, n))).get(kind) or int(rng.integers(2, n))
    az = start + step * np.arange(length)
    if kind == 'hole':
        az = start + step * np.arange(n)
        first, width = int(rng.integers(1, n // 2)), int(rng.integers(1, max(2, n // 3)))
        az = np.delete(az, np.arange(first, first + width))
    return az.astype(float), kind


def grid(az, samples, unit, storage):
    angles, units = np.deg2rad(az) if unit == 'rad' else az, dict(azimuth=unit, elevation='deg', frequency='GHz')
    if storage == 'power':
        return RcsGrid(angles, [0.], F, CHANNELS, rcs_power=np.abs(samples) ** 2, units=units)
    if storage == 'power and phase':
        return RcsGrid(angles, [0.], F, CHANNELS, rcs_power=np.abs(samples) ** 2, rcs_phase=np.angle(samples), units=units)
    if storage == 'solver field':
        return RcsGrid(angles, [0.], F, CHANNELS, rcs=samples / np.sqrt(4 * np.pi), rcs_storage_domain='raw_field', units=units)
    return RcsGrid(angles, [0.], F, CHANNELS, rcs=samples, units=units)


def close(got, wanted, storage):
    """Both have the same samples missing, and the others agree; a frequency or channel without any sample may be left out."""
    f, c = np.isin(F, np.round(got.frequencies, 9)), np.isin(CHANNELS, got.polarizations)
    if not (np.isnan(wanted[:, :, ~f].real).all() and np.isnan(wanted[..., ~c].real).all()):
        return False
    wanted = wanted[:, :, f][..., c]
    missing = np.isnan(wanted.real)
    own = np.asarray(got.rcs_power) if storage == 'power' else np.asarray(got.rcs)
    wanted = np.abs(wanted) ** 2 if storage == 'power' else wanted
    return own.shape == wanted.shape and np.array_equal(np.isnan(own.real), missing) and (missing.all() or np.nanmax(np.abs(own - wanted)) <= 2e-5 * np.nanmax(np.abs(wanted)))


def lost(what, got, result):
    """Every sample of every file is in the result, at an azimuth of its direction."""
    own = np.asarray(result.rcs_power if storage == 'power' else result.rcs)
    for index, ((az, _kind), each) in enumerate(zip(files, samples)):
        each = np.abs(each) ** 2 if storage == 'power' else each
        for x, look in zip(az, each):
            places = np.flatnonzero(np.abs(np.mod(got - x + 180, 360) - 180) < 1e-4)
            same = np.abs(own[places] - look) <= 2e-5 * np.nanmax(np.abs(each))
            if not (np.isnan(look.real) | same.any(axis=0) if len(places) else np.zeros(1, bool)).all():
                bad(f'Join {what}: the look at {x:g} of file {index + 1} is lost')
                return


turn = lambda a: np.mod(np.round(a, 6), 360)
closed = lambda az: abs(np.ptp(az) - 360) < 1e-6
long = lambda az: np.ptp(az) > 360 + 1e-6
degrees = lambda result, unit: np.rad2deg(result.azimuths) if unit == 'rad' else np.asarray(result.azimuths)

for number in range(rounds):
    step = float(rng.choice([15., 20., 30., 45., 7.5]))
    files = [sweep(step) for _ in range(int(rng.choice([2, 2, 3])))]
    unit = str(rng.choice(['deg', 'deg', 'rad']))
    storage = str(rng.choice(['complex', 'solver field', 'power and phase', 'power']))
    samples = [field(az) for az, _kind in files]
    looks = 'the same'
    if rng.random() < .3:                                               # some samples are missing
        looks = 'some missing'
        for each in samples:
            each[rng.random(each.shape) < .1] = np.nan
        for (az, _kind), each in zip(files, samples):                   # the two ends of a closed sweep are one look here
            if closed(az):
                each[-1] = np.where(np.isnan(each[0].real), np.nan, field(az[-1:])[0])
    elif rng.random() < .4:                                             # one look of one file is another
        looks = 'one other'
        which = int(rng.integers(len(files))); row = int(rng.integers(len(samples[which])))
        samples[which][row] *= 1 + .1 * rng.uniform(.01, 1)
        other = which, row
    grids = [grid(az, each, unit, storage) for (az, _kind), each in zip(files, samples)]
    what = f'{unit}, {storage}, samples {looks}: ' + ' and '.join(f'{kind} {az[0]:g} to {az[-1]:g} ({len(az)})' for az, kind in files) + f', step {step:g}'
    orders = list(itertools.permutations(range(len(files))))
    order = orders[int(rng.integers(len(orders)))]

    # ---- Overlap
    if looks != 'one other':
        plain = [az for az in files[0][0] if all(np.any(np.abs(az - other) < 1e-5) for other, _kind in files[1:])]
        if any(long(az) for az, _kind in files):
            expected = np.array(plain)
            directions = None
        else:
            directions = sorted(set.intersection(*(set(turn(az)) for az, _kind in files)))
        try:
            results, said = RcsGrid.overlap_many(*[grids[k] for k in order]), None
        except ValueError as error:
            results, said = None, str(error)
        key = 'Overlap: ' + ('refused' if said else 'a result'); seen[key] = seen.get(key, 0) + 1
        if directions is None and results is not None and looks == 'the same':
            got = degrees(results[0], unit)
            if len(got) != len(expected) or np.abs(got - expected).max() > 1e-4:
                bad(f'Overlap {what}: azimuths {got}, not {expected}')
        if directions is not None and looks == 'the same':
            if not directions:
                if not said:
                    bad(f'Overlap {what}: a result without a common direction')
            elif said:
                bad(f'Overlap {what}: refused: {said}')
            else:
                got = degrees(results[0], unit)
                both_ends = all(closed(az) for az, _kind in files)
                if sorted(set(turn(got))) != directions:
                    bad(f'Overlap {what}: directions {sorted(set(turn(got)))}, not {directions}')
                elif len(got) != len(directions) + (len(got) > 1 and closed(got)):
                    bad(f'Overlap {what}: {len(got)} azimuths for {len(directions)} directions')
                elif both_ends and len({az[0] for az, _k in files}) == 1 and not closed(got):
                    bad(f'Overlap {what}: the closed sweep is open')
                # In one piece where one of the files has it in one piece.
                shortest = min(np.ptp(np.array([x for x in az if turn(x) in directions])) for az, _kind in files)
                if np.ptp(got) > shortest + 1e-3:
                    bad(f'Overlap {what}: {got[0]:g} to {got[-1]:g}, {np.ptp(got):g} long, though a file has it in {shortest:g}')
                for result in results:
                    if not np.array_equal(result.azimuths, results[0].azimuths):
                        bad(f'Overlap {what}: the results have other azimuths')
                    if not close(result, field(got), storage):
                        bad(f'Overlap {what}: other samples')
                again = RcsGrid.overlap_many(*grids)
                if not np.array_equal(again[0].azimuths, results[0].azimuths):
                    bad(f'Overlap {what}: the order of the files matters')
                turned = any(not np.any(np.abs(az - x) < 1e-4) for x in got for az, _kind in files)
                if turned != any('full turn' in note for note in operation_notes(results[0])):
                    bad(f'Overlap {what}: turned {turned}, said {operation_notes(results[0])}')
        if directions and looks == 'some missing' and results is not None:
            got = degrees(results[0], unit)
            wanted = field(got)
            for (az, _kind), each in zip(files, samples):               # missing in one is missing in all
                rows = [int(np.flatnonzero(turn(az) == x)[0]) for x in turn(got)]
                wanted[np.isnan(each[rows].real)] = np.nan
            if any(not close(result, wanted, storage) for result in results):
                bad(f'Overlap {what}: other samples, or other ones missing')

    # ---- Join
    try:
        result, said = RcsGrid.join_many(*[grids[k] for k in order]), None
    except ValueError as error:
        result, said = None, str(error)
    key = f'Join, samples {looks}: ' + ('refused' if said else 'a result'); seen[key] = seen.get(key, 0) + 1
    everything = np.unique(np.round(np.concatenate([az for az, _kind in files]), 6))
    if looks == 'one other':
        # Another sample at the same number is refused; at a number a turn apart both stay.
        which, row = other
        azimuth = files[which][0][row]
        same_number = any(np.any(np.abs(az - azimuth) < 1e-5) for k, (az, _kind) in enumerate(files) if k != which)
        if same_number:
            if not said:
                bad(f'Join {what}: two samples at {azimuth:g}, not refused')
            continue
        if said:
            bad(f'Join {what}: refused: {said}'); continue
        got = degrees(result, unit)
        lost(what, got, result)
        # Looks that differ in a direction which another file numbers a turn apart: the azimuths stay as they are stored. (The last look of a
        # closed sweep may differ from its first one and have a place of its own all the same.)
        apart = lambda az: np.any(np.abs(np.mod(az - azimuth + 180, 360) - 180) < 1e-4)
        shared = any(apart(az) for k, (az, _kind) in enumerate(files) if k != which)
        kept = len(got) == len(everything) and np.abs(got - everything).max() < 1e-4
        if shared and not any(long(az) or closed(az) for az, _kind in files) and np.ptp(everything) > 360 + 1e-6 and not kept:
            bad(f'Join {what}: other looks, but the azimuths were changed')
        continue
    if said:
        bad(f'Join {what}: refused: {said}'); continue
    got = degrees(result, unit)
    lost(what, got, result)
    truth = field(got)
    known = np.zeros(truth.shape, bool)
    for (az, _kind), each in zip(files, samples):                       # what no file has is missing
        for k, x in enumerate(got):
            rows = np.flatnonzero(turn(az) == turn(x)) if len(got) != len(everything) or np.abs(got - everything).max() > 1e-4 else np.flatnonzero(np.abs(az - x) < 1e-4)
            for r in rows:
                known[k] |= ~np.isnan(each[r].real)
    truth[~known] = np.nan
    ends = len(got) > 1 and closed(got)
    if any(long(az) for az, _kind in files) or np.ptp(everything) <= 360 + 1e-6:
        if len(got) != len(everything) or np.abs(got - everything).max() > 1e-4:
            bad(f'Join {what}: azimuths {got[0]:g} to {got[-1]:g} ({len(got)}), not those stored ({len(everything)})')
        continue
    directions = sorted(set.union(*(set(turn(az)) for az, _kind in files)))
    if sorted(set(turn(got))) != directions:
        bad(f'Join {what}: directions {sorted(set(turn(got)))}, not {directions}')
    elif looks == 'the same' and len(got) != len(directions) + ends:
        bad(f'Join {what}: {len(got)} azimuths for {len(directions)} directions')
    elif looks == 'the same' and ends and not any(closed(az) for az, _kind in files):
        bad(f'Join {what}: closed, though no file is')
    elif looks == 'the same' and not close(result, field(got), storage):
        bad(f'Join {what}: other samples')
    elif looks == 'some missing' and not ends and not close(result, truth, storage):
        bad(f'Join {what}: other samples, or other ones missing')
    if looks == 'the same':
        # In one piece: no numbering of the same directions, turned as a whole, would be shorter.
        angles = np.array(directions)
        if not ends and len(angles) > 1:
            gaps = np.diff(np.r_[angles, angles[0] + 360])
            shortest = 360 - gaps.max()
            if np.ptp(got) > shortest + 1e-3:
                key = 'Join: longer than needed'; seen[key] = seen.get(key, 0) + 1
                if np.ptp(got) > 360:
                    bad(f'Join {what}: {np.ptp(got):g} long')
        if not any('were matched' in note for note in operation_notes(result)):
            bad(f'Join {what}: said {operation_notes(result)}')
print(', '.join(f'{k} {v}' for k, v in sorted(seen.items())))
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.stdout.flush()
sys.exit(bool(wrong))
