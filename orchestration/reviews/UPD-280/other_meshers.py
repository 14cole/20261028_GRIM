"""other_meshers.py make FOLDER NAME[,NAME…] ROW[,ROW…] [METHOD[,METHOD…]] [first]
other_meshers.py says CHECKOUT FOLDER

Does the number in the tab depend on who made the mesh? The vehicles of PO_full_wave_trial/cad.py, meshed by the rows
of the mesh table (ROW is the highest frequency in GHz) with every surface method of gmsh that can do it: "adapt",
"delaunay", "frontal" (the one behind the table), "parallel", and "quads", which GRIM splits in two when it reads them.
With "first" the rows are those of the first table, made for triangles that lie in even rows.
"delaunay*1.04" makes the same with 1.04 times the size and the angle of the row: another draw of the same kind of mesh.
"says" prints what MeshShape.coarse_above_ghz of CHECKOUT says of each mesh, and how many times its row that is.
Environment for "make": PRODUCT, CSG and GMSH as in PO_full_wave_trial/places.py.
"""
import pathlib
import sys

import numpy as np

# size in inches, angle in degrees, smallest size in inches
FIRST = {1: (2.0, 12, .1), 2: (1.5, 9, .1), 3: (1.25, 7, .1), 4: (1.0, 6, .1), 6: (0.9, 5, .1), 10: (0.7, 4, .1),
         18: (0.5, 3, .1)}
ROWS = {1: (1.25, 8, .3), 2: (0.9, 5.5, .2), 3: (0.8, 4.5, .2), 4: (0.7, 4, .2), 6: (0.5, 3, .15),
        10: (0.45, 2.5, .1), 18: (0.3, 1.75, .07)}
METHODS = {"adapt": 1, "delaunay": 5, "frontal": 6, "quads": 8, "parallel": 9}


def make(folder, names, rows, methods):
    trial = pathlib.Path(__file__).resolve().parents[1] / "PO_full_wave_trial"
    sys.path.insert(0, str(trial))
    import places                                                   # noqa: F401
    source = (trial / "gm.py").read_text()
    for old, new in (("'Mesh.MeshSizeMin': size_in * .999", "'Mesh.MeshSizeMin': SMALLEST"),
                     ("'Mesh.MeshSizeExtendFromBoundary': 0", "'Mesh.MeshSizeExtendFromBoundary': 1"),
                     ("'Mesh.MeshSizeFromCurvature': 0", "'Mesh.MeshSizeFromCurvature': EDGES, "
                                                         "'Mesh.RecombineAll': int(METHOD == 8)"),
                     ("'Mesh.Algorithm': 6", "'Mesh.Algorithm': METHOD"),
                     ("if k == 2: t.append(xyz[at[n.astype(int)]].reshape(-1, 3, 3))",
                      "q = xyz[at[n.astype(int)]].reshape(-1, 3 if k == 2 else 4, 3); "
                      "t.extend([q] if k == 2 else [q[:, [0, 1, 2]], q[:, [0, 2, 3]]])")):
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        for row in rows:
            size, angle, smallest = (FIRST if sys.argv[-1] == "first" else ROWS)[row]
            for method in methods:
                kind, _, scale = method.partition("*")
                mesher = {"__name__": "gm", "__file__": str(trial / "gm.py"), "METHOD": METHODS[kind],
                          "SMALLEST": smallest,
                          "EDGES": int(np.ceil(180 / angle - 1e-9)) / float(scale or 1)}
                exec(compile(source, "gm.py", "exec"), mesher)
                try:
                    t = mesher["make"](name, size * float(scale or 1))[0]
                except Exception as error:
                    print(f"{name} {row} {method}: {str(error)[:90]}", flush=True)
                    import gmsh
                    gmsh.finalize()
                    continue
                np.save(folder / f"{name}_{row}_{method}.npy", t * 0.0254)
                print(f"{name} {row} {method}: {len(t):,} triangles", flush=True)


def says(checkout, folder):
    sys.path[:0] = [str(checkout), str(checkout / "tools/GHOST")]
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    for path in sorted(folder.glob("*.npy"), key=lambda p: (p.stem.split("_")[0], int(p.stem.split("_")[1]), p.stem)):
        name, row, method = path.stem.split("_")
        t = np.load(path)
        ghz = MeshShape(t).coarse_above_ghz()
        print(f"{name:10s} {row:>3s} GHz row, {method:9s} {len(t):7,d} triangles: {ghz:6.2f} GHz, "
              f"{ghz / int(row):.2f} times the row", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "make":
        make(pathlib.Path(sys.argv[2]), sys.argv[3].split(","), [int(r) for r in sys.argv[4].split(",")],
             sys.argv[5].split(",") if sys.argv[5:] not in ([], ["first"]) else list(METHODS))
    else:
        says(pathlib.Path(sys.argv[2]).resolve(), pathlib.Path(sys.argv[3]))
