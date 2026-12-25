"""UPD-075: operations between datasets whose channels differ, each result against plain arithmetic on {channel: samples}.

    channels.py CHECKOUT [ROUNDS [SEED]]

Two or three datasets with channels drawn by lot, in any order, stored in five ways, with V up or down, with holes. Looked at: the numbers,
the channels and their order, the words about what was left out, the file after saving and loading, extra arrays, and that no input changes.
"""
import hashlib
import sys
import tempfile
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import numpy as np
from GRIM_Backend.datasets.constants import CONIC_VH_BASIS_CONVENTION as UP
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.operations import operation_notes
from GRIM_Backend.datasets.transforms import coherent_divide

rounds, seed = (int(x) for x in (sys.argv[2:4] + ['600', '1'][len(sys.argv) - 2:]))
rng, wrong, seen, work = np.random.default_rng(seed), 0, {}, Path(tempfile.mkdtemp())
DOWN, SETS = ('earth V/H', 'VV/HH/VH', 'radar earth-frame V/H'), (['VV', 'HH', 'VH', 'HV'], ['VV', 'HH', 'VH', 'HV'], ['LL', 'RR', 'LR', 'RL'])
ACTIONS = {'coherent +': RcsGrid.coherent_add, 'coherent + of several': RcsGrid.coherent_add_many, 'coherent -': RcsGrid.coherent_subtract, 'support reference': RcsGrid.support_referenced_difference,
           'coherent /': coherent_divide, 'incoherent +': RcsGrid.incoherent_add, 'incoherent + of several': RcsGrid.incoherent_add_many, 'incoherent -': RcsGrid.incoherent_subtract,
           'difference in dB': RcsGrid.arithmetic_db_subtract}
POWER = ('incoherent +', 'incoherent + of several', 'incoherent -', 'difference in dB')


def made(channels, basis, storage, size, holes):
    """The dataset, and its true field with V down, by channel."""
    shape = (5, 2, 3, len(channels))
    field = size * (rng.normal(size=shape) + 1j * rng.normal(size=shape))
    field += 2 * size * np.exp(1j * rng.uniform(0, 6.28, shape))        # nothing close to zero
    if holes:
        field[rng.random(shape) < .1] = np.nan
    stored = field * np.array([-1. if basis == UP and c in ('VH', 'HV') else 1. for c in channels])
    extra, samples = ({'polarization_basis': basis} if basis else {}), dict(rcs=stored.astype(np.complex64 if storage == 'single' else complex))
    if storage == 'power and phase':
        samples = dict(rcs_power=np.abs(stored) ** 2, rcs_phase=np.angle(stored))
    elif storage == 'raw field':
        samples = dict(rcs=stored / np.sqrt(4 * np.pi), rcs_storage_domain='raw_field')
    elif storage == 'raw beside':
        raw = stored / np.sqrt(4 * np.pi); extra.update(rcs_amp_real=raw.real.copy(), rcs_amp_imag=raw.imag.copy())
    grid = RcsGrid(np.arange(5.), [0., 3.], [9., 10., 11.], channels, **samples, extra=extra, units=dict(azimuth='deg', elevation='deg', frequency='GHz'))
    return grid, dict(zip(channels, np.moveaxis(field, -1, 0)))


def mark(grid):
    return hashlib.sha256(b''.join(np.ascontiguousarray(x).tobytes() for x in (grid.rcs, grid.power)) + repr(sorted(map(str, grid.extra or {}))).encode() + str(grid.history).encode()).hexdigest()


def bad(text):
    global wrong
    wrong += 1
    if wrong < 12:
        print('WRONG', text, flush=True)


