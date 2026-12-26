"""Closed-form 2D scattering-width series for circular cylinders."""

import numpy as np
from scipy import special as sp

from ghost_backend.validation import layers as radial


C0 = 299_792_458.0
ETA0 = 376.730313668


def _hankel2(n, z):
    """Hankel function of the second kind, order n, argument z."""
    return sp.hankel2(n, z)


def _jn(n, z):
    return sp.jn(n, z)


def _jn_prime(n, z):
    """Derivative of Bessel J_n w.r.t. argument.  Array-safe."""
    return sp.jvp(n, z, 1)


def _hankel2_prime(n, z):
    """Derivative of Hankel H_n^{(2)} w.r.t. argument.  Array-safe."""
    return sp.h2vp(n, z, 1)


def _nmax_for_ka(ka, pad=10):
    """Safe series truncation. Wiscombe's rule + pad."""
    ka_abs = abs(complex(ka))
    n = int(np.ceil(ka_abs + 4.05 * ka_abs**(1.0 / 3.0) + 2.0))
    return max(10, n + pad)


def pec_cylinder_backscatter_amplitude(radius_m, freq_hz, polarization):
    """Return the PEC-circle backscatter amplitude in the solver convention.

    The solver stores the bare layer-potential amplitude ``B`` and reports
    ``sigma_2D = |B|^2 / (4*k)``.  Its physical asymptotic amplitude is
    ``A = +j*B``.  For the cylindrical-wave series ``f`` used below these
    conventions give ``B = -4j*f``.

    Keeping this complex reference public lets resonance tests catch phase
    and sign errors that an RCS-only comparison would hide.
    """

    pol = polarization.upper()
    k = 2.0 * np.pi * freq_hz / C0
    ka = k * radius_m
    N = _nmax_for_ka(ka)
    n_arr = np.arange(-N, N + 1)

    if pol == 'TM':

        a_n = -_jn(n_arr, ka) / _hankel2(n_arr, ka)
    elif pol == 'TE':

        a_n = -_jn_prime(n_arr, ka) / _hankel2_prime(n_arr, ka)
    else:
        raise ValueError(f"Unknown polarization {polarization}")

    series_amplitude = np.sum(a_n * (-1.0)**n_arr)
    return complex(-4.0j * series_amplitude)


def sigma_pec_cylinder(radius_m, freq_hz, polarization):
    """
    Monostatic 2D backscatter sigma_2D for a PEC circular cylinder.

    Parameters
    ----------
    radius_m : float
        Cylinder radius in meters.
    freq_hz : float
        Frequency in Hz.
    polarization : str
        'TM' (E_z axial, Dirichlet) or 'TE' (H_z axial, Neumann).

    Returns
    -------
    sigma_2D in meters.
    """
    k = 2.0 * np.pi * freq_hz / C0
    amplitude = pec_cylinder_backscatter_amplitude(
        radius_m, freq_hz, polarization
    )
    sigma = abs(amplitude)**2 / (4.0 * k)
    return float(sigma)


def sigma_impedance_cylinder(radius_m, zs_ohm, freq_hz, polarization):
    """Monostatic 2-D width of a Leontovich impedance cylinder in air.

    ``zs_ohm`` uses the solver convention ``Zs = R + jX`` with
    ``exp(+j*omega*t)``.  With the radial normal directed from the cylinder
    into air, the scalar Robin coefficient is

      TM: beta = -j*k*eta0/Zs
      TE: beta = -j*k*Zs/eta0

    and each cylindrical harmonic satisfies
    ``d(u)/dr + beta*u = 0`` at ``r = radius_m``.  The PEC limits reduce to
    the Dirichlet TM and Neumann TE coefficients used by
    :func:`sigma_pec_cylinder`.
    """

    pol = polarization.upper()
    z_s = complex(zs_ohm)
    if abs(z_s) == 0.0:
        return sigma_pec_cylinder(radius_m, freq_hz, pol)
    k = 2.0 * np.pi * freq_hz / C0
    ka = k * radius_m
    N = _nmax_for_ka(ka)
    n_arr = np.arange(-N, N + 1)
    if pol == 'TM':
        beta = -1j * k * ETA0 / z_s
    elif pol == 'TE':
        beta = -1j * k * z_s / ETA0
    else:
        raise ValueError(f"Unknown polarization {polarization}")

    Jn = _jn(n_arr, ka)
    Jnp = np.asarray([_jn_prime(int(n), ka) for n in n_arr])
    Hn = _hankel2(n_arr, ka)
    Hnp = np.asarray([_hankel2_prime(int(n), ka) for n in n_arr])
    a_n = -(k * Jnp + beta * Jn) / (k * Hnp + beta * Hn)
    amp = np.sum(a_n * (-1.0)**n_arr)
    return float((4.0 / k) * abs(amp)**2)


