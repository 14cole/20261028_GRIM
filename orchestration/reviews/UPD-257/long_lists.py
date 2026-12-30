"""long_lists.py CHECKOUT SEED SECONDS: random bodies (generator of alone_or_together.py), all bounces, bare or coated, with 520 to 700 frequencies in any order, so that the run cuts them into parts of 500, and with one or two workers.
Three of the frequencies are solved alone too. How far do the two results lie apart, as a share of the strongest look?"""
import os
import sys
import time

sys.dont_write_bytecode = True
import numpy as np                                                       # noqa: E402

here = os.path.dirname(os.path.abspath(__file__))
tree, seed, seconds = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
source = open(os.path.join(here, 'alone_or_together.py')).read()
exec(source[source.index('def turned('):source.index("\nif sys.argv[1] == 'same'")])   # its body(rng)
sys.path[:0] = [tree, os.path.join(tree, 'tools', 'GHOST')]
from GRIM_Backend.po.calculation import mesh_estimate as m                # noqa: E402

begun, count, worst, apart = time.time(), 0, 0., 0
while time.time() - begun < seconds:
    rng = np.random.default_rng([seed, count])
    name, t, part = body(rng)
    top = rng.uniform(4., 8.) * .2998 / np.ptp(t.reshape(-1, 3), axis=0).max()   # 4 to 8 wavelengths at the highest frequency
    coats = int(rng.integers(0, 3))
    shape = m.MeshShape(t, skin=rng.integers(0, coats + 1, part.max() + 1)[part]) if coats else m.MeshShape(t)
    f = rng.permutation(top * np.linspace(.15, 1., int(rng.integers(520, 701))))
    Z = rng.uniform(.05, 2., (coats, len(f))) + 1j * rng.uniform(-1., 1., (coats, len(f))) if coats else None
    az, el = rng.uniform(0, 2 * np.pi, 6), rng.uniform(-.6, .6, 6)
    looks = np.stack([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)], 1)
    solver = m.MeshBody(shape, bounces=None)
    workers = int(rng.integers(1, 3))
    a = np.asarray(solver.fields(looks, f, impedance=Z, workers=workers))
    some = np.sort(rng.choice(len(f), 3, replace=False))
    some[-1] = max(some[-1], 500 + int(rng.integers(0, len(f) - 500)))       # one behind the cut
    b = np.concatenate([np.asarray(solver.fields(looks, f[[i]], impedance=None if Z is None else Z[:, [i]], workers=1)) for i in some], axis=1)
    off = abs(a[:, some] - b).max() / abs(b).max()
    worst, apart, count = max(worst, off), apart + (off > 1e-9), count + 1
    if off > 1e-9:
        print(f'  number {count - 1}: {name}, {coats} coatings, {len(f)} frequencies, {workers} workers: {off:.1e} of the peak apart', flush=True)
print(f'{os.path.basename(tree.rstrip("/"))}, seed {seed}: {count} bodies with 520 to 700 frequencies: {apart} differ from the frequencies alone, the most by {worst:.1e} of the peak')
