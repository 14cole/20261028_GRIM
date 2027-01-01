"""at_the_number.py CHECKOUT MESHES OUT CASE[,CASE…] [po|box]: how accurate is a mesh right at a frequency?

CASE is NAME_ROW_METHOD@GHZ: a mesh of other_meshers.py (MESHES/NAME_ROW_METHOD.npy, meters, nose toward +z) solved by
the PO Solver tab's own path, Full wave (or PO with "po", PO with the round body by GHOST with "box"), 181 azimuths from
nose to tail, elevations 0 to 30. Writes OUT/CASE.npz in the order of ../accuracy_goal/references, for
../accuracy_goal/apart.py. A case that is there already is left alone.
"""
import os
import pathlib
import sys
import tempfile
import time

import numpy as np

tree = pathlib.Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../checks/full_wave")]


def main():
    words = sys.argv[5:]
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, estimate_body_from_mesh
    from bodies import write_stl
    meshes, out = pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    for case in sys.argv[4].split(","):
        to = out / f"{case}{'_' + words[0] if words else ''}.npz"
        if to.exists():
            continue
        name, ghz = case.split("@")
        t = np.load(meshes / f"{name}.npy") @ np.array([[0.0, 0, 1], [1, 0, 0], [0, 1, 0]])
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "body.stl"
            write_stl(path, t)
            begun = time.time()
            said = estimate_body_from_mesh(
                str(path), units="meters", output_grim=str(pathlib.Path(folder) / "a.grim"),
                frequencies_ghz=[float(ghz)], azimuths_deg=list(np.arange(-90.0, 91.0)),
                elevations_deg=[0.0, 10.0, 20.0, 30.0], full_wave=not words, round_body="box" in words)
            root = np.asarray(RcsGrid.load(said["output"]).rcs)[::-1, :, 0, :2]
        np.savez(to, F=np.transpose(root, (1, 0, 2)).reshape(-1, 2) / np.sqrt(4 * np.pi), N=0)
        print(f"{case}{' ' + words[0] if words else ''}: {said['triangle_count']:,} triangles, the tab says "
              f"{MeshShape(t).coarse_above_ghz():.3g} GHz, {time.time() - begun:.0f} s. "
              f"{' '.join(said['warnings'])[:120]}", flush=True)


if __name__ == "__main__":
    main()
