"""Compare nonsymmetric H-matrix solves with full double-precision LU.

From tools/GHOST, run each timing in a fresh process, for example
  python scripts/benchmark_twod_asymmetric.py foil2 dense --save dense.npz
  python scripts/benchmark_twod_asymmetric.py foil2 compressed --reference dense.npz
  python scripts/benchmark_twod_asymmetric.py foil2 audit
  python scripts/benchmark_twod_asymmetric.py sheet40 audit
  python scripts/benchmark_twod_asymmetric.py sheet40 audit --degree 3 --sheet-pair disk
  python scripts/benchmark_twod_asymmetric.py sheet192 audit --sheet-pair disk
  python scripts/benchmark_twod_asymmetric.py bridge60 audit --experiment both
  python scripts/benchmark_twod_asymmetric.py bodies600 compressed --experiment weighted
  python scripts/benchmark_twod_asymmetric.py rotated80 audit --experiment weighted
  python scripts/benchmark_twod_asymmetric.py kite34 compressed --save kite34.npz
  python scripts/benchmark_twod_asymmetric.py blob34 compressed --save blob34.npz

Audit retains the compressed solutions and independently assembles dense A
to check every row. Its time and memory are not benchmark measurements.
Use kite3 for a dense cross-check. The 21,514-unknown P1 kite34 needs
about 6.9 GiB per complex dense matrix, before LU copies and workspace.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.linalg import sweep
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d

BRIDGE = 'ghost_backend/geometry/geometries/material_examples/type1_dielectric_bridge.geo'
CASES = {
    'sheet192': (BRIDGE, 1., 'meters'),
    'sheet384': (BRIDGE, 1., 'meters'),
    'slabs4': (None, 1., 'meters'),
    'sheet40': ('scripts/benchmark_geometries/sheet40.geo', 1., 'meters'),
    'bridge60': ('scripts/benchmark_geometries/bridge60.geo', 1., 'meters'),
    'bridge600': ('scripts/benchmark_geometries/bridge600.geo', 1., 'meters'),
    'tilted60': ('scripts/benchmark_geometries/tilted60.geo', 1., 'meters'),
    'rotated80': ('scripts/benchmark_geometries/rotated80.geo', 1.46, 'meters'),
    'bodies600': ('scripts/benchmark_geometries/bodies600.geo', 1., 'meters'),
    'bodies100mm': ('scripts/benchmark_geometries/bodies100mm.geo', 1., 'meters'),
    'blob3': (None, 3., 'meters'),
    'blob34': (None, 34., 'meters'),
    'blob47': (None, 47., 'meters'),
    'kite3': (None, 3., 'meters'),
    'kite24': (None, 24., 'meters'),
    'kite34': (None, 34., 'meters'),
    'step': ('studies/creeping_wave_step/geometry/pec_step.geo', 130., 'inches'),
    'foil': ('ghost_backend/airfoil.geo', .65, 'inches'),
    'foil2': ('ghost_backend/airfoil.geo', 1.35, 'inches'),
    'foil3': ('ghost_backend/airfoil.geo', 2., 'inches'),
    'step2': ('studies/creeping_wave_step/geometry/pec_step.geo', 265., 'inches'),
    'trap2': ('ghost_backend/geometry/geometries/material_examples/type3_magnetic_dielectric.geo',
              42., 'meters'),
    'trap': ('ghost_backend/geometry/geometries/material_examples/type3_magnetic_dielectric.geo',
             23., 'meters'),
}
ANGLES = np.arange(0., 360., 5.).tolist()


def kite_snapshot(asymmetric=False):
    """Reproduce the review's clockwise, 900-chord PEC kite at .geo precision."""
    t = np.pi - 2*np.pi*np.arange(900)/900
    points = np.column_stack((np.cos(t) + .65*np.cos(2*t) - .65, 1.5*np.sin(t)))
    if asymmetric:
        # The 22,007 and 30,277 unknown regressions from the independent
        # 28bd5c9 review. The shear uses the already perturbed x coordinate.
        points[:, 0] += .12*np.sin(3*t + .9)
        points[:, 1] += .30*points[:, 0]
        points[:, 1] += .15*np.cos(3*t + .4)
    chords = ''.join('{:.12g} {:.12g} {:.12g} {:.12g}\n'.format(*p, *q)
                     for p, q in zip(points, np.roll(points, -1, axis=0)))
    text = ('Title: kite_pec\nSegment: body\nproperties: 2 -20 0 0 0\n'
            + chords + 'IBCS_Resistances:\n\nDielectrics:\n')
    if asymmetric:
        text = text.replace('kite_pec', 'blob_pec')
    return build_geometry_snapshot(*parse_geometry(text))


