"""Automatic retries one rejected hierarchical correction under fresh tile admission."""
import os
import unittest
from unittest.mock import patch

from ghost_backend.compressed import runtime
from ghost_backend.compressed.hmatrix import HMatrixRejected, SheetCorrectionRejected
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
from ghost_backend.execution.options import automatic_options, execution_scope, sheet_tile_retry
from ghost_backend.execution.errors import OperatorIntegrityError
from ghost_backend.execution.options import integrity_tile_retry
from ghost_backend.execution.selection import batch_selection_scope
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from scripts.benchmark_twod_asymmetric import geometry


def solve(mode='automatic', threads=1, *, selected='compressed', retry_order=()):
    snapshot, directory, frequency, units = geometry('sheet40')
    for segment in snapshot['segments']:
        segment['properties'][1] = '24' if segment['seg_type'] == '1' else '12'
    settings = dict(automatic_options(), mesh_strategy='global', factorization=mode,
                    assembly_threads=threads, blas_threads=1, angle_batch_size=2, rhs_compression='off')
    # Use the scheduled order independently of host RAM.
    plan = dict(requested='adaptive', selected=selected, retry_order=list(retry_order))
    with execution_scope(settings, limit_blas=True), batch_selection_scope(plan):
        return solve_monostatic_rcs_2d(snapshot, [frequency], [10., 40., 70., 100.],
                                        geometry_units=units, material_base_dir=directory)


