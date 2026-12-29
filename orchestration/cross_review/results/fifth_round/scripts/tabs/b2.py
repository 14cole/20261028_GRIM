"""Plain even sweeps, rounded: which are not corrected? No gaps, nothing missing."""
import sys, numpy as np, collections
from GRIM_Backend.isar.support import without_rounding
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
N = int(sys.argv[2]) if len(sys.argv) > 2 else 4000
out = collections.Counter(); ex = collections.defaultdict(list)
for trial in range(N):
    f32 = rng.random() < .3
    count = int(np.exp(rng.uniform(np.log(5), np.log(1500))))
    unit = 10.0 ** -rng.integers(0, 5)
    if rng.random() < .5:
        step = rng.choice([1/3, .7, 1/7, .25, .15, .125, .35, .05/3, 1/6, 2/3, 1/30, 1/60, .0225, .045, 0.1125, 360/256, 360/512, 360/1024, 360/2048, 360/4096, 0.3/7])
        start = rng.choice([0., -180., -60., 10., 300., 0.05, 1/3])
    else:
        step = unit * np.exp(rng.uniform(np.log(1.02), np.log(19))); start = rng.uniform(-180, 180)
    if step / unit < 1.02 or step / unit > 19: continue
    if step * count > 360: count = int(360 / step)
    if count < 5: continue
    true = start + step * np.arange(count)
    p = np.round(true / unit) * unit
    if f32: p = p.astype(np.float32).astype(float)
    if len(np.unique(p)) < count: continue
    st = np.diff(p)
    if np.ptp(st) < .5 * unit: out['even as it is'] += 1; continue
    v, u = without_rounding(p)
    raw = np.ptp(p - true) / 2; new = np.ptp(v - true) / 2
    size = 'n<12' if count < 12 else 'n<30' if count < 30 else 'n>=30'
    key = ('f32 ' if f32 else 'f64 ') + size + (' corrected' if u > 0 else ' NOT corrected')
    if u > 0 and new > raw * 1.0001: key += ' but worse'
    out[key] += 1
    if 'NOT' in key or 'worse' in key: ex[key].append((count, step, unit, start, step/unit, raw/step, new/step))
for k in sorted(out): print(k, out[k])
for k in ex:
    print(k)
    for e in sorted(ex[k], key=lambda e: -e[0])[:12]: print("   n=%d step %.6g unit %g start %.5g step/unit %.4f raw %.3f new %.3f" % e)
