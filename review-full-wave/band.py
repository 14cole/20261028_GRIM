"""Fixed physical sphere, 1-10 GHz. No interpolation between samples."""

from b1 import *
from scipy.optimize import brentq


def test():
    radius = 0.0265
    res = {}
    with open("data/band_condition.csv", "w") as out:
        print("GHz,m,side,MFIE_pct,estimated_condition_1", file=out)
        frs = list(range(1, 11))
        for n in range(1, 5):
            for pol in (0, 1):

                def fn(x):
                    return jn(n, x) if pol == 0 else jn(n, x, True) + jn(n, x) / x

                for a in np.arange(0.5, 5.56, 0.01):
                    if fn(a) * fn(a + 0.01) < 0:
                        f = brentq(fn, a, a + 0.01) * c0 / (k * radius * 1e9)
                        if f <= 10:
                            frs.append(f)
        for fr in sorted(frs):
            w = c0 / fr / 1e9
            r = radius / w
            m = max(2, int(np.ceil(r * 1.25 / 0.3)))
            g = Mesh(sphere(r, m)).operators().incident(az)
            ref = db(mie(r) * w * w)
            u = abs(db(mie(r, 0, 52) * w * w) - ref)
            for a in shares:
                print(
                    fr,
                    m,
                    g.L.max(),
                    a,
                    cond(g.system(alpha=0.01 * a)[0]),
                    sep=",",
                    file=out,
                    flush=True,
                )
                res["sphere26.5mm", fr, str(a) + "%"] = (
                    db(g.solve(alpha=0.01 * a) * w * w),
                    ref,
                    u,
                )
            pts = np.r_[np.zeros((1, 3)), 0.45 * r * np.eye(3), -0.45 * r * np.eye(3)]
            res["sphere26.5mm", fr, "7 probes"] = db(interior(g, pts) * w * w), ref, u
    save("band", res)


if __name__ == "__main__":
    test()
