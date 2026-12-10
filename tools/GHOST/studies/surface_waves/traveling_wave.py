"""Analytical TE0 traveling wave in a 9 mm thick dielectric slab in air.

At 10 GHz, the core has relative permittivity 2.25. Both media are lossless
and nonmagnetic. The slab extends to infinity along y and z, and the interfaces
are at x = ±4.5 mm. E_y has unit amplitude at x = z = 0. With exp(+i omega t),
a mode traveling along +z has spatial phase -beta*z. The amplitude decays
transversely in air while the phase advances along the guide. This is a
guided-mode reference without ends, a source discontinuity or reflections.
"""

from pathlib import Path

import numpy as np
from matplotlib.figure import Figure
from scipy.constants import c
from scipy.optimize import brentq


def run(out: Path) -> None:
    """Write the transverse profile and the centerline propagation trace."""
    frequency_hz = 10e9
    half_thickness_m = 4.5e-3
    core_eps = 2.25
    cladding_eps = 1.0
    k0 = 2 * np.pi * frequency_hz / c
    v = k0 * half_thickness_m * np.sqrt(core_eps - cladding_eps)

    # Even TE modes obey u*tan(u) = w and u² + w² = V². TE0 uses the first root.
    def dispersion(u):
        return u * np.tan(u) - np.sqrt(v**2 - u**2)

    upper = min(v, np.nextafter(np.pi / 2, 0.0))
    u = brentq(dispersion, 0, upper)
    h = u / half_thickness_m
    decay = np.sqrt(v**2 - u**2) / half_thickness_m
    beta = np.sqrt(k0**2 * core_eps - h**2)
    guided_wavelength_m = 2 * np.pi / beta

    # Check the propagation constant using the cladding equation independently.
    np.testing.assert_allclose(beta**2, k0**2 * cladding_eps + decay**2, rtol=1e-11)
    # E_y is continuous by construction. Its derivative (tangential H_z) must
    # also match at x = a. Even symmetry enforces the other interface.
    edge_field = np.cos(u)
    np.testing.assert_allclose(-h * np.sin(u), -decay * edge_field, rtol=1e-10)

    x = np.linspace(-4 * half_thickness_m, 4 * half_thickness_m, 321)
    distance_in_air = np.maximum(np.abs(x) - half_thickness_m, 0)
    transverse = np.where(
        np.abs(x) <= half_thickness_m,
        np.cos(h * x),
        edge_field * np.exp(-decay * distance_in_air),
    )
    z = np.linspace(0, 2 * guided_wavelength_m, 201)
    centerline = np.exp(-1j * beta * z)
    phase_deg = np.rad2deg(np.unwrap(np.angle(centerline)))
    np.testing.assert_allclose(phase_deg[[0, 100, 200]], [0, -360, -720], atol=1e-9)
    np.testing.assert_allclose(np.abs(centerline), 1.0, atol=1e-12, rtol=0)

    np.savetxt(
        out / 'slab-cross-section.csv',
        np.column_stack([x, transverse]),
        delimiter=',', header='x_m,Ey_at_z0_normalized', comments='',
    )
    np.savetxt(
        out / 'slab-propagation.csv',
        np.column_stack([z, centerline.real, centerline.imag, phase_deg]),
        delimiter=',', header='z_m,Ey_real_normalized,Ey_imag_normalized,phase_deg', comments='',
    )
    figure = Figure(figsize=(8, 6), layout='constrained')
    profile, phase = figure.subplots(2, 1)
    figure.suptitle('Traveling TE₀ mode in a straight dielectric slab')
    profile.axvspan(-1e3 * half_thickness_m, 1e3 * half_thickness_m,
                    color='#dee8ef', label='Dielectric core')
    profile.plot(1e3 * x, transverse, color='#294f79')
    profile.set(xlabel='Distance across guide, x (mm)', ylabel='Normalized |Eᵧ| at z = 0')
    profile.legend()
    phase.plot(1e3 * z, phase_deg, color='#294f79')
    phase.set(xlabel='Distance along guide, z (mm)', ylabel='Unwrapped centerline phase (°)',
              title=f'Guided wavelength {1e3 * guided_wavelength_m:.2f} mm at 10 GHz')
    for ax in (profile, phase):
        ax.grid(axis='y', alpha=0.25)
    figure.savefig(out / 'traveling-wave.png', dpi=160)
