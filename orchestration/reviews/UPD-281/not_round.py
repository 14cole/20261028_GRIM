"""not_round.py mesh FOLDER                       environment GMSH, LD_LIBRARY_PATH (gmsh 5)
not_round.py edges AFTER FOLDER
not_round.py looks BEFORE AFTER FOLDER GHZ [BODY,...]

Does the rule of UPD-281 take real edges from bodies that are round only in part? A tube 8 in wide and 96 in long

  chisel   its first 16 in cut by two planes that meet in a ridge across the axis
  scarf    its rear end cut at 45 degrees
  hatch    with a flat 3 in wide and 30 in long milled into its side
  recess   with a recess 0.05 in deep, 3 in wide and 30 in long, that follows the round skin

in irregular triangles by the mesh table. "edges" lists what the rule takes out, by how far it turns. "looks" compares
"Solve the round body with GHOST" before and after with GRIM's Full wave: elevations 0 and 20, 181 azimuths each.
"""
import math
import os
import pathlib
import struct
import subprocess
import sys
import tempfile

import numpy as np

ROWS = {"1": (23, 1.25, 0.3), "2": (33, 0.9, 0.2), "3": (40, 0.8, 0.2), "10": (72, 0.45, 0.1)}
BODIES = ("chisel", "scarf", "hatch", "recess")
AZ = np.arange(-90.0, 90.01, 1.0)
WIDE, TIP = 4.0, 96.0


def mesh(folder, case):
    sys.path.insert(0, os.environ["GMSH"])
    import gmsh
    name, row = case.split("_")
    edges, size, least = ROWS[row]
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    g = gmsh.model.occ

    def prism(points, axis, start, long):
        """A polygon in the plane across one axis, drawn along it."""
        put = {"y": lambda a, b: (a, start, b), "z": lambda a, b: (a, b, start)}[axis]
        q = [g.addPoint(*put(a, b)) for a, b in points]
        lines = [g.addLine(q[i], q[(i + 1) % len(q)]) for i in range(len(q))]
        made = g.extrude([(2, g.addPlaneSurface([g.addCurveLoop(lines)]))], *((0, long, 0) if axis == "y" else (0, 0, long)))
        return [each for each in made if each[0] == 3]

    body = [(3, g.addCylinder(0, 0, 0, 0, 0, TIP, WIDE))]
    if name == "chisel":
        g.cut(body, prism([(0, TIP), (WIDE + 1, TIP - 16 * (WIDE + 1) / WIDE), (WIDE + 1, TIP + 1), (0, TIP + 1)], "y", -6, 12)
              + prism([(0, TIP), (-WIDE - 1, TIP - 16 * (WIDE + 1) / WIDE), (-WIDE - 1, TIP + 1), (0, TIP + 1)], "y", -6, 12))
    elif name == "scarf":
        g.cut(body, prism([(-WIDE - 1, -1), (WIDE + 1, -1), (WIDE + 1, 2 * WIDE + 1), (-WIDE, 0), (-WIDE - 1, 0)], "y", -6, 12))
    elif name == "hatch":
        deep = math.sqrt(WIDE * WIDE - 1.5 * 1.5)
        g.cut(body, prism([(deep, -3), (WIDE + 1, -3), (WIDE + 1, 3), (deep, 3)], "z", 40, 30))
    else:
        outer, inner = g.addCylinder(0, 0, 40, 0, 0, 30, WIDE + 1), g.addCylinder(0, 0, 40, 0, 0, 30, WIDE - 0.05)
        ring, _ = g.cut([(3, outer)], [(3, inner)])
        part, _ = g.intersect(ring, prism([(0, -1.5), (WIDE + 2, -1.5), (WIDE + 2, 1.5), (0, 1.5)], "z", 39, 32))
        g.cut(body, part)
    g.synchronize()
    for key, value in {"MeshSizeMin": min(least, 0.05) if name == "recess" else least, "MeshSizeMax": size, "MeshSizeExtendFromBoundary": 1,
                       "MeshSizeFromPoints": 0, "Algorithm": 5, "MeshSizeFromCurvature": edges}.items():
        gmsh.option.setNumber("Mesh." + key, value)
    solid = gmsh.model.getEntities(3)
    gmsh.model.mesh.generate(2)
    ids, xyz, _ = gmsh.model.mesh.getNodes()
    at = np.zeros(int(ids.max()) + 1, int)
    at[ids.astype(int)] = np.arange(len(ids))
    t = [xyz.reshape(-1, 3)[at[nodes.astype(int)]].reshape(-1, 3, 3)
         for _, face in gmsh.model.getBoundary(solid, oriented=False)
         for kind, nodes in zip(*[gmsh.model.mesh.getElements(2, face)[i] for i in (0, 2)]) if kind == 2]
    np.save(folder / f"{case}.npy", np.concatenate(t))
    print(f"{case}: {len(solid)} solid, {sum(map(len, t)):,} triangles, {gmsh.model.occ.getMass(3, solid[0][1]):.1f} cubic in", flush=True)
    gmsh.finalize()


