"""No added resistance, even inside. Test separate auxiliary boundary conditions."""

from traces import *
from report import save, plot
from mode import sample
from sweep import roots
from power import audit
import csv


def main():
    res = {}
    z = Z0 / eta
    with open("data/deep/neutral_metrics.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "body",
                "MHz",
                "run",
                "condition1",
                "inside_rel_13VV",
                "max_aux_fraction",
                "max_abs_error_dB",
                "miss",
            ]
        )

        def tests(t, body, mhz, r, u):
            g = Mesh(t).operators().incident(az)
            for tag, zi in [
                ("equal", z),
                ("phase", z - 0.1j),
                ("PEC interior", 0.0),
                ("aux", z + 0.1),
            ]:
                x, c, lu = calc(g, z, zi)
                y = db(g.field(x, z) * (wave * 1500 / mhz) ** 2)
                p = (
                    np.array([[0, 0, 0.7], [0.7, 0, 0], [0, 0.7, 0], [0.5, 0.5, 0.25]])
                    * 0.44
                    * (mhz / 1500)
                )
                if body == "disk":
                    p[:, 0] *= 0.12
                if body == "prolate":
                    p[:, 0] *= 1.15
                inc = (
                    np.stack([g.e[27], g.b[27]])[:, None]
                    * np.exp(-1j * k * (p @ g.s[27]))[None, :, None]
                )
                rel = la.norm(inc + sample(g, x[:, 27], p)) / la.norm(inc)
                ext, phys, aux = audit(g, z, zi, x)
                res[body, mhz / 1000, tag] = y, r, u
                row = [
                    body,
                    mhz,
                    tag,
                    c,
                    rel,
                    max(aux / ext),
                    max(abs(y - r)),
                    sum(abs(y - r) > 3),
                ]
                print(*row, flush=True)
                w.writerow(row)
                f.flush()

        for mhz in [1500.0, 1499.5, roots()[1]]:
            radius = 0.44 * mhz / 1500
            r = db(mie(radius, z) * (wave * 1500 / mhz) ** 2)
            tests(
                sphere(radius, 6),
                "sphere",
                mhz,
                r,
                abs(r - db(mie(radius, z, 52) * (wave * 1500 / mhz) ** 2)),
            )
        for name, t, m, n in [
            ("prolate", sphere(0.44, 6) * [1.15, 1, 1], 48, 72),
            ("disk", disk(0.12, 0.18, [Z0] * 4)[0], 2, 3),
        ]:
            a, r = [np.loadtxt(f"data/deep/{name}{i}.txt") for i in [m, n]]
            tests(t, name, 1500.0, r, abs(a - r))
    save("deep/neutral", res)
    plot(
        "deep/neutral",
        res,
        [
            (name, 1.5, 1, ["equal", "phase", "PEC interior"])
            for name in ["sphere", "prolate", "disk"]
        ],
    )


if __name__ == "__main__":
    main()
