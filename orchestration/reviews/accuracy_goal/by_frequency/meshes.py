"""meshes.py NAME EDGES[,EDGES…] FOLDER [size=2] [smallest=.1] [tag=…]

One of the vehicles of PO_full_wave_trial/cad.py as an exact solid, meshed by gmsh the way Cubit's scheme TriMesh does
it: so many triangle sides around a full turn of any curve (180 over the geometry approximation angle), none longer
than size and hardly any shorter than smallest, in inches. Written to FOLDER as NAME_EDGES.exo with the blocks nose,
body and fins (meters, nose toward +y as the PO Solver tab has it) and as .npy (meters, nose toward +z).
Environment: PRODUCT, CSG and GMSH as in PO_full_wave_trial/places.py.
"""
import pathlib
import sys

import numpy as np

here = pathlib.Path(__file__).resolve()
trial = here.parents[2] / "PO_full_wave_trial"
sys.path.insert(0, str(trial))
import places                                                       # noqa: E402,F401
import cad                                                          # noqa: E402
from GRIM_Backend.tests.test_assembly_surface_files import write_exodus     # noqa: E402

option = dict(each.split("=") for each in sys.argv[4:])
size, smallest, tag = float(option.get("size", 2)), float(option.get("smallest", 0.1)), option.get("tag", "")
source = (trial / "gm.py").read_text()
for old, new in (("'Mesh.MeshSizeMin': size_in * .999", f"'Mesh.MeshSizeMin': {smallest}"),
                 ("'Mesh.MeshSizeExtendFromBoundary': 0", "'Mesh.MeshSizeExtendFromBoundary': 1"),
                 ("'Mesh.MeshSizeFromCurvature': 0", "'Mesh.MeshSizeFromCurvature': EDGES")):
    assert source.count(old) == 1, old
    source = source.replace(old, new)
mesher = {"__name__": "gm", "__file__": str(trial / "gm.py")}
exec(compile(source, "gm.py", "exec"), mesher)

name, folder = sys.argv[1], pathlib.Path(sys.argv[3])
folder.mkdir(parents=True, exist_ok=True)
line = np.array(cad.build(name)[0])
outline = line[::-1][np.r_[True, np.diff(line[::-1, 1]) > 1e-9]]
outline[0, 0] = line[line[:, 1] == line[:, 1].min(), 0].max()       # the flat rear ends at its rim, not at the axis
widest = line[:, 0].max()
shoulder = max(z for r, z in line if abs(r - widest) < 1e-9)        # where the nose ends
for edges in sys.argv[2].split(","):
    mesher["EDGES"] = int(edges)
    t, solids, _ = mesher["make"](name, size)                       # inches, nose toward +z
    r, z = np.hypot(t[..., 0], t[..., 1]), t[..., 2]
    on = (np.abs(r - np.interp(z, outline[:, 1], outline[:, 0])) < 2e-2).all(1) | (np.abs(z) < 1e-6).all(1)
    block = np.where(on & (z > shoulder - 1e-4).all(1), 0, np.where(on, 1, 2))
    points, corners = np.unique(np.round(t.reshape(-1, 3), 9), axis=0, return_inverse=True)
    corners = corners.reshape(-1, 3)
    sides = np.sort(np.stack([corners, np.roll(corners, -1, 1)], 2).reshape(-1, 2), 1)
    sides, shared = np.unique(sides, axis=0, return_counts=True)
    rim = (np.abs(points[:, 2]) < 1e-6) & (np.abs(np.hypot(points[:, 0], points[:, 1]) - outline[0, 0]) < 1e-4)
    out = folder / f"{name}_{edges}{tag}"
    np.save(f"{out}.npy", t * 0.0254)
    write_exodus(f"{out}.exo", points * 0.0254 @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]),
                 [(i + 1, "TRI3", corners[block == i]) for i in range(3)], ["nose", "body", "fins"])
    length = np.linalg.norm(t - np.roll(t, 1, 1), axis=2)
    print(f"{name}, {edges} edges: {len(t):,} triangles (nose {np.sum(block == 0):,}, body {np.sum(block == 1):,}, fins "
          f"{np.sum(block == 2):,}), {solids} solid, open sides {(shared != 2).sum()}, {rim[sides].all(1).sum()} edges on "
          f"the rear rim, sides {length.min():.3f} to {length.max():.2f} in", flush=True)
