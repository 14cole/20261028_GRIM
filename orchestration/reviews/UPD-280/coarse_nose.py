"""coarse_nose.py CHECKOUT FOLDER [GHZ,GHZ]: what a nose drawn in a few steps costs.

A tube 8 in across and 96 in long with a half-round nose, by GHOST alone: the nose as a polygon of 3, 4 and 6 steps from
its tip to the tube against the round one, within 30 degrees of the nose, VV and HH, elevation 0. It repeats the table
behind the 1% in PO_SOLVER_METHOD.md. Beside it what the tab says of the body with 96 sides around.
"""
import os
import sys

import numpy as np

sys.path[:0] = [sys.argv[1], os.path.join(sys.argv[1], "tools/GHOST"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../checks/full_wave")]
IN = 0.0254
STEP = 0.5


def outline(steps):
    """(radius, y) from the tip at +y to the flat rear, in meters."""
    at = np.linspace(0.0, np.pi / 2, steps + 1)
    nose = np.c_[4 * np.sin(at), 44 + 4 * np.cos(at)]
    return np.r_[nose, [(4.0, -48.0), (0.0, -48.0)]] * IN


def main():
    from bodies import round_field, turned
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    ghz = [float(each) for each in (sys.argv[3] if len(sys.argv) > 3 else "3,10").split(",")]
    az = np.arange(90.0, 120.0 + STEP / 2, STEP)
    level = lambda f: 20 * np.log10(np.maximum(np.abs(f), 1e-30)) + 10 * np.log10(4 * np.pi)
    exact = level(round_field(outline(90), ghz, az, 0 * az))
    for steps in (3, 4, 6, 90):
        line = outline(steps)
        says = MeshShape(turned(line, 96)).coarse_above_ghz()
        if steps == 90:
            line = outline(45)                                      # how sure the reference itself is
        d = np.abs(level(round_field(line, ghz, az, 0 * az)) - exact)
        told = []
        for k, f in enumerate(ghz):
            seen = exact[:, k] > -40
            part = d[:, k][seen]
            told.append(f"{f:g} GHz: {100 * (part <= 3).mean():5.1f}% within 3 dB, {100 * (part <= 1).mean():5.1f}% "
                        f"within 1 dB, most {part.max():.1f} dB ({seen.sum()} looks)")
        print(f"{'nose in ' + str(steps) + ' steps' if steps < 90 else 'reference in 45 steps'}, the tab says "
              f"{says:.3g} GHz; " + "; ".join(told), flush=True)


if __name__ == "__main__":
    main()
