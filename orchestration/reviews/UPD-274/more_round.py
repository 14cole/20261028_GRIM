"""more_round.py CHECKOUT FOLDER [names=…]: writes more round bodies with GHOST's solution as known.py's kit.

Very thin disks, a lens and a cone with knife edges, a deep round duct, a can with a narrow groove, one with a small step,
one with ribs, a disk whose rounded rim is drawn in 3 to 24 steps, a long thin tube.
Then: known.py CHECKOUT FOLDER names=NAME;NAME
"""
import os
import pathlib
import sys

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../checks/full_wave"), sys.argv[1], sys.argv[1] + "/tools/GHOST"]

import math


def rim(steps, radius=0.003):
    """A disk 6 mm thick whose rim is rounded, drawn in so many steps over the half turn."""
    turns = [math.pi * i / steps for i in range(steps + 1)]
    return [(0, radius)] + [(0.113 + radius * math.sin(a), radius * math.cos(a)) for a in turns] + [(0, -radius)]


def ribs(count=12):
    """A can with small ribs, 3 mm wide, 2 mm high and 12 mm apart."""
    line = [(0, 0.25), (0.1, 0.25)]
    for i in range(count):
        top = 0.07 - 0.012 * i
        line += [(0.1, top), (0.102, top), (0.102, top - 0.003), (0.1, top - 0.003)]
    return line + [(0.1, -0.25), (0, -0.25)]


DISK = lambda thick: [(0, thick / 2), (0.116, thick / 2), (0.116, -thick / 2), (0, -thick / 2)]
BODIES = {
    "disk_2_mm": (DISK(0.002), (1.0, 2.0, 3.0, 5.0)), "disk_half_mm": (DISK(0.0005), (1.0, 2.0, 3.0, 5.0)),
    "lens": ([(0, 0.005), (0.15, 0), (0, -0.005)], (1.0, 2.0, 3.0, 4.0)),
    "cone": ([(0, 0.3), (0.1, 0), (0, 0)], (1.0, 2.0, 3.0)),
    "duct": ([(0, -0.2), (0.08, -0.2), (0.08, 0.25), (0.1, 0.25), (0.1, -0.25), (0, -0.25)], (0.9, 1.2, 1.5, 2.0, 3.0)),
    "groove": ([(0, 0.25), (0.1, 0.25), (0.1, 0.0015), (0.08, 0.0015), (0.08, -0.0015), (0.1, -0.0015), (0.1, -0.25), (0, -0.25)], (1.0, 1.5, 2.0, 3.0)),
    **{f"rim_in_{steps}_steps": (rim(steps), (1.5, 3.0, 5.0)) for steps in (3, 6, 12, 24)},
    "step_2_mm": ([(0, 0.25), (0.1, 0.25), (0.1, 0), (0.098, 0), (0.098, -0.25), (0, -0.25)], (1.5, 3.0)),
    "ribs": (ribs(), (1.5, 3.0)),
    "thin_tube": ([(0, 0.6), (0.01, 0.57), (0.01, -0.6), (0, -0.6)], (0.5, 1.0, 2.0, 3.0)),
}


def main():
    import numpy as np
    from bodies import AZ, EL, dbsm, round_field, turned, volume, write_stl
    out = pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    asked = [each.split("=")[1].split(";") for each in sys.argv[3:] if each.startswith("names=")]
    for name in asked[0] if asked else BODIES:
        line, ghz = BODIES[name]
        mesh = turned(line)
        assert volume(mesh) > 0, name
        field = round_field(line, np.array(ghz), AZ, EL)
        write_stl(out / (name + ".stl"), mesh)
        np.savez(out / (name + ".npz"), ghz=np.array(ghz), az=AZ, el=EL, field=field, level=dbsm(field))
        print(name, len(mesh), "triangles; peaks", " ".join(f"{g:g} GHz {a:.1f}/{b:.1f}" for g, (a, b) in zip(ghz, dbsm(field).max(axis=0))), flush=True)


if __name__ == "__main__":
    main()
