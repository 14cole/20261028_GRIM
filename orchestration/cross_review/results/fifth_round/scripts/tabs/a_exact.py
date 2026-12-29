"""Exact files (positions on a grid or exact even sweeps): when does without_rounding move them?"""
import numpy as np
from GRIM_Backend.isar.support import without_rounding
def show(name, p):
    p = np.asarray(p, float)
    v, u = without_rounding(p)
    m = np.abs(v - p).max()
    print(f"{name:60s} n={len(p):5d} unit={u:.6g} moved={m:.6g}", "" if m == 0 else "  <-- moved %.2f of the smallest step" % (m / np.diff(p).min()))
# two passes with offset
for step in (0.3, 0.6, 1.5, 3.0):
    for frac in (1/6, 0.2, 0.25, 0.3, 1/3, 0.4, 0.45, 0.5):
        a = np.arange(0, 60 * step - 1e-9, step)
        p = np.sort(np.r_[a, a + frac * step])
        show(f"two passes step {step} offset {frac:.3f} of it", np.round(p, 9))
    print()
# three passes
for fr in ((0, 1/4, 1/2), (0, 1/5, 3/5), (0, 1/5, 2/5), (0, .25, .75), (0, 2/7, 4/7), (0, 3/7, 5/7), (0, 3/8, 6/8), (0, 3/8, 5/8), (0,2/5,4/5)):
    a = np.arange(0, 60) * 1.0
    p = np.sort(np.concatenate([a + f for f in fr]))
    show(f"three passes step 1 offsets {np.round(fr,3)}", np.round(p, 9))
