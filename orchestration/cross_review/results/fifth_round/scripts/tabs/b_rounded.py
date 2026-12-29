"""Even sweeps rounded to a unit, with offsets, gaps, float32: how far are the values from the truth?"""
import sys, numpy as np
from GRIM_Backend.isar.support import without_rounding, sampling_limits, gap_summary
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
N = int(sys.argv[2]) if len(sys.argv) > 2 else 4000
worst = []
stats = dict(total=0, visible=0, corrected=0, uncorrected=0, worse=0)
for trial in range(N):
    kind = rng.choice(['plain', 'gap', 'missing', 'float32', 'two parts', 'offset'])
    count = int(np.exp(rng.uniform(np.log(6), np.log(800))))
    ratio = np.exp(rng.uniform(np.log(1.05), np.log(18)))          # step / unit
    unit = 10.0 ** -rng.integers(0, 5)
    step = ratio * unit
    start = rng.uniform(-180, 180) if rng.random() < .6 else np.round(rng.uniform(-180, 180))
    true = start + step * np.arange(count)
    keep = np.ones(count, bool)
    if kind == 'gap' and count > 12:
        a = rng.integers(3, count - 4); keep[a:a + rng.integers(1, max(2, count // 4))] = False
    if kind == 'missing':
        keep = rng.random(count) > rng.uniform(0, .15); keep[:2] = True
    true = true[keep]
    if kind == 'two parts' and count > 20:
        k = len(true) // 2
        f = rng.choice([2, 3, .5, 1.5])
        true = np.r_[true[:k], true[k - 1] + f * step * np.arange(1, count - k)]
        if f * ratio < 1.05: continue
    p = np.round(true / unit) * unit
    if kind == 'float32':
        p = p.astype(np.float32).astype(float)
    p = np.unique(p)
    if len(p) != len(true) or len(p) < 6: continue
    v, u = without_rounding(p)
    stats['total'] += 1
    raw = np.abs(p - true).max(); new = np.abs(v - true - 0).max()
    # allow a constant offset, which only shifts phases of all looks alike
    d = v - true; new_c = np.ptp(d) / 2; raw_c = np.ptp(p - true) / 2
    st = np.diff(p)
    if np.ptp(st) > .06 * st.min(): stats['visible'] += 1
    if u > 0: stats['corrected'] += 1
    elif np.ptp(st) > .06 * st.min(): stats['uncorrected'] += 1
    if new_c > raw_c * 1.001 + 1e-9:
        stats['worse'] += 1
        worst.append((new_c / step, raw_c / step, kind, len(p), ratio, unit, start))
print(stats)
worst.sort(reverse=True)
for w in worst[:25]: print("new %.3f raw %.3f of the step  %-10s n=%d step/unit %.3f unit %g start %.4f" % w)
