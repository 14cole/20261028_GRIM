"""Withhold two frequencies from the disk setup, using the higher angular order."""

import numpy as np

from coupled import level, path, solve
from trial3d import geometry


def trial(f):
    t, w, s = geometry("fast7_20")
    scale = f / 1500
    t[:, :3] *= scale
    s[:, :3] *= scale
    s[:, 9] *= scale
    amp, _, stats = solve(t, w, s, ridge=1e-7)
    y = level(amp / scale)
    ref = np.loadtxt(f"data/exterior/ghost_disk{f}_{6 if f == 1495 else 24}.txt")
    print("change", f, max(abs(y - ref)), sum(abs(y - ref) > 3), flush=True)
    np.savez(path / f"disk{f}.tmp.npz", y=y, stats=stats)


if __name__ == "__main__":
    for f in [1505, 1495]:
        trial(f)
