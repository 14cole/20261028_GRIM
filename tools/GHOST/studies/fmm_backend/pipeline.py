"""One whole GHOST sweep in this process, by any backend; prints one JSON line.

    python pipeline.py kite 3 fmm --angles 361 --save fmm.npz --reference dense.npz

``--automatic`` runs GHOST as its window does by default: two meshes of long quadratic and cubic
elements, refined where they need it, which certify each other. The method ``automatic`` leaves the
backend to GHOST, with the FMM in place of Compressed if a ``--profile`` is given.

Peak memory is the process high-water mark, so every measurement needs a fresh
process (``run_study.py`` takes care of that).
"""
import argparse
from contextlib import nullcontext
from functools import partial
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

import numpy as np
try:
    import resource
except ImportError:            # Windows
    resource = None

sys.path.insert(0, str(Path(__file__).resolve().parent))
from systems import geometry
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
import backend


def peak_mib():
    if resource is None:
        import psutil
        return psutil.Process().memory_info().peak_wset/2**20
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024


def run(name, frequency, method, count, threads=4, degree=1, density=20, batch=256,
        condition=True, compression='auto', settings=None, automatic=False, **limits):
    """(report, fields). ``limits`` are GHOST's ``ram_budget_gib`` and ``compressed_storage_mib``."""
    snapshot, directory, units, size = geometry(name)
    if not automatic:
        snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=density))
    angles = (np.arange(count)*360./count).tolist()
    mesh = dict(mesh_strategy='adaptive') if automatic else dict(basis_order=degree, mesh_strategy='global')
    options = dict(**mesh, factorization='compressed' if method == 'fmm' else method,
                   assembly_threads=threads, blas_threads=threads, angle_batch_size=batch,
                   rhs_compression=compression, dense_residual_storage='memory', **limits)
    environment = {} if automatic else dict(GHOST_2D_MIRROR_LU='0', GHOST_HMATRIX_MIN_UNKNOWNS='1')
    studied = method == 'fmm' or method == 'automatic' and bool(settings)
    solve = solve_monostatic_rcs_2d_certified if automatic else partial(solve_monostatic_rcs_2d, compute_condition_number=condition)
    before, start = peak_mib(), time.perf_counter()
    with patch.dict(os.environ, environment), execution_scope(options, limit_blas=True), compact_samples(), \
            backend.installed(**(settings or {})) if studied else nullcontext([]) as events:
        result = solve(snapshot, [frequency], angles, material_base_dir=directory, geometry_units=units)
    seconds = time.perf_counter()-start
    meta = result['metadata']
    fields = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['samples']]).reshape(count, 2)
    report = dict(geometry=name, frequency=frequency, method=method, angles=count, threads=threads, degree=degree,
                  unknowns=meta['dense_largest_system'], ka=2*np.pi*frequency*1e9/299792458*size,
                  seconds=seconds, peak_mib=peak_mib(), added_mib=peak_mib()-before,
                  gate=meta['quality_gate']['passed'], backend=meta['linear_backend'],
                  condition=meta.get('condition_est_max'), residual=meta['residual_norm_max'],
                  stages={k: v for k, v in meta['runtime_profile']['stage_seconds'].items() if v > .01})
    if automatic:
        report.update(degree=0, certified=bool(meta.get('mesh_convergence_certified')))
    if method == 'compressed' and not automatic:
        factors = meta['compressed_factors']
        report.update(operator_mib=[f['compressed'].get('retained_bytes', 0)/2**20 for f in factors],
                      inverse_mib=[f['preconditioners'][-1]['bytes']/2**20 for f in factors])
    if studied:
        report.update(operator_mib=[e['operator_bytes']/2**20 for e in events],
                      inverse_mib=[e['inverse_bytes']/2**20 for e in events],
                      storage_mib=[{k: v/2**20 for k, v in e['storage'].items()} for e in events],
                      **{k: [e[k] for e in events] for k in (
                          'near_seconds', 'far_seconds', 'inverse_seconds', 'solve_seconds', 'iterations', 'passes',
                          'products', 'gmres_columns', 'krylov_vectors', 'inverse_rank', 'ranks',
                          'max_backward_error', 'max_sampled_backward_error', 'comparison', 'near_error',
                          'near_check_seconds')},
                      seal_seconds=[e.get('seal_seconds') for e in events], handed_over=events.handed_over)
    if not report['gate']:
        report['gate_detail'] = str(meta['quality_gate'])[:600]
    return report, fields


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('geometry'); p.add_argument('frequency', type=float)
    p.add_argument('method', choices=('dense', 'compressed', 'fmm', 'automatic'))
    p.add_argument('--angles', type=int, default=361); p.add_argument('--threads', type=int, default=4)
    p.add_argument('--degree', type=int, default=1); p.add_argument('--density', type=float, default=20)
    p.add_argument('--batch', type=int, default=256); p.add_argument('--no-condition', action='store_true')
    p.add_argument('--compression', default='auto'); p.add_argument('--save'); p.add_argument('--reference')
    p.add_argument('--profile', choices=tuple(backend.PROFILES)); p.add_argument('--automatic', action='store_true')
    p.add_argument('--ram', type=float, help="GHOST's RAM budget in GiB")
    p.add_argument('--set', action='append', default=[], metavar='NAME=VALUE', help='FMM setting')
    a = p.parse_args()
    settings = {} if a.method == 'automatic' and not a.profile else dict(profile=a.profile or 'fast')
    for item in a.set:
        key, value = item.split('=')
        settings[key] = getattr(np, value) if key == 'inverse_dtype' else value if key == 'engine' else value == 'True' if key in ('paired', 'compiled', 'single', 'checked', 'quadrature', 'skeleton') else (
            int(value) if key in ('leaf', 'width', 'regenerated', 'seed') else float(value))
    report, fields = run(a.geometry, a.frequency, a.method, a.angles, a.threads, a.degree, a.density, a.batch,
                         not a.no_condition, a.compression, settings, a.automatic, **({'ram_budget_gib': a.ram} if a.ram else {}))
    report['profile'], report['settings'] = settings.get('profile', '') if a.method in ('fmm', 'automatic') else '', a.set
    if a.save:
        np.savez(a.save, fields=fields)
    if a.reference:
        reference = np.load(a.reference)['fields']
        report['field_error'] = (abs(fields-reference).max(0)/abs(reference).max(0)).tolist()
    print(json.dumps(report))


if __name__ == '__main__':
    main()
