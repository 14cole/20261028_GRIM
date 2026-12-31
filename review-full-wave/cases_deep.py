"""Angle cuts and loss controls. No change to physical Z except explicit test cases."""

from traces import *
from report import save, plot
from pathlib import Path
import csv


def series():
    for m in [6, 5, 7]:
        yield "sphere" + str(m), sphere(0.44, m), Z0 / eta, "ball"
    for m in [6, 8]:
        yield "prolate" + str(m), sphere(0.44, m) * [1.15, 1, 1], Z0 / eta, "prolate"
    for h in [0.12, 0.085, 0.066]:
        t, z = disk(h, 0.18, [Z0] * 4)
        yield "disk" + str(h), t, z, "disk"
    for name in ["react", "opposite", "all", "half", "two", "lo", "hi"]:
        t, z = disk(0.12, *cases[name])
        yield name, t, z, name


def main():
    res = {}
    with open("data/deep/summary.csv", "w") as out:
        wr = csv.writer(out, lineterminator="\n")
        wr.writerow(
            [
                "body",
                "scheme",
                "reference",
                "unknowns",
                "max_side",
                "condition1",
                "miss",
                "weak_miss",
                "weak_count",
                "miss_stable",
                "stable",
                "max_error",
                "median_error",
                "max_ref_change",
            ]
        )

        def record(body, tag, refname, y, r, u, cond, n):
            r, u = np.broadcast_to(r, y.shape), np.broadcast_to(u, y.shape)
            weak = r < r.max() - 20
            err = abs(y - r)
            miss = err > 3
            settled = u <= 0.5
            row = [
                body,
                tag,
                refname,
                n,
                g.L.max(),
                cond,
                sum(miss),
                sum(weak & miss),
                sum(weak),
                sum(miss & settled),
                sum(settled),
                err.max(),
                np.median(err),
                u.max(),
            ]
            wr.writerow(row)
            out.flush()
            res[body + " " + refname, freq, tag] = y, r, u
            print(*row, flush=True)

        for body, t, z, kind in series():
            if kind in ("ball", "prolate", "disk"):
                j0, j1 = (2, 3) if kind == "disk" else (48, 72)
                p0, p1 = [Path(f"data/deep/{kind}{j}.txt") for j in [j0, j1]]
                if not p1.exists():
                    raise FileNotFoundError(p1)
                r = np.loadtxt(p1)
                u = abs(np.loadtxt(p0) - r)
            else:
                r, u = refs(kind)
            g = Mesh(t).operators().incident(az)
            if body == "sphere6":
                assert np.array_equal(g.system(z)[0], system(g, z, z)[0])
            schemes = [("equal", None), ("aux", z + 0.1)]
            if body == "sphere6":
                schemes.extend(
                    [("phase", z - 0.1j), ("unit", 1.0), ("small", z + 0.01)]
                )
            for tag, zi in schemes:
                x, c, lu = calc(g, z, zi)
                y = db(g.field(x, z) * wave**2)
                record(body, tag, "GHOST", y, r, u, c, len(x))
                if kind == "ball":
                    exact = db(mie(0.44, z) * wave**2)
                    record(
                        body,
                        tag,
                        "Mie",
                        y,
                        exact,
                        abs(db(mie(0.44, z, 52) * wave**2) - exact),
                        c,
                        len(x),
                    )
                del x, lu
            del g
    save("deep/cuts", res)
    plot(
        "deep/cuts",
        res,
        [
            (name, freq, 1, ["equal", "aux"])
            for name in ["sphere6 Mie", "sphere6 GHOST", "prolate6 GHOST"]
        ],
    )
    plot(
        "deep/limits",
        res,
        [
            (name + " GHOST", freq, 0, ["equal", "aux"])
            for name in ["disk0.12", "disk0.066", "react"]
        ],
    )


if __name__ == "__main__":
    main()
