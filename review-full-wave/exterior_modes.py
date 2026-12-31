"""Tests on complex amplitudes. The substitutions are diagnostic only."""

import csv
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from traces import db, pi, wave

path = Path("data/exterior")


def data(name):
    with open(path / (name + ".csv")) as f:
        return list(csv.DictReader(f))


def amp(row):
    return complex(float(row["real"]), float(row["imag"]))


def fit(held):
    x = np.array(
        sorted(
            [
                [float(r["MHz"]) - 1500, float(r["real"]), float(r["imag"])]
                for r in data("disk_scan")
                if r["method"] == "rings" and r["pol"] == "VV" and r["m"] == "1"
            ]
        )
    )
    t = x[:, 0]
    y = x[:, 1] + 1j * x[:, 2]
    sel = (abs(t) <= 10) & (~np.isin(abs(t), held))

    # Fit a simple pole with a slowly varying complex background to the local amplitude.
    def basis(a):
        return np.c_[np.ones(len(t)), t, 1 / (t - a[0] + 1j * a[1])]

    def residual(a):
        b = basis(a)
        return b @ np.linalg.lstsq(b[sel], y[sel], rcond=None)[0] - y

    p = least_squares(
        lambda a: residual(a)[sel].view(float),
        [0, 5],
        bounds=([-10, 0.01], [10, 50]),
        gtol=1e-13,
    ).x
    errors = abs(residual(p))
    check = errors[np.isin(abs(t), held)]
    return p[0] + 1500, p[1], max(errors[sel]), max(check) if len(check) else ""


def replacements():
    with open(path / "substitution.csv", "w") as output:
        wr = csv.writer(output, lineterminator="\n")
        wr.writerow(
            [
                "pol",
                "order_replaced",
                "RWG_dBsm",
                "substitution_dBsm",
                "rings_dBsm",
                "GHOST_dBsm",
                "RWG_minus_GHOST_dB",
                "sub_minus_GHOST_dB",
            ]
        )
        for j, pol in enumerate(["HH", "VV"]):

            def select(file, name, pol=pol):
                return np.array(
                    [
                        amp(r)
                        for r in data(file)
                        if r["case"] == name and r["pol"] == pol
                    ]
                )

            a = select("rwg_modes", "0.12")
            b = select("ring_modes", "disk")

            def level(y):
                return db(4 * pi * abs(y.sum()) ** 2 * wave**2)

            ref = np.loadtxt(path / "ghost_disk10.txt")[180 + j]
            for m in range(len(b)):
                c = a.copy()
                c[m] = b[m]
                wr.writerow(
                    [
                        pol,
                        m,
                        level(a),
                        level(c),
                        level(b),
                        ref,
                        level(a) - ref,
                        level(c) - ref,
                    ]
                )
    with open(path / "fit.csv", "w") as output:
        wr = csv.writer(output, lineterminator="\n")
        wr.writerow(
            [
                "held_out_offsets_MHz",
                "center_MHz",
                "pole_halfwidth_MHz",
                "max_train_abs",
                "max_held_abs",
            ]
        )
        for offsets in [[], [5], [3], [1]]:
            wr.writerow([str(offsets), *fit(offsets)])


if __name__ == "__main__":
    replacements()
