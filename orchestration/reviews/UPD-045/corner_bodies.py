"""The body estimate with bounces against a full-wave solution: metal bodies with corners, a channel, a duct, a small aircraft.

    corner_bodies.py CHECKOUT [BODY,BODY]

The solver is that of ../UPD-042_043/full_wave_box.py, not GRIM's. Every body is turned to a skew position, so that a cut has
cross-pol. The estimate is read from the finished file. Averages are over the looks into the corner or opening, and over all.
About a minute for a body on two free cores. With CACHE=FOLDER the full-wave results are kept there for the next run.
"""
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "UPD-042_043"))
import numpy as np

from full_wave_box import WAVE, FullWave, estimated, radar, turned


def blocks(lines, filled, step=np.inf):
    """The closed skin of all cells between the grid ``lines`` that ``filled(x, y, z)`` says yes to, cut to ``step``."""
    fine = [np.unique(np.concatenate([np.linspace(a, b, max(1, math.ceil((b - a) / step - 1e-9)) + 1) for a, b in zip(line, line[1:])]))
            for line in lines]
    middle = [0.5 * (line[1:] + line[:-1]) for line in fine]
    solid = np.array([[[filled(x, y, z) for z in middle[2]] for y in middle[1]] for x in middle[0]])
    solid = np.pad(solid, 1)
    out = []
    for axis in range(3):
        u, w = (axis + 1) % 3, (axis + 2) % 3
        for side in (0, 1):
            inside = np.moveaxis(solid, axis, 0)
            skin = inside[1:-1] & ~(inside[2:] if side else inside[:-2])
            for at in np.argwhere(np.moveaxis(skin, 0, axis)[tuple(slice(1, -1) if a != axis else slice(None) for a in range(3))]):
                p = np.zeros((4, 3))
                p[:, axis] = fine[axis][at[axis] + side]
                p[:, u] = fine[u][at[u] + np.array([0, 1, 1, 0])]
                p[:, w] = fine[w][at[w] + np.array([0, 0, 1, 1])]
                quad = [p[[0, 1, 2]], p[[0, 2, 3]]]
                out += quad if side else [q[::-1] for q in quad]
    return np.array(out)


# Grid lines in wavelengths, which cells are metal, which looks (in the body's own axes) lead into the corner, and the position.
BODIES = {
    "step": (([0, 1.0, 2.6], [0, 1.8], [0, 0.8, 2.4]), lambda x, y, z: x < 1.0 or z < 0.8,
             lambda d: (d[:, 0] > 0.17) & (d[:, 2] > 0.17), (25.0, 20.0, -30.0)),
    "three faces": (([0, 0.7, 2.2], [0, 0.7, 2.2], [0, 0.7, 2.2]), lambda x, y, z: x < 0.7 or y < 0.7 or z < 0.7,
                    lambda d: (d > 0.17).all(axis=1), (70.0, -15.0, 10.0)),
    "channel": (([0, 0.5, 2.0, 2.5], [0, 2.2], [0, 0.6, 1.9]), lambda x, y, z: z < 0.6 or x < 0.5 or x > 2.0,
                lambda d: d[:, 2] > 0.5, (-35.0, 40.0, 20.0)),
    "duct": (([0, 0.3, 1.8, 2.1], [0, 1.3, 2.5], [0, 0.3, 1.8, 2.1]), lambda x, y, z: y > 1.3 or not (0.3 < x < 1.8 and 0.3 < z < 1.8),
             lambda d: d[:, 1] < -0.4, (15.0, 10.0, 12.0)),
    "aircraft": (([-1.7, -0.4, 0.4, 1.7], [-1.9, -1.1, -0.7, 0.3, 1.9], [-0.35, -0.1, 0.1, 0.35, 1.35]),
                 lambda x, y, z: (abs(x) < 0.4 and z < 0.35) or (abs(z) < 0.1 and -0.7 < y < 0.3) or (abs(x) < 0.1 and y < -1.1),
                 lambda d: (d[:, 2] > 0.25) & (np.abs(d[:, 0]) > 0.25), (12.0, 8.0, -10.0)),
}
BODIES["aircraft"][0][0].extend([-0.1, 0.1])
BODIES["aircraft"][0][0].sort()
AZIMUTH, ELEVATIONS = np.arange(0.0, 360.0, 2.0), (0.0, 30.0)


def exact(name, lines, filled, position):
    kept = Path(os.environ["CACHE"], f"{name.replace(' ', '_')}.npy") if os.environ.get("CACHE") else None
    if kept and kept.exists():
        return np.load(kept)
    skin = blocks([np.array(line) * WAVE for line in lines], lambda x, y, z: filled(x / WAVE, y / WAVE, z / WAVE), WAVE / 7.5)
    solver = FullWave(turned(skin, position))
    field = np.stack([solver.fields(*radar(AZIMUTH, elevation)) for elevation in ELEVATIONS], 1)
    if kept:
        np.save(kept, field)
    return field


if __name__ == "__main__":
    chosen = sys.argv[2].split(",") if len(sys.argv) > 2 else BODIES
    level = lambda x: 10.0 * math.log10(4.0 * math.pi * np.mean(np.abs(x) ** 2) + 1e-30)
    for name in chosen:
        lines, filled, into, position = BODIES[name]
        plain = blocks([np.array(line) * WAVE for line in lines], lambda x, y, z: filled(x / WAVE, y / WAVE, z / WAVE))
        true = exact(name, lines, filled, position)
        found = estimated(turned(plain, position), AZIMUTH, ELEVATIONS)
        axes = turned(np.eye(3), position)
        within = np.stack([into(radar(AZIMUTH, elevation)[0] @ axes.T) for elevation in ELEVATIONS], 1)
        for channel, label in enumerate(("VV", "HH", "VH")):
            t, f = true[..., channel], found[..., channel]
            like = np.vdot(t[within], f[within]) / np.linalg.norm(t[within]) / np.linalg.norm(f[within])
            print(f"{name:12s} {label}: into it ({within.sum()} looks) exact {level(t[within]):6.1f} dBsm, estimate {level(f[within]) - level(t[within]):+6.1f} dB, "
                  f"likeness {abs(like):.2f} at {np.degrees(np.angle(like)):+5.0f} deg; all looks {level(t):6.1f} dBsm, {level(f) - level(t):+5.1f} dB", flush=True)
