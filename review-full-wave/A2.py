from quarter import *
from report import save, plot
import sys

az = np.tile(np.arange(181), 4)
el = np.repeat([0, 10, 20, 30], 181)
names = {"canards": 1.5, "straight": 1.5, "rocket": 3}


def run(name, h, local=1):
    fr = names[name]
    path = Path(f"data/{name}_{h}_{local}.txt")
    if not path.exists() or "--fresh" in sys.argv:
        t0 = perf_counter()
        g = Mesh(build(name, fr, h, local))
        print(name, h, local, g.n, g.L.max(), flush=True)
        if name != "rocket":
            g.incident(az, el)
        if name == "rocket":
            # Rotate the illumination into the symmetry frame of the 12 degree fin offset.
            a = np.radians(12)
            R = np.array(
                [[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]
            )
            g.incident(az, el, R)
        del g.D
        print("rhs", perf_counter() - t0, flush=True)
        y = db(field(g) * (c0 / fr / 1e9) ** 2)
        np.savetxt(
            path,
            y,
            header=f"{g.n} edges max {g.L.max()} wavelengths HH then VV",
            fmt="%.10f",
        )
        print("elapsed", perf_counter() - t0, flush=True)
    return np.loadtxt(path)


def main():
    res = {}
    cut = {}
    for name, fr in names.items():
        y, b, r = [run(name, h) for h in [0.3, 0.24, 0.2]]
        u = abs(b - r)
        for label, a in [("0.30", y), ("0.24", b)]:
            res[name, fr, label] = a, r, u
            cut[name, fr, label] = a[362:724], r[362:724], u[362:724]
    save("A2", res, az, el)
    for p in [0, 1]:
        plot(
            "A2" + str(p), cut, [(n, f, p, ["0.30", "0.24"]) for n, f in names.items()]
        )


if __name__ == "__main__":
    main()
