"""External study of a grounded homogeneous shell. Positive Im eps for exp(-iwt)."""

from refs import *
from report import save, plot


def layer(r, th, eps, N=36):
    n = np.arange(1, N + 1)

    def pair(x, f):
        return f(n, x), f(n, x, True) + f(n, x) / x

    m = np.sqrt(eps)
    ji, di = pair(k * m * (r - th), jn)
    yi, bi = pair(k * m * (r - th), yn)
    j, d = pair(k * m * r, jn)
    y, b = pair(k * m * r, yn)
    # Tangential E vanishes at inner conductor (TE value, TM derivative).
    zte = (j * yi - y * ji) / (1j * m * (d * yi - b * ji))
    ztm = (d * bi - b * di) / (-1j * m * (j * bi - y * di))
    return modal(r, zte, ztm, n)


def modal(r, zte, ztm, n):
    x = k * r
    j = jn(n, x)
    d = jn(n, x, True) + j / x
    h = j + 1j * yn(n, x)
    p = d + 1j * (yn(n, x, True) + yn(n, x) / x)
    b = (j - 1j * zte * d) / (h - 1j * zte * p)
    a = (d + 1j * ztm * j) / (p + 1j * ztm * h)
    return abs(np.sum((2 * n + 1) * (-1.0) ** n * (a - b))) ** 2 / (4 * pi)


def main():
    eps = 3.2 + 0.08j
    m = np.sqrt(eps)
    res = {}
    for r in [0.44, 1.0, 2.0]:
        for th in [0.002, 0.01, 0.02, 0.05, 0.10]:
            z = -1j * np.tan(k * m * th) / m
            ref = db(layer(r, th, eps) * wave**2)
            change = abs(ref - db(layer(r, th, eps, 48) * wave**2))
            y = db(mie(r, z) * wave**2)
            print(r, th, z * eta, y, ref, change)
            assert change < 1e-5
            res["sphere" + str(r), freq, str(th)] = np.full(362, y), ref, change
    save("B5", res)
    plot(
        "B5",
        res,
        [
            (body, freq, 0, ["0.05"])
            for body in ["sphere0.44", "sphere1.0", "sphere2.0"]
        ],
    )


if __name__ == "__main__":
    main()
