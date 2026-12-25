"""Does a build count the outer side of every piece of the body mesh, and does it say only what is true?

    pieces.py CHECKOUT

A box with a pod beside it, and one line on the pod. The pod, or the box, is drawn in ways that CAD exports have. Printed for each:
whether the build runs, how far its parts lie from those of the clean mesh, and what it says about the mesh. About 20 seconds.
"""
import re
import sys
from pathlib import Path

root = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(root / "tools/GHOST"), str(root)]
import numpy as np

from tests import test_assembly_features as shared
from ghost_backend.geometry.surface import TriangleSurface

UNITS = {"meters": 1.0, "millimeters": 1e3, "inches": 1.0 / 0.0254}


class Vehicle(shared.BuildFiles):
    def runTest(self):
        pass

    def built(self, mesh, units="meters", shift=(0.0, 0.0, 0.0), **options):
        shared.write_stl(self.dir / "box.stl", (np.concatenate(mesh) + shift) * UNITS[units])
        x, y, z = np.add([0.6, 0.0, 0.13], shift) * UNITS[units]
        half = 0.05 * UNITS[units]
        shared.write_lines(self.dir / "lines.csv", [["pod", "seam", 1, x, y - half, z, x, y + half, z, 0, 0, 1, 0, 0, 1]])
        for old in self.dir.glob("vehicle*.grim"):
            old.unlink()
        plan = self.plan(self.base, surface_units=units, coordinate_units=units, **options)
        return shared.amplitude(self.features(plan)), [str(text) for text in plan.validation_warnings]


def split(triangles, times):
    """Every triangle cut into four, ``times`` times."""
    for _ in range(times):
        a, b, c = np.moveaxis(triangles, 1, 0)
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        triangles = np.concatenate([np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return triangles


def finer(triangles, times):
    """Every triangle cut into three at its middle, so that the sides it shares with others stay whole."""
    for _ in range(times):
        a, b, c = np.moveaxis(triangles, 1, 0)
        m = (a + b + c) / 3
        triangles = np.concatenate([np.stack(t, 1) for t in ((a, b, m), (b, c, m), (c, a, m))])
    return triangles


v = Vehicle()
v.setUp()
v.base = v.body("body.grim", np.arange(0.0, 360.0, 30.0))
box, pod = shared.box(), np.array([0.6, 0.0, 0.0]) + shared.box((0.12, 0.3, 0.26))
turned = lambda mesh: mesh[:, ::-1]
clean = v.built([box, pod])[0]
top = np.isclose(pod[..., 2], 0.13).all(axis=1)
bottom = np.isclose(pod[..., 2], -0.13).all(axis=1)
hull = split(pod[~bottom], 1)                                  # open below, drawn right
one_side = np.isclose(hull[..., 0], 0.66).all(axis=1)
# A flap welded to nothing: a thin sheet drawn from both sides, bent and tilted.
grid = np.stack(np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9), indexing="ij"), -1).reshape(-1, 2)
sheet = np.stack([0.3 * grid[:, 0] + 0.1 * grid[:, 1], 0.4 * grid[:, 1], 0.05 * np.sin(3 * grid[:, 0]) + 0.13 * grid[:, 1]], 1) + [-0.9, 0.2, 0.3]
cells = [(i * 9 + j, i * 9 + 9 + j, i * 9 + 10 + j, i * 9 + 1 + j) for i in range(8) for j in range(8)]
sheet = np.array([sheet[list(t)] for a, b, c, d in cells for t in ((a, b, c), (a, c, d))])
cases = {
    "clean": ([box, pod], {}),
    "pod mirrored, so drawn inside out": ([box, turned(pod)], {}),
    "same in millimeters, 9 m from the origin": ([box, turned(pod)], dict(units="millimeters", shift=(2.0, 9.0, 1.0))),
    "same in inches": ([box, turned(pod)], dict(units="inches", shift=(0.0, 12.7, 0.0))),
    "hollow box, inner skin drawn as CAD does": ([box, turned(0.8 * box), pod], {}),
    "hollow pod": ([box, pod, turned(0.8 * (pod - [0.6, 0, 0]) + [0.6, 0, 0])], {}),
    "a sheet drawn from both sides beside it": ([box, pod, sheet, turned(sheet)], {}),
    "a flat plate drawn from both sides": ([box, pod, np.array([-0.9, 0.2, 0.3]) + shared.box((0.31, 0.47, 0.0))[:4]], {}),
    "pod open below, right": ([box, hull], {}),
    "open pod, one side drawn the wrong way": ([box, hull[~one_side], turned(hull[one_side])], {}),
    "open pod, that side finely meshed": ([box, hull[~one_side], turned(finer(hull[one_side], 2))], {}),
    "the same with Flip mesh normals": ([box, hull[~one_side], turned(finer(hull[one_side], 2))], dict(flip_surface_normals=True)),
    "pod standing on the box, sharing a face": ([box, np.array([0.6, 0, 0.0]) + shared.box((0.12, 0.3, 0.26)), np.array([0.6, 0, -0.23]) + shared.box((0.12, 0.3, 0.2))], {}),
    "same, the pod inside out": ([box, turned(pod), np.array([0.6, 0, -0.23]) + shared.box((0.12, 0.3, 0.2))], {}),
}
for name, (mesh, options) in cases.items():
    try:
        found, said = v.built(mesh, **options)
        off = np.abs(np.abs(found) - np.abs(clean)).max() / np.abs(clean).max()
        result = f"difference {off:.1e}"
    except ValueError as exc:
        result, said = "REFUSED: " + re.sub(r"^.*?line \d+ ", "", str(exc))[:95], []
    about = [text for text in said if re.search(r"triangle|wind|wound|orient|open|boundary|normals|duplicate|manifold|inward", text)]
    print(f"{name:45s} {result}")
    for text in about:
        print(f"{'':12s}says: {text[:230]}")
v.doCleanups()
