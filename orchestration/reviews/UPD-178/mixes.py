"""The one Bruggeman solver of UPD-178 against roots worked out with 40 digits.

    mixes.py CHECKOUT [rounds] [seed]

For spheres the mixing equation sum f_i (z_i - e) / (z_i + 2 e) = 0 is a
polynomial in e. Its roots are found here with mpmath, and the physical one is
followed from strong loss (where exactly one root is passive) down to the loss
of the case. The answer of FREDDY's combine_mix has to be that root.
"""
import sys
import time
from pathlib import Path

import mpmath as mp
import numpy as np

tree = Path(sys.argv[1]).resolve()
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 60
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
sys.path.insert(0, str(tree / 'tools/FREDDY'))
from ibc.compute import combine_mix

mp.mp.dps = 40
right = wrong = 0


def say(good, text):
    global right, wrong
    right, wrong = right + bool(good), wrong + (not good)
    if not good:
        print('WRONG', text, flush=True)


def polynomial(z, f):
    total = [mp.mpc(0)] * (len(z) + 1)
    for i in range(len(z)):
        part = [f[i] * z[i], -f[i]]                       # f_i (z_i - e), rising powers of e
        for j in range(len(z)):
            if j != i:
                grown = [mp.mpc(0)] * (len(part) + 1)
                for k, c in enumerate(part):
                    grown[k] += c * z[j]
                    grown[k + 1] += 2 * c
                part = grown
        total = [a + b for a, b in zip(total, part)]
    return total


def roots(z, f):
    return mp.polyroots(polynomial(z, f)[::-1], maxsteps=400, extraprec=200)


def between(z, f):
    """Every root whose phase lies between those of the constituents."""
    phase = [mp.arg(v) for v in z]
    phase = [p - 2 * mp.pi if p > mp.mpf(10) ** -30 else p for p in phase]
    low, high = min(phase), max(phase)
    out = []
    for r in roots(z, f):
        p = mp.arg(r)
        p = p - 2 * mp.pi if p > mp.mpf(10) ** -12 else p
        if low - mp.mpf(10) ** -12 <= p <= high + mp.mpf(10) ** -12:
            out.append(r)
    return out


def followed(z, f):
    """The passive root of the same mix with more loss, followed to no added loss."""
    angles = [mp.arg(v) for v in z]
    angles = [a - 2 * mp.pi if a > mp.mpf(10) ** -30 else a for a in angles]
    here = None
    steps = [mp.mpf(1) - mp.mpf(k) / 60 for k in range(60)] + [mp.mpf(10) ** (-1.8 - mp.mpf(k) / 5) for k in range(80)]
    for t in steps:
        turned = [abs(v) * mp.expj(a * (1 - t) - mp.pi / 2 * t) for v, a in zip(z, angles)]
        every = roots(turned, f)
        here = min(every, key=(lambda r: abs(r - here)) if here is not None else (lambda r: mp.im(r)))
    return min(roots(z, f), key=lambda r: abs(r - here))


def freddy(z, f):
    """eps and mu of the mix, as FREDDY gives them."""
    columns = [[complex(v)] for v in z]
    out = combine_mix([1.], columns, [[1 + 0j]] * len(z), [float(v) for v in f], 'bruggeman')
    return out.eps_r[0], out.mu_r[0]


rng = np.random.default_rng(seed)
start = time.time()
worst = {}
told = {}
for number in range(rounds):
    n = int(rng.integers(2, 6))
    size = 10 ** rng.uniform(0, 2.5, n)
    for kind in ('lossy', 'little loss', 'lossless', 'plasma with loss', 'lossless plasma', 'conductor', 'far apart'):
        f = rng.dirichlet(np.ones(n))
        if kind == 'lossy':
            z = size * np.exp(-1j * rng.uniform(.02, 1.3, n))
        elif kind == 'little loss':
            z = size * np.exp(-1j * 10 ** rng.uniform(-9, -3, n))
        elif kind == 'lossless':
            z = size + 0j
        elif kind == 'plasma with loss':
            z = size * np.exp(-1j * np.where(rng.random(n) < .5, rng.uniform(1.8, 3.1, n), rng.uniform(.01, 1., n)))
        elif kind == 'lossless plasma':
            sign = np.where(rng.random(n) < .5, -1., 1.)
            sign[0], sign[1] = 1., -1.
            z = size * sign + 0j
        elif kind == 'conductor':
            z = size + 0j
            z[-1] = 4 - 1j * 10 ** rng.uniform(2, 7)
        else:
            z = 10 ** rng.uniform(-3, 4, n) * np.exp(-1j * rng.uniform(0, 3.1, n))
        exact_z = [mp.mpc(v.real, v.imag) for v in z.astype(complex)]
        exact_f = [mp.mpf(float(v)) for v in f / f.sum()]
        name = f'{kind} {number}: z = {[complex(v) for v in z]}, f = {[float(v) for v in f]}'
        try:
            got, one = freddy(z, f)
        except ValueError as error:
            told[kind] = told.get(kind, 0) + 1
            say(False, f'{name}: refused: {error}')
            continue
        if kind in ('lossless plasma', 'little loss', 'plasma with loss', 'far apart'):
            truth = followed(exact_z, exact_f)
        else:
            candidates = between(exact_z, exact_f)
            if len(candidates) != 1:
                truth = followed(exact_z, exact_f)
            else:
                truth = candidates[0]
        gap = float(abs(mp.mpc(got.real, got.imag) - truth) / abs(truth))
        worst[kind] = max(worst.get(kind, 0), gap)
        # With no loss at all the solver adds a trace of 1e-9; near a double root that moves the answer more.
        say(gap <= (1e-3 if kind == 'lossless plasma' else 1e-7 if kind == 'little loss' else 1e-8),
            f'{name}: got {got}, exact {complex(truth)}, off by {gap:.2g}')
        say(got.imag <= 1e-9 * abs(got), f'{name}: gains power, {got}')
        say(one == 1, f'{name}: mu of parts without magnetism is {one}')
for kind, value in worst.items():
    print(f'    {kind}: farthest from the exact root {value:.2g}, refused {told.get(kind, 0)} of {rounds}')
print(f'=== {right} right, {wrong} wrong, {time.time() - start:.0f} s, {tree.name}, rounds {rounds}, seed {seed}')
