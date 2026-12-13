"""Optional monostatic TE contact study. Never supplies a production certificate."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_single_polarization


def extrapolate(coarse, middle, fine):
    """Complex Aitken delta-squared per angle. Mask noisy or unstable ratios."""
    fields = np.asarray([coarse, middle, fine], complex)
    if not np.isfinite(fields).all():
        raise ValueError('Non-finite contact study fields.')
    first, last = np.diff(fields, axis=0)
    # Require two measurable changes and a contraction with headroom
    # from the pole at ratio 1. No bound on the extrapolated error follows.
    noise = 1.e-10 * np.max(np.abs(fields))
    valid = (abs(last) > noise) & (abs(last) < .9 * abs(first))
    estimate = fields[-1].copy()
    ratio = last[valid] / first[valid]
    estimate[valid] += last[valid] * ratio / (1.0 - ratio)
    return estimate, valid


def study(snapshot, frequency, angles, units, directory=None, degree=1, backend='dense'):
    """Keep bulk sizing fixed and vary only the flagged sheet endpoints."""
    levels, fields = [], []
    options = dict(factorization=backend, basis_order=degree, mesh_strategy='global',
                   mesh_grading=True, assembly_threads=1, blas_threads=1)
    with execution_scope(options, limit_blas=True):
        for removed in (6, 3, 0):
            result = solve_monostatic_rcs_2d_single_polarization(
                dict(snapshot, _2d_sheet_contact_coarsening=removed), [frequency], angles,
                'TE', geometry_units=units, material_base_dir=directory,
                compute_condition_number=True, strict_quality_gate=True)
            meta = result['metadata']
            contacts = [c for c in meta['sheet_dielectric_junctions'] if c['junction_limited']]
            if any(c.get('kind') == 'air_gap' for c in contacts):
                raise ValueError('The welded contact study cannot refine a free-end air gap.')
            if not contacts:
                raise ValueError('No junction-limited TE sheet endpoints found.')
            lengths = np.array([c['panel_lengths_m'] for c in contacts])
            if levels and not np.allclose(previous, 8 * lengths, rtol=1.e-5, atol=0.):
                raise ValueError('Unequal contact refinement ratios. Extrapolation withheld.')
            previous = lengths
            levels.append(dict(removed_halvings=removed, panels=meta['panel_count'],
                               contacts=contacts, warnings=meta['warnings']))
            fields.append(np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag'])
                                    for s in result['samples']]))
    estimate, valid = extrapolate(*fields)

    def pair(z):
        return [float(z.real), float(z.imag)]

    return dict(mesh_convergence_certified=False, frequency_ghz=frequency,
                note='Diagnostic TE/VV amplitudes [real, imaginary]. A missing estimate '
                     'indicates noisy or noncontracting differences. Check bulk refinement separately.',
                levels=levels, amplitudes=[
                    dict(angle_deg=float(angle), coarse=pair(fields[0][i]), middle=pair(fields[1][i]),
                         fine=pair(fields[2][i]), aitken=pair(estimate[i]) if valid[i] else None)
                    for i, angle in enumerate(angles)])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('geometry', type=Path)
    parser.add_argument('frequency_ghz', type=float)
    parser.add_argument('angles_deg', nargs='+', type=float)
    parser.add_argument('--units', required=True)
    parser.add_argument('--degree', type=int, choices=(1, 2, 3), default=1)
    parser.add_argument('--backend', choices=('dense', 'compressed'), default='dense')
    args = parser.parse_args()
    geometry, folder = load_geometry_snapshot(str(args.geometry.resolve()), {})
    print(json.dumps(study(geometry, args.frequency_ghz, args.angles_deg, args.units, folder,
                           args.degree, args.backend), indent=2, allow_nan=False))
