"""limits.py CHECKOUT [CHECKOUT ...] MESH.npy@GHZ ...: how many false edges on the round skin does each checkout take out?

MESH holds triangles in meters or inches with the axis along z. One line for each mesh: the edges that PO takes, those that
run around the axis, and how many pieces and inches each checkout leaves out. Edges only, nothing is solved.
"""
import pathlib
import pickle
import subprocess
import sys

import numpy as np


def count(tree, meshes):
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
    from GRIM_Backend.po.calculation import mesh_estimate as m
    from GRIM_Backend.po.calculation.round_body import find_round_body
    told = []
    for each in meshes:
        name, _, ghz = each.partition("@")
        t = np.load(name).astype(float)
        t = t * 0.0254 if np.ptp(t[..., 2]) > 10 else t
        shape = m.MeshShape(m.to_axis_frame(t @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])))
        edges, body = m.MeshBody(shape, bounces=1).edges_at([float(ghz)]), find_round_body(shape.triangles, shape.skin)
        kept = m._real_edges(edges, body, shape.triangles)
        away = np.cross(body.axis, edges.middle - body.foot)
        around = np.abs(np.einsum("ij,ij->i", edges.along, away)) >= 0.95 * np.linalg.norm(away, axis=1)
        told.append((len(edges.length), int(around.sum()), len(edges.length) - len(kept.length), (edges.length.sum() - kept.length.sum()) / 0.0254))
    sys.stdout.buffer.write(pickle.dumps(told))


if __name__ == "__main__":
    if sys.argv[1] == "one":
        count(pathlib.Path(sys.argv[2]).resolve(), sys.argv[3:])
    else:
        trees = [each for each in sys.argv[1:] if "@" not in each]
        meshes = sys.argv[1 + len(trees):]
        runs = [subprocess.Popen([sys.executable, "-W", "ignore", __file__, "one", tree, *meshes], stdout=subprocess.PIPE) for tree in trees]
        found = [pickle.loads(run.communicate()[0]) for run in runs]
        for mesh, *rows in zip(meshes, *found):
            print(f"{pathlib.Path(mesh).name}: {rows[0][0]} pieces of edge, {rows[0][1]} around the axis; out "
                  + ", ".join(f"{pathlib.Path(tree).name} {row[2]} ({row[3]:.1f} in)" for tree, row in zip(trees, rows)))
