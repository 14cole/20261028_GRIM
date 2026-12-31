"""A rectangular .02 wavelength fin joined to a finite PEC support.
All faces use shared nodes. Wavelength coordinates. No GRIM code.
"""

from b1 import *


def body(h):
    def axis(a, b):
        return np.linspace(a, b, 1 + int(np.ceil((b - a) / h)))

    x = axis(-0.37, 0.37)
    y = np.r_[axis(-0.16, 0)[:-1], axis(0, 0.46)]
    z = np.r_[axis(-0.12, -0.01), axis(0.01, 0.12)]
    grid = [x, y, z]
    shape = tuple(len(a) - 1 for a in grid)
    inside = {
        (i, j, l)
        for i, j, l in np.ndindex(shape)
        if y[j] < 0 or abs((z[l] + z[l + 1]) / 2) < 0.01
    }
    ts = []
    tag = []
    for cell in sorted(inside):
        for k0 in range(3):
            e = np.roll(np.eye(3, dtype=int), -k0, axis=0)
            for sign in [-1, 1]:
                if tuple(cell + sign * e[0]) in inside:
                    continue
                lo = np.array(cell) + int(sign > 0) * e[0]
                a, b, c, d = np.array(
                    [
                        [grid[k][index] for k, index in enumerate(node)]
                        for node in [lo, lo + e[1], lo + e[1] + e[2], lo + e[2]]
                    ]
                )
                faces = (
                    np.array([[a, b, c], [a, c, d]])
                    if sum(cell) % 2
                    else np.array([[a, b, d], [b, c, d]])
                )
                ts.extend(faces[:, ::sign])
                tag.extend([sign if k0 == 2 and y[cell[1]] >= 0 else 0] * 2)
    return np.array(ts), np.array(tag)


def main():
    vals = {}
    for h in [0.19, 0.125, 0.054, 0.044]:
        t, tag = body(h)
        g = Mesh(t).operators().incident(az, 10)
        print("step", h, g.n, g.L.max(), flush=True)
        assert len(g.v) - g.n + len(t) == 2
        for name, coat in [("one", tag > 0), ("both", tag != 0)]:
            vals[name, str(h)] = db(g.solve(coat * 100 / eta) * wave**2)
        for a in shares if h in (0.19, 0.125) else [5]:
            vals["PEC", str(h) + " " + str(a) + "%"] = db(
                g.solve(alpha=0.01 * a) * wave**2
            )
        if h in (0.19, 0.125):
            pts = np.array(
                [[x, y, 0.0] for x in (-0.21, 0, 0.21) for y in (-0.08, 0.14, 0.32)]
            )
            vals["PEC", str(h) + " probes"] = db(interior(g, pts) * wave**2)
    res = {}
    for (name, label), v in vals.items():
        suffix = " 5%" if name == "PEC" else ""
        r = vals[name, "0.044" + suffix]
        b = vals[name, "0.054" + suffix]
        if label.startswith(("0.19", "0.125")):
            res[name, freq, label] = v, r, abs(b - r)
    save("fin", res, az, 10)
    plot(
        "fin",
        res,
        [
            ("PEC", freq, 1, ["0.19 1%", "0.19 5%", "0.19 50%"]),
            ("one", freq, 1, ["0.19", "0.125"]),
            ("both", freq, 1, ["0.19", "0.125"]),
        ],
    )
    np.savez(
        "data/fin_reference.npz",
        **{
            n + "_" + l: v
            for (n, l), v in vals.items()
            if l.startswith(("0.044", "0.054"))
        },
    )


if __name__ == "__main__":
    main()
