"""Exact answers for the checks of UPD-264, written for this review and independent of GHOST.

Metal spheres with any number of concentric layers by their series, whole in free space, or as half spheres on
an endless metal plane by images. Time convention exp(+jwt), lossy materials eps' - j eps''.
The field F has sigma = 4 pi |F|^2. ``python exact.py`` checks the module against itself.
"""
import numpy as np
from scipy.special import spherical_jn, spherical_yn

C0 = 299792458.0


def _riccati(n, z):
    """psi, chi and their derivatives for the orders n at the complex number z."""
    j, y = spherical_jn(n, z), spherical_yn(n, z)
    return (z * j, z * y, j + z * spherical_jn(n, z, derivative=True), y + z * spherical_yn(n, z, derivative=True))


def coefficients(radius, layers, k0):
    """a_n and b_n of a metal sphere with ``layers`` [(outer radius, eps, mu)] from the inside out."""
    outer = layers[-1][0] if layers else radius
    x = k0 * outer
    n = np.arange(1, int(x + 4.05 * x ** (1 / 3) + 12) + 1)
    found = []
    for kind in ('electric', 'magnetic'):
        u, v = (np.ones(len(n), complex), np.zeros(len(n), complex))[::1 if kind == 'electric' else -1]
        r = radius
        for out, eps, mu in layers:
            m, p = np.sqrt(complex(eps * mu)), complex(eps if kind == 'electric' else mu)
            psi, chi, dpsi, dchi = _riccati(n, m * k0 * r)
            w = psi * dchi - dpsi * chi
            a, b = (u * dchi - (p / m) * v * chi) / w, ((p / m) * v * psi - u * dpsi) / w
            psi, chi, dpsi, dchi = _riccati(n, m * k0 * out)
            u, v = a * psi + b * chi, (m / p) * (a * dpsi + b * dchi)
            r = out
        psi, chi, dpsi, dchi = _riccati(n, complex(x))
        zeta, dzeta = psi - 1j * chi, dpsi - 1j * dchi                     # outgoing for exp(+jwt)
        found.append((u * dpsi - v * psi) / (u * dzeta - v * zeta))
    return found


def amplitudes(radius, layers, k0, angles_deg):
    """S1 and S2 at these scattering angles (0 is forward)."""
    a, b = coefficients(radius, layers, k0)
    c = np.cos(np.radians(np.atleast_1d(np.asarray(angles_deg, float))))
    pi0, pi1 = np.zeros(len(c)), np.ones(len(c))
    s1, s2 = np.zeros(len(c), complex), np.zeros(len(c), complex)
    for i in range(len(a)):
        n = i + 1
        tau = n * c * pi1 - (n + 1) * pi0
        f = (2 * n + 1) / (n * (n + 1))
        s1 += f * (a[i] * pi1 + b[i] * tau)
        s2 += f * (a[i] * tau + b[i] * pi1)
        pi0, pi1 = pi1, ((2 * n + 1) * c * pi1 - (n + 1) * pi0) / n
    return s1, s2


def sphere(radius, layers, ghz):
    """F straight back from a whole sphere in free space, one number."""
    k0 = 2e9 * np.pi * ghz / C0
    return complex(amplitudes(radius, layers, k0, 180.0)[0][0] / (1j * k0))


def half_sphere(radius, layers, ghz, aspects_deg):
    """F straight back, (VV, HH), from a half sphere on an endless metal plane; aspect 0 looks straight at the plane."""
    k0 = 2e9 * np.pi * ghz / C0
    back = amplitudes(radius, layers, k0, 180.0)[0][0]
    s1, s2 = amplitudes(radius, layers, k0, 2.0 * np.asarray(aspects_deg, float))
    return np.array([back - s2, back - s1]) / (1j * k0)


def db(f):
    return 20.0 * np.log10(np.maximum(np.abs(f), 1e-300)) + 10.0 * np.log10(4.0 * np.pi)


if __name__ == '__main__':
    k = 2e9 * np.pi * 3 / C0
    bare = sphere(.05, [], 3)
    print('metal sphere, 50 mm, 3 GHz: %.3f dBsm; far below its size (Rayleigh, 9 (ka)^4 pi a^2): %.4f and %.4f dB' % (
        db(bare), db(sphere(.0005, [], 3)), 10 * np.log10(9 * (k * .0005) ** 4 * np.pi * .0005 ** 2)))
    print('large metal sphere against pi a^2: %.3f dB' % (db(sphere(3., [], 3)) - 10 * np.log10(np.pi * 9)))
    print('a layer of air changes it by %.1e; one layer cut into three by %.1e' % (
        abs(sphere(.05, [(.06, 1, 1)], 3) / bare - 1), abs(sphere(.05, [(.052, 3 - .3j, 1.2 - .1j), (.055, 3 - .3j, 1.2 - .1j), (.06, 3 - .3j, 1.2 - .1j)], 3)
                                                          / sphere(.05, [(.06, 3 - .3j, 1.2 - .1j)], 3) - 1)))
    a, b = coefficients(.05, [(.06, 4., 1.)], k)
    n = np.arange(1, len(a) + 1)
    total, scattered = np.sum((2 * n + 1) * (a + b).real), np.sum((2 * n + 1) * (abs(a) ** 2 + abs(b) ** 2))
    print('without loss, what is taken from the wave less what is scattered: %.1e of it' % abs(1 - scattered / total))
    # Small half sphere on metal: a dipole normal to the plane, 4 pi a^3 (V), and one along it, 2 pi a^3.
    a, t = .0005, np.array([0., 30., 60., 90.])
    v, h = half_sphere(a, [], 3, t)
    s = np.sin(np.radians(t))
    print('small half sphere, F/(k^2 a^3): VV %s HH %s; the two dipoles give %s and %s' % (
        np.round(abs(v) / (k * k * a ** 3), 4), np.round(abs(h) / (k * k * a ** 3), 4),
        np.round(abs(2 * s * s - (-1) * 1.), 4), np.round(np.cos(np.radians(t)) ** 2, 4)))
