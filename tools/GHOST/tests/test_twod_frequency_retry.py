"""Failure boundaries for direct Automatic monostatic requests."""
import pickle
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.execution import options, selection
from ghost_backend.execution.errors import BackendNumericalError, OperatorIntegrityError
from ghost_backend.execution.frequency_retry import IncompleteSweepError, solve_frequencies
from ghost_backend.twod import solver
from scripts.benchmark_twod_asymmetric import geometry


class LocalRetryTests(unittest.TestCase):
    def setUp(self):
        self.snapshot, self.directory, _, self.units = geometry('rotated80')
        for seg in self.snapshot['segments']:
            seg['properties'][1] = '8'
        self.profile = dict(options.automatic_options(2.), mesh_strategy='global',
                            assembly_threads=1, blas_threads=1)
        self.frequencies = [1., .8, 1.2]
        self.angles = [11., 47.]
        self.visited = []
        self.single = solver.solve_monostatic_rcs_2d_single_polarization

    def arguments(self, **kwargs):
        return dict(geometry_snapshot=self.snapshot, material_base_dir=self.directory,
                    geometry_units=self.units, elevations_deg=self.angles,
                    frequencies_ghz=self.frequencies, **kwargs)

    def execute(self, reject, **kwargs):
        def channel(**unit):
            f = unit['frequencies_ghz'][0]
            mode = options.option('factorization')
            self.visited.append((f, unit['polarization'], mode))
            if unit['polarization'] == 'TM' and reject(f, mode):
                raise np.linalg.LinAlgError('synthetic second-channel failure')
            return self.single(**unit)
        plan = dict(requested='adaptive', selected='dense', retry_order=['compressed'])
        with patch.object(solver, 'solve_monostatic_rcs_2d_single_polarization', channel), \
                selection.batch_selection_scope(plan):
            return solver.solve_monostatic_rcs_2d(
                self.snapshot, np.array(self.frequencies), self.angles,
                geometry_units=self.units, material_base_dir=self.directory,
                execution_options=self.profile, **kwargs)

    def assert_grid(self, result, frequencies):
        expected = [(f, a, p) for f in frequencies for a in self.angles for p in ('VV', 'HH')]
        self.assertEqual(expected, [(r['frequency_ghz'], r['theta_inc_deg'], r['polarization'])
                                    for r in result['samples']])
        for pol in ('VV', 'HH'):
            self.assertEqual(len(result['co_solved_samples'][pol]), len(expected)//2)

    def test_retry_is_local_and_preserves_order(self):
        events = []
        result = self.execute(lambda f, m: f == .8 and m == 'dense',
                              progress_callback=lambda n, t, text: events.append(n/t))
        self.assert_grid(result, self.frequencies)
        self.assertEqual([v[0] for v in self.visited], [1., 1., .8, .8, .8, .8, 1.2, 1.2])
        self.assertEqual(events, sorted(events))
        self.assertEqual(events[-1], 1.)
        meta = result['metadata']
        self.assertEqual(meta['frequency_execution']['retried_frequencies'], [.8])
        self.assertEqual(meta['backend_selection']['selected'], 'mixed')
        self.assertEqual(meta['backend_selection']['requested'], 'automatic')
        self.assertTrue(meta['quality_gate']['passed'])
        plans = [v['metadata']['backend_selection'] for v in meta['frequency_metadata']]
        self.assertEqual([v['selected'] for v in plans], ['dense', 'compressed', 'dense'])
        self.assertEqual(plans[1]['failed_attempts'][0]['error'], 'LinAlgError')
        self.assertIsNone(options.current_options())

    def test_exhaustion_is_explicit(self):
        with self.assertRaises(IncompleteSweepError) as cm:
            self.execute(lambda f, m: f == .8)
        partial = cm.exception.partial_result
        self.assert_grid(partial, [1., 1.2])
        self.assertEqual(cm.exception.failures[0]['frequency_ghz'], .8)
        self.assertTrue(partial['metadata']['incomplete'])
        self.assertFalse(partial['metadata']['quality_gate']['passed'])

    def test_every_frequency_failed(self):
        with self.assertRaises(IncompleteSweepError) as cm:
            self.execute(lambda f, m: True)
        self.assertIsNone(cm.exception.partial_result)
        self.assertEqual(len(cm.exception.failures), 3)
        restored = pickle.loads(pickle.dumps(cm.exception))
        self.assertEqual(restored.failures, cm.exception.failures)
        self.assertIsNone(restored.partial_result)

    def test_invalid_frequency_fails_before_solving(self):
        for frequencies in ([1., 1.], [1., 0.], [1., np.nan]):
            self.frequencies = frequencies
            with self.assertRaises(ValueError):
                self.execute(lambda f, m: False)
        self.assertEqual(self.visited, [])

    def test_final_out_of_range_material_fails_before_either_channel(self):
        self.frequencies = [1., .8, 1.3, .9, 2.6]
        with tempfile.TemporaryDirectory() as directory:
            self.directory = directory
            Path(directory, 'medium.csv').write_text(
                'frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'
                '500000000,4.6,-0.3,1,0\n2500000000,2.4,-0.3,1,0\n',
                encoding='ascii')
            self.snapshot['dielectrics'][0] = ['1', 'medium.csv']
            with self.assertRaisesRegex(ValueError, 'outside the characterized range'):
                self.execute(lambda f, m: False)
        self.assertEqual(self.visited, [])

    def test_result_and_merge_budget_is_checked_before_solving(self):
        from ghost_backend.execution.frequency_retry import _result_estimate
        from ghost_backend.twod.samples import compact_samples

        self.angles = list(range(361))
        dense = {'selected': 'dense'}
        estimate = _result_estimate(len(self.angles), dense)
        with compact_samples():
            self.assertLess(_result_estimate(len(self.angles), dense), estimate)
        limits = []

        def planner(unit, options_profile, checkpoint):
            limits.append(options.allocated_memory_budget())
            if len(limits) == 3:
                raise MemoryError('no backend fits')
            return dense

        with patch.object(selection, 'select_backend', planner):
            with self.assertRaisesRegex(MemoryError, 'preflight at 1.2 GHz') as cm:
                self.execute(lambda f, m: False)
        self.assertIsInstance(cm.exception.__cause__, MemoryError)
        self.assertEqual(self.visited, [])
        self.assertEqual(len(limits), 3)
        self.assertAlmostEqual(limits[0] - limits[-1], 4 * estimate / 1024**3)
        self.assertIsNone(options.allocated_memory_budget())

    def test_mixed_preflight_accumulates_each_backend_once(self):
        from ghost_backend.execution.frequency_retry import _preflight, _result_estimate
        from ghost_backend.twod.samples import compact_samples

        dense = {'selected': 'dense'}
        tiles = {'selected': 'compressed', 'candidates': {'compressed': {}}}
        hierarchical = {'selected': 'compressed', 'candidates': {'compressed': {'hmatrix': True}}}
        self.frequencies = [1., .8, 1.2, 1.4]
        self.angles = [0.]
        plans = [dense, hierarchical, tiles, dense]
        limits = []

        def planner(*args, **kwargs):
            limits.append(options.allocated_memory_budget())
            return plans[len(limits) - 1]

        with compact_samples(), patch.object(selection, 'select_backend', planner):
            _preflight(self.arguments(), self.profile, 2., lambda: None)
            sample_bytes = _result_estimate(1, dense) - 96 * 1024
        self.assertEqual(len(limits), 4)
        for a, b, kib in zip(limits, limits[1:], (96, 192, 160)):
            self.assertAlmostEqual((a - b) * 1024**3, 2 * (kib * 1024 + sample_bytes))
        self.assertIsNone(options.allocated_memory_budget())

    def test_long_compressed_sweep_refused_before_first_channel(self):
        self.frequencies = [1. + i / 1000 for i in range(300)]
        self.angles = [0.]
        self.profile.update(options.automatic_options(.30))

        def planner(*args, **kwargs):
            if options.allocated_memory_budget() < .20:
                raise MemoryError('no compressed workspace')
            return {'selected': 'compressed', 'candidates': {'compressed': {'hmatrix': True}}}

        with patch.object(selection, 'select_backend', side_effect=planner) as forecast:
            with self.assertRaisesRegex(MemoryError, 'Sweep preflight.*no compressed workspace'):
                self.execute(lambda f, m: False)
        self.assertGreater(forecast.call_count, 250)
        self.assertLess(forecast.call_count, 300)
        self.assertEqual(self.visited, [])
        self.assertIsNone(options.allocated_memory_budget())

    def test_live_retained_charge_can_still_stop_the_sweep(self):
        with patch('ghost_backend.twod.checkpoints._retained_sweep_bytes',
                   return_value=2 * 1024**3):
            with self.assertRaisesRegex(MemoryError, 'Completed results'):
                self.execute(lambda f, m: False)
        self.assertEqual([f for f, _, _ in self.visited], [1., 1.])
        self.assertIsNone(options.allocated_memory_budget())

    def test_cancel_during_forecast_prevents_first_solve(self):
        event = threading.Event()

        def stop(*args, **kw):
            event.set()
            return {'selected': 'dense'}

        with patch.object(selection, 'select_backend', side_effect=stop) as forecast:
            with self.assertRaises(InterruptedError):
                self.execute(lambda f, m: False, abort_event=event)
        self.assertEqual(forecast.call_count, 1)
        self.assertEqual(self.visited, [])

    def test_automatic_dense_advisory_avoids_circular_retry_advice(self):
        from types import SimpleNamespace
        from ghost_backend.execution.failure import dense_advisory

        state = SimpleNamespace(current_resources=dict(nodes=8, system_dofs=16), n_rhs=2)
        with options.execution_scope(self.profile), \
                patch.object(options, 'automatic_backend_requested', return_value=True), \
                patch.object(solver, '_solve_memory_limit_gb', return_value=1.), \
                patch.object(solver, '_estimate_memory_gb', return_value=.5):
            advice = dense_advisory(state)
        self.assertTrue(advice['fits'])
        self.assertNotIn('Select Automatic', advice['message'])
        self.assertIn('fresh admission', advice['message'])

    def test_fatal_errors_never_publish_partial_data(self):
        for error in (MemoryError(), InterruptedError(), OperatorIntegrityError(),
                      KeyboardInterrupt(), ValueError(), OSError()):
            def fail(*_):
                raise error
            with self.assertRaises(type(error)) as caught:
                solve_frequencies(fail, self.arguments(), self.profile)
            self.assertIs(caught.exception, error)

    def test_failed_integrity_replay(self):
        def fail(*_):
            raise BackendNumericalError('failed replay') from OperatorIntegrityError('corrupt')
        with self.assertRaises(BackendNumericalError) as cm:
            solve_frequencies(fail, self.arguments(), self.profile)
        self.assertIsInstance(cm.exception.__cause__, OperatorIntegrityError)

    def test_abort_and_progress_error(self):
        event = threading.Event()
        def cancel(*_):
            event.set()
            raise np.linalg.LinAlgError('aborted')
        with self.assertRaises(InterruptedError):
            solve_frequencies(cancel, self.arguments(abort_event=event), self.profile)
        def failure(*args):
            raise np.linalg.LinAlgError('caller')
        with self.assertRaisesRegex(RuntimeError, 'callback'):
            self.execute(lambda f, m: False, progress_callback=failure)

    def test_automatic_profile_matches_individual_units(self):
        profile = dict(options.automatic_options(2.), assembly_threads=1, blas_threads=1)

        def solve(fs):
            return solver.solve_monostatic_rcs_2d(
                self.snapshot, fs, self.angles, geometry_units=self.units,
                material_base_dir=self.directory, execution_options=profile)

        full = solve([.85, 1.05])
        self.assert_grid(full, [.85, 1.05])
        self.assertTrue(full['metadata']['quality_gate']['passed'])
        self.assertEqual(full['metadata']['frequency_execution']['retried_frequencies'], [])
        reference = [v for f in (.85, 1.05) for v in solve([f])['samples']]
        for key in ('rcs_amp_real', 'rcs_amp_imag'):
            np.testing.assert_allclose([r[key] for r in full['samples']],
                                       [r[key] for r in reference], rtol=1e-11, atol=1e-13)

    def test_fixed_profile_is_not_enrolled(self):
        with patch('ghost_backend.execution.frequency_retry.solve_frequencies') as local:
            r = solver.solve_monostatic_rcs_2d(
                self.snapshot, [.85, 1.05], self.angles, geometry_units=self.units,
                material_base_dir=self.directory, execution_options=dict(self.profile, factorization='dense'))
        local.assert_not_called()
        self.assert_grid(r, [.85, 1.05])
