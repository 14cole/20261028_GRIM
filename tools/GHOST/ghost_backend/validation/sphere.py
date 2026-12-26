"""Analytic sphere scattering references for the BoR solver."""

import math
from typing import Tuple

import numpy as np
from scipy import special as sp

from ghost_backend.validation import layers as radial

C0 = 299_792_458.0
ETA0 = 376.730313668


def _riccati_psi(nmax: 'int', z: 'complex') -> 'Tuple[np.ndarray, np.ndarray]':
    """psi_n(z) = z j_n(z) and psi_n'(z), n = 0..nmax."""
    n = np.arange(0, nmax + 1)

    jn = np.sqrt(np.pi / (2.0 * z)) * sp.jv(n + 0.5, z)
    jnm1 = np.empty_like(jn)
    jnm1[1:] = jn[:-1]
    jnm1[0] = np.cos(z) / z
    psi = z * jn
    dpsi = z * jnm1 - n * jn
    return psi, dpsi


def _riccati_zeta(nmax: 'int', z: 'complex') -> 'Tuple[np.ndarray, np.ndarray]':
    """zeta_n(z) = z y_n(z) and zeta_n'(z), n = 0..nmax."""
    n = np.arange(0, nmax + 1)
    yn = np.sqrt(np.pi / (2.0 * z)) * sp.yv(n + 0.5, z)
    ynm1 = np.empty_like(yn)
    ynm1[1:] = yn[:-1]
    ynm1[0] = np.sin(z) / z
    zeta = z * yn
    dzeta = z * ynm1 - n * yn
    return zeta, dzeta


def _riccati_xi(nmax: 'int', z: 'complex') -> 'Tuple[np.ndarray, np.ndarray]':
    """xi_n(z) = psi_n - j zeta_n = z h_n^(2)(z) (outgoing, e^{+jwt})."""
    psi, dpsi = _riccati_psi(nmax, z)
    zeta, dzeta = _riccati_zeta(nmax, z)
    return psi - 1j * zeta, dpsi - 1j * dzeta


def _nmax_for(x: 'float', pad: 'int' = 12) -> 'int':
    """Wiscombe-style truncation for size parameter x."""
    x = abs(x)
    return max(6, int(math.ceil(x + 4.05 * x ** (1.0 / 3.0))) + pad)


def _coeffs_pec(x: 'float', nmax: 'int') -> 'Tuple[np.ndarray, np.ndarray]':
    psi, dpsi = _riccati_psi(nmax, x)
    xi, dxi = _riccati_xi(nmax, x)
    a = -dpsi / dxi
    b = -psi / xi
    return a, b


def _coeffs_impedance(x: 'float', zs: 'complex', nmax: 'int') -> 'Tuple[np.ndarray, np.ndarray]':
    """
    Leontovich sphere.  Modal equations (outward normal):
        TM: [dpsi + A dxi] = +(j zs/eta0) [psi + A xi]
        TE: [psi + B xi]  = -(j zs/eta0) [dpsi + B dxi]
    The RELATIVE sign between TM and TE is pinned by Weston's theorem:
    a Z_s = eta0 impedance sphere has identically zero backscatter
    (A_n == B_n for every mode).  The same-sign variant violates it by
    +28 dB above PEC (physically impossible for a passive matched
    absorber) -- the exact analog of the TE sign bug found in the 2D
    solver.  zs -> 0 reduces both to the PEC conditions.
    """
    psi, dpsi = _riccati_psi(nmax, x)
    xi, dxi = _riccati_xi(nmax, x)
    g = 1j * complex(zs) / ETA0
    a = -(dpsi - g * psi) / (dxi - g * xi)
    b = -(psi + g * dpsi) / (xi + g * dxi)
    return a, b


