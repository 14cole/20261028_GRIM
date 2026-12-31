"""Add one decade of rim sources and raise both source and test density at the failed null."""

import numpy as np

from coupled import level, path, solve
from solid_disk import design


def trial(f):
    t, w, s = design(7, 18, seed=83, perturb=0.01, opt=(16, 5, 6, 0.065, 0.80, 9))
    scale = f / 1500
    t[:, :3] *= scale
    s[:, :3] *= scale
    s[:, 9] *= scale
    amp, _, stats = solve(t, w, s, ridge=1e-7)
    y = level(amp / scale)
    suffix = {1495: "1495_6", 1500: "10", 1505: "1505_24"}[f]
    ref = np.loadtxt(f"data/exterior/ghost_disk{suffix}.txt")
    print("change", f, max(abs(y - ref)), sum(abs(y - ref) > 3), flush=True)
    np.savez(path / f"refine{f}.tmp.npz", y=y, stats=stats)


if __name__ == "__main__":
    for f in (1505, 1500, 1495):
        trial(f)
