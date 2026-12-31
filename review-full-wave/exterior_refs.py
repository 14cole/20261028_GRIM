"""Use GHOST BoR on the original dimensions in meters, without changing impedance."""

import os
from pathlib import Path
from time import perf_counter

import disk
import ghost_check as ghost
from sweep import roots
from traces import Z0, db, eta, mie, np, wave

path = Path("data/exterior")
peak = roots()[1]


def generate(which, n):
    f = path / f"ghost_{which}{n}.txt"
    if f.exists() and not os.environ.get("FRESH_GHOST"):
        return np.loadtxt(f)
    t = perf_counter()
    if which.startswith("disk"):
        disk.freq = float(which[4:].strip("_") or "1500") / 1000.0
        y = disk.reference(0.18, [Z0] * 4, n)
    else:
        ghost.freq = peak / 1000.0
        y = ghost.ball(n)
    assert len(y) == 362 and np.isfinite(y).all()
    np.savetxt(f, y, fmt="%.12f")
    print(which, n, "sec", perf_counter() - t, "range", y.min(), y.max(), flush=True)
    return y


if __name__ == "__main__":
    print(
        "Mie", peak, db(mie(0.44 * peak / 1500, Z0 / eta) * (wave * 1500 / peak) ** 2)
    )
    for case, n in [
        ("disk", 4),
        ("disk", 6),
        ("disk", 10),
        ("peak", 48),
        ("peak", 96),
        ("peak", 192),
        ("peak", 384),
    ]:
        generate(case, n)
    for mhz in (1495, 1505):
        for n in (6, 4):
            generate(f"disk{mhz}_", n)
    for n in (10, 16, 24):
        generate("disk1505_", n)
