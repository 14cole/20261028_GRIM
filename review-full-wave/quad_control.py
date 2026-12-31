"""Keep geometry fixed when varying integration accuracy. Include a real scattering peak."""

from traces import *
from report import save, plot
from sweep import roots


def run():
    z = Z0 / eta
    res = {}
    for acc in [1, 3]:
        g = Mesh(sphere(0.44, 6)).operators(acc).incident(az)
        for tag, zi in [("equal", None), ("aux", z + 0.1)]:
            x, c, lu = calc(g, z, zi)
            y = db(g.field(x, z) * wave**2)
            r = db(mie(0.44, z) * wave**2)
            print(acc, tag, c, np.max(abs(y - r)), sum(abs(y - r) > 3), flush=True)
            res["rule" + str(acc), freq, tag] = (
                y,
                r,
                abs(db(mie(0.44, z, 52) * wave**2) - r),
            )
    for f in [roots()[1], 1499.5]:
        radius = 0.44 * f / 1500
        g = Mesh(sphere(radius, 6)).operators().incident(az)
        w = wave * 1500 / f
        for tag, zi in [("equal", None), ("aux", z + 0.1)]:
            x, c, lu = calc(g, z, zi)
            y = db(g.field(x, z) * w**2)
            r = db(mie(radius, z) * w**2)
            res["sphere", f * 0.001, tag] = y, r, abs(db(mie(radius, z, 52) * w**2) - r)
    save("deep/control", res)
    plot(
        "deep/control",
        res,
        [
            ("sphere", roots()[1] * 0.001, 1, ["equal", "aux"]),
            ("sphere", 1499.5 * 0.001, 1, ["equal", "aux"]),
            ("rule3", freq, 1, ["equal", "aux"]),
        ],
    )


if __name__ == "__main__":
    run()
