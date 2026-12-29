"""limits_of_jitter.py CHECKOUT: how far the shown area goes in sweeps that are only uneven, in units of what their mean step supports."""
import sys
from pathlib import Path
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from GRIM_Backend.isar.support import sampling_limits
C = 299_792_458.; f = np.linspace(9e9, 11e9, 101); rng = np.random.default_rng(1)


def share(az):
    mean = np.ptp(az)/(len(az)-1); return sampling_limits(az, f)[0]/(C/4/f.max()/np.deg2rad(mean))


def told(name, make, count=300):
    for looks in (41, 201, 1001):
        got = np.array([share(np.sort(make(looks))) for _ in range(count if looks < 1000 else 100)])
        print(f'{name}, {looks} looks: median {np.median(got):.2f}, least {got.min():.2f}, below 0.95 in {np.mean(got < .95):.0%}, below 0.8 in {np.mean(got < .8):.0%}')


for amount in (.1, .2, .3): told(f'each look off by up to {amount:g} step', lambda n: .1*(np.arange(n)+rng.uniform(-amount, amount, n)))
for amount in (.05, .1, .2): told(f'each look off by {amount:g} step rms', lambda n: .1*(np.arange(n)+rng.normal(0, amount, n)))
for amount in (.05, .1, .2, .3): told(f'steps vary by themselves by {amount:.0%} rms', lambda n: np.cumsum(.1*np.clip(rng.normal(1, amount, n), .1, None)))
for amount in (.05, .1, .2, .3): told(f'the speed swings by {amount:.0%}, two swings', lambda n: np.cumsum(.1*(1+amount*np.sin(4*np.pi*np.arange(n)/n+rng.uniform(0, 6)))))
