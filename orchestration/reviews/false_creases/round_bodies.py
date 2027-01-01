"""round_bodies.py mesh FOLDER [CASE]                 environment GMSH, LD_LIBRARY_PATH (gmsh 5)
round_bodies.py edges CHECKOUT FOLDER
round_bodies.py looks CHECKOUT FOLDER GHZ[,...] [BODY,...] [skin=FILE.csv]

"Solve the round body with GHOST" on round bodies of bare metal without fins, from irregular triangles by the mesh
table for 1, 2, 3 and 6 GHz. "mesh" makes them with two methods of gmsh, each in a process of its own. "edges" counts
the edges that PO takes, and how many of them run around the axis as the real ones do. "looks" compares with GHOST's
exact solution of the true shape: 361 azimuths at elevation 0, VV and HH. With "skin" the body is coated all over;
the file is one as FREDDY writes it. With NEXT_ROW=1 in the environment the meshes for 6 and 10 GHz are made by the
next finer row of the table, as PO_SOLVER.md says for this check box.
"""
import math
import os
import pathlib
import struct
import subprocess
import sys
import tempfile

import numpy as np

IN = 0.0254
NOSE = [(0.0, 60.0), (0.9, 57.0), (1.7, 53.5), (2.35, 49.5), (2.8, 45.0), (3.0, 40.0)]
# The outline from the tip of the nose down, (radius, height) in inches; three numbers more are an arc's center.
BODIES = {
    "flare": NOSE + [(3.0, 12.0), (4.5, 5.0), (4.5, 0.0), (0.0, 0.0)],          # widens by 12 degrees before the rear
    "step": NOSE + [(3.0, 20.0), (3.3, 20.0), (3.3, 0.0), (0.0, 0.0)],          # a step of 0.3 in
    "flat": [(0.0, 50.0), (3.0, 50.0), (3.0, 0.0), (0.0, 0.0)],                 # cut square at both ends
    "cone": [(0.0, 30.0), (5.0, 0.0), (0.0, 0.0)],
    "fat": [(0.0, 24.0), ((0.0, 18.0), (6.0, 18.0)), (6.0, 0.0), (0.0, 0.0)],   # 24 in long, 12 in wide, round nose
    "ball": [(0.0, 10.0), ((0.0, 5.0), (5.0, 5.0)), ((0.0, 5.0), (0.0, 0.0))],
    "egg": [(0.0, 40.0), ((-48.0, 20.0), (4.0, 20.0)), ((-48.0, 20.0), (0.0, 0.0))],
    "strap": [(0.0, 50.0), (3.0, 50.0), (3.0, 0.0), (0.0, 0.0)],                # with a strap 0.05 in thick along it
}
ROWS = {"1": (23, 1.25, 0.3), "2": (33, 0.9, 0.2), "3": (40, 0.8, 0.2), "6": (60, 0.5, 0.15)}
if os.environ.get("NEXT_ROW"):                                                  # the rows for 10 and 18 GHz, as the guide says
    ROWS = {"6": (72, 0.45, 0.1), "10": (103, 0.3, 0.07)}
METHODS = {"delaunay": 5, "adapt": 1}


def cases():
    return [f"{body}_{row}_{method}" for body in BODIES for row in ROWS for method in METHODS]


