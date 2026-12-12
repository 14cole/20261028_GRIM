"""Repeatable single-process 2D measurement. Run each case in a fresh process.

From tools/GHOST, run e.g. python scripts/benchmark_twod.py disk --save base.npz
and later python scripts/benchmark_twod.py disk --reference base.npz.
"""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import time
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ghost_backend.execution.options import execution_scope
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import (
    solve_bistatic_rcs_2d, solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified,
)

# Frequency GHz, direction count, degree, observations, angular batch width
CASES = {
    'disk': (200, 721, 1, 0, 256),
    'memory': (200, 721, 1, 0, 256),
    'sweep': (40, 256, 1, 0, 64),
    'cubic': (10, 1024, 3, 0, 256),
    'mixed': (40, 65, 1, 0, 32),
    'export': (4, 80, 1, 180, 64),
    'compressed': (24, 35, 3, 0, 32),
    'airfoil': (2, 180, 2, 0, 256),
    'airfoil-checked': (2, 180, 1, 0, 256),
    'airfoil-disk': (.5, 72, 1, 0, 24),
    'airfoil-compressed': (.5, 72, 2, 0, 48),
    'airfoil-bistatic': (.5, 36, 1, 36, 12),
    'airfoil-cubic': (.5, 256, 3, 0, 128),
    'step-mixed': (12, 72, 1, 0, 256),
}


def geometry(mixed=False, *, case=None):
    file = 'studies/surface_waves/geometries/pec_cylinder.geo'
    if case and case.startswith('airfoil'):
        file = 'ghost_backend/airfoil.geo'
    elif case == 'step-mixed':
        file = 'studies/creeping_wave_step/geometry/pec_step.geo'
    snapshot, directory = load_geometry_snapshot(str(ROOT / file), {})
    if case in ('airfoil', 'airfoil-cubic', 'airfoil-compressed'):
        snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=10))
    if mixed or case in ('mixed', 'step-mixed'):
        sheet, _ = load_geometry_snapshot(
            str(ROOT / 'ghost_backend/geometry/geometries/material_examples/type1_impedance_sheet.geo'), {})
        segment = sheet['segments'][0]
        segment['point_pairs'] = [dict(x1=-.5, x2=.5, y1=2., y2=2.)]
        segment['properties'][1] = '-20'
        snapshot['segments'].append(segment)
        snapshot.update(ibcs=sheet['ibcs'], segment_count=2)
    return snapshot, directory


def benchmark(case, save=None, reference=None, threads=1):
    freq, count, order, receivers, batch = CASES[case]
    snapshot, directory = geometry(case=case)
    angles = np.linspace(0, 360, count, endpoint=False).tolist()
    observations = np.linspace(0, 360, receivers, endpoint=False).tolist()
    backend = {'airfoil': 'automatic', 'airfoil-compressed': 'compressed',
               'compressed': 'compressed'}.get(case, 'dense')
    storage = 'auto' if case.startswith('airfoil') or backend == 'compressed' else 'memory'
    if case in ('disk', 'airfoil-disk'):
        storage = 'disk'
    options = dict(basis_order=order, mesh_strategy='global', factorization=backend,
                   angle_batch_size=batch, dense_residual_storage=storage, assembly_threads=threads,
                   blas_threads=threads, rhs_compression='off' if case == 'cubic' else 'auto')
    report = dict(case=case, threads=threads)
    with execution_scope(options, limit_blas=True), compact_samples():
        solve = solve_bistatic_rcs_2d if receivers else solve_monostatic_rcs_2d
        kwargs = dict(material_base_dir=directory)
        if case == 'airfoil-checked':
            solve = solve_monostatic_rcs_2d_certified
        else:
            kwargs['compute_condition_number'] = True
        start = time.perf_counter()
        result = solve(snapshot, [freq], angles, *([observations] if receivers else []),
                       **kwargs)
        report['seconds'] = time.perf_counter() - start
    meta = result['metadata']
    profile = meta['runtime_profile']
    report.update(assembly_calls=profile['stage_calls'].get('operators', 0),
                  stages=profile['stage_seconds'], panels=meta['panel_count'],
                  backend=meta.get('linear_backend'), certified=meta.get('mesh_convergence_certified'),
                  residual=meta['residual_norm_max'], passed=meta['quality_gate']['passed'])
    report['condition_est_max'] = meta.get('condition_est_max')
    report['mirror_factors'] = meta.get('mirror_factors', {})
    if case == 'airfoil-checked' and not report['certified']:
        raise ValueError('Expected both airfoil polarizations to pass mesh certification')
    if report['certified']:
        channels = meta['mesh_convergence']['channels']
        report['mesh_change_over_peak'] = {
            ch: channel['complex_max_normalized'] for ch, channel in channels.items()
        }
    if receivers:
        with tempfile.TemporaryDirectory() as tmp:
            start = time.perf_counter()
            files = export_solver_result(result, str(Path(tmp) / 'measurement.grim'))
            report['export_seconds'] = time.perf_counter() - start
            report['bytes'] = sum(Path(f).stat().st_size for f in files)
            for path in files:
                with zipfile.ZipFile(path) as archive:
                    if archive.testzip() is not None:
                        raise ValueError('Invalid archive')
    if sys.platform.startswith('linux'):
        import resource
        report['peak_mib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    fields = np.array([complex(row['rcs_amp_real'], row['rcs_amp_imag']) for row in result['samples']])
    if not np.isfinite(fields).all() or not report['passed']:
        raise ValueError('Failed finite-field or quality check')
    if reference:
        with np.load(reference, allow_pickle=False) as data:
            expected = data['fields']
            if str(data['case']) != case or expected.shape != fields.shape:
                raise ValueError('Reference does not match case or field count')
        scale = max(np.max(np.abs(expected)), 1e-300)
        delta = np.abs(fields-expected)
        away = np.abs(expected) > 1e-6*scale
        report['max_difference_over_peak'] = float(np.max(delta) / scale)
        report['max_absolute_difference'] = float(np.max(delta))
        report['quiet_count'] = int(np.sum(~away))
        report['max_quiet_absolute_difference'] = float(np.max(delta[~away], initial=0.))
        report['max_phase_difference_deg'] = float(np.max(
            np.abs(np.angle(fields[away]/expected[away], deg=True)), initial=0.))
        np.testing.assert_allclose(fields, expected, rtol=0, atol=1e-10*scale)
    if save:
        np.savez(save, case=case, fields=fields)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=CASES)
    parser.add_argument('--save')
    parser.add_argument('--reference')
    parser.add_argument('--threads', type=int, default=1, help='Assembly and BLAS threads per solve')
    print(json.dumps(benchmark(**vars(parser.parse_args()))))
