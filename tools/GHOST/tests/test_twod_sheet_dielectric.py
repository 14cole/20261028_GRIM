"""Independent circular modes and asymmetric air-side sheet junctions."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
from scipy import special

from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.runs.quality import solver_report_text
from ghost_backend.twod import solver
from ghost_backend.twod.formulations import sheet_dielectric
from ghost_backend.twod.formulations.sheet_dielectric import JunctionLimitedError
from scripts.check_twod_sheet_contact import extrapolate, study


EXAMPLE = (Path(__file__).resolve().parents[1] / 'ghost_backend' / 'geometry' /
           'geometries' / 'material_examples' / 'type1_dielectric_bridge.geo')
CARD = '-0.045 0.0 0.055 0.0'
ANGLES = [7., 46., 84., 171., 217.]


def bridge(n):
    text = EXAMPLE.read_text(encoding='utf-8')
    return text.replace('3 16 0 ', f'3 {n} 0 ').replace('1 32 10 ', f'1 {2*n} 10 ')


def circular(n):
    t = -np.arange(n)*2*np.pi/n
    points = np.column_stack((np.cos(t), np.sin(t)))
    lines = ['Title: Dielectric core surrounded by an impedance sheet']
    for radius, name, props in [(1., 'core 3', '3 1 0 1 0'), (1.6, 'sheet 1', '1 1 10 0 0')]:
        lines.extend(['Segment: ' + name, 'properties: ' + props])
        for a, b in zip(points, np.roll(points, -1, axis=0)):
            lines.append(' '.join(f'{v:.15g}' for v in radius*np.r_[a, b]))
    return '\n'.join(lines + ['IBCS_Resistances:', '10 constant 120 -35 0 0',
                              'Dielectrics:', '1 2.5 -0.08 1.1 -0.01', ''])


def modes(frequency, te):
    """Match a regular core mode, an air annulus and an outgoing exterior wave."""
    eps, mu = 2.5-.08j, 1.1-.01j
    k = 2*np.pi*frequency*1.e9/299792458.
    index = np.sqrt(eps*mu)
    n = np.arange(-28, 29)
    u = special.jv(n, index*k)
    q = index/(eps if te else mu)*special.jvp(n, index*k)
    a = u*special.yvp(n, k) - q*special.yv(n, k)
    b = q*special.jv(n, k) - u*special.jvp(n, k)
    x = 1.6*k
    value = a*special.jv(n, x) + b*special.yv(n, x)
    flux = a*special.jvp(n, x) + b*special.yvp(n, x)
    ratio = 376.730313668/(120-35j)
    if te:
        value -= 1j*ratio*flux
    else:
        flux += 1j*ratio*value
    coeff = ((special.jv(n, x)*flux - special.jvp(n, x)*value) /
             (special.h2vp(n, x)*value - special.hankel2(n, x)*flux))
    return -4j*np.sum((-1.)**n*coeff)


def fields(text, backend='dense', degree=1, bistatic=False, frequency=1.):
    fn = solver.solve_bistatic_rcs_2d if bistatic else solver.solve_monostatic_rcs_2d
    opts = dict(factorization=backend, basis_order=degree, mesh_strategy='global',
                assembly_threads=1, blas_threads=1)
    extra = dict(observation_angles_deg=ANGLES) if bistatic else {}
    with execution_scope(opts, limit_blas=True):
        result = fn(build_geometry_snapshot(*parse_geometry(text)), [frequency], ANGLES,
                    geometry_units='meters', compute_condition_number=True,
                    strict_quality_gate=True, **extra)
    data = np.asarray([[complex(s['rcs_amp_real'], s['rcs_amp_imag'])
                        for s in result['co_solved_samples'][p]] for p in ('VV', 'HH')])
    return data, result['metadata']


class SheetDielectricTests(unittest.TestCase):
    def test_cylindrical_series(self):
        ref = np.array([modes(.08, te) for te in (True, False)])[:, None]
        errors = []
        for n in (48, 96):
            vals, _ = fields(circular(n), 'compressed', frequency=.08)
            errors.append(np.max(abs(vals/ref - 1), axis=1))
        self.assertTrue(np.all(errors[1] < .3*errors[0]))
        self.assertLess(max(errors[1]), .0022)

    def test_bridge_convergence_and_independent_volume_model(self):
        # Independent graded Q2 volume FEM with PML and a split TE trace.
        # Audit 9663e95, ghost-2d-pr48-49-50-review, section 8.
        ref = np.array([[-1.40047386+.65622264j, -1.50801766-1.15417549j, 2.31354906-4.09129369j,
                         -1.40657485+.60860689j, -1.34758776+.12228203j],
                        [.24806973+.21009808j, 1.60038779+.23183032j, -2.88088962+3.04594544j,
                         2.37783605-1.23356908j, 1.25430565-2.14770898j]])
        trial = [fields(bridge(n))[0] for n in (3, 8, 16)]
        peak = np.max(abs(ref), axis=1)
        self.assertLess(max(np.max(abs(trial[-1] - ref), axis=1)/peak), .0005)
        self.assertTrue(np.all(np.max(abs(trial[2]-trial[1]), axis=1)
                               < np.max(abs(trial[1]-trial[0]), axis=1)))

    def test_junction_limited_te(self):
        text = bridge(8).replace('3.4 -0.08', '4 -20')
        _, meta = fields(text, backend='compressed', bistatic=True)
        self.assertTrue(meta['junction_limited'])
        self.assertFalse(meta['mesh_convergence_certified'])
        self.assertTrue(any('junction-limited' in w for w in meta['warnings']))
        self.assertIn('junction-limited', solver_report_text(meta))
        channel = meta['channel_metadata']
        self.assertFalse(channel['HH']['junction_limited'])
        self.assertTrue(channel['VV']['junction_limited'])
        self.assertNotIn('estimated_published_error', channel['VV'])
        contacts = sorted(meta['sheet_dielectric_junctions'], key=lambda c: c['point_m'][0])
        self.assertEqual([c['junction_limited'] for c in contacts], [True, False])
        nu = 2/np.pi * np.arctan(abs(4-20j)**-.5)
        self.assertAlmostEqual(contacts[0]['normal_nu'], nu)
        self.assertAlmostEqual(contacts[0]['wedge_nu'], nu)
        # Even a micron of air breaks the attachment on the left.
        gap = text.replace(CARD, '-0.044999 0.0 0.055 0.0')
        _, free = fields(gap)
        self.assertTrue(free['junction_limited'])
        records = {c['kind']: c for c in free['sheet_dielectric_junctions']}
        self.assertFalse(records['welded']['junction_limited'])
        self.assertAlmostEqual(records['air_gap']['gap_m'], 1.e-6, places=13)
        self.assertNotIn('wedge_nu', records['air_gap'])
        self.assertIn('air gap', solver_report_text(free))

    def test_high_contrast_gap_refuses_te_and_pair_only(self):
        text = bridge(16).replace('3.4 -0.08', '40 0').replace(CARD, '-0.04499 0.0 0.055 0.0')
        snapshot = build_geometry_snapshot(*parse_geometry(text))
        args = (snapshot, [1.], ANGLES)
        for strategy in ('global', 'local', 'adaptive'):
            with self.subTest(strategy=strategy), execution_scope(
                    dict(mesh_strategy=strategy, mesh_grading=False,
                         factorization='dense' if strategy == 'global' else 'compressed')):
                with patch('ghost_backend.twod.formulations.sheet_dielectric.solve',
                           side_effect=AssertionError('unnecessary matrix assembly')):
                    with self.assertRaisesRegex(JunctionLimitedError, '1 GHz.*air gap'):
                        solver.solve_monostatic_rcs_2d_certified_single_polarization(
                            *args, 'TE', geometry_units='meters')
                    with self.assertRaises(JunctionLimitedError):
                        solver.solve_monostatic_rcs_2d_certified(*args, geometry_units='meters')
                    if strategy == 'global':
                        with self.assertRaises(JunctionLimitedError):
                            solver.solve_bistatic_rcs_2d_certified(*args, ANGLES, geometry_units='meters')
        with execution_scope(dict(mesh_strategy='global', factorization='dense')):
            tm = solver.solve_monostatic_rcs_2d_certified_single_polarization(
                *args, 'TM', geometry_units='meters')
        self.assertTrue(tm['metadata']['mesh_convergence_certified'])
        with self.assertRaisesRegex(ValueError, 'air gap'):
            study(snapshot, 1., ANGLES, 'meters')

    def test_gap_screen_projects_onto_face_and_tracks_wavelength(self):
        # No vertex at the projection. The 7 mm gap is within lambda/50
        # at 0.8 GHz and outside it at 1 GHz.
        text = bridge(8).replace(CARD, '-0.038 0.01234 0.055 0.0')
        _, low = fields(text, frequency=.8)
        self.assertFalse(low['junction_limited'])
        high = text.replace('3.4 -0.08', '12 0')
        _, far = fields(high)
        self.assertFalse(far['junction_limited'])
        _, near = fields(high, 'compressed', frequency=.8)
        self.assertTrue(near['junction_limited'])
        self.assertFalse(near['channel_metadata']['HH']['junction_limited'])
        record, = [c for c in near['sheet_dielectric_junctions'] if c['kind'] == 'air_gap']
        self.assertAlmostEqual(record['gap_m'], .007, places=13)
        self.assertAlmostEqual(record['screen_distance_m'], 299792458./(.8e9*50))
        np.testing.assert_allclose(record['nearest_point_m'], [-.045, .01234], atol=1.e-14)
        snapshot = build_geometry_snapshot(*parse_geometry(high))
        with execution_scope(dict(mesh_strategy='global', factorization='dense')):
            with self.assertRaisesRegex(JunctionLimitedError, r'0\.8 GHz.*air gap'):
                solver.solve_monostatic_rcs_2d_certified(
                    snapshot, [1., .8], ANGLES, geometry_units='meters')

    def test_certificate_refuses_unresolved_contact_before_assembly(self):
        high = bridge(16).replace('3.4 -0.08', '40 0')
        snapshot = build_geometry_snapshot(*parse_geometry(high))
        args = (snapshot, [1.], ANGLES)
        for strategy in ('global', 'local', 'adaptive'):
            with self.subTest(strategy=strategy), execution_scope(
                    dict(mesh_strategy=strategy, factorization='dense', mesh_grading=False)):
                with patch('ghost_backend.twod.formulations.sheet_dielectric.solve',
                           side_effect=AssertionError('unnecessary matrix assembly')):
                    with self.assertRaisesRegex(JunctionLimitedError, 'junction-limited'):
                        solver.solve_monostatic_rcs_2d_certified(*args, geometry_units='meters')
                    if strategy == 'global':
                        with self.assertRaises(JunctionLimitedError):
                            solver.solve_bistatic_rcs_2d_certified(*args, ANGLES, geometry_units='meters')
        with execution_scope(dict(mesh_strategy='global', factorization='dense', basis_order=1)):
            result = solver.solve_monostatic_rcs_2d_certified_single_polarization(
                *args, 'TM', geometry_units='meters')
        self.assertTrue(result['metadata']['mesh_convergence_certified'])

    def test_contact_study_vs_graded_fem(self):
        # Same independent Q2 FEM, raw/fem_references.json, case Y.
        text = bridge(16).replace('3.4 -0.08', '40 0').replace('2.2 -0.18 1.1 -0.015', '2 0 1 0')
        ref = np.array([-2.35394538+1.09803272j, -1.71409672-1.50717108j, .56292011-3.40586322j,
                        -2.44133110+.35369164j, -1.83197119+.00499787j])
        result = study(build_geometry_snapshot(*parse_geometry(text)), 1., ANGLES, 'meters')
        self.assertFalse(result['mesh_convergence_certified'])
        errors = []
        for key in ('coarse', 'middle', 'fine', 'aitken'):
            field = np.array([complex(*s[key]) for s in result['amplitudes']])
            errors.append(np.max(abs(field-ref)) / np.max(abs(ref)))
        self.assertTrue(np.all(np.diff(errors) < 0.))
        self.assertLess(errors[2], .009)
        self.assertLess(errors[3], .0012)
        # The relative floor lies exactly on a binary subdivision here.
        # Reversing the card must not change the number of halvings.
        reverse, meta = fields(text.replace(CARD, '0.055 0.0 -0.045 0.0'))
        self.assertEqual(meta['panel_count'], result['levels'][-1]['panels'])
        fine = np.array([complex(*s['fine']) for s in result['amplitudes']])
        np.testing.assert_allclose(reverse[0], fine, rtol=1.e-10, atol=1.e-11)

    def test_aitken_withholds_unstable_estimates(self):
        estimate, valid = extrapolate([1, 1, 1, 1], [.5, 1, 2, 2], [.25, 1, 3, 3.5])
        self.assertEqual(list(valid), [True, False, False, False])
        self.assertAlmostEqual(estimate[0], 0.)

    def test_fused_permuted_tiles_match_independent_operators(self):
        dense = sheet_dielectric._dense_matrix
        checked = []

        def separate(oracle, k, trace, flux, single, double):
            return tuple(oracle.primitive(op, rows, cols, k=k)
                         for op, rows, cols in (('S', trace, single), ('KP', flux, single),
                                               ('K', trace, double), ('W', flux, double)))

        def check(oracle):
            layout = oracle.mixed
            rng = np.random.default_rng(431)
            # Include both equation types at the same physical nodes, both
            # solids, the sheet, and the two TE pins in shuffled subsets.
            body = np.arange(0, len(layout.body), 7)
            card = np.flatnonzero(layout.region < 0)
            rows = rng.permutation(np.r_[layout.body[body], layout.nn+body, card])
            cols = rng.permutation(np.r_[layout.body[body], layout.nn+body, card[::2]])
            with patch.object(solver, '_assemble_linear_operator_matrices_multi',
                              wraps=solver._assemble_linear_operator_matrices_multi) as assemble:
                actual = oracle.get(rows, cols)
                self.assertEqual(assemble.call_count, 3)  # air and two solids
            with patch.object(sheet_dielectric, '_layers', separate):
                reference = oracle.get(rows, cols)
            np.testing.assert_allclose(actual, reference, rtol=1e-11, atol=1e-12)
            checked.append(oracle.pol)
            return dense(oracle)

        with patch.object(sheet_dielectric, '_dense_matrix', check):
            fields(bridge(4), degree=2)
        self.assertEqual(checked, ['TE', 'TM'])

    def test_shared_dense_matrix_matches_fresh_tm(self):
        # The two solids have distinct complex eps and mu. Reusing the
        # TE matrix must replace sheet rows, columns and the interior ratios.
        text = bridge(8)
        pair, meta = fields(text)
        self.assertEqual(meta['assembled_system_reuses'], 1)
        with execution_scope(dict(factorization='dense', basis_order=1, mesh_strategy='global',
                                  assembly_threads=1, blas_threads=1), limit_blas=True):
            result = solver.solve_monostatic_rcs_2d_single_polarization(
                build_geometry_snapshot(*parse_geometry(text)), [1.], ANGLES, 'TM',
                geometry_units='meters', compute_condition_number=True)
        standalone = [complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['samples']]
        np.testing.assert_allclose(pair[1], standalone, rtol=1e-11, atol=1e-12)

    def test_endpoints_direction_and_bistatic(self):
        text = bridge(3)
        ref, _ = fields(text)
        reverse, _ = fields(text.replace(CARD, '0.055 0.0 -0.045 0.0'))
        np.testing.assert_allclose(reverse, ref, atol=1.e-10)
        for limit, fmm, backend in [('1', '1', 'cpu_fmm'), ('1', '0', 'cpu_hmatrix'), ('1024', '1', 'cpu_compressed')]:
            with patch.dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS=limit, GHOST_2D_FMM=fmm):
                grid, metadata = fields(text, 'compressed', bistatic=True)
            self.assertEqual(metadata['linear_backend'], backend)
            np.testing.assert_allclose(grid.reshape(2, 5, 5).diagonal(axis1=1, axis2=2),
                                       ref, rtol=1.e-10, atol=1.e-11)

    def test_disconnected_equal_materials_and_gap(self):
        # Reassigning a material ID cannot join the two independent interiors.
        text = bridge(3).replace(CARD, '-0.04 0.0 0.05 0.0').replace(
            '2 2.2 -0.18 1.1 -0.015', '2 3.4 -0.08 1 0')
        a, _ = fields(text, degree=2)
        b, _ = fields(text.replace('3 3 0 2 0', '3 3 0 1 0'), 'compressed', degree=2)
        np.testing.assert_allclose(a, b, rtol=1e-10, atol=1e-11)

    def test_reject_embedded_or_crossing_sheet(self):
        for replacement in ('-0.1 0 -0.06 0', '-0.1 .004 .06 .004'):
            with self.assertRaisesRegex(ValueError, 'material-region|intersection'):
                fields(bridge(3).replace(CARD, replacement))
