"""round_fins.py EDGES FOLDER [size=2] [smallest=.1] [tag=…]

The finned rocket of PO_full_wave_trial/cad.py with a half-round front edge on its fins, 0.197 in thick, as one exact
solid, meshed as in meshes.py: how many triangles a small rounding takes. Blocks nose, body and fins; meters.
Environment: PRODUCT, CSG and GMSH as in PO_full_wave_trial/places.py.
"""
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "PO_full_wave_trial"))
import places                                                       # noqa: E402,F401
import cad                                                          # noqa: E402
import gmsh                                                         # noqa: E402
from GRIM_Backend.tests.test_assembly_surface_files import write_exodus     # noqa: E402

option = dict(each.split("=") for each in sys.argv[3:])
thick = 0.197
g = gmsh.model.occ
gmsh.initialize()
gmsh.option.setNumber("General.Terminal", 0)
line = cad.build("codex")[0]
p = [g.addPoint(r, 0, z) for r, z in line]
around = [g.addSpline(p[:19])] + [g.addLine(p[i], p[i + 1]) for i in range(18, len(p) - 1)] + [g.addLine(p[-1], p[0])]
turned = g.revolve([(2, g.addPlaneSurface([g.addCurveLoop(around)]))], 0, 0, 0, 0, 0, 1, 2 * math.pi)
q = 0.5                                                             # the root goes on into the body, along the fin's lines
rear, front = 2 + (2 - 0.667) * q, 8 + (8 - 3.667) * q
inner, tip, tip_rear, tip_front = 3.4 - 3 * q, 6.4, 0.667, 3.667
fins = []
for turn in (12, 102, 192, 282):
    along = np.array([tip - inner, tip_front - front])
    along /= np.linalg.norm(along)
    back = np.array([along[1], -along[0]])
    back = back if back[1] < 0 else -back
    a = np.array([inner, front]) + back * thick / 2 - along         # the axis of the half cylinder in front, 1 in longer
    b = np.array([tip, tip_front]) + back * thick / 2 + along       # at both ends, and then cut like the fin
    slope = (tip_rear - rear) / (tip - inner)
    corners = [g.addPoint(r, -thick / 2, z) for r, z in
               ((a[0], rear + slope * (a[0] - inner)), (b[0], rear + slope * (b[0] - inner)), tuple(b), tuple(a))]
    flat = g.addPlaneSurface([g.addCurveLoop([g.addLine(corners[i], corners[(i + 1) % 4]) for i in range(4)])])
    slab = [each for each in g.extrude([(2, flat)], 0, thick, 0) if each[0] == 3]
    rod = [(3, g.addCylinder(a[0], 0, a[1], b[0] - a[0], 0, b[1] - a[1], thick / 2))]
    fin, _ = g.fuse(slab, rod)
    fin, _ = g.intersect(fin, [(3, g.addBox(inner, -2, -5, tip - inner, 4, 30))])
    g.rotate(fin, 0, 0, 0, 0, 0, 1, math.radians(turn))
    fins += fin
g.fuse([each for each in turned if each[0] == 3], fins)
g.synchronize()
solid = gmsh.model.getEntities(3)
for key, value in {"MeshSizeMin": float(option.get("smallest", 0.1)), "MeshSizeMax": float(option.get("size", 2)),
                   "MeshSizeExtendFromBoundary": 1, "MeshSizeFromPoints": 0, "Algorithm": 6,
                   "MeshSizeFromCurvature": int(sys.argv[1])}.items():
    gmsh.option.setNumber("Mesh." + key, value)
gmsh.model.mesh.generate(2)
ids, xyz, _ = gmsh.model.mesh.getNodes()
at = np.zeros(int(ids.max()) + 1, int)
at[ids.astype(int)] = np.arange(len(ids))
t = np.concatenate([xyz.reshape(-1, 3)[at[nodes.astype(int)]].reshape(-1, 3, 3)
                    for _, face in gmsh.model.getBoundary(solid, oriented=False)
                    for kind, nodes in zip(*[gmsh.model.mesh.getElements(2, face)[i] for i in (0, 2)]) if kind == 2])
gmsh.finalize()
r, z = np.hypot(t[..., 0], t[..., 1]), t[..., 2]
outline = np.array(line)[::-1][1:]
on = (np.abs(r - np.interp(z, outline[:, 1], outline[:, 0])) < 2e-2).all(1) | (np.abs(z) < 1e-6).all(1)
block = np.where(on & (z > 72 - 1e-4).all(1), 0, np.where(on, 1, 2))
points, corners = np.unique(np.round(t.reshape(-1, 3), 9), axis=0, return_inverse=True)
corners = corners.reshape(-1, 3)
folder = pathlib.Path(sys.argv[2])
folder.mkdir(parents=True, exist_ok=True)
out = folder / f"round_{sys.argv[1]}{option.get('tag', '')}"
np.save(f"{out}.npy", t * 0.0254)
write_exodus(f"{out}.exo", points * 0.0254 @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]),
             [(i + 1, "TRI3", corners[block == i]) for i in range(3)], ["nose", "body", "fins"])
print(f"rounded fins, {sys.argv[1]} edges, smallest {option.get('smallest', 0.1)} in: {len(t):,} triangles (nose "
      f"{np.sum(block == 0):,}, body {np.sum(block == 1):,}, fins {np.sum(block == 2):,}), {len(solid)} solid")
