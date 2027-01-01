"""round_po.py mesh FOLDER EDGES[,…] [size=2] [smallest=.02] [method=frontal|delaunay|adapt]   environment GMSH
round_po.py exact CHECKOUT FOLDER GHZ
round_po.py po CHECKOUT FOLDER GHZ EDGES[,…] [box]

How fine a mesh PO needs: the round body of the finned rocket alone, 96 in long, 8 in across, with a pointed nose and a
boat tail, bare metal, 361 azimuths at elevation 0. PO, or with "box" PO and "Solve the round body with GHOST", from
meshes with so many triangle sides around a full turn against GHOST's exact solution of the true shape.
"""
import math
import os
import pathlib
import struct
import sys
import tempfile
import time

import numpy as np

WIDE, LONG, TIP = 4.0, 24.0, 96.0                                   # radius, length of the nose, its tip, in
ARC = (WIDE * WIDE + LONG * LONG) / (2 * WIDE)
AZ = np.arange(-90.0, 90.01, 0.5)
option = dict(each.split("=") for each in sys.argv[2:] if "=" in each)


def level(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10 * np.log10(4 * np.pi)


def mesh(folder, several):
    sys.path.insert(0, os.environ["GMSH"])
    import gmsh
    g = gmsh.model.occ
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    for edges in several.split(","):
        gmsh.clear()
        p = [g.addPoint(r, 0, z) for r, z in ((0, TIP), (WIDE, TIP - LONG), (WIDE, 10), (8 / 3, 0), (0, 0))]
        center = g.addPoint(WIDE - ARC, 0, TIP - LONG)
        around = [g.addCircleArc(p[0], center, p[1])] + [g.addLine(p[i], p[(i + 1) % 5]) for i in range(1, 5)]
        g.revolve([(2, g.addPlaneSurface([g.addCurveLoop(around)]))], 0, 0, 0, 0, 0, 1, 2 * math.pi)
        g.synchronize()
        for key, value in {"MeshSizeMin": float(option.get("smallest", 0.02)), "MeshSizeMax": float(option.get("size", 2)),
                           "MeshSizeExtendFromBoundary": 1, "MeshSizeFromPoints": 0,
                           "Algorithm": {"adapt": 1, "delaunay": 5, "frontal": 6}[option.get("method", "frontal")],
                           "MeshSizeFromCurvature": int(edges)}.items():
            gmsh.option.setNumber("Mesh." + key, value)
        solid = gmsh.model.getEntities(3)
        gmsh.model.mesh.generate(2)
        ids, xyz, _ = gmsh.model.mesh.getNodes()
        at = np.zeros(int(ids.max()) + 1, int)
        at[ids.astype(int)] = np.arange(len(ids))
        t = [xyz.reshape(-1, 3)[at[nodes.astype(int)]].reshape(-1, 3, 3)
             for _, face in gmsh.model.getBoundary(solid, oriented=False)
             for kind, nodes in zip(*[gmsh.model.mesh.getElements(2, face)[i] for i in (0, 2)]) if kind == 2]
        np.save(folder / f"body_{edges}.npy", np.concatenate(t))
        print(f"{edges} edges: {sum(map(len, t)):,} triangles", flush=True)
    gmsh.finalize()


def exact(tree, folder, ghz):
    sys.argv = ["bodies", str(tree), str(folder)]
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "checks/full_wave"))
    import bodies
    s = np.linspace(0, 1, 161)
    nose = np.sqrt(ARC * ARC - (LONG * (1 - s)) ** 2) + WIDE - ARC
    nose[0], nose[-1] = 0.0, WIDE
    line = [(r * 0.0254, z * 0.0254) for r, z in
            [*zip(nose.tolist(), (TIP - LONG * s).tolist()), (WIDE, 10.0), (8 / 3, 0.0), (0.0, 0.0)]]
    begun = time.time()
    np.savez(folder / f"exact_{ghz:g}.npz", F=bodies.round_field(line, [ghz], AZ, 0 * AZ)[:, 0])
    print(f"exact, {ghz:g} GHz: {time.time() - begun:.0f} s", flush=True)


def po(folder, ghz, several, box):
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    right, work = level(np.load(folder / f"exact_{ghz:g}.npz")["F"]), pathlib.Path(tempfile.mkdtemp())
    for edges in several.split(","):
        t = np.load(folder / f"body_{edges}.npy") @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])
        rows = np.zeros(len(t), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
        rows["v"] = t
        (work / "a.stl").write_bytes(b"\0" * 80 + struct.pack("<I", len(t)) + rows.tobytes())
        begun = time.time()
        said = estimate_body_from_mesh(str(work / "a.stl"), units="inches", output_grim=str(work / f"{edges}.grim"),
                                       frequencies_ghz=[ghz], azimuths_deg=list(AZ), elevations_deg=[0.0], round_body=box)
        found = level(np.asarray(RcsGrid.load(said["output"]).rcs)[:, 0, 0, :2] / np.sqrt(4 * np.pi))
        off, seen, strong = np.abs(found - right), right > -40, right > -20
        print(f"{'check box' if box else 'PO alone'}, {ghz:g} GHz, {edges} edges, {len(t):,} triangles: of {seen.sum()} looks "
              f"above -40 dBsm {100 * np.mean(off[seen] < 3):.1f}% within 3 dB, {100 * np.mean(off[seen] < 1):.1f}% within 1, "
              f"most {off[seen].max():.1f} dB; above -20 dBsm {100 * np.mean(off[strong] < 3):.1f}%, most "
              f"{off[strong].max():.1f} dB; {time.time() - begun:.0f} s", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "mesh":
        mesh(pathlib.Path(sys.argv[2]), sys.argv[3])
    else:
        tree = pathlib.Path(sys.argv[2]).resolve()
        sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
        if sys.argv[1] == "exact":
            exact(tree, pathlib.Path(sys.argv[3]), float(sys.argv[4]))
        else:
            po(pathlib.Path(sys.argv[3]), float(sys.argv[4]), sys.argv[5], "box" in sys.argv)
