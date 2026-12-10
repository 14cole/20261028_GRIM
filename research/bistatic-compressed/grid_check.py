"""Verify grid labels, signed fields and uneven RHS batches on a small dielectric."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np


def main(root, output):
    sys.path.insert(0, str(root / 'tools/GHOST'))
    from ghost_backend.execution.options import automatic_run, cpu_allocation_scope, execution_scope
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey

    source = root / 'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo'
    snapshot, materials = load_geometry_snapshot(str(source), {})
    snapshot['segments'][0]['properties'][1] = '24'
    frequency = 1.1
    profiles = automatic_run('bistatic')['execution_options']
    relative_limit = 1e-9
    records = []
    rng = np.random.default_rng(43805)
    for n_inc, n_obs in ((37, 521), (263, 5)):
        inc = rng.permutation(np.linspace(-171.7, 173.9, n_inc)).tolist()
        obs = rng.permutation(np.linspace(-175.2, 169.7, n_obs)).tolist()
        ref = {}
        for mode, batch, reverse in (('dense', 13, False), ('compressed', 256, False),
                                     ('compressed', 7, True)):
            ii, oo = (inc[::-1], obs[::-1]) if reverse else (inc, obs)
            args = dict(geometry_snapshot=snapshot, material_base_dir=materials, geometry_units='meters',
                        frequencies_ghz=[frequency], incidence_angles_deg=ii, observation_angles_deg=oo)
            options = dict(profiles, factorization=mode, angle_batch_size=batch,
                           assembly_threads=1, blas_threads=1, mesh_grading=False)
            with cpu_allocation_scope(1), execution_scope(options), compact_samples():
                result = run_fresh(solve_bistatic_rcs_2d_survey, args, options, 'double',
                                   False, frequency_workers=1)
            record = dict(incident=n_inc, receiver=n_obs, factorization=mode,
                          batch=batch, reversed=reverse, channels={})
            for pol in ('VV', 'HH'):
                samples = result['co_solved_samples'][pol]
                assert len(samples) == n_inc * n_obs
                rows = list(samples)
                np.testing.assert_equal([r['theta_inc_deg'] for r in rows], np.repeat(ii, n_obs))
                np.testing.assert_equal([r['theta_scat_deg'] for r in rows], np.tile(oo, n_inc))
                values = np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag'])
                                   for r in rows]).reshape(n_inc, n_obs)
                if reverse:
                    values = values[::-1, ::-1]
                if mode == 'dense':
                    ref[pol] = values
                channel = result['metadata']['channel_metadata'][pol]
                error = float(np.max(np.abs(values-ref[pol])) / np.max(np.abs(ref[pol])))
                assert channel['quality_gate']['passed'] and error < relative_limit
                assert bool(channel['compressed_factors']) == (mode == 'compressed')
                record['channels'][pol] = dict(backend=channel['linear_backend'], relative_peak_error=error,
                                               residual=channel['residual_norm_max'])
            records.append(record)
    output.write_text(json.dumps(records, indent=2) + '\n')
    print(json.dumps(records, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    main(args.root.resolve(), args.output.resolve())