def slabs_snapshot(h=6.e-4):
    """Four clockwise slabs from the independent PR 53 regression, in metres."""
    lines = ['Title: Four stacked dielectric slabs']
    y = 0.
    for i, height in enumerate((.030, .022, .030, .022)):
        x = -.1 + .013*i
        length = .2*(1-.11*i)
        corners = np.array([[x, y], [x, y+height], [x+length, y+height], [x+length, y]])
        lines.extend([f'Segment: b{i} 3', f'properties: 3 1 0 {i+1} 0'])
        for a, b in zip(corners, np.roll(corners, -1, axis=0)):
            count = max(1, round(np.linalg.norm(b-a)/h))
            for j in range(count):
                left = a+(b-a)*j/count
                right = a+(b-a)*(j+1)/count if j+1 < count else b
                lines.append(' '.join(f'{v:.14g}' for v in (*left, *right)))
        lines.append('')
        y += height+.0006
    lines.extend(['IBCS_Resistances:', '', 'Dielectrics:', '1 3.4 -0.08 1 0',
                  '2 2.2 -0.18 1.1 -0.015', '3 6 -1 1.5 -0.2', '4 12 0 1 0', ''])
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines)))


def geometry(case):
    path, frequency, units = CASES[case]
    if case == 'slabs4':
        return slabs_snapshot(), str(ROOT), frequency, units
    if path is None:
        return kite_snapshot(case.startswith('blob')), str(ROOT), frequency, units
    snapshot, directory = load_geometry_snapshot(str(ROOT / path), {})
    if case.startswith('trap'):
        snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=20))
    # Apply the same map to every occurrence of each endpoint, including
    # material junctions. Leave the original geometry files untouched.
    for segment in snapshot['segments']:
        if case in ('sheet192', 'sheet384'):
            count = 192 if case == 'sheet192' else 384
            segment['properties'][1] = str(count * (2 if segment['seg_type'] == '1' else 1))
        for pair in segment['point_pairs']:
            for index in ('1', '2'):
                x, y = pair['x'+index], pair['y'+index]
                if case.startswith('foil'):
                    pair['y'+index] = y + .006*x*(x + 11.75)
                elif case.startswith('trap'):
                    pair['x'+index] = .96*x + .15*y - 2.1*x*y
                    pair['y'+index] = y + .08*x + .86*x*y
    return snapshot, directory, frequency, units


