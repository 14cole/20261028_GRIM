"""Two runs of one sector joined: 0.3 deg steps, the second 0.1 deg (1/3 of a step) later. Exact positions."""
import sys, numpy as np
from kit import *
step, off, half = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
a = np.arange(-half, half + 1e-9, step)
az = np.round(np.sort(np.r_[a, a + off]), 9)
f = np.round(np.arange(9.0, 11.0001, 0.02), 9)
lim = C0 / (4 * 11e9 * np.radians(step))        # half extent that ONE run supports
for frac in (0.0, 0.5, 0.9, 1.3, 1.9):
    x = frac * lim
    pts = [(x, 1.0, 0.0)]
    d = grid(az, 0., f, field(pts, az, f))
    b = image(d)[0]
    lv = level(b, x, 1.0, .06 * lim + .05); hi = highest_elsewhere(b, [(x, 1.0)], .12 * lim + 0.1, .5)
    print(f"target at x={x:.3f} m: read {lv[0]:7.2f} dB at ({lv[1]:.3f},{lv[2]:.3f});  strongest elsewhere {hi[0]:7.2f} dB at ({hi[1]:.3f},{hi[2]:.3f}); shown limits {np.round(b['supported_area']['limits'],3)}  one run supports {lim:.3f} m")
