"""Fixed physical radius. Freeze material impedance even at off-center frequencies."""

from traces import *
import csv
from scipy.optimize import brentq
from scipy.special import spherical_jn, spherical_yn
from pathlib import Path


def roots():
    f = lambda u, n, x: u(n, x, True) / u(n, x) + 1 / x
    x1 = brentq(lambda x: f(spherical_jn, 5, x) - 2, 2, 3)
    x2 = brentq(lambda x: f(spherical_yn, 6, x) + 2, 2, 3)
    return np.array([x1, x2]) * 1500 / (k * 0.44)


def run():
    z = Z0 / eta
    center, physical = roots()
    with open("data/deep/sweep.csv", "w") as file:
        wr = csv.writer(file, lineterminator="\n")
        wr.writerow(
            [
                "MHz",
                "Mie_dBsm",
                "case",
                "test_dBsm",
                "diff_dB",
                "below_peak_dB",
                "ref_change_dB",
                "cond1_est",
                "coefficient_l2",
            ]
        )
        fs = np.unique(
            np.r_[
                physical,
                center,
                1490,
                1495,
                1498,
                1499,
                1499.5,
                1499.75,
                1499.9,
                1500,
                1500.1,
                1500.25,
                1500.5,
                1501,
                1502,
                1505,
                1510,
            ]
        )

        def exact(f, n=36):
            return db(mie(0.44 * f / 1500, z, n) * (wave * 1500 / f) ** 2)

        for f in sorted(fs, key=lambda a: abs(a - 1500)):
            r = 0.44 * f / 1500
            ref = exact(f)
            g = Mesh(sphere(r, 6)).operators().incident([13])
            for name, zi in [("equal", None), ("aux", z + 0.1)]:
                x, c, lu = calc(g, z, zi)
                y = db(g.field(x, z)[1] * (wave * 1500 / f) ** 2)
                row = [
                    f,
                    ref,
                    name,
                    y,
                    y - ref,
                    0,
                    abs(ref - exact(f, 52)),
                    c,
                    la.norm(x[:, 1]),
                ]
                wr.writerow(row)
                file.flush()
                print(*row, flush=True)


if __name__ == "__main__":
    run()
