"""passes.py SEED SECONDS: two runs over the same sector, the second offset by a part of a step, all azimuths stored with 1 to 3 decimals. Which step does ISAR take? Truth: the step of one run,
because a target repeats at that distance with cos(pi*offset) of its level. Classes: 'whole multiples' = stored steps are n and n+1 units (known: read as one even sweep), 'other' = everything else."""
import sys, time; import numpy as np
from collections import Counter, defaultdict
from both import *
rng = np.random.default_rng(int(sys.argv[1])); end = time.time() + float(sys.argv[2]); F = np.arange(8e9, 12.01e9, 1e8); tot, bad, ex = Counter(), Counter(), defaultdict(list)
while time.time() < end:
    step = float(rng.choice([1., .5, .25, 1/3, .4, .3, .2, .6, .75, 1.5, 2., .15, .35])); off = float(rng.uniform(.04, .5)); n = int(rng.integers(12, 150)); dec = int(rng.integers(1, 4)); u = 10.**-dec
    if rng.random() < .5: off = max(round(off * step, dec), u) / step     # the operator entered a round offset
    if off > .5 or off * step < .9 * u: continue
    a = float(rng.choice([0., -10., rng.uniform(-90, 90)])) + step * np.arange(n); az = np.unique(np.round(np.r_[a, a + off * step], dec)); az = np.round(az, 9)
    if len(az) != 2 * n: continue
    d = np.diff(az); q = np.unique(np.round(d / u).astype(int)); multiples = len(q) == 2 and abs(q[0] / (q[1] - q[0]) - round(q[0] / (q[1] - q[0]))) < 1e-9
    even = np.ptp(d) <= .1 * d.mean()
    ghost = 20 * np.log10(abs(np.cos(np.pi * off)))
    kind = 'even' if even else 'whole multiples' if multiples else 'two stored steps, no multiples' if len(q) == 2 else 'three or more stored steps'
    tot[kind] += 1
    c = {t: s.look_steps(az, F)[1][0].max() / step for t, s in (('old', old_s), ('new', new_s))}
    for t in c:
        if c[t] < .8 and ghost > -20: bad[kind, t] += 1
    if c['new'] < .8 and ghost > -14 and not multiples: ex[kind, 'old right' if c['old'] >= .8 else 'both'].append((ghost, f'step {step:.4g} offset {off:.3f} of it, dec {dec}, n {n}: old {c["old"]:.2f} new {c["new"]:.2f} of the step, repeat {ghost:.1f} dB, stored {az[:8].tolist()}'))
for k in tot: print(f'{k:34s} {tot[k]:6d}  taken as finer: old {bad[k, "old"]:5d} new {bad[k, "new"]:5d}')
for k, v in ex.items(): print(k, len(v)); [print('    ', t) for _, t in sorted(v, reverse=True)[:6]]
