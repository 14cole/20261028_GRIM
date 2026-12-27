"""Analytic sphere scattering references for the BoR solver."""

import math
from typing import Tuple

import numpy as np

from ghost_backend.validation import layers as radial

C0 = 299_792_458.0
ETA0 = 376.730313668


def _nmax_for(x: 'float', pad: 'int' = 12) -> 'int':
    """Wiscombe-style truncation for size parameter x."""
    x = abs(x)
    return max(6, int(math.ceil(x + 4.05 * x ** (1.0 / 3.0))) + pad)


def _coeffs_layered(k0: 'float', core, layers) -> 'Tuple[np.ndarray, np.ndarray]':
    """
    Concentric layers ``(outer_radius_m, eps_r, mu_r)``, from the inside out, on
    a core: ``(radius_m,)`` for PEC or ``(radius_m, eps_r, mu_r)``.

    Debye rules: TM has U and (1/eps) U' continuous, TE has mu instead of eps;
    on a PEC core TM U' = 0 and TE U = 0.
    """
    radii = [float(core[0])] + [float(layer[0]) for layer in layers]
    if radii[0] <= 0.0 or any(a >= b for a, b in zip(radii, radii[1:])):
        raise ValueError("The radii must be positive and grow from the core outward.")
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