def drawn(folder, case):
    return np.load(folder / f"{case}.npy") @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])


def edges(folder):
    from GRIM_Backend.po.calculation import mesh_estimate as m
    from GRIM_Backend.po.calculation.round_body import find_round_body
    for path in sorted(folder.glob("*_*.npy")):
        name, row = path.stem.split("_")
        shape = m.MeshShape(m.to_axis_frame(drawn(folder, path.stem) * 0.0254))
        try:
            body = find_round_body(shape.triangles, shape.skin)
        except ValueError as why:
            print(f"{path.stem}: no round body ({str(why)[:90]})", flush=True)
            continue
        taken = m.MeshBody(shape, bounces=1).edges_at([float(row)])
        from GRIM_Backend.po.calculation.round_body import pieces_of
        away = np.cross(body.axis, taken.middle - body.foot)
        around = np.abs(np.einsum("ij,ij->i", taken.along, away)) >= 0.95 * np.linalg.norm(away, axis=1)
        out = ~(around | ~pieces_of(body, shape.triangles[taken.face]).all(axis=1))
        turn = np.degrees(taken.angle - np.pi)
        kept = m._real_edges(taken, body, shape.triangles)
        assert len(kept.length) == (~out).sum()
        radius = np.linalg.norm(away, axis=1)
        flat = np.abs(radius - WIDE * 0.0254) > 0.3 * 0.0254                # clearly off the round skin
        print(f"{path.stem}: body {np.ptp(body.outline[:, 1]) / 0.0254:.1f} in long, edges {taken.length.sum() / 0.0254:.0f} in, out "
              f"{taken.length[out].sum() / 0.0254:.0f} in, by turn under 15 / 15 to 20 / 20 to 30 / over 30 degrees "
              f"{' / '.join(f'{taken.length[out & (turn >= a) & (turn < b)].sum() / 0.0254:.0f}' for a, b in ((0, 15), (15, 20), (20, 30), (30, 400)))} in; "
              f"of them more than 0.3 in off the tube {taken.length[out & flat].sum() / 0.0254:.1f} in", flush=True)


def solve(tree, folder, case, ghz, way):
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    t, work = drawn(folder, case), pathlib.Path(tempfile.mkdtemp())
    rows = np.zeros(len(t), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    rows["v"] = t
    (work / "a.stl").write_bytes(b"\0" * 80 + struct.pack("<I", len(t)) + rows.tobytes())
    said = estimate_body_from_mesh(str(work / "a.stl"), units="inches", output_grim=str(work / "a.grim"), frequencies_ghz=[ghz],
                                   azimuths_deg=list(AZ), elevations_deg=[0.0, 20.0], **{way: True})
    np.save(folder / f"{tree.name}_{case}_{ghz:g}_{way}.npy",
            20 * np.log10(np.maximum(np.abs(np.asarray(RcsGrid.load(said["output"]).rcs)[:, :, 0, :2]), 1e-30)))


def looks(before, after, folder, ghz, bodies):
    for name in bodies:
        case = f"{name}_{ghz:g}"
        for tree, way in ((after, "full_wave"), (before, "round_body"), (after, "round_body")):
            if not (folder / f"{tree.name}_{case}_{ghz:g}_{way}.npy").exists():
                done = subprocess.run([sys.executable, "-W", "ignore", __file__, "one", str(tree), str(folder), case, f"{ghz:g}", way],
                                      capture_output=True, text=True)
                if done.returncode:
                    print(f"{case}, {tree.name}, {way}: {done.stderr.strip().splitlines()[-1][:200]}", flush=True)
                    break
        else:
            right = np.load(folder / f"{after.name}_{case}_{ghz:g}_full_wave.npy")
            seen = right > -40
            told = []
            for tree in (before, after):
                off = np.abs(np.load(folder / f"{tree.name}_{case}_{ghz:g}_round_body.npy") - right)[seen]
                told.append(f"{tree.name} {100 * np.mean(off < 3):.1f}% within 3 dB, {100 * np.mean(off < 1):.1f}% within 1, most {off.max():.1f}")
            print(f"{case}: {seen.sum()} looks above -40 dBsm; {'; '.join(told)}", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "mesh":
        if len(sys.argv) > 3:
            mesh(pathlib.Path(sys.argv[2]), sys.argv[3])
        else:
            for each in (f"{body}_{row}" for body in BODIES for row in ROWS):
                subprocess.run([sys.executable, __file__, "mesh", sys.argv[2], each], timeout=200)
    elif sys.argv[1] == "edges":
        tree = pathlib.Path(sys.argv[2]).resolve()
        sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
        edges(pathlib.Path(sys.argv[3]))
    elif sys.argv[1] == "one":
        solve(pathlib.Path(sys.argv[2]).resolve(), pathlib.Path(sys.argv[3]), sys.argv[4], float(sys.argv[5]), sys.argv[6])
    else:
        looks(*(pathlib.Path(each).resolve() for each in sys.argv[2:4]), pathlib.Path(sys.argv[4]), float(sys.argv[5]),
              sys.argv[6].split(",") if len(sys.argv) > 6 else BODIES)
