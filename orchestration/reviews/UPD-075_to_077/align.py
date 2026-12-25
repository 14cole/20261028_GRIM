"""UPD-076: Align against the definition of a direction, on axes drawn by lot.

    align.py CHECKOUT [ROUNDS [SEED]]

Every sample is a smooth function of its direction, so that the right answer is known wherever the two files number the direction.
Intersect: exactly the looks of the reference whose direction the file has, with the file's own samples. Interpolate: everything the file can
support, straight lines between neighbors, also across the seam; refused with a reason where it would have to guess.
"""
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
LABELS = ['VV', 'HH', 'VH', 'HV']


def bad(text):
    global wrong
    wrong += 1
    if wrong < 12:
        print('WRONG', text, flush=True)


def value(direction, f, channel):
    a = np.deg2rad(direction)
    return (2 + np.cos(a) + .5 * np.sin(2 * a)) * (1 + .1 * (f - 9)) * (1 + LABELS.index(channel)) * np.exp(1j * (.4 * np.sin(a) + .3 * LABELS.index(channel)))


def sweep(step):
    """A sweep of whole steps: its start, how it is numbered, how long it is; perhaps with a hole, perhaps closed, perhaps longer than a turn."""
    n = round(360 / step)
    start = step * int(rng.integers(-n, n + 1))
    kind = rng.choice(['turn', 'closed', 'sector', 'hole', 'longer'], p=[.35, .2, .3, .1, .05])
    if kind == 'turn':
        az = start + step * np.arange(n)
    elif kind == 'closed':
        az = start + step * np.arange(n + 1)
    elif kind == 'longer':
        az = start + step * np.arange(n + int(rng.integers(2, 6)))
    else:
        az = start + step * np.arange(int(rng.integers(2, n)))
        if kind == 'hole':
            az = start + step * np.arange(n)
            first, width = int(rng.integers(1, n // 2)), int(rng.integers(2, n // 3))
            az = np.delete(az, np.arange(first, first + width))
    return az.astype(float), str(kind)


def grid(az, channels, f, unit):
    values = np.stack([value(az[:, None], f[None, :], c) for c in channels], -1)[:, None]
    return RcsGrid(np.deg2rad(az) if unit == 'rad' else az, [0.], f, channels, rcs=values, units=dict(azimuth=unit, elevation='deg', frequency='GHz'))


for number in range(rounds):
    step = float(rng.choice([5., 10., 15., .5 * 15]))
    (own, own_kind), (ref, ref_kind) = sweep(step), sweep(step)
    mode, unit = str(rng.choice(['intersect', 'interp'])), str(rng.choice(['deg', 'deg', 'rad']))
    if mode == 'interp' and rng.random() < .6:
        ref = ref + step * rng.uniform(.1, .9)
    f = np.array([9., 10., 11.])
    channels = [list(rng.permutation(LABELS)[:rng.integers(1, 5)]) for _ in range(2)]
    channels = [[str(c) for c in x] for x in channels]
    file, reference = grid(own, channels[0], f, unit), grid(ref, channels[1], f, unit)
    common = [c for c in channels[1] if c in channels[0]]
    what = f'{mode} {unit}: file {own_kind} {own[0]:g} to {own[-1]:g} ({len(own)}), reference {ref_kind} {ref[0]:g} to {ref[-1]:g} ({len(ref)}), step {step:g}, {channels}'
    long_file = np.ptp(own) > 360 + 1e-6
    unwrapped = lambda a, b: np.abs(np.mod(a - b + 180, 360) - 180) < 1e-4
    same_number = np.array([np.abs(own - x).min() < 1e-4 for x in ref])
    same_direction = np.array([unwrapped(own, x).any() for x in ref])
    has = same_number if long_file else same_direction
    try:
        result = file.align_to(reference, mode=mode)
        said = None
    except ValueError as error:
        said = str(error)
    key = f'{mode}: ' + ('refused' if said else 'a result')
    seen[key] = seen.get(key, 0) + 1
    if not common:
        if not said:
            bad(f'{what}: a result without a common channel')
        continue
    if mode == 'intersect':
        if not has.any():
            if not said:
                bad(f'{what}: a result without a common look')
            continue
        if said:
            bad(f'{what}: refused: {said}'); continue
        wanted, truth = ref[has], np.stack([value(ref[has][:, None], f[None], c) for c in common], -1)[:, None]
    else:
        # Which looks can be had: inside the numbers of the file, or in its direction between two neighbors, also across the seam.
        gap, reach = own[0] + 360 - own[-1], max(np.diff(own)[0], np.diff(own)[-1])
        inside = (ref >= own[0] - 1e-7) & (ref <= own[-1] + 1e-7)
        turned = own[0] + np.mod(ref - own[0], 360)
        turned = np.where(np.abs(turned - own[0] - 360) < 1e-4, own[0], turned)
        reachable = inside | (turned <= own[-1] + 1e-4) | (gap <= reach + 1e-4) if not long_file else inside
        if not reachable.all():
            if not said:
                bad(f'{what}: a result where {ref[~reachable][:3]} would have to be guessed')
            elif 'extrapolation' not in said:
                bad(f'{what}: refused, but with "{said}"')
            continue
        if said:
            bad(f'{what}: refused: {said}'); continue
        x = np.where(inside, ref, turned)
        rows, axis = (np.r_[own, own[0] + 360], None) if not long_file and gap <= reach + 1e-4 and gap > 1e-4 else (own, None)
        right = np.clip(np.searchsorted(rows, x, side='left'), 1, len(rows) - 1)
        left = right - 1
        w = np.clip((x - rows[left]) / (rows[right] - rows[left]), 0, 1)
        table = np.stack([value(rows[:, None], f[None], c) for c in common], -1)
        wanted, truth = ref, ((1 - w)[:, None, None] * table[left] + w[:, None, None] * table[right])[:, None]
    got_az = np.rad2deg(result.azimuths) if unit == 'rad' else np.asarray(result.azimuths)
    if result.polarizations.tolist() != common:
        bad(f'{what}: channels {result.polarizations.tolist()}'); continue
    if len(got_az) != len(wanted) or np.abs(got_az - wanted).max() > 1e-9:
        bad(f'{what}: azimuths {got_az[:3]}...{got_az[-1]}, {len(got_az)}, not {wanted[:3]}...{wanted[-1]}, {len(wanted)}'); continue
    error = np.abs(result.rcs - truth).max() / np.abs(truth).max()
    if error > 3e-6:
        bad(f'{what}: off by {error:.2g}')
    notes = ' | '.join(operation_notes(result))
    if (len(common) < len(channels[0])) != ('channels' in notes):
        bad(f'{what}: channels kept, said "{notes}"')
    turned_some = (~same_number & same_direction).any() if mode == 'intersect' and not long_file else mode == 'interp' and not long_file and not inside.all()
    if mode == 'intersect' and bool(turned_some) != ('full turn' in notes):
        bad(f'{what}: turned {turned_some}, said "{notes}"')
print(', '.join(f'{k} {v}' for k, v in seen.items()))
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.exit(bool(wrong))