def _coeffs_layered(k0: 'float', core, layers) -> 'Tuple[np.ndarray, np.ndarray]':
    """
    Concentric layers ``(outer_radius_m, eps_r, mu_r)``, from the inside out, on
    a core: ``(radius_m,)`` for PEC or ``(radius_m, eps_r, mu_r)``.

    Debye rules: TM has U and (1/eps) U' continuous, TE has mu instead of eps;
    on a PEC core TM U' = 0 and TE U = 0.
    """
    radii = [float(core[0])] + [float(layer[0]) for layer in layers]
    if radii[0] <= 0.0 or any(a >= b for a, b in zip(radii, radii[1:])):
        raise ValueError("The radii must be positive and grow from the core outwards.")
    media = [(radial.wave_number(k0, e, u), complex(e), complex(u))
             for e, u in [layer[1:] for layer in layers] + ([core[1:]] if len(core) == 3 else [])]
    nmax = _nmax_for(max([k0 * radii[-1]] + [abs(k) * r for (k, _, _), r in zip(media, radii[1:] + radii[:1])]))
    order = radial.orders(nmax, k0, radii[-1], 0.5)
    found = []
    for pol in ("TM", "TE"):
        weights = [1.0 / (e if pol == "TM" else u) for _, e, u in media]
        if len(core) == 3:
            value, flux = radial.inside(order, media[-1][0], weights[-1], radii[0], True)
        else:
            value = np.full(order.shape, complex(pol == "TM"))
            flux = np.full(order.shape, complex(pol == "TE"))
        for (k, _, _), weight, inner, outer in zip(media, weights, radii, radii[1:]):
            value, flux = radial.across(order, value, flux, k, weight, inner, outer, True)
        found.append(radial.reflected(order, value, flux, k0, radii[-1], True))
    return found[0], found[1]


def _backscatter_sigma(k: 'float', a_n: 'np.ndarray', b_n: 'np.ndarray') -> 'float':
    """sigma_back = (lambda^2/4pi) |sum (-1)^n (2n+1)(A_n - B_n)|^2, n>=1."""
    n = np.arange(1, len(a_n))
    s = np.sum(((-1.0) ** n) * (2 * n + 1) * (a_n[1:] - b_n[1:]))
    lam = 2.0 * math.pi / k
    return float((lam ** 2 / (4.0 * math.pi)) * abs(s) ** 2)


def _sigma_scat_ext(k: 'float', a_n: 'np.ndarray', b_n: 'np.ndarray') -> 'Tuple[float, float]':
    """Total scattering and extinction cross sections (m^2)."""
    n = np.arange(1, len(a_n))
    w = 2 * n + 1
    sca = (2.0 * math.pi / k ** 2) * np.sum(w * (np.abs(a_n[1:]) ** 2 + np.abs(b_n[1:]) ** 2))
    ext = -(2.0 * math.pi / k ** 2) * np.sum(w * np.real(a_n[1:] + b_n[1:]))
    return float(sca), float(ext)


def _pi_tau(nmax: 'int', cos_t: 'float') -> 'Tuple[np.ndarray, np.ndarray]':
    """Angular functions pi_n, tau_n (n = 0..nmax) by recurrence."""
    pi = np.zeros(nmax + 1)
    tau = np.zeros(nmax + 1)
    pi[1] = 1.0
    tau[1] = cos_t
    for n in range(2, nmax + 1):
        pi[n] = ((2 * n - 1) * cos_t * pi[n - 1] - n * pi[n - 2]) / (n - 1)
        tau[n] = n * cos_t * pi[n] - (n + 1) * pi[n - 1]
    return pi, tau


def _bistatic_sigma(k: 'float', a_n: 'np.ndarray', b_n: 'np.ndarray', theta_bis_deg: 'float') -> 'Tuple[float, float]':
    """
    Bistatic (sigma_VV, sigma_HH) at bistatic angle theta (180 deg = back).
    S2 pairs A with tau (E-plane), S1 pairs A with pi (H-plane).
    """
    nmax = len(a_n) - 1
    ct = math.cos(math.radians(theta_bis_deg))
    pi_n, tau_n = _pi_tau(nmax, ct)
    n = np.arange(1, nmax + 1)
    w = (2 * n + 1) / (n * (n + 1))
    s1 = np.sum(w * (a_n[1:] * pi_n[1:] + b_n[1:] * tau_n[1:]))
    s2 = np.sum(w * (a_n[1:] * tau_n[1:] + b_n[1:] * pi_n[1:]))


    lam = 2.0 * math.pi / k
    pref = lam ** 2 / math.pi
    return float(pref * abs(s2) ** 2), float(pref * abs(s1) ** 2)


