"""Generate guide meshes and solve the requested grids. Paths are given in REPORT.md."""

import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REVIEWS = Path(os.environ["BOARD"]).resolve() / "orchestration/reviews"
RUN = Path(os.environ["RUN"]).resolve()
SIZE = {60: (0.5, 0.15), 72: (0.45, 0.1), 103: (0.3, 0.07)}


def mesh(name, sides):
    path = RUN / f"{name}_{sides}.exo"
    if not path.exists():
        size, small = SIZE[sides]
        subprocess.run(
            [
                sys.executable,
                str(
                    Path(__file__).with_name("seven.py")
                    if name == "seven"
                    else REVIEWS / "accuracy_goal/by_frequency/meshes.py"
                ),
                name,
                str(sides),
                str(RUN),
                f"size={size}",
                f"smallest={small}",
            ],
            check=True,
        )
    return path


def solve(name, freq, coated, ghost):
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh

    tag = f"{name}_{freq}" + ("_coated" if coated else "") + ("_G" if ghost else "_P")
    out = RUN / (tag + ".npz")
    if out.exists():
        return
    start = time.monotonic()
    path = mesh(name, (72 if ghost else 60) if freq == 6 else (103 if ghost else 72))
    print(tag, "starting", time.ctime(), flush=True)

    def progress(done, total, what):
        if done % 10 == 0 and done != progress.last:
            print(tag, done, what, round(time.monotonic() - start, 1), flush=True)
            progress.last = done

    progress.last = -1
    result = estimate_body_from_mesh(
        str(path),
        units="meters",
        output_grim=str(RUN / (tag + ".grim")),
        frequencies_ghz=[freq],
        azimuths_deg=list(range(-90, 91)),
        elevations_deg=[0, 10, 20, 30],
        round_body=ghost,
        coating=str(ROOT / "GRIM_Backend/po/example/magnetic_100mil.csv") if coated else None,
        progress_callback=progress,
    )
    grid = RcsGrid.load(result["output"])
    # Native grid is azimuth, elevation, frequency, channel. Nose is CAD +y.
    a = np.asarray(grid.rcs)[::-1, :, 0, :2].transpose(1, 0, 2)
    assert a.shape == (4, 181, 2) and np.isfinite(a).all()
    field = a / np.sqrt(4 * np.pi)
    with np.load(result["output"]) as saved:
        np.testing.assert_array_equal(saved["azimuths"], np.arange(-90, 91))
        np.testing.assert_array_equal(saved["elevations"], [0, 10, 20, 30])
        np.testing.assert_array_equal(saved["polarizations"][:2], ["VV", "HH"])
        np.testing.assert_allclose(
            field, saved["rcs_complex"][::-1, :, 0, :2].transpose(1, 0, 2), rtol=2e-6
        )
    np.savez(out, F=field.reshape(724, 2), count=result["triangle_count"])
    print(tag, "done", round(time.monotonic() - start, 1), result["warnings"], flush=True)


if __name__ == "__main__":
    for case in sys.argv[1:]:
        name, freq, skin, method = case.split("/")
        solve(name, int(freq), skin == "coated", method == "G")
