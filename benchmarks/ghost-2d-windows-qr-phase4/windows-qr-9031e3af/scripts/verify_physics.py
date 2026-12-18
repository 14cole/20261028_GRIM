"""Check convergence tables from portable field samples and an independent
scalar power-series calculation for the two circular material pairs.

The series is for these small arguments only. This file uses the standard
library and does not load SciPy, GHOST, or physical.py.
"""

import cmath
import math
from collections import defaultdict
from functools import lru_cache
from math import factorial, pi

from tables import OUT, read_table
from verify import close, unique

GAMMA = 0.57721566490153286060651209008240243


@lru_cache(None)
def jy(n, z):
    """Integer-order Frobenius series through 29 powers of (z/2)^2."""
    assert 0 < abs(z) < 2.2 and 0 <= n <= 24
    h = z / 2
    j = 0j
    correction = 0j
    for k in range(29):
        term = (-1) ** k * h ** (n + 2 * k) / (factorial(k) * factorial(n + k))
        j += term
        harmonic = sum(1 / u for u in range(1, k + 1)) + sum(1 / u for u in range(1, n + k + 1))
        correction += term * harmonic
    singular = sum(factorial(n - k - 1) * h ** (2 * k - n) / factorial(k) for k in range(n))
    y = (2 * (cmath.log(h) + GAMMA) * j - singular - correction) / pi
    return j, y


def pair(n, x):
    j, y = jy(n, x)
    a, b = jy(n + 1, x)
    return (j, y), (n * j / x - a, n * y / x - b)


def scalar_series(pol, eps, mu, terms):
    # Eliminate the two layer coefficients using the inner PEC condition.
    # Match the exterior logarithmic derivative by cross multiplication.
    k = 2 * pi * 1e9 / 299792458
    x = k * 0.05
    m = cmath.sqrt(eps * mu)
    material = eps if pol == "VV" else mu
    ans = 0j
    for n in range(terms + 1):
        r, s = pair(n, m * k * 0.04)[1 if pol == "VV" else 0]
        (a, b), (u, v) = pair(n, m * x)
        value = a * s - b * r
        slope = (u * s - v * r) * m / material
        (j, y), (jp, yp) = pair(n, x)
        numerator = j * slope - jp * value
        denominator = (jp - 1j * yp) * value - (j - 1j * y) * slope
        ans += (2 if n else 1) * (-1) ** n * numerator / denominator
    return -4j * ans


def references(refs):
    assert len(refs) == 4
    largest = 0
    for (case, pol), r in refs.items():
        eps = complex(float(r["eps_real"]), float(r["eps_imag"]))
        mu = complex(float(r["mu_real"]), float(r["mu_imag"]))
        assert eps == complex(2.8, -0.06)
        assert mu == (complex(1.3, -0.02) if case == "circleMag" else 1)
        ref = complex(float(r["real"]), float(r["imag"]))
        for order in (12, 18, 22):
            err = abs(scalar_series(pol, eps, mu, order) - ref) / abs(ref)
            assert err < 2e-14, (case, pol, order, err)
            largest = max(largest, err)
        width = abs(ref) ** 2 * 299792458 / (8 * pi * 1e9)
        close(r["sigma_m"], width)
        close(r["independent_width_m"], width)
    return largest


def sample(x):
    return complex(float(x["real"]), float(x["imag"]))


def dense(key):
    out = defaultdict(list)
    for row in read_table("dense/" + key):
        p = row["pol"]
        assert float(row["angle"]) == int(row["position"]) == len(out[p])
        out[p].append(sample(row))
    assert set(out) == {"VV", "HH"} and all(len(x) == 361 for x in out.values())
    return out


def near(a, b):
    # Comparisons between scalar modulus and NumPy complex abs, in the
    # continuum diagnostic only. No solver decision is based on this.
    assert math.isclose(float(a), b, rel_tol=5e-11, abs_tol=5e-15), (a, b)


def check_physics():
    refs = unique("physics/series", "case pol", OUT)
    largest = references(refs)
    curves = unique("physics/polygon", "run pol", OUT)
    assert len(curves) == 140
    actual = set()
    for case in ("circle", "circleMag"):
        for n in (64, 128, 256, 512, 1024):
            lu = f"{case}N{n}-lu"
            fields = defaultdict(list, {(lu, p): a for p, a in dense(lu).items()})
            for r in read_table("columns/" + lu):
                values = fields[r["run"], r["pol"]]
                assert len(values) == int(r["position"]) == float(r["angle"])
                values.append(sample(r))
            assert len(fields) == 14
            for (run, p), a in fields.items():
                assert len(a) == 361
                r = curves[run, p]
                assert int(r["m"]) == n and case == r["case"]
                actual.add((run, p))
                y = sample(refs[case, p])
                e = [abs(z - y) / abs(y) for z in a]
                near(r["relative_complex_max"], max(e))
                near(r["relative_complex_max"], e[int(r["worst_angle"])])
                near(r["relative_complex_rms"], math.sqrt(sum(t * t for t in e) / len(e)))
                near(r["relative_width_max"], max(abs(abs(z / y) ** 2 - 1) for z in a))
                near(r["magnitude_spread"], (max(map(abs, a)) - min(map(abs, a))) / abs(y))
    assert actual == curves.keys()
    rows = unique("physics/refinement", "per_side pol", OUT)
    square = {int(n): dense(r["run"]) for (n, p), r in rows.items() if p == "VV"}
    assert len(rows) == 26 and len(square) == 13

    def gap(a, b):
        return max(abs(x - y) for x, y in zip(a, b, strict=True))

    for (n, p), r in rows.items():
        m = int(n)
        y = square[960][p]
        x = square[m][p]
        close(r["peak_vs_finest"], gap(x, y) / max(map(abs, y)))
        close(
            r["l2_vs_finest"],
            math.sqrt(
                sum(abs(u - v) ** 2 for u, v in zip(x, y, strict=True)) / sum(abs(t) ** 2 for t in y)
            ),
        )
        near(
            r["width_vs_finest"],
            max(abs(abs(u) ** 2 - abs(v) ** 2) for u, v in zip(x, y, strict=True))
            / max(map(abs, y)) ** 2,
        )
        if r["previous"]:
            close(r["previous_gap"], gap(x, square[int(r["previous"])][p]) / max(map(abs, x)))
        if r["doubling_order"]:
            prev = square[m // 2][p]
            close(r["doubling_order"], math.log2(gap(square[m // 4][p], prev) / gap(prev, x)))
    print(
        f"Rechecked {len(curves)} polygon and {len(rows)} square curves. Largest difference from independent power series {largest:.5g}."
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    check_physics()
