"""real_edges.py mesh FOLDER [CASE]              environment GMSH, LD_LIBRARY_PATH (gmsh 5)
real_edges.py counts AFTER FOLDER [CASE,...]
real_edges.py looks AFTER FOLDER GHZ CASE[,...]

What does the rule of UPD-281 take from real edges that lie close to the round skin, in irregular triangles by the mesh
table? A tube 8 in wide and 96 in long with a flat milled into its side over 30 in, 1.5, 3 and 5 in wide: the long edges
turn by 11, 22 and 39 degrees. "counts" lists how much of these two edges PO takes, and how much the rule leaves. "looks"
solves with "Solve the round body with GHOST" as it is and with the taken ones put back: elevations 0, 30 and 60.
"""
import math
import os
import pathlib
import struct
import subprocess
import sys
import tempfile

import numpy as np

ROWS = {"3": (40, 0.8, 0.2), "6": (60, 0.5, 0.15), "10": (72, 0.45, 0.1), "18": (103, 0.3, 0.07),
        "3fine": (40, 0.8, 0.2), "10fine": (72, 0.45, 0.1)}         # by the rows for 3 and 10 GHz, but 0.15 in along the flat
WIDTHS = (1.5, 3.0, 5.0)
CASES = {f"flat{wide:g}_{row}": (wide, row) for row in ROWS for wide in WIDTHS}
AZ = np.arange(-90.0, 90.01, 1.0)
IN, RADIUS = 0.0254, 4.0


def mesh(folder, case):
    sys.path.insert(0, os.environ["GMSH"])
    import gmsh
    wide, row = CASES[case]
    edges, size, least = ROWS[row]
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    g, deep = gmsh.model.occ, math.sqrt(RADIUS ** 2 - wide ** 2 / 4)
    g.cut([(3, g.addCylinder(0, 0, 0, 0, 0, 96, RADIUS))], [(3, g.addBox(deep, -6, 40, 6, 12, 30))])
    g.synchronize()
    for key, value in {"MeshSizeMin": least, "MeshSizeMax": size, "MeshSizeExtendFromBoundary": 1, "MeshSizeFromPoints": 0,
                       "Algorithm": 5, "MeshSizeFromCurvature": edges}.items():
        gmsh.option.setNumber("Mesh." + key, value)
    if row.endswith("fine"):                                   # 0.15 in beside its two long edges, growing from there
        field, near = gmsh.model.mesh.field, [tag for dim, tag in gmsh.model.getEntitiesInBoundingBox(deep - .01, -6, 39.9, deep + .01, 6, 70.1, 1)
                                              if gmsh.model.occ.getMass(dim, tag) > 29]
        gmsh.option.setNumber("Mesh.MeshSizeMin", min(least, 0.15))
        gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
        field.add("Distance", 1)
        field.setNumbers(1, "CurvesList", near)
        field.setNumber(1, "Sampling", 400)
        field.add("Threshold", 2)
        for key, value in {"InField": 1, "SizeMin": 0.15, "SizeMax": size, "DistMin": 0.1, "DistMax": 3 * size}.items():
            field.setNumber(2, key, value)
        field.setAsBackgroundMesh(2)
    solid = gmsh.model.getEntities(3)
    gmsh.model.mesh.generate(2)
    ids, xyz, _ = gmsh.model.mesh.getNodes()
    at = np.zeros(int(ids.max()) + 1, int)
    at[ids.astype(int)] = np.arange(len(ids))
    t = [xyz.reshape(-1, 3)[at[nodes.astype(int)]].reshape(-1, 3, 3)
         for _, face in gmsh.model.getBoundary(solid, oriented=False)
         for kind, nodes in zip(*[gmsh.model.mesh.getElements(2, face)[i] for i in (0, 2)]) if kind == 2]
    np.save(folder / f"{case}.npy", np.concatenate(t))
    print(f"{case}: {len(solid)} solid, {sum(map(len, t)):,} triangles", flush=True)
    gmsh.finalize()


def drawn(folder, case):
    return np.load(folder / f"{case}.npy") @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])


