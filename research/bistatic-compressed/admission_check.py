"""Exercise the same bistatic mesh under a tight worker grant and a funded Dense reference.

Run from the checkout with Python and GHOST's requirements installed:
    python research/bistatic-compressed/admission_check.py /tmp/admission
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/GHOST'))

from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.execution.options import automatic_run, cpu_allocation_scope, execution_scope
from ghost_backend.execution.selection import select_bistatic_backend
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey


def inputs(mode, budget):
    example = ROOT / 'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo'
    geometry, material_dir = load_geometry_snapshot(str(example), {})
    for segment in geometry['segments']:
        segment['properties'][1] = '384'  # 1,536 boundary panels, 3,072 system unknowns
    angles = dict(incidence_angles_deg=[31., -12., 150., 55., 99., 0.],
                  observation_angles_deg=[-16. + 23.7 * i for i in range(13)])
    arguments = dict(geometry_snapshot=geometry, material_base_dir=material_dir, geometry_units='meters',
                     frequencies_ghz=[3.0], **angles)
    options = dict(automatic_run('bistatic')['execution_options'], factorization=mode, basis_order=1,
                   ram_budget_gib=budget, mesh_grading=False, assembly_threads=1, blas_threads=1)
    return arguments, options


def run(directory, name, mode, budget):
    args, options = inputs(mode, budget)
    record = dict(mode=mode, budget_gib=budget)
    with execution_scope(options, memory_budget_gib=budget, limit_blas=True), cpu_allocation_scope(1), compact_samples():
        try:
            plan = select_bistatic_backend(args, options)
        except MemoryError as error:
            record['planning_refusal'] = str(error)
        else:
            assert list(plan['candidates']) == [mode] and plan['selected'] == mode
            record['candidate_gib'] = plan['candidates'][mode]['peak_gb']
            record['unknowns'] = max(m['unknowns'] for m in plan['meshes'])
            assert record['candidate_gib'] <= budget
        try:
            solved = run_fresh(solve_bistatic_rcs_2d_survey, args, options, 'double', False, frequency_workers=1)
        except MemoryError as error:
            record['solve_refusal'] = str(error)
        else:
            record['channels'] = {pol: solved['metadata']['channel_metadata'][pol]['linear_backend']
                                  for pol in ('VV', 'HH')}
            assert solved['metadata']['quality_gate']['passed']
            expected = [(i, o) for i in args['incidence_angles_deg'] for o in args['observation_angles_deg']]
            fields = {}
            for pol in record['channels']:
                rows = solved['co_solved_samples'][pol]
                assert [(r['theta_inc_deg'], r['theta_scat_deg']) for r in rows] == expected
                fields[pol] = np.asarray([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in rows])
            np.savez(directory / (name + '.npz'), **fields)
    (directory / (name + '.json')).write_text(json.dumps(record, indent=2) + '\n')
    return record


def grid_checks():
    from ghost_backend.twod.samples import BISTATIC_ROW_ALLOWANCE_BYTES, FIELDS, bistatic_grid_bytes
    from ghost_backend.execution.frequency_sweep import _plan
    args, options = inputs('compressed', 0.95)
    args.update(incidence_angles_deg=np.linspace(-90, 90, 180).tolist(),
                observation_angles_deg=np.linspace(-180, 180, 361).tolist())
    ni, no = len(args['incidence_angles_deg']), len(args['observation_angles_deg'])
    checks = []
    with execution_scope(options, memory_budget_gib=0.95), cpu_allocation_scope(2):
        for compact, recovery in [(False, False), (True, False), (True, True)]:
            forecast = select_bistatic_backend(args, options, compact_output=compact, write_recovery=recovery)
            candidate = forecast['candidates']['compressed']
            assert len(forecast['candidates']) == 1 and forecast['selected'] == 'compressed'
            for r in forecast['meshes']:
                channel = ni * no * (len(FIELDS) * 8 if compact else BISTATIC_ROW_ALLOWANCE_BYTES)
                expected_grid = bistatic_grid_bytes(ni, no) + (channel if r['polarization'] == 'TM' else 0)
                assert r['bistatic_grid_bytes'] == expected_grid
                peak = r['backend_peak_gib']['compressed'] * 1024**3
                assert peak >= expected_grid
                if recovery:
                    assert peak >= r['bistatic_publication_bytes'] >= 6 * 1024 * ni * no
            booking = _plan(args, options, False, [3.0], 2, 0.95, 2,
                            bistatic_options=dict(compact_output=compact, write_recovery=recovery))
            assert len(booking) == 1 and booking[0]['memory_gib'] >= candidate['peak_gb']
            checks.append(dict(compact=compact, recovery=recovery, grid=[ni, no],
                               candidate_gib=candidate['peak_gb'], booked_gib=booking[0]['memory_gib']))
        # This grid alone needs 1.12 GiB for a single ordinary result channel.
        # Pricing the two polarizations must decline on this 0.95 GiB grant.
        args['observation_angles_deg'] = np.linspace(-180, 180, 6500).tolist()
        try:
            select_bistatic_backend(args, options, compact_output=False)
        except MemoryError as error:
            checks.append(dict(grid=[ni, 6500], refusal=str(error)))
        else:
            raise AssertionError('Published a forecast for an unfunded receiver grid')
    # A parent publication must apply the exporter budget even with one worker.
    from ghost_backend.execution.recovery import RecoveryRun
    args['incidence_angles_deg'] = np.linspace(-180, 180, 360, endpoint=False).tolist()
    args['observation_angles_deg'] = np.linspace(-180, 180, 720, endpoint=False).tolist()
    with TemporaryDirectory() as output, execution_scope(options, memory_budget_gib=0.95):
        recovery = RecoveryRun.create(output, args, options, 'double', False)
        try:
            run_fresh(solve_bistatic_rcs_2d_survey, args, options, 'double', False,
                      frequency_workers=1, recovery=recovery)
        except MemoryError as error:
            assert 'Bistatic recovery export requires' in str(error)
            assert not recovery.completed()
            checks.append(dict(grid=[360, 720], recovery=True, workers=1, refusal=str(error)))
        else:
            raise AssertionError('Admitted a parent export that exceeds the grant')
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--job', choices=('dense_tight', 'compressed_tight', 'dense_reference'))
    a = parser.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    jobs = {'dense_tight': ('dense', 0.48), 'compressed_tight': ('compressed', 0.48),
            'dense_reference': ('dense', 2.0)}
    if a.job:
        print(json.dumps(run(a.output, a.job, *jobs[a.job])), flush=True)
        return
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
               GHOST_TILE_PROCESSES='0')
    for name in jobs:
        subprocess.run([sys.executable, __file__, str(a.output), '--job', name], env=env, check=True)
    records = {k: json.loads((a.output / (k + '.json')).read_text()) for k in jobs}
    assert 'planning_refusal' in records['dense_tight'] and 'solve_refusal' in records['dense_tight']
    assert set(records['compressed_tight']['channels'].values()) == {'cpu_hmatrix'}
    with np.load(a.output / 'compressed_tight.npz') as x, np.load(a.output / 'dense_reference.npz') as y:
        errors = {p: float(np.max(np.abs(x[p] - y[p])) / np.max(np.abs(y[p]))) for p in ('VV', 'HH')}
    assert max(errors.values()) < 1e-8
    result = dict(cases=records, max_error_over_dense_peak=errors, receiver_checks=grid_checks())
    (a.output / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
