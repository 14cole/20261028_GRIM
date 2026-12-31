"""Fixed physical size. Feed GHOST the same complex surface impedance as GRIM."""

import sys
from pathlib import Path
from time import perf_counter
import numpy as np
from check import c0

folder = Path("data/dielectric")
material = "dielectric_100mil.csv"
src = folder / material
product = Path("../GRIM_Backend/po/example") / material
if product.exists():
    assert product.read_text() == src.read_text()
csv = np.loadtxt(src, skiprows=1, delimiter=",")
az = np.arange(181)
grid = np.arange(1000, 2001, 25)
base = c0 / 1.5e9


def impedance(mhz):
    return complex(*(np.interp(mhz * 1e6, csv[:, 0], csv[:, j]) for j in (1, 2)))


def ghost(mhz, n):
    sys.path.insert(0, str(Path("../tools/GHOST").resolve()))
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot

    p = base * np.array([[0, 0.09], [0.58, 0.09], [0.58, -0.09], [0, -0.09]])
    text = f"title: disk\nsegment: disk 2\nproperties: 2 -{n} 1 0 0\n"
    text += "".join(f"{a} {b} {c} {d}\n" for (a, b), (c, d) in zip(p, p[1:]))
    z = impedance(mhz)
    text += f"IBCS_Resistances:\n1 constant {z.real} {z.imag} 0 0\nDielectrics:\n"
    out = solve_monostatic_rcs_bor(
        build_geometry_snapshot(*parse_geometry(text)),
        [mhz / 1000],
        az.tolist(),
        geometry_units="meters",
        workers=1,
        mode_tol=1e-7,
    )
    # GHOST's VV is in the meridian plane. Here that plane is xy, hence HH.
    return np.array(
        [
            [row["rcs_db"] for row in out["co_solved_samples"][pol]]
            for pol in ("VV", "HH")
        ]
    ).T.ravel()


def compute(mhz, n):
    t = perf_counter()
    y = ghost(mhz, n)
    assert len(y) == 362 and np.isfinite(y).all()
    np.savetxt(folder / f"ghost_{mhz}_{n}.txt", y, fmt="%.12f")
    print(mhz, n, min(y), max(y), round(perf_counter() - t, 2), flush=True)


if __name__ == "__main__":
    for f in dict.fromkeys([1500, 1000, 2000, *grid]):
        for n in [40, 60]:
            compute(f, n)