for number in range(rounds):
    name = list(ACTIONS)[number % len(ACTIONS)]
    count = int(rng.integers(3, 5)) if name.endswith('several') else 2
    family = SETS[rng.integers(3)]
    lists = [list(rng.permutation(family)[:rng.integers(1, 5)]) for _ in range(count)]
    lists = [[str(c) for c in own] for own in lists]
    bases = [UP if rng.random() < .4 else str(rng.choice(DOWN)) for _ in range(count)]
    storages = [str(rng.choice(['double', 'single', 'power and phase', 'raw field', 'raw beside'])) for _ in range(count)]
    made_ones = [made(own, basis, storage, 8. if k == 0 and name == 'incoherent -' else 1., rng.random() < .3) for k, (own, basis, storage) in enumerate(zip(lists, bases, storages))]
    grids, fields = zip(*made_ones)
    common = [c for c in lists[0] if all(c in own for own in lists)]
    what, before = f'{name}: {" + ".join(",".join(x) for x in lists)}, {bases}, {storages}', [mark(g) for g in grids]
    with warnings.catch_warnings(record=True) as told:
        warnings.simplefilter('always')
        try:
            result = ACTIONS[name](*grids)
        except ValueError as refused:
            if common and not ('smaller' in str(refused) or 'negative' in str(refused)):
                bad(f'{what}: refused with {refused}')
            elif not common and 'no channel in common' not in str(refused):
                bad(f'{what}: said {refused}')
            seen['refused'] = seen.get('refused', 0) + 1
            continue
    if not common:
        bad(f'{what}: a result without a common channel'); continue
    seen[name] = seen.get(name, 0) + 1
    if result.polarizations.tolist() != common or result.shape != (5, 2, 3, len(common)):
        bad(f'{what}: channels {result.polarizations.tolist()}, not {common}'); continue
    # What the result has to be, with V as the first input that declares it (all do here). Power knows no sign.
    turn = np.array([-1. if bases[0] == UP and c in ('VH', 'HV') else 1. for c in common])
    parts = [np.stack([own[c] for c in common], -1) for own in fields]
    with np.errstate(all='ignore'):
        if name in POWER:
            p = [np.abs(x) ** 2 for x in parts]
            truth = p[0] - p[1] if name.endswith('-') else p[0] / p[1] if 'dB' in name else sum(p)
            got = np.asarray(result.power, float)
        else:
            truth = (parts[0] - parts[1] if name in ('coherent -', 'support reference') else sum(parts)) * turn if '/' not in name else parts[0] / parts[1]
            got = np.asarray(result.rcs)
    known = np.isfinite(truth)
    scale = np.abs(sum(np.abs(np.nan_to_num(x)) ** (2 if name in POWER and 'dB' not in name else 1) for x in parts)) if '/' not in name and 'dB' not in name else np.abs(truth)
    if (np.isfinite(got) != known).any():
        bad(f'{what}: holes at other places')
    elif known.any() and (np.abs(got - truth)[known] / scale[known]).max() > 3e-6:
        bad(f'{what}: off by {(np.abs(got - truth)[known] / scale[known]).max():.2g}')
    # What is said.
    missing = [c for c in dict.fromkeys(c for own in lists for c in own) if c not in common]
    notes, words = ' | '.join(operation_notes(result)), ' '.join(str(w.message) for w in told)
    if bool(missing) != ('Left out' in notes) or any(c not in notes.split('Left out', 1)[-1] for c in missing) or bool(missing) != ('left out' in words):
        bad(f'{what}: left out {missing}, said "{notes}", warned "{words}"')
    turned = name not in POWER and {'VH', 'HV'} & set(common) and any(b == UP for b in bases) and any(b != UP for b in bases)
    if bool(turned) != ('was changed' in notes):
        bad(f'{what}: sign {"changed" if turned else "not changed"}, said "{notes}"')
    if [mark(g) for g in grids] != before:
        bad(f'{what}: an input has changed')
    for key, value in (result.extra or {}).items():
        if np.ndim(value) == 4 and np.shape(value) != result.shape:
            bad(f'{what}: {key} has the shape {np.shape(value)}')
    file = work / f'{number % 40}.grim'
    result.save(str(file)); again = RcsGrid.load(str(file))
    field = 'power' if name in POWER else 'rcs'
    if again.polarizations.tolist() != common or not np.allclose(getattr(again, field), getattr(result, field), rtol=1e-6, atol=0, equal_nan=True):
        bad(f'{what}: the file holds something else')
print(', '.join(f'{k} {v}' for k, v in seen.items()))
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.exit(bool(wrong))
