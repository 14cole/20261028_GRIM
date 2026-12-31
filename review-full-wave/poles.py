"""Poles as functions of complex normalized impedance at fixed frequency.
Multiply bottom block rows by z, so P(z) = P0 + z P1 is linear.
Eigenvalues of inv(P(s)) P1 are 1/(s - pole). No physical loss is adjusted.
"""

from traces import *
from scipy.special import spherical_jn as jn, spherical_yn as yn
import csv


def analytic(n=5):
    x = k * 0.44
    j = jn(n, x)
    d = jn(n, x, True) + j / x
    h = j + 1j * yn(n, x)
    p = d + 1j * (yn(n, x, True) + yn(n, x) / x)
    return 1j * j / d, -1j * h / p


def extract(g):
    s = Z0 / eta
    # nearest interior TE5 and exterior TE6 multiplets span 11 and 13 dimensions
    a, _ = g.system(s)
    n = g.n
    a[n:] *= s
    lu = la.lu_factor(np.asfortranarray(a), overwrite_a=True)
    first = np.block([[0.5 * g.gram, np.zeros_like(g.T)], [-g.K, g.T]])
    rng = np.random.default_rng(81)
    q = rng.normal(size=(2 * n, 36)) + 1j * rng.normal(size=(2 * n, 36))
    for it in range(9):
        q = la.qr(la.lu_solve(lu, first @ q), mode="economic")[0]
    y = la.lu_solve(lu, first @ q)
    mu, v = la.eig(q.conj().T @ y)
    poles = s - 1 / mu
    x = q @ v
    # Re-evaluate the original pencil residual for every Ritz pair
    res = la.norm(a @ x - (first @ x) / mu, axis=0) / la.norm(a, 1)
    return poles * eta, res, x


def run():
    for n in [5, 6]:
        print("TE", n, "interior and exterior in ohms", np.array(analytic(n)) * eta)
    with open("data/deep/poles.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["m", "quadrature", "real_ohm", "imag_ohm", "relative_pencil_residual"]
        )
        for m, acc in [(6, 0), (5, 0), (7, 0), (8, 0), (6, 3)]:
            g = Mesh(sphere(0.44, m)).operators(acc).incident([13])
            p, s, v = extract(g)
            sel = np.argsort(abs(p - Z0))[:24]
            print(m, acc, "resolved", sum(s < 1e-8))
            for i in sel:
                if s[i] >= 1e-8:
                    continue
                print(round(p[i].real, 6), round(p[i].imag, 6), f"{s[i]:.3g}")
                w.writerow([m, acc, p[i].real, p[i].imag, s[i]])
            f.flush()


if __name__ == "__main__":
    run()