def mesh(folder, case):
    sys.path.insert(0, os.environ["GMSH"])
    import gmsh
    name, row, method = case.split("_")
    edges, size, least = ROWS[row]
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    g, line, around = gmsh.model.occ, BODIES[name], []
    first = last = g.addPoint(line[0][0], 0, line[0][1])
    for to in line[1:]:
        arc = isinstance(to[0], tuple)
        end = g.addPoint((to[1] if arc else to)[0], 0, (to[1] if arc else to)[1])
        around.append(g.addCircleArc(last, g.addPoint(to[0][0], 0, to[0][1]), end) if arc else g.addLine(last, end))
        last = end
    around.append(g.addLine(last, first))
    made = g.revolve([(2, g.addPlaneSurface([g.addCurveLoop(around)]))], 0, 0, 0, 0, 0, 1, 2 * math.pi)
    if name == "strap":
        g.fuse([each for each in made if each[0] == 3], [(3, g.addBox(2.8, -0.5, 10, 0.25, 1, 30))])
    g.synchronize()
    for key, value in {"MeshSizeMin": 0.05 if name == "strap" else least, "MeshSizeMax": size,
                       "MeshSizeFromPoints": 0, "MeshSizeExtendFromBoundary": 1, "MeshSizeFromCurvature": edges,
                       "Algorithm": METHODS[method]}.items():
        gmsh.option.setNumber("Mesh." + key, value)
    solid = gmsh.model.getEntities(3)
    gmsh.model.mesh.generate(2)
    ids, xyz, _ = gmsh.model.mesh.getNodes()
    at = np.zeros(int(ids.max()) + 1, int)
    at[ids.astype(int)] = np.arange(len(ids))
    t = []
    for _, face in gmsh.model.getBoundary(solid, oriented=False):
        kinds, _, nodes = gmsh.model.mesh.getElements(2, face)
        t += [xyz.reshape(-1, 3)[at[own.astype(int)]].reshape(-1, 3, 3) for kind, own in zip(kinds, nodes) if kind == 2]
    t = np.concatenate(t)
    np.save(folder / f"{case}.npy", t)
    print(f"{case}: {len(t):,} triangles", flush=True)
    gmsh.finalize()


def true_outline(name):
    """The outline in meters, its arcs in 160 steps."""
    points = [BODIES[name][0]]
    for to in BODIES[name][1:]:
        if isinstance(to[0], tuple):
            (r, z), end, begin = to[0], to[1], points[-1]
            one, two = (math.atan2(y - z, x - r) for x, y in (begin, end))
            size = math.hypot(begin[0] - r, begin[1] - z)
            turn = np.linspace(one, two, 161)[1:-1]
            points += [(r + size * math.cos(a), z + size * math.sin(a)) for a in turn] + [end]
        else:
            points.append(to)
    return [(float(r) * IN, float(z) * IN) for r, z in points]


def in_the_tab(folder, case):
    """The triangles as the tab gets them: the nose toward +y, in inches."""
    return np.load(folder / f"{case}.npy") @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])


def edges(tree, folder):
    from GRIM_Backend.po.calculation import mesh_estimate as m, round_body
    for case in cases():
        if not (folder / f"{case}.npy").exists():
            continue
        shape = m.MeshShape(m.to_axis_frame(in_the_tab(folder, case)) * IN)
        body = round_body.find_round_body(shape.triangles, shape.skin)
        if body is None:                                        # a ball has no axis of its own
            print(f"{case}: no round body found", flush=True)
            continue
        found = m.MeshBody(shape, bounces=1).edges_at([float(case.split("_")[1])])
        if hasattr(m, "_real_edges"):
            found = m._real_edges(found, body, shape.triangles)
        away = np.cross(body.axis, found.middle - body.foot)
        ring = np.abs(np.einsum("ij,ij->i", found.along, away)) >= 0.95 * np.linalg.norm(away, axis=1)
        print(f"{case}: {len(shape.triangles):,} triangles, {ring.sum()} pieces of edge around the axis, "
              f"{(~ring).sum()} others, {found.length[~ring].sum() / IN:.1f} in together", flush=True)


def exact(line, ghz, az, skin):
    """(look, [VV, HH]) of the round body with this outline from +y to -y, by GHOST's solver for round bodies."""
    import bodies
    from ghost_backend.assembly.line_expansion import _pol_unit_vectors
    from GRIM_Backend.po.calculation import mesh_estimate as m, round_body
    from GRIM_Backend.po.calculation.coated_skin import skin_impedance
    if skin is None:
        return bodies.round_field(line, [ghz], az, 0 * az)[:, 0]
    frame = m.to_axis_frame(np.eye(3))                          # GHOST's round body has its axis along z
    r, v, h = bodies.looks_of(az, 0 * az)
    own = np.stack([np.asarray(p) @ frame.T for p in _pol_unit_vectors(r @ frame)])
    body = round_body.RoundBody(np.array([0.0, 0.0, 1.0]), np.zeros(3), np.array(line), np.ones(len(line) - 1, int),
                                1.0, 0.0, 72)
    f = round_body.solved_fields(body, r @ frame, [ghz], impedance=np.stack([[0j], skin_impedance(skin, [ghz])]))
    turn = np.einsum("aix,bix->iab", own, np.stack([v, h]))
    return np.einsum("iac,iab,ibc->ic", turn, f[:, 0][:, [0, 2, 2, 1]].reshape(len(r), 2, 2), turn)


