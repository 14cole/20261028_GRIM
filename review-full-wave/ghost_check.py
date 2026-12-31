"""GHOST BoR adapter for a polygonal meridian. Reuse the disk adapter for the flat-ended case."""

from traces import Z0, az, freq, wave, db, mie, eta
from disk import reference
import numpy as np
from pathlib import Path
import sys


def ball(n, aspect=1):
    sys.path.insert(0, str(Path("../tools/GHOST").resolve()))
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot

    a = np.linspace(0, np.pi, n + 1)
    p = 0.44 * wave * np.column_stack([np.sin(a), aspect * np.cos(a)])
    p[-1, 0] = 0
    text = "title: sphere\nsegment: sphere 2\nproperties: 2 1 1 0 0\n"
    text += "".join(f"{a} {b} {c} {d}\n" for (a, b), (c, d) in zip(p, p[1:]))
    text += f"IBCS_Resistances:\n1 constant {Z0.real} {-Z0.imag} 0 0\nDielectrics:\n"
    out = solve_monostatic_rcs_bor(
        build_geometry_snapshot(*parse_geometry(text)),
        [freq],
        az.tolist(),
        geometry_units="meters",
        workers=1,
        mode_tol=1e-7,
    )
    return np.array(
        [[row["rcs_db"] for row in out["co_solved_samples"][p]] for p in ("VV", "HH")]
    ).T.ravel()


if __name__ == "__main__":
    for name, mesh in [
        ("ball", [24, 48, 72]),
        ("prolate", [48, 72]),
        ("disk", [1, 2, 3]),
    ]:
        for n in mesh:
            path = Path(f"data/deep/{name}{n}.txt")
            if not path.exists():
                print("start", name, n, flush=True)
                try:
                    y = (
                        ball(n, 1.15 if name == "prolate" else 1)
                        if name != "disk"
                        else reference(0.18, [Z0] * 4, n)
                    )
                except Exception as ex:
                    print(ex)
                    continue
                np.savetxt(path, y, fmt="%.10f")
            y = np.loadtxt(path)
            print(name, n, y.min(), y.max())
