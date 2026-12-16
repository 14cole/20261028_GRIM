"""Compare H-matrix workspace policies in fresh processes on the same host.

Run from tools/GHOST with the dependencies in ghost-2d-compact-sampling.yml.
  python scripts/benchmark_twod_compact_sampling.py disk --out disk.json
  python scripts/benchmark_twod_compact_sampling.py separate --reverse --out separate.json
Use --small for a quick check of both paths, without a large memory claim.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

from benchmark_twod_asymmetric import compare


def comparison(legacy, default):
    """Check numerical equivalence independently of noisy wall and RSS deltas."""
    for key in ('mode', 'dofs', 'frequency_ghz', 'degree', 'threads', 'backend'):
        if legacy[key] != default[key]:
            raise ValueError(f'Unmatched runs for {key}')
    if legacy['backend'] != 'cpu_hmatrix':
        raise ValueError('Expected hierarchical assembly')
    expected_targets = 2 if legacy['mode'] == 'disk' else 1
    vectors = []
    for report, compact in ((legacy, False), (default, True)):
        if (len(report['sampling']) != 2 or
                any(s['compact_sampling'] is not compact or
                    s['shared_query_targets'] != expected_targets for s in report['sampling'])):
            raise ValueError('Unexpected sampling path')
        values = np.asarray(report['fields'], dtype=float)
        if values.shape != (144, 2) or not np.isfinite(values).all():
            raise ValueError('Expected 72 finite complex VV/HH pairs')
        vectors.append(values[:, 0] + 1j*values[:, 1])
        if not 0 <= report['sampled_backward_error'] <= 1e-12:
            raise ValueError('Sampled backward error exceeds the solve limit')
    errors = compare(vectors[1], vectors[0])
    if not all(e <= 1e-10 for e in errors.values()):
        raise ValueError(f'Field regression {errors}')
    for key in ('operator_bytes_sum', 'inverse_bytes_sum', 'inverse_max_rank'):
        if legacy[key] != default[key]:
            raise ValueError(f'Unexpected change in {key}')
    for a, b in zip(legacy['sampling'], default['sampling']):
        for key in ('max_rank', 'geometry_coefficients', 'interaction_lists'):
            if a[key] != b[key]:
                raise ValueError(f'Unexpected change in {key}')
    return dict(bit_identical=vectors[0].tobytes() == vectors[1].tobytes(),
                relative_peak_error=errors,
                peak_change_pct=100*(default['peak_mib']/legacy['peak_mib'] - 1),
                time_change_pct=100*(default['seconds']/legacy['seconds'] - 1))


def run(mode, reverse, small, threads):
    reports = {}
    with tempfile.TemporaryDirectory() as temp:
        for name in (('default', 'legacy') if reverse else ('legacy', 'default')):
            env = os.environ.copy()
            # Exercise the actual unset default, including on developer machines.
            env.pop('GHOST_HMATRIX_COMPACT_SAMPLING', None)
            if name == 'legacy':
                env['GHOST_HMATRIX_COMPACT_SAMPLING'] = '0'
            path = Path(temp) / (name + '.json')
            args = [sys.executable, '-u', str(Path(__file__).with_name('benchmark_twod_sheet_scale.py')),
                    mode, '--threads', str(threads), '--out', str(path)]
            if small:
                args.append('--small')
            print('Running', name, flush=True)
            subprocess.run(args, env=env, check=True)
            reports[name] = json.loads(path.read_text())
    summary = comparison(**reports)
    print('Comparison', json.dumps(summary, allow_nan=False), flush=True)
    return dict(order=list(reports), summary=summary, **reports)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('separate', 'disk'))
    parser.add_argument('--threads', type=int, default=4)
    parser.add_argument('--reverse', action='store_true')
    parser.add_argument('--small', action='store_true')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.write_text(json.dumps(run(args.mode, args.reverse, args.small, args.threads),
                                    allow_nan=False))