def run(case, method, threads=1, degree=1):
    snapshot, directory, frequency, units = geometry(case)
    options = dict(basis_order=degree, mesh_strategy='global', factorization=method,
                   assembly_threads=threads, blas_threads=threads, angle_batch_size=48,
                   rhs_compression='auto', dense_residual_storage='memory')
    # This audit reads the hierarchical matrix's own records.
    with patch.dict(os.environ, GHOST_2D_MIRROR_LU='0', GHOST_2D_FMM='0'):
        start = time.perf_counter()
        with execution_scope(options, limit_blas=True), compact_samples():
            result = solve_monostatic_rcs_2d(snapshot, [frequency], ANGLES,
                material_base_dir=directory, geometry_units=units, compute_condition_number=True)
        elapsed = time.perf_counter() - start
    meta = result['metadata']
    expected = 'cpu_hmatrix' if method == 'compressed' else 'cpu'
    # At P3 on sheet40 the TM fit can fail validation. TE must still use
    # its own hierarchical solve. Both polarizations must pass the audit.
    if (case == 'sheet40' and degree == 3 and method == 'compressed'
            and meta['linear_backend'] == 'mixed'):
        te, tm = meta['compressed_factors']
        if (te['compressed'].get('operator') == 'hmatrix'
                and tm['compressed'].get('hmatrix_fallback')
                and 'sheet_checked_error' in tm):
            expected = 'mixed'
    if meta['linear_backend'] != expected or not meta['quality_gate']['passed']:
        raise RuntimeError('Unexpected backend or failed quality gate on ' + case)
    samples = result['samples']
    fields = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in samples])
    if (not np.isfinite(fields).all() or
            [(s['theta_inc_deg'], s['polarization']) for s in samples] !=
            [(angle, pol) for angle in ANGLES for pol in ('VV', 'HH')]):
        raise ValueError('Invalid fields or channel ordering.')
    report = dict(case=case, frequency_ghz=frequency, threads=threads, degree=degree,
                  seconds=elapsed, dofs=meta['dense_largest_system'], backend=expected,
                  stages=meta['runtime_profile']['stage_seconds'],
                  condition=meta['condition_est_max'], residual=meta['residual_norm_max'])
    if sys.platform.startswith('linux'):
        import resource
        report['peak_mib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    if method == 'compressed':
        factors = meta['compressed_factors']
        if case in ('kite34', 'blob34', 'blob47') and degree == 1 and report['dofs'] < 20000:
            raise RuntimeError('Large geometry regression needs at least 20,000 unknowns.')
        # A joint TE/TM query is counted by both operators. Report each
        # operator separately so these counts are never double-counted.
        report['experiment'] = factors[0]['compressed']['experiment']
        if case in ('sheet40', 'sheet192', 'sheet384'):
            report['sheet_pair'] = factors[0]['compressed'].get('sheet_partner_storage', 'separate')
            report['sheet_scratch_bytes'] = sum(f['compressed'].get('spooled_bytes', 0) for f in factors)
        report['inverse_max_rank'] = max(p['max_rank'] for f in factors for p in f['preconditioners'])
        hierarchical = factors[:1] if expected == 'mixed' else factors
        if expected == 'mixed':
            report['tm_fallback'] = tm['compressed']['hmatrix_fallback']
        report['sampling'] = [
            {key: f['compressed'][key] for key in
             ('eta', 'extended_cluster_limit', 'max_rank',
              'geometry_queries', 'geometry_coefficients', 'coefficient_fraction',
              'shared_query_targets', 'interaction_lists', 'dense_interaction_lists')}
            for f in hierarchical]
        report['operator_bytes_sum'] = sum(f['compressed']['retained_bytes'] for f in factors)
        report['inverse_bytes_sum'] = sum(f['preconditioners'][-1]['bytes'] for f in factors)
        report['direct_svd_lists'] = sum(f['compressed'].get('direct_svd_lists', 0) for f in factors)
        report['direct_qr_blocks'] = sum(p.get('direct_qr_blocks', 0)
                                         for f in factors for p in f['preconditioners'])
        report['sampled_backward_error'] = max(f['max_sampled_backward_error'] for f in hierarchical)
    return report, fields


def compare(fields, reference):
    if fields.shape != reference.shape or not np.isfinite(reference).all():
        raise ValueError('Invalid field reference.')
    peak = np.max(abs(reference.reshape(-1, 2)), axis=0)
    delta = np.max(abs((fields - reference).reshape(-1, 2)), axis=0)
    errors = delta / np.maximum(peak, np.finfo(float).tiny)
    return dict(zip(('VV', 'HH'), errors.tolist()))


def audit(case, threads=1, degree=1):
    original = sweep.solve
    batches, checks = [], []

    def capture(factor, rhs, *args, **kwargs):
        result = original(factor, rhs, *args, **kwargs)
        batches.append((rhs.copy(), result.copy()))
        return result

    def verify(factor, rhs, *args, **kwargs):
        saved_rhs, x = batches[len(checks)]
        np.testing.assert_allclose(saved_rhs, rhs, rtol=1e-13, atol=0.)
        residual = rhs - factor.a @ x
        physical, scaled = factor.backward_errors_by_column(x, rhs, residual)
        exact = original(factor, rhs, *args, **kwargs)
        checks.append(dict(rows=rhs.shape[0], columns=rhs.shape[1],
                           physical=float(np.max(physical)), equilibrated=float(np.max(scaled)),
                           relative_solution_l2=float(np.linalg.norm(x-exact)/np.linalg.norm(exact))))
        return exact

    with patch.object(sweep, 'solve', capture):
        report, fields = run(case, 'compressed', threads, degree)
    with patch.object(sweep, 'solve', verify):
        _, reference = run(case, 'dense', threads, degree)
    if len(checks) != len(batches) or sum(item['columns'] for item in checks) != len(fields):
        raise RuntimeError('Incomplete all-row audit.')
    return dict(case=case, threads=threads, degree=degree, dofs=report['dofs'], checks=checks,
                experiment=report['experiment'], inverse_max_rank=report['inverse_max_rank'],
                relative_peak_error=compare(fields, reference),
                **{k: report[k] for k in ('sheet_pair', 'sheet_scratch_bytes', 'tm_fallback') if k in report})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=CASES)
    parser.add_argument('method', choices=('compressed', 'dense', 'audit'))
    parser.add_argument('--threads', type=int, default=1)
    parser.add_argument('--degree', type=int, choices=(1, 2, 3), default=1)
    parser.add_argument('--save', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--experiment', choices=('standard', 'contact', 'weighted', 'both'),
                        help='override GHOST_HMATRIX_EXPERIMENT for this process')
    parser.add_argument('--check-contact-rank', action='store_true',
                        help='run standard and contact on slabs4 and fail on any inverse rank increase')
    parser.add_argument('--sheet-pair', choices=('separate', 'memory', 'disk'),
                        help='opt in to paired compressed assembly for a mixed sheet bridge')
    args = parser.parse_args()
    if args.sheet_pair:
        if args.case not in ('sheet40', 'sheet192', 'sheet384') or args.method == 'dense':
            parser.error('--sheet-pair requires a compressed or audit mixed sheet bridge case')
        os.environ['GHOST_HMATRIX_SHEET_PAIR'] = args.sheet_pair
    if args.check_contact_rank:
        if (args.case != 'slabs4' or args.method != 'compressed' or args.degree != 1
                or args.experiment or args.save or args.reference):
            parser.error('--check-contact-rank requires slabs4 compressed, P1, without other modes or files')
        ranks = {}
        for mode in ('standard', 'contact'):
            with patch.dict(os.environ, GHOST_HMATRIX_EXPERIMENT=mode):
                trial, _ = run(args.case, 'compressed', args.threads, args.degree)
            if trial['dofs'] != 5276 or trial['experiment'] != mode:
                raise SystemExit('Unexpected geometry or experiment for stacked slab regression.')
            ranks[mode] = trial['inverse_max_rank']
        print(json.dumps(dict(case=args.case, inverse_max_rank=ranks), indent=2))
        if ranks['contact'] > ranks['standard']:
            raise SystemExit('Contact raised the stacked slab inverse rank.')
        return
    if args.experiment:
        if args.method == 'dense':
            parser.error('the experiment only applies to H-matrix assembly')
        os.environ['GHOST_HMATRIX_EXPERIMENT'] = args.experiment
    if args.method == 'audit':
        if args.save or args.reference:
            parser.error('audit runs both methods in memory')
        report = audit(args.case, args.threads, args.degree)
    else:
        report, fields = run(args.case, args.method, args.threads, args.degree)
        if args.reference:
            with np.load(args.reference) as ref:
                report['relative_peak_error'] = compare(fields, ref['fields'])
        if args.save:
            np.savez(args.save, fields=fields)
    print(json.dumps(report, indent=2, allow_nan=False))
    if any(max(item['physical'], item['equilibrated']) > 1e-12 for item in report.get('checks', [])):
        raise SystemExit('Full-matrix backward error exceeded 1e-12.')
    if max(report.get('relative_peak_error', {}).values(), default=0.) > 1e-10:
        raise SystemExit('Complex field error exceeded 1e-10 of channel peak.')


if __name__ == '__main__':
    main()
