"""Which step does ISAR give a sweep: even sweeps stored with rounded coordinates, and real passes that alternate.

usage: isar_rounded_random.py CHECKOUT SEED SECONDS
An even sweep must keep its step, however its coordinates were rounded (0.1, 0.01, 0.05, 0.25, 1/64 ...), up to a fifth.
Two or three passes must get the step of one pass, unless their steps are whole multiples of their difference:
then rounding of an even sweep gives the same numbers, and either answer is fine ("open" below).
"""
import sys, time
from collections import Counter
import numpy as np
from GRIM_Backend.isar import support

rng = np.random.default_rng(int(sys.argv[2])); end = time.time() + float(sys.argv[3])
count, wrong, shown = Counter(), Counter(), Counter()


def judged(positions, axis):
    """(finest, coarsest) step that ISAR takes for these positions, as an azimuth sweep (degrees) or a frequency sweep (GHz)."""
    even_f, even_a = np.arange(8e9, 12.01e9, 1e8), np.arange(-10, 10.01, .5)
    look = support.look_steps(positions, even_f) if axis == 'azimuth' else support.look_steps(even_a, positions * 1e9)
    k, unit = (0, 1.) if axis == 'azimuth' else (1, 1e9)
    return look[0][k].min() / unit, look[1][k].max() / unit


def note(kind, positions, axis, step, tolerance=.2, more=''):
    fine, coarse = judged(positions, axis); count[kind] += 1
    if abs(coarse / step - 1) > tolerance:
        wrong[kind] += 1; shown[kind] += 1
        if shown[kind] <= 3:
            print(f'  {kind}: {axis}, step {step:.4g}, taken as {coarse:.4g} (finest {fine:.4g}), {len(positions)} positions {np.round(positions[:7], 4).tolist()} {positions.dtype} {more}')


while time.time() < end:
    axis = rng.choice(['azimuth', 'frequency']); looks = int(rng.integers(16, 400)); dtype = rng.choice([np.float64, np.float32])
    # an even sweep with rounded coordinates
    unit = rng.choice([1., .5, .25, .1, .05, .02, .01, 1 / 64, .001]) * (1. if axis == 'azimuth' else .1)
    ratio = rng.choice([rng.uniform(1.6, 12.), 2.5, 10 / 3, 5 / 3, 3.5, 7 / 3, 25 / 3, 1.75, 4.5]); step = unit * ratio
    looks = min(looks, int((300 if axis == 'azimuth' else 9) / step)); start = rng.uniform(-90, 0) if axis == 'azimuth' else rng.uniform(1, 8)
    if looks >= 16:
        true = (start if rng.random() < .5 else round(start)) + step * np.arange(looks)
        counts = true / unit; stored = (np.floor(counts + .5 + 1e-9) if rng.random() < .5 else np.rint(counts)) * unit
        stored = stored.astype(dtype)
        if (np.diff(stored) > 0).all():
            part = 10 ** (np.log10(unit) % 1); usual = np.isclose([part, part], [1., 10.]).any()
            note(f'even, rounded to {"a power of ten" if usual else "2, 2.5 or 5 times one" if np.isclose(part, [2., 2.5, 5.]).any() else "1/64"}', stored, axis, step, more=f'rounded to {unit:.4g}')
            shift = rng.uniform(-3, 3) * (1. if axis == 'azimuth' else .01)     # an offset that came after the rounding
            note('even, rounded, then shifted', (stored.astype(float) + shift).astype(dtype), axis, step, more=f'rounded to {unit:.4g}')
            if looks > 40:
                kept = np.ones(looks, bool); kept[rng.integers(3, looks - 3, 2)] = False
                note('even, rounded, two samples missing', stored[kept], axis, step, .35, more=f'rounded to {unit:.4g}')
    # passes that alternate
    passes = int(rng.integers(2, 4)); step = float(rng.choice([.3, .5, 1., 2.])) * (1. if axis == 'azimuth' else .05)
    cells = 100 if rng.random() < .5 else 20
    offsets = np.sort(rng.choice(np.arange(1, cells), passes - 1, replace=False)) / cells
    inside = np.diff(np.r_[0., offsets, 1.]); contrast = np.ptp(inside)
    least, looks = .04, int(rng.integers(12, 120)); looks = min(looks, int((300 if axis == 'azimuth' else 9) / step))
    if inside.min() < least or contrast < .15 / passes or looks < 12:
        continue
    start = round(rng.uniform(-90, 0)) if axis == 'azimuth' else round(rng.uniform(1, 8), 1)
    places = np.unique(np.round(np.concatenate([start + step * (np.arange(looks) + o) for o in np.r_[0., offsets]]), 9)).astype(dtype)
    multiples = inside / contrast; open_ = np.abs(multiples - np.round(multiples)).max() < .12 and multiples.min() > .5
    note(f'{passes} passes' + (', open' if open_ else ''), places, axis, step, more=f'offsets {np.round(offsets, 3).tolist()} of a step')

for kind in sorted(count):
    print(f'{kind:42s} {wrong[kind]:5d} wrong of {count[kind]}')
