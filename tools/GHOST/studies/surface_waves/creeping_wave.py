"""Total exterior magnetic field around two circular cylinders under fixed illumination.

The incident TE plane wave has unit axial magnetic field and travels along +x
with the exp(+i omega t) convention. Angles run from the illuminated front
to the rear along one half of the boundary. The shadow-side trace includes
interference from both paths around the cylinder and, for the dielectric,
transmission through the interior.
"""

from pathlib import Path

import numpy as np
from matplotlib.figure import Figure
from scipy import special


def _surface_field(angle_rad, ka, relative_eps, highest_mode):
    """Evaluate the exterior limit of H_z at the cylinder radius."""
    azimuth = np.pi - angle_rad
    modes = np.arange(-highest_mode, highest_mode + 1)
    incident = special.jv(modes, ka)
    incident_derivative = special.jvp(modes, ka)
    outgoing = special.hankel2(modes, ka)
    outgoing_derivative = special.h2vp(modes, ka)
    if relative_eps is None:
        # The normal derivative of the axial magnetic field vanishes on PEC.
        scattering = -incident_derivative / outgoing_derivative
    else:
        # Both media have unit relative permeability. Match H_z and its
        # permittivity-scaled normal derivative across the boundary.
        index = np.sqrt(complex(relative_eps))
        interior = special.jv(modes, index * ka)
        scaled_derivative = (index / relative_eps) * special.jvp(modes, index * ka)
        scattering = (
            (scaled_derivative * incident - incident_derivative * interior)
            / (outgoing_derivative * interior - scaled_derivative * outgoing)
        )
    surface_coefficients = (-1j)**modes * (incident + scattering * outgoing)
    return np.exp(1j * azimuth[:, None] * modes) @ surface_coefficients


def run(out: Path) -> None:
    """Write a phase and amplitude plot and the underlying complex field samples."""
    radius_m = 1.25 * 0.0254
    ka = (2 * np.pi * 10e9 / 299_792_458) * radius_m
    angle_rad = np.linspace(0, np.pi, 361)
    angle_deg = np.rad2deg(angle_rad)
    cases = [
        ('Bare conductor', None, '#294f79'),
        ('Solid dielectric', 2.5 - 0.01j, '#a34823'),
    ]

    figure = Figure(figsize=(8, 6))
    amplitude_axis, phase_axis = figure.subplots(2, 1, sharex=True)
    columns = [angle_deg]
    for label, relative_eps, color in cases:
        field = _surface_field(angle_rad, ka, relative_eps, 40)
        comparison = _surface_field(angle_rad, ka, relative_eps, 34)
        error = np.max(np.abs(field - comparison))
        if not np.isfinite(error) or error > 1e-11:
            raise RuntimeError(f'{label} cylinder series failed its convergence check ({error:.3g}).')
        columns.extend([field.real, field.imag])
        amplitude_axis.plot(angle_deg, np.abs(field), label=label, color=color, linewidth=2)
        phase = np.rad2deg(np.unwrap(np.angle(field)))
        phase_axis.plot(angle_deg, phase - phase[0], color=color, linewidth=2)

    for axis in (amplitude_axis, phase_axis):
        axis.axvspan(90, 180, color='#e7e9ed', zorder=-3)
        axis.axvline(90, color='#7d828c', linestyle='--', linewidth=0.8)
        axis.grid(axis='y', alpha=0.2)
        axis.spines[['top', 'right']].set_visible(False)
        axis.margins(x=0)
    amplitude_axis.legend(frameon=False, ncol=2, loc='lower left', bbox_to_anchor=(0, 1.01))
    amplitude_axis.text(0.975, 0.89, 'Geometric shadow', transform=amplitude_axis.transAxes,
                        ha='right', color='#3d4550')
    amplitude_axis.set_ylabel('Total |H$_z$| / |H$_{inc}$|')
    phase_axis.set_ylabel('Unwrapped phase change (°)')
    phase_axis.set_xlabel('Position around cylinder from illuminated front (°)')
    phase_axis.set_xticks(np.arange(0, 181, 30))
    figure.suptitle('Local field around a circular cylinder', x=0.12, y=0.968, ha='left',
                    fontsize=17, weight='bold')
    figure.text(0.12, 0.898, '10 GHz   ·   radius 1.25 in   ·   fixed plane wave   ·   TE polarization')
    figure.subplots_adjust(left=0.14, right=0.97, bottom=0.12, top=0.80, hspace=0.18)
    figure.savefig(out / 'cylinder-trace.png', dpi=170)
    np.savetxt(out / 'cylinder-trace.csv', np.column_stack(columns), delimiter=',', comments='',
               header='surface_angle_deg,PEC_Hz_real,PEC_Hz_imag,dielectric_Hz_real,dielectric_Hz_imag')