def with_strips():
    """Let GRIM estimate every round body from even strips, as it does beside fins that are one solid with it.

    A body alone can get its own triangles for that. Then its false creases cancel, and nothing would be tested.
    """
    from GRIM_Backend.po.calculation import round_body
    own = round_body.find_round_body

    def found(*mesh, **options):
        body = own(*mesh, **options)
        return body and body._replace(drawn=np.zeros(0, int))
    round_body.find_round_body = found


def looks(tree, folder, ghz, names, skin):
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh

    def level(field):
        return 20 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10 * np.log10(4 * np.pi)

    with_strips()
    az, work = np.arange(-90.0, 90.01, 0.5), pathlib.Path(tempfile.mkdtemp())
    for name in names:
        kept = folder / f"exact_{name}_{ghz}{'_' + pathlib.Path(skin).stem if skin else ''}.npz"
        if not kept.exists():
            np.savez(kept, F=exact(true_outline(name), float(ghz), az, skin))
        right = level(np.load(kept)["F"])
        for method in METHODS:
            path = folder / f"{name}_{ghz}_{method}.npy"
            if not path.exists():
                print(f"{path.stem}: no mesh", flush=True)
                continue
            t = in_the_tab(folder, path.stem)
            rows = np.zeros(len(t), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
            rows["v"] = t
            (work / "a.stl").write_bytes(b"\0" * 80 + struct.pack("<I", len(t)) + rows.tobytes())
            said = estimate_body_from_mesh(
                str(work / "a.stl"), units="inches", output_grim=str(work / "a.grim"), frequencies_ghz=[float(ghz)],
                azimuths_deg=list(az), elevations_deg=[0.0], coating=skin,
                round_body=True)
            off = np.abs(level(np.asarray(RcsGrid.load(said["output"]).rcs)[:, 0, 0, :2] / np.sqrt(4 * np.pi)) - right)
            seen = right > -40
            print(f"{name}{' coated' if skin else ''}, {ghz} GHz, {method}, {len(t):,} triangles: of {seen.sum()} "
                  f"looks above -40 dBsm {100 * np.mean(off[seen] < 3):.1f}% within 3 dB, "
                  f"{100 * np.mean(off[seen] < 1):.1f}% within 1, most {off[seen].max():.1f} dB", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "mesh" and len(sys.argv) > 3:
        mesh(pathlib.Path(sys.argv[2]), sys.argv[3])
    elif sys.argv[1] == "mesh":
        pathlib.Path(sys.argv[2]).mkdir(exist_ok=True)
        for each in cases():                                    # the method "adapt" can go on for minutes
            try:
                subprocess.run([sys.executable, __file__, "mesh", sys.argv[2], each], timeout=120)
            except subprocess.TimeoutExpired:
                print(f"{each}: no mesh in two minutes", flush=True)
    else:
        checkout, folder = pathlib.Path(sys.argv[2]).resolve(), pathlib.Path(sys.argv[3])
        sys.path[:0] = [str(checkout), str(checkout / "tools/GHOST"),
                        str(pathlib.Path(__file__).resolve().parents[2] / "checks/full_wave")]
        if sys.argv[1] == "edges":
            edges(checkout, folder)
        else:
            skins = [each[5:] for each in sys.argv[5:] if each.startswith("skin=")]
            names = [each for each in sys.argv[5:] if not each.startswith("skin=")]
            for ghz in sys.argv[4].split(","):
                looks(checkout, folder, ghz, names[0].split(",") if names else
                      [name for name in BODIES if name != "strap"], skins[0] if skins else None)
