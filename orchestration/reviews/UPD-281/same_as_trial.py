"""same_as_trial.py TRIAL UPDATE MESH.npy[@GHZ] ...: does the update keep the same edges as the trial that it is built on?

MESH holds triangles in meters or inches with the axis along z. Both checkouts find the edges and the round body by
themselves, each in a process of its own; every row of every edge must be the same to the last bit, and so must be which
of them count. So the results measured with the trial hold for the update.
"""
import pathlib
import pickle
import subprocess
import sys

import numpy as np


def edges(tree, meshes):
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
    from GRIM_Backend.po.calculation import mesh_estimate as m
    from GRIM_Backend.po.calculation.round_body import find_round_body
    out = []
    for each in meshes:
        name, _, ghz = each.partition("@")
        t = np.load(name).astype(float)
        t = t * 0.0254 if np.ptp(t[..., 2]) > 10 else t
        shape = m.MeshShape(m.to_axis_frame(t @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])))
        taken = m.MeshBody(shape, bounces=1).edges_at([float(ghz or 1)])
        kept = m._real_edges(taken, find_round_body(shape.triangles, shape.skin), shape.triangles)
        out.append((len(shape.triangles), len(taken.length), [np.asarray(a) for a in kept[:-2]]))
    sys.stdout.buffer.write(pickle.dumps(out))


if __name__ == "__main__":
    if sys.argv[1] == "one":
        edges(pathlib.Path(sys.argv[2]).resolve(), sys.argv[3:])
    else:
        both = [subprocess.Popen([sys.executable, "-W", "ignore", __file__, "one", tree, *sys.argv[3:]], stdout=subprocess.PIPE)
                for tree in sys.argv[1:3]]
        old, new = (pickle.loads(run.communicate()[0]) for run in both)
        wrong = 0
        for mesh, (size, taken, a), (_, other, b) in zip(sys.argv[3:], old, new):
            same = taken == other and all(np.array_equal(x, y) for x, y in zip(a, b))
            wrong += not same
            print(f"{pathlib.Path(mesh).name}: {size:,} triangles, {taken} pieces of edge, {len(a[0])} count; "
                  f"{'the same in both' if same else 'DIFFERENT'}")
        print("=== all the same" if not wrong else f"=== {wrong} DIFFERENT")
