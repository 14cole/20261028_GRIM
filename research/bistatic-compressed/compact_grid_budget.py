"""Measure compact, in-memory output at two grants. Linux ru_maxrss is read in KiB.

Run each grant in a fresh process, for example:
    OPENBLAS_NUM_THREADS=1 python compact_grid_budget.py /path/to/tree 0.6 tight.json
    OPENBLAS_NUM_THREADS=1 python compact_grid_budget.py /path/to/tree 2 funded.json
    OPENBLAS_NUM_THREADS=1 python compact_grid_budget.py /path/to/tree 1.08 plain.json --plain --trace-size
"""
import argparse
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
import resource
import sys

import numpy as np


def run(root, grant, plain, trace_size):
    sys.path.insert(0, str(root / 'tools/GHOST'))
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.options import automatic_run, cpu_allocation_scope, execution_scope
    from ghost_backend.execution.selection import select_bistatic_backend
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey

    if not sys.platform.startswith('linux'):
        raise ValueError('This probe measures peak Linux process RSS.')
    source = root / 'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo'
    snapshot, materials = load_geometry_snapshot(str(source), {})
    snapshot['segments'][0]['properties'][1] = '6'
    args = dict(geometry_snapshot=snapshot, material_base_dir=materials, geometry_units='meters',
                frequencies_ghz=[0.22], incidence_angles_deg=np.linspace(0, 359, 360),
                observation_angles_deg=np.linspace(-179.5, 179.5, 1080))
    for key in ('incidence_angles_deg', 'observation_angles_deg'):
        args[key] = args[key].tolist()
    options = dict(automatic_run('bistatic')['execution_options'], factorization='compressed',
                   ram_budget_gib=grant, assembly_threads=1, blas_threads=1)
    record = dict(budget_gib=grant, output_mode='plain' if plain else 'compact',
                  incidence_count=360, observation_count=1080)
    from ghost_backend.twod import checkpoints
    from unittest.mock import patch
    size_walks = []
    size_of = checkpoints._retained_bytes
    def measured_size(value, seen=None):
        if seen is not None:
            return size_of(value, seen)
        before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
        result = size_of(value, seen)
        after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
        size_walks.append(dict(estimated_mib=result / 2**20, high_water_before_mib=before,
                               high_water_after_mib=after))
        return result
    trace = patch.object(checkpoints, '_retained_bytes', measured_size) if trace_size else nullcontext()
    with trace, (nullcontext() if plain else compact_samples()), cpu_allocation_scope(1), execution_scope(options):
        try:
            forecast = select_bistatic_backend(args, options)
            record['forecast_gib'] = forecast['candidates']['compressed']['peak_gb']
            record['grid_allowance_mib'] = max(r['bistatic_grid_bytes'] for r in forecast['meshes']) / 2**20
        except MemoryError as error:
            record['forecast_refusal'] = str(error)
        try:
            result = run_fresh(solve_bistatic_rcs_2d_survey, args, options, 'double',
                               False, frequency_workers=1)
        except MemoryError as error:
            record['solve_refusal'] = str(error)
        else:
            channels = result['co_solved_samples']
            record['row_counts'] = {k: len(v) for k, v in channels.items()}
            if not plain:
                record['channel_array_mib'] = sum(v.nbytes for v in channels.values()) / 2**20
            observed_peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            record['field_sha256'] = {}
            for channel, rows in channels.items():
                if plain:
                    samples = np.fromiter((complex(row['rcs_amp_real'], row['rcs_amp_imag'])
                                           for row in rows), dtype='<c16', count=len(rows))
                else:
                    cols = rows.fields
                    samples = np.asarray(rows.data[:, cols.index('rcs_amp_real')] +
                                         1j*rows.data[:, cols.index('rcs_amp_imag')], dtype='<c16')
                record['field_sha256'][channel] = hashlib.sha256(samples).hexdigest()
            record['quality_passed'] = result['metadata']['quality_gate']['passed']
    if 'solve_refusal' in record:
        observed_peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    record['peak_process_rss_mib'] = observed_peak / 1024
    if trace_size:
        record['retained_memory_walks'] = size_walks
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('grant_gib', type=float)
    parser.add_argument('output', type=Path)
    parser.add_argument('--plain', action='store_true', help='Use ordinary Python sample rows.')
    parser.add_argument('--trace-size', action='store_true', help='Record peak RSS around retained-byte accounting.')
    args = parser.parse_args()
    record = run(args.root.resolve(), args.grant_gib, args.plain, args.trace_size)
    args.output.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))