def sigma_pec_sphere(radius_m: 'float', freq_hz: 'float') -> 'float':
    k = 2.0 * math.pi * freq_hz / C0
    x = k * radius_m
    a, b = _coeffs_pec(x, _nmax_for(x))
    return _backscatter_sigma(k, a, b)


def sigma_impedance_sphere(radius_m: 'float', freq_hz: 'float', zs_ohm: 'complex') -> 'float':
    k = 2.0 * math.pi * freq_hz / C0
    x = k * radius_m
    a, b = _coeffs_impedance(x, zs_ohm, _nmax_for(x))
    return _backscatter_sigma(k, a, b)


def sigma_electric_sheet_sphere(radius_m, freq_hz, zs_ohm):
    """Air/air electric sheet: continuous E, n x (H_out-H_in)=E/Zs.

    Independent regular/outgoing radial boundary match, with no excluded
    conductor interior. Zs=0 gives PEC; increasing |Zs| gives transparency.
    """
    k = 2*np.pi*freq_hz/C0
    nmax = _nmax_for(k*radius_m)
    psi, dp = _riccati_psi(nmax, k*radius_m)
    xi, dx = _riccati_xi(nmax, k*radius_m)
    g = 1j*complex(zs_ohm)/ETA0
    a, b = np.zeros(nmax+1, complex), np.zeros(nmax+1, complex)
    for n in range(1, nmax+1):
        a[n] = np.linalg.solve([[dx[n], -dp[n]], [dx[n]-g*xi[n], g*psi[n]]], [-dp[n], -dp[n]+g*psi[n]])[0]
        b[n] = np.linalg.solve([[xi[n], -psi[n]], [xi[n]+g*dx[n], -g*dp[n]]], [-psi[n], -psi[n]-g*dp[n]])[0]
    return _backscatter_sigma(k, a, b)


def sigma_dielectric_sphere(radius_m: 'float', eps_r: 'complex', mu_r: 'complex', freq_hz: 'float') -> 'float':
    k = 2.0 * math.pi * freq_hz / C0
    return _backscatter_sigma(k, *_coeffs_layered(k, (radius_m, eps_r, mu_r), []))


def sigma_coated_pec_sphere(core_radius_m: 'float', outer_radius_m: 'float',
                            eps_r: 'complex', mu_r: 'complex', freq_hz: 'float') -> 'float':
    k = 2.0 * math.pi * freq_hz / C0
    return _backscatter_sigma(k, *_coeffs_layered(k, (core_radius_m,), [(outer_radius_m, eps_r, mu_r)]))


def sigma_multilayer_pec_sphere(radii_m, eps_list, mu_list,
                                freq_hz: 'float') -> 'float':
    """Backscatter RCS (m^2) of a PEC sphere under N concentric coating
    layers.  radii_m = [core, r1, ..., rN] ascending; eps/mu inner->outer."""
    if len(radii_m) != len(eps_list) + 1 or len(mu_list) != len(eps_list):
        raise ValueError("radii_m must be [core, r1..rL]; eps/mu one per layer.")
    k = 2.0 * math.pi * freq_hz / C0
    return _backscatter_sigma(k, *_coeffs_layered(k, (radii_m[0],), list(zip(radii_m[1:], eps_list, mu_list))))


def sigma_bistatic_pec_sphere(radius_m: 'float', freq_hz: 'float', theta_bis_deg: 'float') -> 'Tuple[float, float]':
    """(sigma_VV, sigma_HH) at bistatic angle theta (180 = backscatter)."""
    k = 2.0 * math.pi * freq_hz / C0
    x = k * radius_m
    a, b = _coeffs_pec(x, _nmax_for(x))
    return _bistatic_sigma(k, a, b, theta_bis_deg)


def cross_sections_dielectric_sphere(radius_m: 'float', eps_r: 'complex', mu_r: 'complex',
                                     freq_hz: 'float') -> 'Tuple[float, float]':
    """(sigma_scattering, sigma_extinction) in m^2 -- optical-theorem gates."""
    k = 2.0 * math.pi * freq_hz / C0
    return _sigma_scat_ext(k, *_coeffs_layered(k, (radius_m, eps_r, mu_r), []))
