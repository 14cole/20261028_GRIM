"""Random Datasets operations on files whose channels stand in different orders, against an older version on files ordered by hand.

    random_operations.py OLD NEW [SEED [COUNT]]

Coherent +, - and ÷, Support Ref, Incoherent + and -, Δ dB, Join and Merge on 2 to 5 random files: one to four channels in random order, V up,
down, undeclared or in an unknown frame, five ways to store samples, gaps, sometimes a missing channel. OLD gets the files in the order of the
first one (Join and Merge as they are). Samples, units, record and refusals have to be the same; the inputs must not change. The result of NEW
is compared after nothing but this: ids, times and hashes are left out of the record. About a minute for 700 operations.
"""
import json
import os
import pickle
import re
import subprocess
import sys
import tempfile
import warnings
from collections import Counter

import numpy as np

UP, DOWN, ODD, OTHER = 'grim_conic_spherical_vh_v1', 'earth V/H', '  EARTH   v/h ', 'some lab frame'
ALL = ['VV', 'HH', 'VH', 'HV']
OPERATIONS = ['coherent +', 'coherent + many', 'coherent -', 'coherent ÷', 'support reference', 'incoherent +', 'incoherent + many', 'incoherent -', 'Δ dB', 'join', 'merge']


def make(rng, channels, basis, storage, az, el, fr, gaps, level):
    from GRIM_Backend.datasets.grid import RcsGrid
    shape = len(az), len(el), len(fr), len(channels)
    f = rng.normal(size=shape) + 1j * rng.normal(size=shape)
    if level:
        f = level * (1 + rng.random(shape)) * np.exp(2j * np.pi * rng.random(shape))
    if gaps == 'some':
        f[rng.random(shape) < .1] = np.nan + 1j * np.nan
    if gaps == 'channel':
        f[..., rng.integers(len(channels))] = np.nan + 1j * np.nan
    extra, units = {}, {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz'}
    if basis:
        extra['polarization_basis'] = basis
        if rng.random() < .2:
            units['polarization_basis'] = basis
    if rng.random() < .2:
        extra['phase_reference'] = 'body origin'
    if rng.random() < .2:
        extra['time_convention'] = 'exp(+jwt)'
    raw = f / np.sqrt(4 * np.pi)
    if storage == 'raw I/Q':
        extra.update(rcs_amp_real=raw.real.copy(), rcs_amp_imag=raw.imag.copy())
    samples = {'complex64': dict(rcs=f.astype(np.complex64)), 'complex128': dict(rcs=f), 'raw I/Q': dict(rcs=f),
               'raw field': dict(rcs=raw.astype(np.complex128 if rng.random() < .5 else np.complex64), rcs_storage_domain='raw_field'),
               'power and phase': dict(rcs_power=np.abs(f) ** 2, rcs_phase=np.angle(f))}[storage]
    return RcsGrid(az, el, fr, channels, **samples, extra=extra, units=units, source_path=None, history='made')


def told(g):
    extra = {}
    for key, value in (g.extra or {}).items():
        value = np.asarray(value)
        extra[key] = value if value.ndim >= 4 else str(value.tolist())
    return dict(rcs=np.asarray(g.rcs), power=np.asarray(g.power), phase=np.asarray(g.phase), pol=[str(p) for p in g.polarizations], units={k: str(v) for k, v in (g.units or {}).items()},
                extra=extra, history=str(g.history), dtype=str(np.asarray(g.rcs).dtype), coverage=g.phase_coverage(), quantity=str(g.linear_quantity()),
                az=np.asarray(g.azimuths).tolist(), fr=np.asarray(g.frequencies).tolist())


def worker(seed, count, by_hand, out):
    warnings.filterwarnings('ignore')
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.datasets.transforms import coherent_divide
    actions = {'coherent +': RcsGrid.coherent_add, 'coherent + many': RcsGrid.coherent_add_many, 'coherent -': RcsGrid.coherent_subtract, 'coherent ÷': coherent_divide,
               'support reference': RcsGrid.support_referenced_difference, 'incoherent +': RcsGrid.incoherent_add, 'incoherent + many': RcsGrid.incoherent_add_many,
               'incoherent -': RcsGrid.incoherent_subtract, 'Δ dB': RcsGrid.arithmetic_db_subtract, 'join': RcsGrid.join_many}
    names, rows = lambda g: [str(p) for p in g.polarizations], []
    for number in range(count):
        rng = np.random.default_rng([seed, number])
        operation = str(rng.choice(OPERATIONS))
        n = int(rng.choice([2, 3, 5]))
        az, el, fr = np.arange(int(rng.integers(1, 9))) * 2., np.arange(int(rng.integers(1, 3))) * 5., 9 + .1 * np.arange(int(rng.integers(1, 7)))
        pick, grids = [ALL[i] for i in sorted(rng.choice(4, int(rng.choice([1, 2, 3, 4, 4, 4])), replace=False))], []
        for i in range(n):
            channels = [pick[j] for j in rng.permutation(len(pick))]
            if i and rng.random() < .05 and len(channels) > 1:
                channels = channels[1:]
            basis = [UP, DOWN, ODD, None, OTHER][int(rng.choice(5, p=[.35, .35, .1, .15, .05]))]
            storage = str(rng.choice(['complex64', 'complex128', 'raw field', 'raw I/Q', 'power and phase'], p=[.35, .15, .25, .1, .15]))
            # A difference of powers is only allowed where it is positive.
            grids.append(make(rng, channels, basis, storage, az, el, fr if operation != 'join' else fr + 10 * i, str(rng.choice(['no', 'some', 'channel'], p=[.6, .3, .1])),
                              (.4 if i else 1.) if operation == 'incoherent -' else None))
        policy = str(rng.choice(['priority-first', 'coherent-mean', 'power-mean']))
        order, moved = names(grids[0]), any(names(g) != names(grids[0]) for g in grids)
        if by_hand and operation not in ('join', 'merge'):
            grids = [g if names(g) == order or set(names(g)) != set(order) else g.axis_crop(polarizations=order) for g in grids]
        before = [np.array(g.rcs) for g in grids]
        try:
            used = grids if operation.endswith('many') or operation in ('join', 'merge') else grids[:2]
            result = RcsGrid.stitch_many(*used, policy=policy) if operation == 'merge' else actions[operation](*used)
            one = told(result[0] if isinstance(result, tuple) else result)
        except Exception as error:
            one = dict(error=f'{type(error).__name__}: {error}')
        if any(not np.array_equal(np.array(g.rcs), b, equal_nan=True) for g, b in zip(grids, before)):
            one = dict(error='AN INPUT WAS CHANGED')
        rows.append((operation, number, moved, one))
    with open(out, 'wb') as file:
        pickle.dump(rows, file)


def tidy(text):
    """A record without what differs in every run, and without the inputs' own past, which ordering by hand adds to."""
    def cut(value):
        if isinstance(value, dict):
            return {k: cut(v) for k, v in value.items() if k not in ('rcs_amp_real', 'rcs_amp_imag', 'previous_operation_id', 'previous_operation')}
        return [cut(v) for v in value] if isinstance(value, list) else value
    if text.startswith('{"events"'):
        last = json.loads(text)['events'][-1]
        last.pop('id', None)
        text = json.dumps(cut(last), sort_keys=True)
    return re.sub(r'20\d\d-\d\d-\d\dT[0-9:.+Z-]+', 'TIME', re.sub(r'[0-9a-f]{64}|[0-9a-f]{32}', 'ID', text))


def differences(a, b):
    if 'error' in a or 'error' in b:
        return [] if tidy(a.get('error', '')) == tidy(b.get('error', '')) else [('error', a.get('error', 'a result'), b.get('error', 'a result'))]
    found = [(k, a[k], b[k]) for k in ('pol', 'dtype', 'coverage', 'quantity', 'az', 'fr', 'units') if a[k] != b[k]]
    for k in ('rcs', 'power', 'phase'):
        same = (np.exp(1j * a[k]), np.exp(1j * b[k])) if k == 'phase' else (a[k], b[k])
        if a[k].shape != b[k].shape or not np.allclose(*same, rtol=3e-7, atol=3e-7 if k == 'phase' else 0, equal_nan=True):
            found.append((k, 'samples', 'other samples'))
    if tidy(a['history']) != tidy(b['history']):
        found.append(('record', tidy(a['history'])[-300:], tidy(b['history'])[-300:]))
    for k in sorted(set(a['extra']) | set(b['extra'])):
        u, v = a['extra'].get(k), b['extra'].get(k)
        if isinstance(u, np.ndarray) and isinstance(v, np.ndarray):
            same = u.shape == v.shape and np.allclose(u, v, rtol=3e-7, atol=0, equal_nan=True)
        else:
            same = isinstance(u, str) and isinstance(v, str) and tidy(u) == tidy(v)
        if not same:
            found.append((k, str(u)[:200], str(v)[:200]))
    return found


def main():
    old, new = (os.path.abspath(t) for t in sys.argv[1:3])
    seed, count = [int(v) for v in sys.argv[3:5]] + [1, 700][len(sys.argv[3:5]):]
    with tempfile.TemporaryDirectory() as folder:
        running = []
        for tree, by_hand in ((old, '1'), (new, '')):
            out = os.path.join(folder, 'old' if by_hand else 'new')
            env = dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST'))))
            running.append((out, subprocess.Popen([sys.executable, os.path.abspath(__file__), '--worker', str(seed), str(count), by_hand, out], env=env)))
        results = []
        for out, process in running:
            if process.wait():
                sys.exit('a worker failed')
            with open(out, 'rb') as file:
                results.append(pickle.load(file))
    counts, bad = Counter(), []
    for (operation, number, moved, a), (*_, b) in zip(*results):
        found = differences(a, b)
        counts[operation, 'other order' if moved else 'same order', 'refused' if 'error' in b else 'result', 'DIFFERENT' if found else 'same'] += 1
        if found:
            bad.append((operation, number, found))
    for key, value in sorted(counts.items()):
        print(f'{value:4d} {", ".join(key)}')
    for operation, number, found in bad[:6]:
        print('---', operation, number, *(f'\n    {name}: was {a}\n    {" " * len(name)}  now {b}' for name, a, b in found[:4]))
    print(f'WRONG: {len(bad)}' if bad else 'ALL RIGHT')
    sys.exit(bool(bad))


if __name__ == '__main__':
    worker(int(sys.argv[2]), int(sys.argv[3]), bool(sys.argv[4]), sys.argv[5]) if sys.argv[1] == '--worker' else main()