def long_edges(edges, wide, m):
    """Which pieces lie on the two long edges of the flat."""
    at = edges.middle / IN @ m.to_axis_frame(np.eye(3)).T @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]).T
    deep = math.sqrt(RADIUS ** 2 - wide ** 2 / 4)
    return (np.abs(at[:, 0] - deep) < 0.01) & (np.abs(np.abs(at[:, 1]) - wide / 2) < 0.01) & (at[:, 2] > 40.01) & (at[:, 2] < 69.99)


def counts(folder, cases):
    from GRIM_Backend.po.calculation import mesh_estimate as m
    from GRIM_Backend.po.calculation.round_body import find_round_body
    for case, (wide, row) in CASES.items():
        if case in cases and (folder / f"{case}.npy").exists():
            shape = m.MeshShape(m.to_axis_frame(drawn(folder, case) * IN))
            taken = m.MeshBody(shape, bounces=1).edges_at([float(row.removesuffix("fine"))])
            kept = m._real_edges(taken, find_round_body(shape.triangles, shape.skin), shape.triangles)
            before, after = (each.length[long_edges(each, wide, m)].sum() / IN for each in (taken, kept))
            turn = np.degrees(taken.angle[long_edges(taken, wide, m)] - np.pi)
            print(f"{case}: {len(shape.triangles):,} triangles; of 60 in of long edges PO takes {before:.1f}, the rule leaves {after:.1f}"
                  + (f" (turning by {turn.min():.0f} to {turn.max():.0f} degrees)" if len(turn) else ""), flush=True)


def solve(folder, ghz, case, back):
    """Levels of one mesh, with the taken ones of the two long edges put back if asked."""
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation import mesh_estimate as m
    rule, wide = m._real_edges, CASES[case][0]

    def with_them(edges, body, triangles):
        kept, real = rule(edges, body, triangles), long_edges(edges, wide, m)
        gone = real & ~np.isin(np.round(edges.middle, 9).view([("", float)] * 3).ravel(), np.round(kept.middle, 9).view([("", float)] * 3).ravel())
        return type(edges)(*(np.concatenate([a, b[gone]]) for a, b in zip(kept[:-2], edges[:-2])), *edges[-2:])

    m._real_edges = with_them if back else rule
    t, work = drawn(folder, case), pathlib.Path(tempfile.mkdtemp())
    rows = np.zeros(len(t), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    rows["v"] = t
    (work / "a.stl").write_bytes(b"\0" * 80 + struct.pack("<I", len(t)) + rows.tobytes())
    said = m.estimate_body_from_mesh(str(work / "a.stl"), units="inches", output_grim=str(work / "a.grim"), frequencies_ghz=[ghz],
                                     azimuths_deg=list(AZ), elevations_deg=[0.0, 30.0, 60.0], round_body=True)
    m._real_edges = rule
    return 20 * np.log10(np.maximum(np.abs(np.asarray(RcsGrid.load(said["output"]).rcs)[:, :, 0, :2]), 1e-30))


def looks(folder, ghz, cases):
    for case in cases:
        here, back = (solve(folder, ghz, case, way) for way in (False, True))
        seen = np.maximum(here, back) > -40
        apart = np.abs(here - back)
        print(f"{case} at {ghz:g} GHz, {seen.sum()} looks above -40 dBsm: without the taken edges {apart[seen].max():.2f} dB at most, "
              f"{100 * np.mean(apart[seen] > 1):.1f}% by more than 1 dB, {100 * np.mean(apart[seen] > 3):.1f}% by more than 3; by elevation "
              f"{' / '.join(f'{apart[:, i][seen[:, i]].max():.2f}' for i in range(3))} dB", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "mesh":
        if len(sys.argv) > 3:
            mesh(pathlib.Path(sys.argv[2]), sys.argv[3])
        else:
            for each in CASES:
                subprocess.run([sys.executable, __file__, "mesh", sys.argv[2], each], timeout=200)
    else:
        sys.path[:0] = [str(pathlib.Path(sys.argv[2]).resolve()), str(pathlib.Path(sys.argv[2]).resolve() / "tools/GHOST")]
        where = pathlib.Path(sys.argv[3])
        if sys.argv[1] == "counts":
            counts(where, sys.argv[4].split(",") if len(sys.argv) > 4 else list(CASES))
        else:
            looks(where, float(sys.argv[4]), sys.argv[5].split(","))
