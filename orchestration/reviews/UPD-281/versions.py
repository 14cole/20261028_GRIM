"""versions.py CHECKOUT[,CHECKOUT...] OUT_FOLDER MESH.npy@GHZ [...] [el=0,20] [step=1] [full=no]

One mesh in several versions of GRIM with "Solve the round body with GHOST", and with Full wave, which says which of them
is closest. MESH holds triangles in inches or meters with the nose toward +z. Azimuths from -90 to 90 by the step, VV and HH,
looks above -40 dBsm. Results are kept in OUT_FOLDER and not solved again.
"""
import pathlib
import struct
import subprocess
import sys
import tempfile

import numpy as np


def one(tree, mesh, ghz, way, file, elevations, step):
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    t = np.load(mesh).astype(float)
    t = (t if np.ptp(t[..., 2]) > 10 else t / 0.0254) @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])
    work = pathlib.Path(tempfile.mkdtemp())
    rows = np.zeros(len(t), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    rows["v"] = t
    (work / "a.stl").write_bytes(b"\0" * 80 + struct.pack("<I", len(t)) + rows.tobytes())
    said = estimate_body_from_mesh(str(work / "a.stl"), units="inches", output_grim=str(work / "a.grim"), frequencies_ghz=[ghz],
                                   azimuths_deg=list(np.arange(-90.0, 90.01, step)), elevations_deg=elevations, **{way: True})
    rcs = np.abs(np.asarray(RcsGrid.load(said["output"]).rcs)[:, :, 0, :2])
    np.save(file, 20 * np.log10(np.maximum(rcs, 1e-30)))


def main():
    option = dict(each.split("=") for each in sys.argv[3:] if "=" in each)
    trees, out = [pathlib.Path(each).resolve() for each in sys.argv[1].split(",")], pathlib.Path(sys.argv[2])
    elevations, step = option.get("el", "0,20"), option.get("step", "1")
    out.mkdir(parents=True, exist_ok=True)
    for each in (each for each in sys.argv[3:] if "=" not in each):
        mesh, _, ghz = each.partition("@")
        name = f"{pathlib.Path(mesh).stem}_{ghz}GHz_el{elevations.replace(',', '_')}_by{step}"
        runs = [(tree, "round_body", out / f"{name}_{tree.name}.npy") for tree in trees]
        if option.get("full") != "no":
            runs.append((trees[-1], "full_wave", out / f"{name}_full.npy"))
        for tree, way, file in runs:
            if not file.exists():
                subprocess.run([sys.executable, "-W", "ignore", __file__, "one", str(tree), mesh, ghz, way, str(file), elevations, step], check=True)
        levels = [np.load(file) for *_, file in runs]
        print(f"{pathlib.Path(mesh).stem} at {ghz} GHz", flush=True)
        for (tree, way, _), level in zip(runs, levels):
            if way == "full_wave":
                continue
            seen = np.maximum(level, levels[0]) > -40
            apart = np.abs(level - levels[0])[seen]
            told = f"  {tree.name}: from the first {apart.max():.1f} dB at most, {100 * np.mean(apart > 1):.1f}% by more than 1"
            if option.get("full") != "no":
                seen = levels[-1] > -40
                off = np.abs(level - levels[-1])
                told += (f"; of {seen.sum()} looks {100 * np.mean(off[seen] < 3):.1f}% within 3 dB of Full wave, {100 * np.mean(off[seen] < 1):.1f}% within 1, "
                         f"most {off[seen].max():.1f}, mean {off[seen].mean():.2f}; by elevation "
                         + " / ".join(f"{100 * np.mean(off[:, i][seen[:, i]] < 1):.0f}%" for i in range(level.shape[1])) + " within 1")
            print(told, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "one":
        one(pathlib.Path(sys.argv[2]).resolve(), sys.argv[3], float(sys.argv[4]), sys.argv[5], sys.argv[6],
            [float(each) for each in sys.argv[7].split(",")], float(sys.argv[8]))
    else:
        main()
