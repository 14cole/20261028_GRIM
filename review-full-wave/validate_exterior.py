"""Validate off-center nulls with independent changes to source and test grids."""

import csv

import numpy as np

from exterior_cases import path, settings
from outgoing import disk, sigma, solution
from traces import db, wave


def validate():
    with open(path / "refinement.csv", "w") as file:
        wr = csv.writer(file, lineterminator="\n")
        wr.writerow(
            [
                "MHz",
                "az_deg",
                "pol",
                "default_dBsm",
                "refined_dBsm",
                "refined_minus_default_dB",
            ]
        )
        for label in ["upper", "lower", "disk"]:
            f = settings()[label][0]
            if f == 1500:
                y = np.loadtxt(path / "denser.tmp")
            else:
                _, params, kw = settings()["denser"]
                t, w, s = disk(**params)
                t[:, :2] *= f / 1500
                s[:, :2] *= f / 1500
                y = db(sigma(solution(t, w, s, **kw)) * (wave * 1500 / f) ** 2)
            base = np.loadtxt(path / (label + ".tmp"))
            i = np.argmax(abs(y - base))
            print(f, i, y[i], base[i], y[i] - base[i], flush=True)
            for i, b in enumerate(base):
                wr.writerow([f, i // 2, ["HH", "VV"][i % 2], b, y[i], y[i] - b])


def quadrature():
    from check import Mesh
    from disk import az, disk
    from outgoing import z

    t, _ = disk(0.12, 0.18, [z] * 4)
    g = Mesh(t).operators(3).incident(az)
    y = db(g.solve(z) * wave**2)
    np.savetxt(path / "rwg_0.12 quadrature.tmp", y)
    print("quadrature dBsm", y[180:182])


if __name__ == "__main__":
    validate()
    quadrature()
