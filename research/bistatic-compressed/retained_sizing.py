"""Linux check of the memory charged for retained in-memory bistatic fields.

For example, from the research directory:
    python retained_sizing.py /path/to/tree results/sizing.json --exact
    python retained_sizing.py /path/to/tree results/sweep.json --incidences 360 --receivers 1080 --budget 2.6
"""
import argparse
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
import resource
import sys
from time import perf_counter
from unittest.mock import patch

import numpy as np


def run(args):
    sys.path.insert(0, str(args.tree.resolve() / 'tools/GHOST'))
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.options import automatic_run, cpu_allocation_scope
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod import checkpoints
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey

    geo = args.tree / 'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo'
    snap, materials = load_geometry_snapshot(str(geo), {})
    snap['segments'][0]['properties'][1] = '6'
    controls = dict(automatic_run('bistatic', ram_budget_gib=args.budget)['execution_options'],
                    factorization='compressed', assembly_threads=1, blas_threads=1)
    job = dict(geometry_snapshot=snap, material_base_dir=materials, geometry_units='meters',
               frequencies_ghz=[.22] if args.exact else [.22, .24],
               incidence_angles_deg=np.linspace(0., 359., args.incidences).tolist(),
               observation_angles_deg=np.linspace(-179.5, 179.5, args.receivers).tolist())
    record = dict(budget_gib=args.budget, compact=args.compact, callback=args.callback,
                  incidences=args.incidences, receivers=args.receivers, charges=[])

    def peak():
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024

    size = checkpoints._retained_sweep_bytes
    def trace(results, *, standard_bistatic):
        started = perf_counter()
        total = size(results, standard_bistatic=standard_bistatic)
        record['charges'].append(dict(frequencies=list(results), standard_bistatic=standard_bistatic,
                                      bytes=total, seconds=perf_counter()-started))
        return total

    def complete(frequency, result):
        pass

    with (compact_samples() if args.compact else nullcontext()), cpu_allocation_scope(1), \
         patch.object(checkpoints, '_retained_sweep_bytes', trace):
        try:
            fields = run_fresh(solve_bistatic_rcs_2d_survey, job, controls, 'double', False,
                               frequency_workers=1, on_frequency_complete=complete if args.callback else None)
        except MemoryError as exc:
            record.update(refusal=str(exc), peak_rss_mib=peak())
            return record
    record.update(peak_rss_mib=peak(), field_sha256={}, rows={})
    for channel, rows in fields['co_solved_samples'].items():
        values = np.fromiter((complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in rows),
                             dtype='<c16', count=len(rows))
        record['field_sha256'][channel] = hashlib.sha256(values).hexdigest()
        record['rows'][channel] = len(rows)
        assert len(rows) == len(job['frequencies_ghz']) * args.incidences * args.receivers
    if args.exact:
        owned = {.22: fields}
        record['sizing'] = {}
        for name, measure in (('bounded', lambda: size(owned, standard_bistatic=True)),
                              ('general', lambda: checkpoints._retained_bytes(owned))):
            started = perf_counter()
            amount = measure()
            record['sizing'][name] = dict(bytes=amount, seconds=perf_counter()-started, peak_rss_mib=peak())
        assert record['sizing']['bounded']['bytes'] >= record['sizing']['general']['bytes']
        if args.compact:
            assert record['sizing']['bounded']['bytes'] == record['sizing']['general']['bytes']
    else:
        assert [r['frequencies'] for r in record['charges'] if r['frequencies']] == [[.22]]
        assert all(r['standard_bistatic'] != args.callback for r in record['charges'])
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--incidences', type=int, default=180)
    parser.add_argument('--receivers', type=int, default=540)
    parser.add_argument('--budget', type=float, default=2.)
    parser.add_argument('--exact', action='store_true', help='Compare against the full object-graph walk.')
    parser.add_argument('--compact', action='store_true')
    parser.add_argument('--callback', action='store_true')
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(args), indent=2) + '\n')
