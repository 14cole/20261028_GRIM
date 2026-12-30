"""octaves.py CHECKOUT SEED SECONDS: ray tubes split for whole octaves of the frequency (a trial, octaves.diff) against main: how far is a single frequency from much finer tubes, and how long does it take?
CHECKOUT is main with octaves.diff. The random bodies come from alone_or_together.py, bare, all bounces, one frequency. Finer: tubes with a quarter of the bend and fan, five halvings instead of three, twice as many across."""
import sys
import time

sys.dont_write_bytecode = True
import numpy as np

tree, seed, seconds = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import mesh_estimate as m                # noqa: E402

path = __file__.replace('octaves.py', 'alone_or_together.py')
source = open(path).read()
kit = {'__file__': path, '__name__': 'kit'}
exec(compile(source[:source.index("\nif sys.argv[1] == 'same'")], path, 'exec'), kit)
usual = {name: getattr(m, name) for name in ('_MAX_BEND', '_MAX_FAN', '_HALVINGS', '_TUBES_ACROSS', '_MAX_TUBES', '_MAX_CARRIED', '_OCTAVES')}


def level(t, looks, ghz, **change):
    for name, value in {**usual, **change}.items():
        setattr(m, name, value)
    begun = time.process_time()
    f = m.MeshBody(m.MeshShape(t), bounces=None).fields(looks, [ghz], workers=1)[:, 0, :2]
    for name, value in usual.items():
        setattr(m, name, value)
    return 10 * np.log10(4 * np.pi * abs(f) ** 2 + 1e-30), time.process_time() - begun


begun, rows, spent, number = time.time(), {}, np.zeros(2), 0
while time.time() - begun < seconds:
    rng = np.random.default_rng([seed, number, 77])
    kind, t, _ = kit['body'](rng)
    size = np.ptp(t.reshape(-1, 3), axis=0).max()
    ghz = rng.uniform(2., 11.) * .2998 / size
    v = rng.normal(size=(40, 3))
    looks = v / np.linalg.norm(v, axis=1)[:, None]
    fine, _ = level(t, looks, ghz, _MAX_BEND=.25 * usual['_MAX_BEND'], _MAX_FAN=.25 * usual['_MAX_FAN'], _HALVINGS=5, _TUBES_ACROSS=2 * usual['_TUBES_ACROSS'], _MAX_TUBES=8 * usual['_MAX_TUBES'],
                    _MAX_CARRIED=8 * usual['_MAX_CARRIED'], _OCTAVES=False)
    near = fine > fine.max() - 30
    for i, octaves in enumerate((False, True)):
        x, s = level(t, looks, ghz, _OCTAVES=octaves)
        spent[i] += s
        rows.setdefault((kind, i), []).append(abs(x - fine)[near])
    number += 1
name = tree.rstrip('/').rsplit('/', 1)[-1]
for kind in sorted({k for k, _ in rows}) + ['all']:
    a, b = (np.concatenate([x for (k, j), v in rows.items() if j == i and kind in (k, 'all') for x in v]) for i in (0, 1))
    told = lambda x: f'{np.median(x):.2f} dB in the middle, over 1 dB {(x > 1).mean():.1%}, over 3 dB {(x > 3).mean():.1%}'
    print(f'{name}, seed {seed}, {kind:7s} {sum(len(v) for (k, j), v in rows.items() if j == 0 and kind in (k, "all")):3d} bodies: as in main {told(a)} | whole octaves {told(b)}', flush=True)
print(f'  one frequency: {spent[0]:.1f} -> {spent[1]:.1f} CPU s')
