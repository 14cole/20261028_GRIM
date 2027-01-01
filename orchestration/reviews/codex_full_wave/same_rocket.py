"""same_rocket.py CHECKOUT OUT.npz GHZ[,GHZ…] [po]: GRIM's assembly rocket drawn 100 in long, 360 azimuths at elevation 0.

The same body and looks as in the tests of the solver on the branch codex/full-wave-solver. By the PO Solver tab's own
path: Full wave, or with "po" PO alone and PO with "Solve the round body with GHOST". Fields in meters, (GHz, look, [VV, HH]).
"""
import pathlib
import resource
import sys
import tempfile
import time

import numpy as np

tree = pathlib.Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]


def write_stl(path, triangles):
    """Binary STL with float32 corners."""
    record = np.zeros(len(triangles), dtype=[("n", "<f4", 3), ("t", "<f4", (3, 3)), ("a", "<u2")])
    record["t"] = triangles
    path.write_bytes(bytes(80) + np.uint32(len(triangles)).tobytes() + record.tobytes())


def main():
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.geometry.surface import read_surface_blocks
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    out, ghz = sys.argv[2], sorted(float(each) for each in sys.argv[3].split(","))
    folder = pathlib.Path(tempfile.mkdtemp())
    drawn = read_surface_blocks(str(tree / "GRIM_Backend/assembly/example/rocket.stl"))[0] * (100 / 60)
    print("size in inches:", np.round(np.ptp(drawn.reshape(-1, 3), axis=0), 2), f"{len(drawn):,} triangles", flush=True)
    write_stl(folder / "rocket.stl", drawn)
    kept = {"ghz": np.array(ghz)}
    ways = {"po": {}, "box": {"round_body": True}} if "po" in sys.argv else {"full": {"full_wave": True}}
    for name, way in ways.items():
        fields = []
        for each in ghz:
            begun = time.time()
            said = estimate_body_from_mesh(
                str(folder / "rocket.stl"), units="inches", output_grim=str(folder / f"{name}.grim"),
                frequencies_ghz=[each], azimuths_deg=list(np.arange(360.)), elevations_deg=[0.], **way)
            spent = time.time() - begun
            fields.append(np.asarray(RcsGrid.load(said["output"]).rcs)[:, 0, 0, :2] / np.sqrt(4 * np.pi))
            most = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
            print(f"{name}, {each:g} GHz: {spent:.0f} s, largest process so far {most:,.0f} MiB. "
                  f"{' '.join(said['warnings'])[:300]}", flush=True)
            kept[name] = np.array(fields)
            np.savez(out, **kept)


if __name__ == "__main__":
    main()
