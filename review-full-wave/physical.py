"""Equal-mesh timing on one fixed case. Times are for one frequency."""

from quarter import *
from report import *
import gc, resource


def main():
    az = np.tile(np.arange(360), 4)
    el = np.repeat([0, 10, 20, 30], 360)
    start = perf_counter()
    g = Mesh(build("canards", 1.5, 0.3)).incident(az, el)
    del g.D
    t = perf_counter()
    print("mesh and excitation", t - start, flush=True)
    a = field(g, single=True)
    print("four parities", perf_counter() - t, flush=True)
    gc.collect()
    t = perf_counter()
    A = matrix(g, g.n, 0.05)
    B = 0.95 * g.B + 0.05 * g.F
    d = perf_counter()
    b = g.field(solve(A, B, True))
    print("full matrix", d - t, "single solve", perf_counter() - d, flush=True)
    ref = g.field(solve(A, B))
    w = c0 / 1.5e9
    y, r, z = [db(x * w * w) for x in (a, b, ref)]
    print("max relative to double solve", abs(y - z).max(), abs(r - z).max())
    print(
        "max RSS KiB, both tests in one process",
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    res = {("canards", 1.5, "parities"): (y, r, abs(r - z))}
    save("D2", res, az, el)
    plot(
        "D2",
        {key: tuple(x[:720] for x in triplet) for key, triplet in res.items()},
        [("canards", 1.5, p, ["parities"]) for p in [0, 1]],
        np.arange(360),
    )


if __name__ == "__main__":
    main()
