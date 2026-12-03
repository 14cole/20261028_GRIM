"""Measure one fresh Linux process on a locally exported GHOST product and the frozen public pentagon."""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
from time import monotonic

start = monotonic()
p = argparse.ArgumentParser()
p.add_argument('product', type=Path)
p.add_argument('geometry', type=Path)
p.add_argument('budget', type=float)
p.add_argument('output', type=Path)
a = p.parse_args()
sys.path.insert(0, str(a.product.resolve() / 'tools/GHOST'))

import numpy as np
from threadpoolctl import threadpool_info
from ghost_backend.compressed import polarization_cache
from ghost_backend.execution import memory_budget, options
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey

rec = dict(budget_gib=a.budget, cpus=sorted(os.sched_getaffinity(0)),
           geometry_sha256=hashlib.sha256(a.geometry.read_bytes()).hexdigest(), reloads=[])
def rss():
    return int(Path('/proc/self/statm').read_text().split()[1]) * os.sysconf('SC_PAGE_SIZE')

original_load = polarization_cache.SpooledOperator.load
def track_load(operator):
    if operator.loaded:
        return original_load(operator)
    event = dict(spool_bytes=operator.spool_bytes, bytes_before=rss(), admit_calls=0)
    rec['reloads'].append(event)
    try:
        result = original_load(operator)
    except Exception as exc:
        event['error'] = str(exc)
        raise
    event['bytes_after_load'] = rss()
    return result
polarization_cache.SpooledOperator.load = track_load

original_admit = memory_budget.admit_reload
def track_admit(*args, **kwargs):
    event = rec['reloads'][-1]
    if not event['admit_calls']:
        event['first_admit_rss'] = rss()
    event['admit_calls'] += 1
    return original_admit(*args, **kwargs)
memory_budget.admit_reload = track_admit

o = options.validate_options(dict(options.EFFICIENT_DEFAULTS, factorization='compressed',
    mesh_strategy='global', basis_order=1, mesh_grading=False, ram_budget_gib=a.budget,
    compressed_far_method='verified_cur', compressed_storage_mib=0))
angles = np.arange(0, 360, 2, dtype=float)
last = collections.deque(maxlen=4)
inputs = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(a.geometry.read_text())),
              frequencies_ghz=[3.0], elevations_deg=angles.tolist(), geometry_units='meters',
              progress_callback=lambda done, total, message: last.append(str(message)))
with options.cpu_allocation_scope(4), options.execution_scope(o, limit_blas=True), linear_precision('double'), compact_samples():
    rec['blas_teams'] = [r['num_threads'] for r in threadpool_info() if r['user_api'] == 'blas']
    try:
        result = run_fresh(solve_monostatic_rcs_2d_survey, inputs, o, 'double', False, frequency_workers=1)
    except MemoryError as exc:
        rec.update(outcome='refused', message=str(exc))
    else:
        meta = result['metadata']
        fields = {}
        for pol, label in [('VV','TE'), ('HH','TM')]:
            rows = list(result['co_solved_samples'][pol])
            assert np.array_equal([r['theta_inc_deg'] for r in rows], angles)
            assert np.array_equal([r['frequency_ghz'] for r in rows], [3.] * len(angles))
            fields[label] = np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in rows])
            assert np.isfinite(fields[label]).all()
        np.savez(a.output.with_suffix('.npz'), angles=angles, **fields)
        rec.update(outcome='published', panels=meta['panel_count'], samples=sum(arr.size for arr in fields.values()),
                   channels=list(fields), solver=meta['linear_backend'], max_residual=meta.get('residual_norm_max'),
                   gates={k:v['passed'] for k,v in meta['quality_gate']['channels'].items()},
                   mesh_certified=meta['quality_gate'].get('mesh_convergence_certified'))
rec.update(wall_seconds=monotonic()-start, max_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
           native_libraries=sorted({s.rsplit('/',1)[-1] for s in Path('/proc/self/maps').read_text().splitlines()
                                    if '/native/' in s and '.so' in s}), last_messages=list(last))
a.output.with_suffix('.json').write_text(json.dumps(rec, indent=2)+'\n')
print(json.dumps(rec), flush=True)
