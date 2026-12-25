"""UPD-084: the four merge policies of Join / Merge against the definition of a direction, on two to four files with sweeps drawn by lot.

    merge_policies.py CHECKOUT [ROUNDS [SEED]]

Every file has samples of its own, some of them missing, so that the result shows which files a sample came from. Expected, for each direction, frequency
and channel: every file that has the direction gives one look (the first that it stores; if that one is missing, the second end of its closed sweep), and the
policy takes the first, the last, the mean of the power or the mean of the field, in the order of the files. In a result that goes once around with both ends,
each end takes the same files; a file that has both ends at these numbers gives each its own look, and one numbered a turn apart one of its two looks at this direction. Each direction is stored once. With a file that is longer than one turn, azimuths
count as they are numbered, as before. Also checked: whether what is said about turned azimuths is true, and that no input changes.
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
F, E, CHANNELS = np.array([9., 10., 11.]), np.array([0., 5.]), ['HH', 'VV']
POLICIES = ['priority-first', 'priority-last', 'power-mean', 'coherent-mean']


def bad(text):
    global wrong
    wrong += 1
    if wrong < 12:
        print('WRONG', text, flush=True)


def sweep(step):
    n = round(360 / step)
    start = step * int(rng.integers(-n, n + 1))
    kind = str(rng.choice(['turn', 'closed', 'sector', 'hole', 'longer'], p=[.3, .3, .27, .1, .03]))
    length = dict(turn=n, closed=n + 1, longer=n + int(rng.integers(2, n))).get(kind) or int(rng.integers(1, n))
    az = start + step * np.arange(length)
    if kind == 'hole':
        az = start + step * np.arange(n)
        first, width = int(rng.integers(1, n // 2)), int(rng.integers(1, max(2, n // 3)))
        az = np.delete(az, np.arange(first, first + width))
    return az.astype(float), kind


def grid(az, samples, unit, storage):
    angles, units = np.deg2rad(az) if unit == 'rad' else az, dict(azimuth=unit, elevation='deg', frequency='GHz')
    if storage == 'power':
        return RcsGrid(angles, E, F, CHANNELS, rcs_power=np.abs(samples) ** 2, units=units)
    if storage == 'power and phase':
        return RcsGrid(angles, E, F, CHANNELS, rcs_power=np.abs(samples) ** 2, rcs_phase=np.angle(samples), units=units)
    if storage == 'solver field':
        return RcsGrid(angles, E, F, CHANNELS, rcs=samples / np.sqrt(4 * np.pi), rcs_storage_domain='raw_field', units=units)
    return RcsGrid(angles, E, F, CHANNELS, rcs=samples, units=units)


def one_look(rows):
    """The looks of one file at one direction, in the order it stores them: the first, and the next only where it is missing."""
    look = np.array(rows[0])
    for other in rows[1:]:
        look = np.where(np.isnan(look.real), other, look)
    return look


def merged(looks, policy):
    looks = np.array(looks)
    there = ~np.isnan(looks.real)
    count = there.sum(0)
    if policy == 'priority-first':
        chosen = np.take_along_axis(looks, there.argmax(0)[None], 0)[0]
    elif policy == 'priority-last':
        chosen = np.take_along_axis(looks, (len(looks) - 1 - there[::-1].argmax(0))[None], 0)[0]
    elif policy == 'power-mean':
        chosen = np.where(count == 1, np.nansum(looks, 0), np.sqrt(np.nansum(np.abs(looks) ** 2, 0) / np.maximum(count, 1)) + 0j)
    else:
        chosen = np.nansum(looks, 0) / np.maximum(count, 1)
    return np.where(count > 0, chosen, np.nan + 0j), count


turn = lambda a: np.mod(np.round(a, 6), 360)
degrees = lambda result, unit: np.rad2deg(result.azimuths) if unit == 'rad' else np.asarray(result.azimuths)

for number in range(rounds):
    step = float(rng.choice([15., 30., 45., 60., 7.5]))
    files = [sweep(step) for _ in range(int(rng.choice([2, 2, 3, 4])))]
    unit = str(rng.choice(['deg', 'deg', 'rad']))
    storage = [str(s) for s in rng.choice(['complex', 'solver field', 'power and phase', 'power'], size=len(files), p=[.3, .3, .3, .1])]
    policy = POLICIES[number % 4]
    if policy == 'coherent-mean':
        storage = ['complex' if s == 'power' else s for s in storage]
    samples = []
    for az, _kind in files:
        each = np.exp(rng.normal(0, .6, (len(az), 2, 3, 2)) + 2j * np.pi * rng.random((len(az), 2, 3, 2)))
        if rng.random() < .5:
            each[rng.random(each.shape) < .15] = np.nan
        samples.append(each)
    if any(np.isnan(each.real).all() for each in samples):
        continue
    grids = [grid(az, each, unit, s) for (az, _kind), each, s in zip(files, samples, storage)]
    before = [np.array(g.rcs_power) for g in grids]
    block = int(rng.integers(1, 40)) if rng.random() < .3 else None      # small blocks take other paths through the same work
    from GRIM_Backend.datasets import combine
    usual = combine._JOIN_MERGE_BLOCK_CELLS
    if block:
        combine._JOIN_MERGE_BLOCK_CELLS = block
    what = f'{policy}, {unit}, {"/".join(storage)}, blocks {block}: ' + ' and '.join(f'{kind} {az[0]:g} to {az[-1]:g} ({len(az)})' for az, kind in files) + f', step {step:g}'
    try:
        result, report = RcsGrid.stitch_many(*grids, policy=policy, return_report=True)
    except ValueError as error:
        bad(f'{what}: refused: {error}'); continue
    finally:
        combine._JOIN_MERGE_BLOCK_CELLS = usual
    if any(not np.array_equal(a, np.asarray(g.rcs_power), equal_nan=True) for a, g in zip(before, grids)):
        bad(f'{what}: an input changed')
    got = degrees(result, unit)
    longer = any(np.ptp(az) > 360 + 1e-6 for az, _kind in files)
    everything = np.unique(np.round(np.concatenate([az for az, _kind in files]), 6))
    round_ = not longer and len(got) > 1 and abs(np.ptp(got) - 360) < 1e-4
    seen_key = f'{policy}: ' + ('a file is longer than one turn' if longer else 'closed' if round_ else 'open'); seen[seen_key] = seen.get(seen_key, 0) + 1
    if longer:
        if len(got) != len(everything) or np.abs(got - everything).max() > 1e-4:
            bad(f'{what}: azimuths {got}, not {everything}'); continue
    else:
        directions = sorted(set(turn(everything)))
        if sorted(set(turn(got))) != directions or len(got) != len(directions) + round_:
            bad(f'{what}: azimuths {got} for {len(directions)} directions'); continue
        if round_ and not any(abs(np.ptp(az) - 360) < 1e-6 for az, _kind in files) and np.ptp(everything) < 360 - 1e-6:
            bad(f'{what}: closed, though nothing goes around')
    wanted, counts = np.empty((len(got), 2, 3, 2), complex), np.empty((len(got), 2, 3, 2), int)
    f, c, e = np.isin(F, np.round(result.frequencies, 9)), np.isin(CHANNELS, result.polarizations), np.isin(E, np.round(result.elevations, 9))
    order = [list(result.polarizations).index(name) for name in np.array(CHANNELS)[c]]
    for i, x in enumerate(got):
        looks = []                                                      # of every file that has the direction: the looks that would be right
        for (az, _kind), each in zip(files, samples):
            rows = np.flatnonzero(np.abs(az - x) < 1e-4) if longer else np.flatnonzero(np.abs(np.mod(az - x + 180, 360) - 180) < 1e-4)
            if not len(rows):
                continue
            if round_ and i in (0, len(got) - 1) and len(rows) == 2:
                looks.append([each[rows[0 if i == 0 else 1]]] if np.abs(az[rows] - got[[0, -1]]).max() < 1e-4 else [each[rows[0]], each[rows[1]], one_look(each[rows])])
            else:
                looks.append([one_look(each[rows])])
        ways = [merged(list(some), policy) for some in itertools.product(*looks)] if looks else [(np.nan, 0)]
        if len(ways) > 1:                                               # two closed sweeps numbered a turn apart: which end a look stands at is free
            power = np.asarray(result.rcs_power)[i][..., order]
            ways.sort(key=lambda way: np.nansum(np.abs(np.nan_to_num(power, nan=-9.) - np.nan_to_num(np.abs(way[0][e][:, f][..., c]) ** 2, nan=-9.))))
        wanted[i], counts[i] = ways[0]
    wanted, counts = wanted[:, e][:, :, f][..., c], counts[:, e][:, :, f][..., c]
    power, missing = np.asarray(result.rcs_power), np.isnan(wanted.real)
    power = power[..., order]
    if not np.array_equal(np.isnan(power), missing) or np.nanmax(np.abs(power - np.abs(wanted) ** 2) / np.nanmax(np.abs(wanted)) ** 2, initial=0) > 2e-5:
        bad(f'{what}: other levels at {[f"{x:g}" for x in got[np.flatnonzero((np.isnan(power) != missing).any((1, 2, 3)) | (np.abs(np.nan_to_num(power) - np.nan_to_num(np.abs(wanted)) ** 2) > 1e-4).any((1, 2, 3)))][:6]]}'); continue
    if 'power' not in storage:
        field = np.asarray(result.rcs)[..., order]
        single = counts == 1 if policy == 'power-mean' else ~missing     # a mean of the power has no phase where files were averaged
        if single.any() and np.nanmax(np.abs(field - wanted)[single]) > 1e-4 * np.nanmax(np.abs(wanted)):
            bad(f'{what}: other phases')
        if policy == 'power-mean' and np.isfinite(np.asarray(result.rcs_phase)[..., order][counts > 1]).any():
            bad(f'{what}: a phase where the power of several files was averaged')
    turned = not longer and any(not np.any(np.abs(got - x) < 1e-4) for az, _kind in files for x in az)
    if turned != any('full turn' in note for note in operation_notes(result)):
        bad(f'{what}: turned {turned}, said {operation_notes(result)}')

print(', '.join(f'{k}: {v}' for k, v in sorted(seen.items())))
print(f'{rounds} rounds, ' + ('ALL RIGHT' if not wrong else f'{wrong} WRONG'))
sys.exit(bool(wrong))