class SheetRetry(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, GHOST_2D_FMM='0', GHOST_HMATRIX_MIN_UNKNOWNS='1',
                         GHOST_HMATRIX_SHEET_PAIR='separate')
        env.start()
        self.addCleanup(env.stop)

    def test_damaged_operator_discards_buffered_angles_and_replays_once(self):
        with patch.dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS='0'):
            reference = solve('compressed')
        original = HMatrixFactor.verify_release
        calls = []

        def damage_second(factor):
            calls.append(factor.event['rhs_batches'])
            if len(calls) == 2:
                factor.a.near[0].u[0, 0] += .001
            original(factor)

        for pairing in ('separate', 'disk'):
            calls.clear()
            with self.subTest(pairing=pairing), patch.dict(os.environ, GHOST_HMATRIX_SHEET_PAIR=pairing), \
                    patch.object(HMatrixFactor, 'verify_release', damage_second), \
                    patch.object(runtime, 'admit_tile_fallback', wraps=runtime.admit_tile_fallback) as admit, \
                    self.assertWarnsRegex(RuntimeWarning, 'damaged operator'):
                result = solve(threads='auto')
            self.assertEqual(calls, [2, 2])
            self.assertEqual(admit.call_count, 2)
            self.assertEqual(result['samples'], reference['samples'])
            selection = result['metadata']['backend_selection']
            self.assertEqual([v['error'] for v in selection['failed_attempts']], ['OperatorIntegrityError'])
            self.assertEqual(selection['integrity_tile_retry']['assembly_threads'], 1)
            self.assertIsNone(integrity_tile_retry.get())

    def test_integrity_failure_prefers_admitted_dense_or_stops(self):
        with patch.object(HMatrixFactor, 'verify_release', side_effect=OperatorIntegrityError('damage')), \
                patch.object(runtime, 'admit_tile_fallback') as admit:
            with self.assertRaises(OperatorIntegrityError):
                solve('compressed')
            with self.assertWarnsRegex(RuntimeWarning, 'damaged operator'):
                result = solve(retry_order=('dense',))
            self.assertEqual(result['metadata']['backend_selection']['selected'], 'dense')
            admit.assert_not_called()
            with self.assertWarnsRegex(RuntimeWarning, 'damaged operator'), \
                    self.assertRaisesRegex(MemoryError, 'denied'):
                admit.side_effect = MemoryError('denied')
                solve()
            self.assertEqual(admit.call_count, 1)
            self.assertIsNone(integrity_tile_retry.get())

    def test_tile_damage_during_replay_preserves_first_error_and_stops(self):
        from ghost_backend.compressed.factor import CompressedFactor
        original = CompressedFactor.verify_release
        calls = []

        def change_tile(factor):
            calls.append(factor.a.n)
            factor.a.tiles[0, 0][0][0, 0] += .01
            original(factor)

        with patch.object(HMatrixFactor, 'verify_release', side_effect=OperatorIntegrityError('first damage')), \
             patch.object(CompressedFactor, 'verify_release', change_tile), \
             self.assertWarnsRegex(RuntimeWarning, 'damaged operator'), \
             self.assertRaisesRegex(OperatorIntegrityError, 'tile .*before solution release') as stopped:
            solve()
        self.assertEqual(len(calls), 1)
        self.assertIsInstance(stopped.exception.__cause__, OperatorIntegrityError)
        self.assertEqual(str(stopped.exception.__cause__), 'first damage')
        self.assertIsNone(stopped.exception.__cause__.__traceback__)
        self.assertIsNone(integrity_tile_retry.get())

    def test_replay_after_accepted_angles(self):
        with patch.dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS='0'):
            reference = solve('compressed')
        failure = SheetCorrectionRejected('injected correction rejection')
        original = HMatrixFactor._sheet_refine
        calls = []

        def reject_second(factor, x, b, residual):
            calls.append(len(b))
            if len(calls) == 2:
                raise failure
            return original(factor, x, b, residual)

        with patch.object(HMatrixFactor, '_sheet_refine', reject_second), \
                patch.object(runtime, 'admit_tile_fallback', wraps=runtime.admit_tile_fallback) as admit, \
                self.assertWarnsRegex(RuntimeWarning, 'tiled compression'):
            result = solve(threads='auto')
        self.assertEqual(len(calls), 2)
        self.assertEqual(admit.call_count, 2)
        self.assertEqual(result['samples'], reference['samples'])
        metadata = result['metadata']
        self.assertTrue(metadata['quality_gate']['passed'])
        self.assertEqual(metadata['linear_backend'], 'cpu_compressed')
        failures = metadata['backend_selection']['failed_attempts']
        self.assertEqual([v['error'] for v in failures], ['SheetCorrectionRejected'])
        self.assertEqual(metadata['backend_selection']['sheet_tile_retry']['assembly_threads'], 1)
        self.assertIsNone(sheet_tile_retry.get())

    def test_admitted_dense_precedes_tile_replay(self):
        reference = solve('dense')
        with patch.object(HMatrixFactor, '_sheet_refine', side_effect=SheetCorrectionRejected('bad fit')), \
                patch.object(runtime, 'admit_tile_fallback') as admit:
            result = solve(threads='auto', retry_order=('dense',))
        admit.assert_not_called()
        actual = result['samples']
        expected = reference['samples']
        self.assertEqual(len(actual), len(expected))
        for a, b in zip(actual, expected):
            self.assertEqual(a['polarization'], b['polarization'])
            self.assertEqual(a['theta_inc_deg'], b['theta_inc_deg'])
            for component in ('rcs_amp_real', 'rcs_amp_imag'):
                self.assertAlmostEqual(a[component], b[component], delta=1e-12 * max(1., abs(b[component])))
        self.assertTrue(result['metadata']['quality_gate']['passed'])
        selection = result['metadata']['backend_selection']
        self.assertEqual(selection['selected'], 'dense')
        self.assertEqual([v['error'] for v in selection['failed_attempts']], ['SheetCorrectionRejected'])
        self.assertNotIn('sheet_tile_retry', selection)
        self.assertIsNone(sheet_tile_retry.get())

    def test_denied_dense_allows_one_tile_replay_in_either_order(self):
        from contextlib import contextmanager
        from ghost_backend.execution import policy
        original = policy.layer_lu_attempt
        dense_attempts = []

        @contextmanager
        def deny_dense(selection, mode):
            if mode == 'dense':
                dense_attempts.append(mode)
                raise MemoryError('dense no longer fits')
            with original(selection, mode):
                yield

        for first, second in [('compressed', 'dense'), ('dense', 'compressed')]:
            dense_attempts.clear()
            with self.subTest(first=first), patch.object(policy, 'layer_lu_attempt', deny_dense), \
                    patch.object(HMatrixFactor, '_sheet_refine', side_effect=SheetCorrectionRejected('bad fit')), \
                    self.assertWarnsRegex(RuntimeWarning, 'tiled compression'):
                result = solve(selected=first, retry_order=(second,))
            self.assertEqual(dense_attempts, ['dense'])
            selection = result['metadata']['backend_selection']
            self.assertEqual([v['backend'] for v in selection['failed_attempts']], [first, second])
            self.assertEqual(selection['sheet_tile_retry']['assembly_threads'], 1)
            self.assertTrue(result['metadata']['quality_gate']['passed'])
            self.assertIsNone(sheet_tile_retry.get())

    def test_no_replay_for_other_errors_or_explicit_compression(self):
        for mode, error in [('compressed', SheetCorrectionRejected), ('automatic', HMatrixRejected),
                            ('automatic', InterruptedError)]:
            with self.subTest(mode=mode, error=error), \
                    patch.object(HMatrixFactor, '_sheet_refine', side_effect=error('injected')), \
                    patch.object(runtime, 'admit_tile_fallback') as admit:
                with self.assertRaises(error):
                    solve(mode)
                admit.assert_not_called()
                self.assertIsNone(sheet_tile_retry.get())

    def test_tiled_rejection_cannot_loop(self):
        from ghost_backend.compressed.factor import CompressedFactor
        from ghost_backend.linalg.hierarchical import HierarchicalRejected
        with patch.object(HMatrixFactor, '_sheet_refine', side_effect=SheetCorrectionRejected('bad fit')), \
                patch.object(CompressedFactor, '_sheet_refine', side_effect=HierarchicalRejected('tiles rejected')) as tiled, \
                self.assertWarnsRegex(RuntimeWarning, 'tiled compression'):
            with self.assertRaisesRegex(HierarchicalRejected, 'tiles rejected'):
                solve()
        tiled.assert_called_once()
        self.assertIsNone(sheet_tile_retry.get())

    def test_refused_admission_never_allocates_tiles(self):
        with patch.object(HMatrixFactor, '_sheet_refine', side_effect=SheetCorrectionRejected('injected')), \
                patch.object(runtime, 'admit_tile_fallback', side_effect=MemoryError('denied')) as admit, \
                patch('ghost_backend.compressed.operator.StreamedOperator.__init__') as allocate:
            with self.assertRaisesRegex(MemoryError, 'denied'):
                solve()
        admit.assert_called_once()
        allocate.assert_not_called()
        self.assertIsNone(sheet_tile_retry.get())
