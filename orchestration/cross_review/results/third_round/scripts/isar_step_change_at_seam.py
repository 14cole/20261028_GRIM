"""One sweep through 0/360 whose step changes near the seam: is it one aperture, and is it the same one as away from the seam?

usage: isar_step_change_at_seam.py CHECKOUT OUT [SEED SECONDS]
Without a seed a few examples; with one, random sweeps of two or three parts that lie across the seam (0/360 or 180/-180),
each compared with the same sweep turned away from the seam.
"""
import sys, time
import numpy as np
from GRIM_Backend.isar.geometry import aperture_bands


def sectors(angles, start):
    """Looks of each sector, counted along the sweep; ``start`` is where the axis of the file begins."""
    stored = np.round(np.mod(angles-start, 360.)+start, 9); order = np.argsort(stored); found, _centers = aperture_bands(range(len(stored)), stored[order])
    return sorted(sorted(int(order[i]) for i in one) for one in found)


def sweep(middle, first, steps, counts):
    return middle+first+np.r_[0., np.cumsum(np.repeat(steps, counts))]


if len(sys.argv) < 4:
    for coarse, past, fine in ((.25, 0., .05), (.25, .25, .05), (.25, .5, .05), (.25, .75, .05), (.25, 1., .05), (.25, .25, .1), (.25, .25, .125), (.05, .25, .25), (1., 2., .1)):
        n = int(round(10/coarse+past/coarse)); m = int(round((10-past)/fine)); angles = sweep(0., -10., [coarse, fine], [n, m])
        print(f'steps of {coarse} up to {past} past the seam, then {fine}: looks per sector', [len(x) for x in sectors(angles, 0.)], '| away from the seam', [len(x) for x in sectors(angles+90., 0.)])
else:
    rng = np.random.default_rng(int(sys.argv[3])); end = time.time()+float(sys.argv[4]); count = wrong = shown = 0
    while time.time() < end:
        parts = int(rng.integers(1, 4)); steps = rng.choice([.05, .1, .125, .2, .25, .5, 1.], parts, replace=False); counts = rng.integers(3, 40, parts); span = float(steps@counts)
        gap = rng.random() < .3; angles = sweep(0., 0., steps, counts)
        if gap: at = int(rng.integers(3, len(angles)-3)) if len(angles) > 8 else None; angles = angles if at is None else np.r_[angles[:at], angles[at:]+rng.uniform(4, 9)*steps.max()]
        place = angles[rng.integers(1, len(angles)-1)]; start = rng.choice([0., -180.]); seam = 0. if start == 0. else 180.
        if angles[-1]-angles[0] > 170: continue
        at_seam, away = sectors(angles-place+seam, start), sectors(angles-place+seam+90.+span, start); count += 1
        if at_seam != away:
            wrong += 1; shown += 1
            if shown <= 6: print('steps', steps.tolist(), 'counts', counts.tolist(), 'seam at look', int(np.argmin(abs(angles-place))), 'gap' if gap else 'no gap', '| looks per sector', [len(x) for x in at_seam], '| away', [len(x) for x in away])
    print(f'{wrong} of {count} sweeps get other sectors at the seam than away from it')
