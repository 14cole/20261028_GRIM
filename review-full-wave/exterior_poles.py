"""Resolve the outgoing order-six multiplet and check its radiated angular content."""

import csv
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.special import sph_harm_y
from scipy.special import spherical_jn as jn
from scipy.special import spherical_yn as yn

from check import Mesh, db, eta, k, mie, pi, sphere
from mode import sample
from outgoing import z
from poles import extract
from sweep import roots
from traces import wave

path = Path("data/exterior")
center = roots()[1]


def terms(f):
    x = 0.44 * k * f / 1500
    n = np.arange(1, 37)
    j = jn(n, x)
    h = j + 1j * yn(n, x)
    d = jn(n, x, True) + j / x
    p = d + 1j * (yn(n, x, True) + yn(n, x) / x)
    te = (j - 1j * z * d) / (h - 1j * z * p)
    tm = (d + 1j * z * j) / (p + 1j * z * h)
    full = np.sum((-1.0) ** n * (2 * n + 1) * (te - tm))
    return (-1j * h / p)[5] * eta, te[5], full


def width():
    q = lambda f: abs(terms(f)[1]) ** 2
    top = (
        center
        + minimize_scalar(
            lambda t: -q(center + t),
            bounds=(-0.2, 0.2),
            method="bounded",
            options={"xatol": 1e-9},
        ).x
    )
    left, right = [
        brentq(lambda f: q(f) - q(top) / 2, *sorted((top, top + step)))
        for step in (-2, 2)
    ]
    return top, left, right


def multipole(g, v, r):
    c, w = np.polynomial.legendre.leggauss(16)
    t, phi = np.meshgrid(np.arccos(c), np.arange(33) * 2 * pi / 33)
    t, phi = t.ravel(), phi.ravel()
    u = np.stack([np.sin(t) * np.cos(phi), np.sin(t) * np.sin(phi), np.cos(t)], axis=1)
    values = np.einsum("qpi,pi->qp", sample(g, v, u * 1.3 * r), u) * np.tile(w, 33)
    result = []
    for n in range(1, 14):
        Y = sph_harm_y(n, np.arange(-n, n + 1)[:, None], t, phi)
        result.append(np.sum(abs(values @ Y.conj().T) ** 2, axis=1))
    return result[5][1] / np.sum(result)


def run():
    top, left, right = width()
    print("TE6 peak, half-power limits, width (MHz)", top, left, right, right - left)
    pole = terms(center)[0]
    print("analytical pole (ohms)", pole)
    with open(path / "poles.csv", "w") as file:
        wr = csv.writer(file, lineterminator="\n")
        wr.writerow(
            [
                "triangles",
                "real_ohm",
                "imag_ohm",
                "pencil_residual",
                "sampled_H6_fraction",
            ]
        )
        r = 0.44 * center / 1500
        for m in [6, 8, 10]:
            g = Mesh(sphere(r, m)).operators().incident([13])
            poles, res, v = extract(g)
            checked = []
            for i in np.argsort(abs(poles - z * eta))[:13]:
                assert res[i] < 1e-8
                val = poles[i]
                frac = ""
                if m == 6 and all(abs(val - a) > 1e-5 for a in checked):
                    frac = multipole(g, v[:, i], r)
                    checked.append(val)
                    print(m, val, frac, flush=True)
                wr.writerow([len(g.t), val.real, val.imag, res[i], frac])
    with open(path / "radius.csv", "w") as file:
        wr = csv.writer(file, lineterminator="\n")
        wr.writerow(["delta_micrometers", "RCS_dBsm", "change_dB"])
        lam = wave * 1500 / center
        for dr in [0, -10, 10, -20, 20, -25, 25, -50, 50, -100, 100]:
            y = db(mie((0.44 * wave + dr * 1e-6) / lam, z) * lam**2)
            if dr == 0:
                y0 = y
            wr.writerow([dr, y, y - y0])
    with open(path / "profile.csv", "w") as file:
        wr = csv.writer(file, lineterminator="\n")
        wr.writerow(["MHz", "full_dBsm", "without_TE6_dBsm", "TE6_power"])
        for f in np.linspace(center - 3, center + 3, 601):
            _, a, y = terms(f)
            lam = wave * 1500 / f
            level = db(abs(y) ** 2 / (4 * pi) * lam**2)
            assert abs(level - db(mie(0.44 * f / 1500, z) * lam**2)) < 1e-8
            wr.writerow(
                [f, level, db(abs(y - 13 * a) ** 2 / (4 * pi) * lam**2), abs(a) ** 2]
            )


if __name__ == "__main__":
    run()
