"""Opt-in regional coupling for lossy PEC coatings."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.execution.options import coating_potential, execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.execution.errors import ConditionLimitError
from ghost_backend.runs.quality import solver_report_text
from ghost_backend.twod.assembly.session import COATING_RECORDS
from ghost_backend.twod.checkpoints import input_identity
from ghost_backend.twod.formulations.combined_regions import _absorbing_coating, condition_balance_blocks, couplings
from ghost_backend.twod.solver import (solve_bistatic_rcs_2d, solve_monostatic_rcs_2d,
                                       solve_monostatic_rcs_2d_certified, solve_monostatic_rcs_2d_survey)


FLAG = 'GHOST_2D_COATING_POTENTIAL'


def cylinder(n, material='9 -1.5 2.5 -1.2'):
    theta = -2*np.pi*np.arange(n)/n
    unit = np.column_stack((np.cos(theta), np.sin(theta)))
    lines = ['Title: Lossy annulus']
    for name, kind, radius in [('outer', 3, .14), ('core', 4, .098)]:
        lines.extend(['Segment: ' + name, f'properties: {kind} 1 0 1 0'])
        for a, b in zip(unit, np.roll(unit, -1, axis=0)):
            lines.append(' '.join(f'{x:.14g}' for x in radius*np.r_[a, b]))
    text = '\n'.join(lines + ['IBCS_Resistances:', '', 'Dielectrics:', '1 ' + material, ''])
    return build_geometry_snapshot(*parse_geometry(text))


def solve(snapshot, mode, method='dense', frequencies=(1.,), directory=None):
    settings = dict(basis_order=1, assembly_threads=1, blas_threads=1,
                    mesh_strategy='global', factorization=method)
    with patch.dict(os.environ, {FLAG: mode}), execution_scope(settings, limit_blas=True):
        result = solve_monostatic_rcs_2d(
            snapshot, list(frequencies), [0., 17., 37.], material_base_dir=directory,
            geometry_units='meters', compute_condition_number=True, strict_quality_gate=True)
    fields = np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag'])
                       for r in result['samples']]).reshape(-1, 2)
    return fields, result['metadata']


def layout():
    return dict(ifaces=[dict(r_m=-1, r_p=1, robin_alpha_elements=np.zeros(3), eids=range(3)),
                        dict(r_m=1, r_p=0, eids=range(3, 6))],
                region_ifaces={0: [1], 1: [0, 1]},
                region_props={0: dict(k=1., has_incident=True),
                              1: dict(k=4-1j, eps=4-2j, mu=1., has_incident=False)})


class CoatingPotentialTests(unittest.TestCase):
    def test_option_scope_and_checkpoints(self):
        inputs = dict(geometry_snapshot=cylinder(32))
        with patch.dict(os.environ, {FLAG: ''}):
            self.assertEqual(coating_potential(), 'automatic')
            baseline = input_identity(inputs, {}, 'double', False)
            os.environ[FLAG] = 'absorbing'
            with execution_scope({}):
                os.environ[FLAG] = 'incorrect'
                self.assertEqual(coating_potential(), 'absorbing')
                self.assertNotEqual(input_identity(inputs, {}, 'double', False), baseline)
            with self.assertRaisesRegex(ValueError, FLAG):
                with execution_scope({}):
                    self.fail('Invalid option reached solve')

    def test_only_coating_sources_change(self):
        mesh = SimpleNamespace(elements=[
            SimpleNamespace(node_ids=(i, (i+1) % 3)) for i in range(3)] * 2)
        for reverse in (True, False):
            data = layout()
            if reverse:
                for face in data['ifaces']:
                    face['r_m'], face['r_p'] = face['r_p'], face['r_m']
            with patch.dict(os.environ, {FLAG: 'absorbing'}):
                values = couplings(mesh, data)
                self.assertIs(values, couplings(mesh, data))
            sign = -1 if reverse else 1
            self.assertEqual(values, {(0, 1): sign/(1j*(4-1j)), (1, 1): -sign/(1j*(4-1j)),
                                      (1, 0): -sign/1j})

    def test_eligibility(self):
        with patch.dict(os.environ, {FLAG: 'absorbing'}):
            def eligible(d):
                return _absorbing_coating(d, [True, True])
            self.assertIsNone(_absorbing_coating(layout(), [True, False]))
            for key, value in [('k', 1.), ('k', 1-.01j), ('k', 1+.5j), ('k', -1-1j),
                               ('eps', 1+.1j), ('mu', -1.), ('has_incident', True)]:
                d = layout()
                d['region_props'][1][key] = value
                self.assertIsNone(eligible(d))
            d = layout()
            d['region_props'][1]['k'] = 2*np.pi-1j
            self.assertEqual(eligible(d), 1)
            d['ifaces'][0]['robin_alpha_elements'][1] = 1.
            self.assertIsNone(eligible(d))
            d = layout()
            d['ifaces'][0]['r_m'] = 2
            self.assertIsNone(eligible(d))

    def test_cylinder_convergence_and_condition(self):
        # 55-digit circular harmonics, m=0..23. Enforce TE zero slope
        # or TM zero field at the PEC, match scaled flux at r=.14 m.
        exact = np.array([-1.4286561839269392-1.047686009112851j,
                           1.3934849794583211+.5407927643847365j])
        _, original = solve(cylinder(128), 'standard')
        coarse, _ = solve(cylinder(64), 'absorbing')
        fine, meta = solve(cylinder(128), 'absorbing')
        self.assertTrue(meta['absorbing_coating_used'])
        self.assertLess(meta['condition_est_max'], original['condition_est_max']/5)
        error = np.max(abs(fine/exact-1), axis=0)
        self.assertTrue(np.all(error < .002))
        self.assertTrue(np.all(error < .35*np.max(abs(coarse/exact-1), axis=0)))
        with patch.dict(os.environ, {'GHOST_HMATRIX_MIN_UNKNOWNS': '1'}):
            compressed, info = solve(cylinder(128), 'absorbing', 'compressed')
        self.assertTrue(info['absorbing_coating_used'])
        np.testing.assert_allclose(compressed, fine, atol=1e-10, rtol=0)

    def test_dispersive_sweep_does_not_reuse_a_sign_across_frequencies(self):
        with TemporaryDirectory() as directory:
            Path(directory, 'coat.csv').write_text(
                'frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'
                '900000000,9,-1.5,2.5,-1.2\n1000000000,4,-0.0001,1,0\n')
            fields, meta = solve(cylinder(64, 'coat.csv'), 'absorbing',
                                 frequencies=(.9, 1.), directory=directory)
        self.assertTrue(meta['absorbing_coating_used'])
        self.assertEqual([r['metadata']['absorbing_coating_used']
                          for r in meta['frequency_metadata']], [True, False])
        weak, _ = solve(cylinder(64, '4 -0.0001 1 0'), 'standard')
        np.testing.assert_array_equal(weak, fields[3:])

    def test_core_only_at_complementary_resonances(self):
        # 55-digit concentric-cylinder expansion through |n| = 23. Impose
        # zero TE slope or TM trace at a=.098 m, then match the field and
        # its permittivity/permeability-scaled radial derivative at b=.14 m.
        # At 1 GHz the first two coatings pass the two-face attenuation
        # screen, the last one lies below it. Use the same 192-gon for both.
        for material, vv, hh in (
                ('19.90317267 -8.055637001 1 0',
                 -4.0195233623070665-1.779008845186964j, 4.1269855929612795+0.1711817070535178j),
                ('26.94255526 -9.758631043 1 0',
                 -3.3832242673565758-1.8038218642563597j, 3.4777956493455493+0.6645053085018539j),
                ('82.66219848 -19.27751038 1 0',
                 -3.7139683016458975-2.754674459651623j, 4.420384970455169+1.3860034737571993j)):
            with self.subTest(material=material):
                values, info = solve(cylinder(192, material), 'core')
                self.assertTrue(info['core_coating_used'])
                self.assertTrue(info['quality_gate']['passed'])
                self.assertLess(info['condition_est_max'], 1e5)
                self.assertLess(np.max(abs(values/[vv, hh]-1)), .001)

    def test_a_certified_run_says_which_potential_was_set(self):
        settings = dict(assembly_threads=1, blas_threads=1, mesh_strategy='adaptive', factorization='dense')
        for mode, key in (('core', 'core_coating_used'), ('absorbing', 'absorbing_coating_used'), ('standard', None)):
            with self.subTest(mode=mode), patch.dict(os.environ, {FLAG: mode}), execution_scope(settings, limit_blas=True):
                meta = solve_monostatic_rcs_2d_certified(cylinder(64), [.5], [0., 40.], material_base_dir=None,
                                                         geometry_units='meters')['metadata']
            self.assertTrue(meta['mesh_convergence_certified'])
            self.assertEqual([k for k in ('core_coating_used', 'absorbing_coating_used', 'reversed_potential_used') if meta.get(k)],
                             [key] if key else [])

    def test_core_changes_only_the_coating_source_on_the_pec(self):
        mesh = SimpleNamespace(elements=[
            SimpleNamespace(node_ids=(i, (i+1) % 3)) for i in range(3)] * 2)
        for mode in ('standard', 'absorbing', 'core'):
            data = layout()
            data['region_props'][1]['k'] = 4-.01j
            with patch.dict(os.environ, {FLAG: mode}):
                values = couplings(mesh, data)
            g = 1/(1j*(4-.01j))
            self.assertEqual(values, {(0, 1): g if mode == 'core' else -g,
                                      (1, 1): g, (1, 0): -1/1j})
        with patch.dict(os.environ, {FLAG: 'core'}):
            data = layout()
            data['ifaces'][0]['robin_alpha_elements'][2] = 1
            self.assertIsNone(_absorbing_coating(data, [True, True]))
            data = layout()
            data['ifaces'][0]['r_m'] = 2
            self.assertIsNone(_absorbing_coating(data, [True, True]))
            for key, value in [('k', 1.), ('k', 1+.001j), ('k', complex(np.nan, -1)),
                               ('eps', 1+.1j), ('mu', -1.), ('has_incident', True)]:
                data = layout()
                data['region_props'][1][key] = value
                self.assertIsNone(_absorbing_coating(data, [True, True]))

    def test_core_dispersive_sweep_and_checkpoint_identity(self):
        inputs = dict(geometry_snapshot=cylinder(32))
        identities = []
        for mode in ('standard', 'absorbing', 'core'):
            with patch.dict(os.environ, {FLAG: mode}):
                identities.append(input_identity(inputs, {}, 'double', False))
        self.assertNotEqual(identities[0], identities[2])
        self.assertNotEqual(identities[1], identities[2])
        with TemporaryDirectory() as directory:
            Path(directory, 'coat.csv').write_text(
                'frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'
                '900000000,4,0,1,0\n1000000000,4,-.001,1,0\n')
            fields, meta = solve(cylinder(64, 'coat.csv'), 'core',
                                 frequencies=(.9, 1.), directory=directory)
        self.assertTrue(meta['core_coating_used'])
        self.assertEqual([r['metadata']['core_coating_used']
                          for r in meta['frequency_metadata']], [False, True])
        lossless, _ = solve(cylinder(64, '4 0 1 0'), 'standard', frequencies=(.9,))
        np.testing.assert_array_equal(fields[:3], lossless)


# The standard potential has a false resonance at this coating's circular core
# (test_core_only_at_complementary_resonances); the values are the exact ones.
RESONANT = '19.90317267 -8.055637001 1 0'
EXACT = [-4.0195233623070665-1.779008845186964j, 4.1269855929612795+0.1711817070535178j]


def ferrite_box():
    """Metal box of 100 x 40 mm in 0.5 mm ferrite: a high estimate without any resonance."""
    lines = ['Title: Ferrite on a box']
    for name, kind, gap in [('outer', 3, .0005), ('core', 4, 0.)]:
        x, y = .05+gap, .02+gap
        points = [(-x, -y), (-x, y), (x, y), (x, -y)]
        lines.extend(['Segment: ' + name, f'properties: {kind} 0 0 1 0'])
        for a, b in zip(points, points[1:]+points[:1]):
            lines.append(' '.join(f'{v:.14g}' for v in (*a, *b)))
    text = '\n'.join(lines + ['IBCS_Resistances:', '', 'Dielectrics:', '1 12 -.1 8 -20', ''])
    return build_geometry_snapshot(*parse_geometry(text))


def potentials(info):
    """The potentials that a result names, in its record and in those of its channels."""
    return [[key for key in COATING_RECORDS if key in record] for record in (info, *info['channel_metadata'].values())]


class RefusedCoatingTests(unittest.TestCase):
    def without_retry(self):
        """The solver as it was: a refusal is final."""
        return patch('ghost_backend.twod.coating_retry.solve_with_retry', lambda solve, progress=None: solve())

    def test_false_resonance_stays_refused_and_core_potential_gives_the_exact_field(self):
        snapshot = cylinder(192, RESONANT)
        with self.without_retry(), self.assertRaisesRegex(ConditionLimitError, 'condition_est_max'):
            solve(snapshot, 'standard')
        values, info = solve(snapshot, '')
        self.assertLess(np.max(abs(values/EXACT-1)), .001)
        self.assertLess(info['condition_est_max'], 1e4)
        self.assertEqual(potentials(info), 3*[['core_coating_used']])
        self.assertIn('condition_est_max', info['core_coating_retry'])
        self.assertIn('no false resonance', solver_report_text(info))
        explicit, _ = solve(snapshot, 'core')
        np.testing.assert_array_equal(values, explicit)

    def test_ferrite_box_gets_its_result_from_every_solver(self):
        snapshot = ferrite_box()
        with self.without_retry(), self.assertRaises(ConditionLimitError):
            solve(snapshot, 'standard')
        dense, info = solve(snapshot, '')
        self.assertLess(info['condition_est_max'], 1e5)
        with self.without_retry(), patch('ghost_backend.twod.solver.evaluate_quality_gate',
                                         lambda metadata, thresholds: dict(passed=True)):
            refused, raw = solve(snapshot, 'standard')
        self.assertGreater(raw['condition_est_max'], 1e6)
        self.assertNotIn('core_coating_retry', raw)
        self.assertLess(np.max(abs(dense-refused)), 5e-4*np.max(abs(dense)))
        with patch.dict(os.environ, {'GHOST_HMATRIX_MIN_UNKNOWNS': '1'}):
            for method in ('hierarchical', 'compressed'):
                with self.subTest(method=method):
                    values, meta = solve(snapshot, '', method)
                    self.assertIn('core_coating_retry', meta)
                    np.testing.assert_allclose(values, dense, atol=1e-8, rtol=0)
                    self.assertLess(meta['condition_est_max'], 1e5)

    def test_only_the_core_potential_is_balanced(self):
        mesh = SimpleNamespace(elements=[
            SimpleNamespace(node_ids=(i, (i+1) % 3)) for i in range(3)] * 2)
        for mode, starts in (('automatic', None), ('standard', None), ('absorbing', None), ('core', [0, 3, 6])):
            data = layout()
            data['dof_map'] = {(0, 'plus'): (0, 3), (1, 'plus'): (6, 3), (1, 'minus'): (3, 3)}
            with patch.dict(os.environ, {FLAG: mode}):
                couplings(mesh, data)
            blocks = condition_balance_blocks(data)
            self.assertEqual(None if blocks is None else blocks.tolist(), starts)
            self.assertEqual('core_potential_available' in data, mode == 'automatic')

    def test_sweep_repeats_only_the_refused_frequency(self):
        with TemporaryDirectory() as directory:
            Path(directory, 'coat.csv').write_text(
                'frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'
                '900000000,9,-1.5,2.5,-1.2\n1000000000,19.90317267,-8.055637001,1,0\n')
            snapshot = cylinder(192, 'coat.csv')
            both, info = solve(snapshot, '', frequencies=(.9, 1.), directory=directory)
            first, _ = solve(snapshot, '', frequencies=(.9,), directory=directory)
        np.testing.assert_array_equal(both[:3], first)
        self.assertLess(np.max(abs(both[3:]/EXACT-1)), .001)
        self.assertEqual(['core_coating_retry' in r['metadata'] for r in info['frequency_metadata']], [False, True])
        self.assertEqual([potentials(r['metadata']) for r in info['frequency_metadata']], [3*[[]], 3*[['core_coating_used']]])
        self.assertEqual(potentials(info), 3*[['core_coating_used']])

    def test_certified_survey_and_bistatic_runs(self):
        snapshot, fine = cylinder(96, RESONANT), cylinder(192, RESONANT)
        settings = dict(basis_order=1, assembly_threads=1, blas_threads=1, factorization='dense')
        common = dict(geometry_units='meters', max_panels=5000)
        with patch.dict(os.environ, {FLAG: ''}):
            for strategy in ('global', 'adaptive'):
                messages = []
                with self.subTest(strategy=strategy), execution_scope(dict(settings, mesh_strategy=strategy), limit_blas=True):
                    result = solve_monostatic_rcs_2d_certified(snapshot, [1.], [0.], **common,
                        progress_callback=lambda done, total, message: messages.append(message))
                    self.assertTrue(result['metadata']['mesh_convergence_certified'])
                    self.assertIn('core_coating_retry', result['metadata'])
                    self.assertEqual(potentials(result['metadata']), 3*[['core_coating_used']])
                    self.assertEqual(sum('core potential' in m for m in messages), 1)
            with execution_scope(dict(settings, mesh_strategy='global'), limit_blas=True):
                survey = solve_monostatic_rcs_2d_survey(fine, [1.], [0.], **common)
                bistatic = solve_bistatic_rcs_2d(fine, [1.], [0.], [0., 90.], compute_condition_number=True, **common)
        for result in (survey, bistatic):
            self.assertIn('core_coating_retry', result['metadata'])
            self.assertEqual(potentials(result['metadata']), 3*[['core_coating_used']])
        amplitude = [complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in survey['samples']]
        self.assertLess(np.max(abs(amplitude/np.array(EXACT)-1)), .001)

    def test_refusal_is_final_without_a_lossy_metal_coating_or_a_condition_problem(self):
        from ghost_backend.twod.coating_retry import admit, solve_with_retry
        calls = []

        def attempt(error, layout_data):
            def run():
                calls.append(coating_potential())
                admit(layout_data)
                raise error
            return run

        coated = dict(core_potential_available=1)
        for error, data in ((ConditionLimitError('a'), {}), (ValueError('a'), coated), (MemoryError(), coated)):
            calls.clear()
            with patch.dict(os.environ, {FLAG: ''}), self.assertRaises(type(error)):
                solve_with_retry(attempt(error, data))
            self.assertEqual(calls, ['automatic'])
        for mode in ('core', 'absorbing'):
            calls.clear()
            with patch.dict(os.environ, {FLAG: mode}), self.assertRaises(ConditionLimitError):
                solve_with_retry(attempt(ConditionLimitError('a'), coated))
            self.assertEqual(calls, [mode])
        calls.clear()
        with patch.dict(os.environ, {FLAG: ''}):
            with self.assertRaisesRegex(ConditionLimitError, 'first reason.*gave no result either: first reason'):
                solve_with_retry(attempt(ConditionLimitError('first reason'), coated))
            self.assertEqual(calls, ['automatic', 'core'])
            self.assertEqual(coating_potential(), 'automatic')
