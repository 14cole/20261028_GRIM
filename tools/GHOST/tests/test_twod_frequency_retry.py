"""Failure boundaries for direct Automatic monostatic requests."""
import pickle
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

    def test_fatal_errors_never_publish_partial_data(self):
        for error in (MemoryError(), InterruptedError(), OperatorIntegrityError(),
                      KeyboardInterrupt(), ValueError(), OSError()):
            def fail(*_):
                raise error
            with self.assertRaises(type(error)) as caught:
                solve_frequencies(fail, {'frequencies_ghz': [1., 2.]}, self.profile)
            self.assertIs(caught.exception, error)

    def test_failed_integrity_replay(self):
        def fail(*_):
            raise BackendNumericalError('failed replay') from OperatorIntegrityError('corrupt')
        with self.assertRaises(BackendNumericalError) as cm:
            solve_frequencies(fail, {'frequencies_ghz': [1., 2.]}, self.profile)
        self.assertIsInstance(cm.exception.__cause__, OperatorIntegrityError)

    def test_abort_and_progress_error(self):
        event = threading.Event()
        def cancel(*_):
            event.set()
            raise np.linalg.LinAlgError('aborted')
        with self.assertRaises(InterruptedError):
            solve_frequencies(cancel, dict(frequencies_ghz=[1., 2.], abort_event=event), self.profile)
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
