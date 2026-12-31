"""Fresh processes for resource measurements. No reference enters a solve."""

import csv
import resource
import subprocess
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

from outgoing import ball, disk, sigma, solution
from point_sources import solve3d
from sweep import roots
from traces import db, wave

center = roots()[1]
path = Path("data/exterior")


def settings():
    runs = {"disk": (1500, {}, {}), "sphere": (center, {}, {}), "3D": (center, {}, {})}
    for L in [0, 2, 4, 6]:
        runs[f"rim{L}"] = (1500, {"L": L}, {})
    runs.update(
        {
            "area": (1500, {"power": 0}, {}),
            "no_axial": (1500, {"axial": False}, {}),
            "denser": (
                1500,
                {"n": 28, "L": 6, "ncorner": 7, "split": 0.85, "ng": 14},
                {"nq": 20, "modes": 15, "tol": 1e-12},
            ),
            "lower": (1495, {}, {}),
            "upper": (1505, {}, {}),
        }
    )
    return runs


def one(label):
    f, params, kw = settings()[label]
    lam = wave * 1500 / f
    start = perf_counter()
    if label == "3D":
        sig, rank, err = solve3d(0.44 * f / 1500, 360)
        assert rank == 720
        nrow, ncol, nm = 1440, 720, 1
    else:
        if label == "sphere":
            t, w, s = ball(0.44 * f / 1500, 48, 0.45)
        else:
            t, w, s = disk(**params)
            # Hold the fit points fixed while adding only more rim sources.
            if label.startswith("rim"):
                t, w, _ = disk(L=5)
            t[:, :2] *= f / 1500
            s[:, :2] *= f / 1500
        a, _x, res = solution(t, w, s, diagnose=True, **kw)
        sig = sigma(a)
        err = res.max()
        nrow, ncol, nm = 2 * len(t), 2 * len(s), len(a)
    y = db(sig * lam**2)
    elapsed = perf_counter() - start
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(label, f, nrow, ncol, nm, elapsed, rss, err, sep=",")
    np.savetxt(path / (label + ".tmp"), y, fmt="%.12f")
    if label in ["disk", "denser", "area", "rim0", "rim2", "rim4", "rim6", "no_axial"]:
        np.savetxt(
            path / (label + "_amp.tmp"),
            np.c_[a[:, 180].real, a[:, 180].imag, a[:, 181].real, a[:, 181].imag],
            fmt="%.12g",
        )


def run():
    with open(path / "timing.csv", "w") as file:
        print(
            "case,MHz,rows,cols,blocks,wall_seconds,peak_RSS_KiB,max_residual",
            file=file,
        )
        for key in settings():
            line = subprocess.check_output([sys.executable, __file__, key], text=True)
            print(line, end="", flush=True)
            print(line, end="", file=file, flush=True)
    with open(path / "ring_modes.csv", "w") as file:
        wr = csv.writer(file, lineterminator="\n")
        wr.writerow(["case", "m", "pol", "real", "imag", "total_dBsm"])
        for label in [
            "disk",
            "denser",
            "area",
            "rim0",
            "rim2",
            "rim4",
            "rim6",
            "no_axial",
        ]:
            y = np.loadtxt(path / (label + ".tmp"))
            f = np.loadtxt(path / (label + "_amp.tmp"))
            for m, row in enumerate(f):
                for p, pol in enumerate(["HH", "VV"]):
                    wr.writerow([label, m, pol, *row[2 * p : 2 * p + 2], y[180 + p]])
    with open(path / "band.csv", "w") as file:
        wr = csv.writer(file, lineterminator="\n")
        wr.writerow(
            [
                "MHz",
                "az_deg",
                "pol",
                "rings_dBsm",
                "Mie_dBsm",
                "diff_dB",
                "below_peak_dB",
                "truncation_dB",
                "miss",
            ]
        )
        from check import mie
        from outgoing import z

        for df in [
            -3,
            -2,
            -1.5,
            -1,
            -0.75,
            -0.5,
            -0.375,
            -0.25,
            -0.125,
            0,
            0.125,
            0.25,
            0.375,
            0.5,
            0.75,
            1,
            1.5,
            2,
            3,
        ]:
            f = center + df
            lam = wave * 1500 / f
            r = 0.44 * f / 1500
            y = db(sigma(solution(*ball(r, 48, 0.45))) * lam**2)
            ref = db(mie(r, z) * lam**2)
            unc = abs(ref - db(mie(r, z, 52) * lam**2))
            for i, v in enumerate(y):
                wr.writerow(
                    [
                        f,
                        i // 2,
                        ["HH", "VV"][i % 2],
                        v,
                        ref,
                        v - ref,
                        0,
                        unc,
                        int(abs(v - ref) > 3),
                    ]
                )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        one(sys.argv[1])
    else:
        run()
