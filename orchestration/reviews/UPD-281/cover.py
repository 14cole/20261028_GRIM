"""cover.py mesh FOLDER                          environment GMSH, LD_LIBRARY_PATH (gmsh 5)
cover.py looks CHECKOUT,CHECKOUT[,...] FOLDER [CASE,...]

The limit that UPD-281 names: a low cover along the tube whose sides are beveled by 45 degrees can lose its edges,
because its sides face as the skin does and lie close to it. How much does that change? The body of the finned rocket,
96 in long and 8 in wide, with a cover 60 in long and half an inch wide on top, in irregular triangles by the mesh table. "looks"
solves it with "Solve the round body with GHOST" in each checkout, 361 azimuths at elevation 0 and at 20 degrees, and up
to 1 GHz with GRIM's Full wave besides, which says which of them is closest. Runs that are there already aren't repeated.
"""
import json
import math
import os
import pathlib
import subprocess
import sys

import numpy as np

ROWS = {"1": (23, 1.25, 0.3), "3": (40, 0.8, 0.2), "10": (72, 0.45, 0.1)}
CASES = {f"{high:g}_{row}": (high, row) for row in ROWS for high in (0.05, 0.09, 0.15, 0.3)}
AZ = np.arange(-90.0, 90.01, 0.5)
HALF = float(os.environ.get("HALF", 0.25))      # half the width of its top, in inches; only for "mesh"


def mesh(folder, case):
    sys.path.insert(0, os.environ["GMSH"])
    import gmsh
    high, row = CASES[case]
    edges, size, least = ROWS[row]
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    g = gmsh.model.occ
    wide, long, tip = 4.0, 24.0, 96.0
    arc = (wide * wide + long * long) / (2 * wide)
    p = [g.addPoint(r, 0, z) for r, z in ((0, tip), (wide, tip - long), (wide, 10), (8 / 3, 0), (0, 0))]
    center = g.addPoint(wide - arc, 0, tip - long)
    around = [g.addCircleArc(p[0], center, p[1])] + [g.addLine(p[i], p[(i + 1) % 5]) for i in range(1, 5)]
    body = g.revolve([(2, g.addPlaneSurface([g.addCurveLoop(around)]))], 0, 0, 0, 0, 0, 1, 2 * math.pi)
    # its top at the height above the tube, its sides down at 45 degrees into the tube
    deep = high + 0.3
    flat = [(wide + high, -HALF), (wide + high, HALF), (wide + high - deep, HALF + deep), (wide + high - deep, -HALF - deep)]
    q = [g.addPoint(x, y, 11.0) for x, y in flat]
    made = g.extrude([(2, g.addPlaneSurface([g.addCurveLoop([g.addLine(q[i], q[(i + 1) % 4]) for i in range(4)])]))], 0, 0, 60.0)
    g.fuse([each for each in body if each[0] == 3], [each for each in made if each[0] == 3])
    g.synchronize()
    for key, value in {"MeshSizeMin": least, "MeshSizeMax": size, "MeshSizeExtendFromBoundary": 1, "MeshSizeFromPoints": 0,
                       "Algorithm": 5, "MeshSizeFromCurvature": edges}.items():
        gmsh.option.setNumber("Mesh." + key, value)
    solid = gmsh.model.getEntities(3)
    gmsh.model.mesh.generate(2)
    ids, xyz, _ = gmsh.model.mesh.getNodes()
    at = np.zeros(int(ids.max()) + 1, int)
    at[ids.astype(int)] = np.arange(len(ids))
    t = [xyz.reshape(-1, 3)[at[nodes.astype(int)]].reshape(-1, 3, 3)
         for _, face in gmsh.model.getBoundary(solid, oriented=False)
         for kind, nodes in zip(*[gmsh.model.mesh.getElements(2, face)[i] for i in (0, 2)]) if kind == 2]
    np.save(folder / f"cover_{case}.npy", np.concatenate(t))
    print(f"{case}: {len(solid)} solid, {sum(map(len, t)):,} triangles", flush=True)
    gmsh.finalize()


def one(tree, folder, case, way, file):
    """Levels of one mesh in one checkout, and how much edge along the body counts."""
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
    import struct
    import tempfile
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation import mesh_estimate as m
    from GRIM_Backend.po.calculation.round_body import find_round_body
    row = CASES[case][1]
    t = np.load(folder / f"cover_{case}.npy") @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])
    work = pathlib.Path(tempfile.mkdtemp())
    rows = np.zeros(len(t), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    rows["v"] = t
    (work / "a.stl").write_bytes(b"\0" * 80 + struct.pack("<I", len(t)) + rows.tobytes())
    said = m.estimate_body_from_mesh(str(work / "a.stl"), units="inches", output_grim=str(work / "a.grim"),
                                     frequencies_ghz=[float(row)], azimuths_deg=list(AZ), elevations_deg=[0.0, 20.0], **{way: True})
    shape = m.MeshShape(m.to_axis_frame(t * 0.0254))
    edges, body = m.MeshBody(shape, bounces=1).edges_at([float(row)]), find_round_body(shape.triangles, shape.skin)
    if hasattr(m, "_real_edges"):
        edges = m._real_edges(edges, body, shape.triangles)
    lengthwise = edges.length[np.abs(edges.along @ body.axis) > 0.99].sum() / 0.0254
    rcs = np.abs(np.asarray(RcsGrid.load(said["output"]).rcs)[:, :, 0, :2])
    np.savez(file, level=20 * np.log10(np.maximum(rcs, 1e-30)), lengthwise=lengthwise)


def looks(trees, folder, cases):
    for case in cases:
        high, row = CASES[case]
        runs = [(tree, "round_body") for tree in trees] + [(trees[-1], "full_wave")] * (float(row) <= 1)
        files = [folder / (f"{case}_full_wave.npz" if way == "full_wave" else f"{tree.name}_{case}_{way}.npz") for tree, way in runs]
        for (tree, way), file in zip(runs, files):
            if not file.exists():
                subprocess.run([sys.executable, "-W", "ignore", __file__, "one", str(tree), str(folder), case, way, str(file)], check=True)
        found = [np.load(file) for file in files]
        levels = np.stack([each["level"] for each in found[:len(trees)]])
        seen = levels.max(axis=0) > -40
        apart = np.abs(levels - levels[0])[:, seen]
        print(f"{high:g} in high, {row} GHz, {seen.sum()} looks above -40 dBsm", flush=True)
        for tree, each, change in zip(trees, found, apart):
            told = f"  {tree.name}: edges along the body {each['lengthwise']:.0f} in; changed by {change.max():.2f} dB at most, {100 * np.mean(change > 1):.1f}% by more than 1"
            for full in found[len(trees):]:
                there = full["level"] > -40
                off = np.abs(each["level"] - full["level"])[there]
                told += f"; against Full wave {100 * np.mean(off < 3):.1f}% within 3 dB, {100 * np.mean(off < 1):.1f}% within 1, most {off.max():.1f}"
            print(told, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "mesh":
        if len(sys.argv) > 3:
            mesh(pathlib.Path(sys.argv[2]), sys.argv[3])
        else:
            for each in CASES:
                subprocess.run([sys.executable, __file__, "mesh", sys.argv[2], each], timeout=200)
    elif sys.argv[1] == "one":
        one(pathlib.Path(sys.argv[2]).resolve(), pathlib.Path(sys.argv[3]), *sys.argv[4:7])
    else:
        looks([pathlib.Path(each).resolve() for each in sys.argv[2].split(",")], pathlib.Path(sys.argv[3]),
              sys.argv[4].split(",") if len(sys.argv) > 4 else list(CASES))
