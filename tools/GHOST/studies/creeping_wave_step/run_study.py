"""Compare diffraction from two fixed PEC cylinder cross-sections."""
import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
import sys

import numpy as np
from matplotlib.figure import Figure

STUDY = Path(__file__).resolve().parent
sys.path.insert(0, str(STUDY.parents[1]))

from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey
from ghost_backend.validation.cylinder import pec_cylinder_backscatter_amplitude

FREQUENCIES_GHZ = (4, 6, 8, 10, 12)
CHANNELS = {'VV': 'TE', 'HH': 'TM'}


def solve_pair_member(stem, frequency, panels_per_wavelength):
    path = STUDY / 'geometry' / f'{stem}.geo'
    snapshot, materials = load_geometry_snapshot(str(path), {})
    mesh = specified_mesh_snapshot(snapshot, {'panels_per_wavelength': panels_per_wavelength})
    result = solve_monostatic_rcs_2d_survey(
        geometry_snapshot=mesh, geometry_units='inches', material_base_dir=materials,
        frequencies_ghz=[frequency], elevations_deg=[0.0],
        execution_options={'mesh_strategy': 'global', 'basis_order': 2, 'factorization': 'dense',
                           'enforce_mesh_density': True},
    )
    metadata = result['metadata']
    if not metadata['quality_gate']['passed'] or metadata['polynomial_degree'] != 2:
        raise ValueError(f'{stem} at {frequency} GHz did not pass the P2 survey.')
    fields = {}
    for channel in CHANNELS:
        row, = result['co_solved_samples'][channel]
        if (row['frequency_ghz'], row['theta_inc_deg'], row['theta_scat_deg']) != (frequency, 0, 0):
            raise ValueError(f'Unexpected frequency or angle in {stem} {channel}.')
        value = complex(row['rcs_amp_real'], row['rcs_amp_imag'])
        if not np.isfinite(value):
            raise ValueError(f'Nonfinite complex field in {stem} {channel}.')
        fields[channel] = value
    return fields, metadata['panel_count'], metadata['condition_est_max']


def run(out):
    rows = []
    for frequency in FREQUENCIES_GHZ:
        print(f'Solving PEC pair at {frequency} GHz', flush=True)
        for density in (10, 20):
            clean, clean_panels, clean_condition = solve_pair_member('pec_clean', frequency, density)
            step, step_panels, step_condition = solve_pair_member('pec_step', frequency, density)
            for channel, pol in CHANNELS.items():
                exact = pec_cylinder_backscatter_amplitude(1.25 * 0.0254, frequency * 1e9, pol)
                difference = step[channel] - clean[channel]
                rows.append(dict(frequency_ghz=frequency, panels_per_wavelength=density,
                                 polarization=channel, clean_panels=clean_panels, step_panels=step_panels,
                                 clean_condition_max=clean_condition, step_condition_max=step_condition,
                                 clean_real=clean[channel].real, clean_imag=clean[channel].imag,
                                 step_real=step[channel].real, step_imag=step[channel].imag,
                                 difference_real=difference.real, difference_imag=difference.imag,
                                 clean_series_real=exact.real, clean_series_imag=exact.imag,
                                 clean_relative_error=abs(clean[channel] - exact) / abs(exact)))

    with (out / 'fields.csv').open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    figure = Figure(figsize=(8, 6), layout='constrained')
    axes = figure.subplots(2, 1, sharex=True)
    for ax, channel in zip(axes, CHANNELS):
        for density, marker in ((10, 'o'), (20, '+')):
            selected = [r for r in rows if r['polarization'] == channel and r['panels_per_wavelength'] == density]
            for component, color in (('real', 'tab:blue'), ('imag', 'tab:orange')):
                ax.plot(FREQUENCIES_GHZ, [r['difference_' + component] for r in selected],
                        marker=marker, linestyle='-' if density == 10 else 'none', color=color,
                        label=f'{component}, {density} panels/λ')
        ax.set_ylabel(f'{channel} · complex amplitude')
        ax.grid(axis='y', alpha=.25)
    axes[0].legend(ncols=2, fontsize='small')
    axes[1].set_xlabel('Frequency (GHz)')
    figure.suptitle('Change in total backscatter from a step in a PEC cylinder')
    figure.savefig(out / 'pec-difference.png', dpi=150)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='New output directory')
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out = (args.out or Path('results') / f'pec-step-{stamp}').resolve()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error(f'Output already exists: {out}. Choose a new directory.')
    run(out)
    print(f'Study complete. Results are in {out}.')


if __name__ == '__main__':
    main()
