"""moved_ball.py: the formula of flat_triangles.py on balls of metal and of impedance skins, against exact series (exp(-iwt), k = 1).

A ball that grows by h is a skin that moves outward by h everywhere. Its backscattered field is known exactly for every radius,
and so are the currents, so the slope of the field over the radius tells whether the formula is right.
"""
import numpy as np
from scipy.special import spherical_jn, spherical_yn

MU, W = np.polynomial.legendre.leggauss(200)


def parts(radius, z):
    """The orders, the coefficients of the scattered waves, and the functions of the radius that they need."""
    n = np.arange(1, int(radius + 4.0 * radius ** (1.0 / 3.0) + 12.0))
    j, y = (f(n, radius) for f in (spherical_jn, spherical_yn))
    dj, dy = (f(n, radius, True) for f in (spherical_jn, spherical_yn))
    psi, xi, dpsi, dxi = radius * j, radius * (j + 1j * y), j + radius * dj, (j + 1j * y) + radius * (dj + 1j * dy)
    return n, (dpsi + 1j * z * psi) / (dxi + 1j * z * xi), (psi - 1j * z * dpsi) / (xi - 1j * z * dxi), psi, xi, dpsi, dxi


def angles(mu, n):
    pi = np.zeros((len(n) + 1, len(mu)))
    pi[1] = 1.0
    for q in range(2, len(n) + 1):
        pi[q] = ((2 * q - 1) * mu * pi[q - 1] - q * pi[q - 2]) / (q - 1)
    return pi[1:], np.array([q * mu * pi[q] - (q + 1) * pi[q - 1] for q in range(1, len(n) + 1)])


def backward(radius, z):
    n, a, b, *_ = parts(radius, z)
    pi, tau = angles(np.array([-1.0]), n)
    return ((2 * n + 1) / (n * (n + 1)) * (a * tau[:, 0] + b * pi[:, 0])).sum() / 1j


def by_formula(radius, z):
    n, a, b, psi, xi, dpsi, dxi = parts(radius, z)
    pi, tau = angles(MU, n)
    order = 1j ** n * (2 * n + 1) / (n * (n + 1))

    def along(f, g):
        return ((order * f)[:, None] * g).sum(0) / radius

    def out(f):
        return -1j * ((order * n * (n + 1) * f)[:, None] * pi).sum(0) / radius ** 2 * np.sqrt(1.0 - MU ** 2)

    # The magnetic field along the skin, and with it the currents; the fields out of the skin are their divergences.
    first = along(psi - a * xi, pi) - 1j * along(dpsi - b * dxi, tau)
    other = along(psi - a * xi, tau) - 1j * along(dpsi - b * dxi, pi)
    current = np.pi * radius ** 2 * (W * (first ** 2 + other ** 2)).sum()
    electric, magnetic = (-np.pi * radius ** 2 * (W * out(f) ** 2).sum() for f in (psi - a * xi, psi - b * xi))
    return (current - electric - z ** 2 * current + magnetic) / (4.0 * np.pi)


worst = 0.0
for radius in (3.0, 7.0):
    for z in (0.0, -0.17j, 0.585 - 0.696j, 0.5, 1.0, 3.0 - 1.0j):
        exact = (backward(radius + 1e-4, z) - backward(radius - 1e-4, z)) / 2e-4
        found = by_formula(radius, z)
        worst = max(worst, abs(found - exact))
        print(f"radius {radius:g}/k, impedance {z}: slope of the exact series {exact:.5f}, by the formula {found:.5f}")
print("RIGHT" if worst < 1e-6 else "WRONG", f"(at most {worst:.0e} apart)")
