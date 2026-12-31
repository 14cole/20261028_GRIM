"""Regenerate the independent 1 MHz GHOST cuts from the review tree."""

import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from dielectric_ref import ghost

folder = Path("data/regression")
band = range(1440, 1461)


def calculate(mhz):
    values = [ghost(mhz, n) for n in (40, 60)]
    print("GHOST", mhz, "MHz", flush=True)
    return mhz, values


def generate():
    # Keep GHOST in separate processes from the submitted build's imports.
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = dict(pool.map(calculate, band))
    with (folder / "ghost.csv").open("w") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(["MHz", "az_deg", "el_deg", "pol", "n40_dBsm", "n60_dBsm"])
        for mhz in band:
            a, b = results[mhz]
            assert a.shape == b.shape == (362,) and np.isfinite([a, b]).all()
            for j, (x, y) in enumerate(zip(a, b)):
                w.writerow(
                    [mhz, j // 2, 0, ("HH", "VV")[j % 2], f"{x:.12f}", f"{y:.12f}"]
                )


def near_minimum(f):
    return [ghost(f, n) for n in (90, 120)]


def verify_minimum():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cuts = list(pool.map(near_minimum, [1445, 1446]))
    with (folder / "null_reference.csv").open("w") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(["MHz", "az_deg", "el_deg", "pol", "n90_dBsm", "n120_dBsm"])
        for mhz, (a, b) in zip([1445, 1446], cuts):
            for j, (x, y) in enumerate(zip(a, b)):
                w.writerow(
                    [mhz, j // 2, 0, ("HH", "VV")[j % 2], f"{x:.12f}", f"{y:.12f}"]
                )


if __name__ == "__main__":
    generate()
    verify_minimum()