def layered_cylinder_amplitude(core, layers, freq_hz, polarization, turn_deg=0.):
    """Amplitude B of concentric layers, as :func:`pec_cylinder_backscatter_amplitude` defines it, ``turn_deg`` away from backscatter.

    ``core`` is ``(radius_m,)`` for metal, ``(radius_m, zs_ohm)`` for a Leontovich impedance ``R + jX`` and
    ``(radius_m, eps_r, mu_r)`` for a solid one. ``layers`` holds ``(outer_radius_m, eps_r, mu_r)`` from the inside out;
    passive media have negative imaginary parts.
    """
    pol = polarization.upper()
    if pol not in ('TM', 'TE'):
        raise ValueError(f"Unknown polarization {polarization}")
    radii = [float(core[0])]+[float(layer[0]) for layer in layers]
    if radii[0] <= 0 or any(a >= b for a, b in zip(radii, radii[1:])):
        raise ValueError("The radii must be positive and grow from the core outwards.")
    k0 = 2.0 * np.pi * freq_hz / C0
    media = [(radial.wave_number(k0, eps, mu), 1/complex(mu if pol == 'TM' else eps))
             for eps, mu in [layer[1:] for layer in layers]+([core[1:]] if len(core) == 3 else [])]
    largest = max([k0*radii[-1]]+[abs(k)*r for (k, _), r in zip(media, radii[1:]+radii[:1])])
    n = radial.orders(_nmax_for_ka(largest), k0, radii[-1])
    if len(core) == 3:
        value, flux = radial.inside(n, *media[-1], radii[0])
    elif len(core) == 2 and complex(core[1]) != 0:
        ratio = ETA0/complex(core[1])
        value, flux = np.ones(n.shape, complex), np.full(n.shape, 1j*k0*(ratio if pol == 'TM' else 1/ratio))
    else:
        value, flux = np.full(n.shape, complex(pol == 'TE')), np.full(n.shape, complex(pol == 'TM'))
    for (k, weight), inner, outer in zip(media, radii, radii[1:]):
        value, flux = radial.across(n, value, flux, k, weight, inner, outer)
    a_n = radial.reflected(n, value, flux, k0, radii[-1])
    return complex(-4.0j * np.sum(a_n * (-1.0)**n * np.where(n, 2, 1) * np.cos(n*np.radians(turn_deg))))


def _width(amplitude, freq_hz):
    return float(abs(amplitude)**2 / (4.0 * 2.0 * np.pi * freq_hz / C0))


def sigma_dielectric_cylinder(radius_m, eps_r, mu_r, freq_hz, polarization):
    """Monostatic 2-D width of a homogeneous dielectric cylinder in air.

    ``eps_r`` and ``mu_r`` are relative and, for lossy media under ``exp(+j*omega*t)``, have negative imaginary parts.
    ``polarization`` is 'TM' (E_z axial) or 'TE' (H_z axial).
    """
    return _width(layered_cylinder_amplitude((radius_m, eps_r, mu_r), [], freq_hz, polarization), freq_hz)


def sigma_coated_pec_cylinder(a_inner_m, a_outer_m, eps_r, mu_r,
                              freq_hz, polarization):
    """Monostatic 2-D width of a PEC cylinder of radius ``a_inner_m`` coated with a dielectric out to ``a_outer_m``."""
    return _width(layered_cylinder_amplitude((a_inner_m,), [(a_outer_m, eps_r, mu_r)], freq_hz, polarization), freq_hz)


def two_layer_dielectric_cylinder_amplitude(
    a_core_m,
    a_outer_m,
    eps_shell,
    mu_shell,
    eps_core,
    mu_core,
    freq_hz,
    polarization,
):
    """Stored complex B amplitude of a concentric two-material cylinder, a reference for TYPE 3 + TYPE 5 geometries."""
    return layered_cylinder_amplitude((a_core_m, eps_core, mu_core), [(a_outer_m, eps_shell, mu_shell)], freq_hz, polarization)


def sigma_two_layer_dielectric_cylinder(a_core_m, a_outer_m, eps_shell,
                                      mu_shell, eps_core, mu_core, freq_hz,
                                      polarization):
    """Monostatic width, preserving the existing public reference API."""
    return _width(two_layer_dielectric_cylinder_amplitude(
        a_core_m, a_outer_m, eps_shell, mu_shell, eps_core, mu_core,
        freq_hz, polarization), freq_hz)


def sigma_coated_impedance_cylinder(
    a_inner_m,
    a_outer_m,
    eps_r,
    mu_r,
    zs_ohm,
    freq_hz,
    polarization,
):
    """Monostatic width of a dielectric-coated impedance cylinder.

    The annular dielectric is bounded by air at ``a_outer_m`` and by a
    Leontovich surface at ``a_inner_m``.  This independently exercises the
    solver's TYPE 4 dielectric/IBC boundary rather than only its PEC limit.
    """
    return _width(layered_cylinder_amplitude((a_inner_m, zs_ohm), [(a_outer_m, eps_r, mu_r)], freq_hz, polarization), freq_hz)
