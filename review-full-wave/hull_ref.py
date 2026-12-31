"""Unfinned 96-inch ogive body only. GHOST cannot resolve the four fins."""

import itertools
import os
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

from traces import Z0, az

path = Path("data/coupled")


def nose(x):
    return np.sqrt(74**2 - (x - 72) ** 2) - 70


def hull(n, fr=1.5):
    sys.path.insert(0, str(Path("../tools/GHOST").resolve()))
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry

    x = np.linspace(96, 72, 1 + int(np.ceil(24 * 0.0254 * fr * 1e9 / 299792458 * n)))
    line = np.vstack((np.c_[nose(x), x], [4, 10], [8 / 3, 0], [0, 0])) * 0.0254
    text = f"title: ogive\nsegment: hull 2\nproperties: 2 -{n} 1 0 0\n"
    for (r, x), (s, y) in itertools.pairwise(line):
        text += f"{r} {x} {s} {y}\n"
    text += f"IBCS_Resistances:\n1 constant {Z0.real} {-Z0.imag} 0 0\nDielectrics:\n"
    result = solve_monostatic_rcs_bor(
        build_geometry_snapshot(*parse_geometry(text)),
        [fr],
        az.tolist(),
        geometry_units="meters",
        mode_tol=1e-7,
        workers=1,
    )
    return np.array(
        [
            [row["rcs_db"] for row in result["co_solved_samples"][p]]
            for p in ["VV", "HH"]
        ]
    ).T.ravel()


if __name__ == "__main__":
    from exterior_refs import generate

    for name, levels in [
        ("disk", (6, 10)),
        ("disk1495_", (4, 6)),
        ("disk1505_", (16, 24)),
    ]:
        for factor in levels:
            generate(name, factor)
    b = None
    for n in [14, 24, 36]:
        t = perf_counter()
        p = path / f"ghost_hull{n}.txt"
        if not p.exists() or os.environ.get("FRESH_GHOST"):
            np.savetxt(p, hull(n))
        a = np.loadtxt(p)
        print(n, perf_counter() - t, a[::60], flush=True)
        if b is not None:
            print("difference", abs(a - b).max(), sum(abs(a - b) > 3), flush=True)
        b = a
