"""Shared Dense residual scratch in the public fresh frequency sweep."""
from collections import Counter
from concurrent.futures import Future, wait
from concurrent.futures.process import BrokenProcessPool
from contextlib import ExitStack
import errno
import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import numpy as np

from ghost_backend.execution import frequency_sweep, options, selection
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.linalg import residual_spool
from ghost_backend.runs.quality import solver_report_text
from ghost_backend.twod import solver


MIB = 1024**2


class TestFrequencyScratchAdmission(unittest.TestCase):
    def run_sweep(self, sizes, available, *, compressed=(), worker_failure=None,
                  storage_action=None, disk_probe=None):
        self.saved = {}
        self.published = []
        self.attempts = []
        self.groups = []
        self.payloads = {}
        # Exercise the real planner, worker entry point, retry and publication.
        # Futures finish synchronously. The set handed to wait() records which
        # frequencies the parent allowed to occupy the same dispatch interval.
        frequencies = list(sizes)
        recovery = Mock(directory='test-run')
        recovery.arguments.side_effect = lambda arguments: arguments
        recovery.result.side_effect = lambda: {'metadata': {}}
        def save(frequency, field):
            self.assertNotIn(frequency, self.saved)
            self.saved[frequency] = field['value']
        recovery.save.side_effect = save
        in_worker = False

        def forecast(arguments, settings, certified):
            frequency, = arguments['frequencies_ghz']
            size = sizes[frequency]
            # Only one of these two mesh stages is live at a time.
            meshes = [dict(backend_memory_plans={'dense': {'temporary_disk_bytes': n}})
                      for n in (size // 2, size)]
            candidates = {'dense': dict(peak_gb=0.25, cost=20)}
            if frequency in compressed:
                candidates['compressed'] = dict(peak_gb=0.25, cost=10)
                return dict(requested='adaptive', selected='compressed', retry_order=['dense'], meshes=meshes, candidates=candidates)
            return dict(requested='adaptive', selected='dense', retry_order=[], meshes=meshes, candidates=candidates)

        def solve_monostatic_rcs_2d(**arguments):
            frequency, = arguments['frequencies_ghz']
            self.attempts.append((frequency, 'worker' if in_worker else 'parent'))
            if worker_failure and in_worker and frequency == frequencies[0]:
                raise worker_failure
            if storage_action:
                storage_action(frequency, in_worker, directory)
            return {'metadata': {}, 'value': frequency}

        def submit(compute, payload):
            nonlocal in_worker
            future = Future()
            self.payloads[future] = payload
            in_worker = True
            try:
                future.set_result(compute(payload))
            except Exception as error:
                future.set_exception(error)
            finally:
                in_worker = False
            return future

        def observe_wait(running, **kwargs):
            self.groups.append(tuple(self.payloads[future]['frequency'] for future in running))
            return wait(running, **kwargs)

        def published(frequency, result):
            self.assertIn(frequency, self.saved)
            self.published.append(frequency)

        with ExitStack() as stack:
            directory = stack.enter_context(TemporaryDirectory())
            stack.enter_context(patch.object(solver, 'solve_monostatic_rcs_2d', solve_monostatic_rcs_2d))
            stack.enter_context(patch.object(solver, '_solve_memory_limit_gb', return_value=8.))
            stack.enter_context(patch.object(selection, 'select_backend', side_effect=forecast))
            stack.enter_context(patch.object(options, '_usable_logical_cpus', return_value=2))
            stack.enter_context(patch.object(options, '_quota_cpu_budget', side_effect=lambda n: n))
            stack.enter_context(patch.object(options, 'physical_core_count', return_value=2))
            def available_bytes(path):
                self.assertTrue(os.path.samefile(path, directory))
                return disk_probe(path) if disk_probe is not None else available

            stack.enter_context(patch.object(residual_spool, 'available_spool_bytes', side_effect=available_bytes))
            stack.enter_context(patch('ghost_backend.execution.recovery.RecoveryRun.open', return_value=recovery))
            stack.enter_context(patch.object(frequency_sweep, 'wait', side_effect=observe_wait))
            pool = stack.enter_context(patch.object(frequency_sweep, 'ProcessPoolExecutor')).return_value
            pool._processes = {}
            pool._executor_manager_thread = None
            pool.submit.side_effect = submit
            result = run_fresh(solve_monostatic_rcs_2d, dict(frequencies_ghz=frequencies, elevations_deg=[0.]),
                               dict(options.automatic_options(), temporary_directory=directory), 'double', True,
                               frequency_workers=2, recovery=recovery, on_frequency_complete=published)
        self.assertCountEqual(self.published, frequencies)
        self.assertEqual(self.saved, {f: f for f in frequencies})
        execution = result['metadata']['frequency_execution']
        saved = {'frequency_execution': execution} if execution.get('memory_deferrals') else {}
        recovery.status.assert_called_once_with('completed', **saved)
        for group in self.groups:
            self.assertLessEqual(sum(sizes[f] for f in group if f not in compressed), available)
        return execution

    def test_both_spools_fit_exactly(self):
        execution = self.run_sweep({1.: 120*MIB, 2.: 120*MIB}, 240*MIB)
        self.assertEqual(execution['units_deferred_for_memory'], 0)
        self.assertEqual(execution['memory_deferrals'], [])
        legacy = dict(execution)
        legacy.pop('units_deferred_for_memory')
        legacy.pop('memory_deferrals')
        self.assertEqual(solver_report_text({'frequency_execution': execution}),
                         solver_report_text({'frequency_execution': legacy}))
        self.assertTrue(any(len(group) == 2 for group in self.groups))
        self.assertCountEqual(self.attempts, [(1., 'worker'), (2., 'worker')])

    def test_one_byte_short_keeps_both_results(self):
        execution = self.run_sweep({1.: 120*MIB, 2.: 120*MIB}, 240*MIB - 1)
        self.assertEqual(execution['mode'], 'sequential')
        self.assertNotIn('memory_deferrals', execution)
        self.assertEqual(Counter(frequency for frequency, _ in self.attempts), {1.: 1, 2.: 1})

    def test_zero_disk_job_can_overlap_either_spool(self):
        self.run_sweep({1.: 120*MIB, 2.: 120*MIB, 3.: 0}, 120*MIB)
        self.assertTrue(any(3. in group and len(group) == 2 for group in self.groups))
        self.assertEqual(len(self.attempts), 3)

    def test_unselected_dense_retry_uses_no_spool_until_needed(self):
        self.run_sweep({1.: 120*MIB, 2.: 120*MIB}, 120*MIB, compressed={2.})
        self.assertTrue(any(len(group) == 2 for group in self.groups))
        self.assertCountEqual(self.attempts, [(1., 'worker'), (2., 'worker')])

    def test_typed_no_space_error_retries_only_failed_frequency(self):
        failure = residual_spool.DenseScratchCapacityError(errno.ENOSPC, 'full residual volume')
        self.run_sweep({1.: 120*MIB, 2.: 120*MIB}, 240*MIB, worker_failure=failure)
        self.assertCountEqual(self.attempts, [(1., 'worker'), (1., 'parent'), (2., 'worker')])

    def test_worker_memory_errors_keep_request_order_and_original_messages(self):
        class TileMemoryError(MemoryError):
            pass
        failures = {3.: TileMemoryError('tile (17, 3) needs 320 bytes'),
                    1.: MemoryError(''),
                    2.: residual_spool.DenseScratchCapacityError(errno.ENOSPC, 'full residual volume')}
        rejected = [dict(polynomial_degree=3, frequency_ghz=1., coarsening=4.,
                         error_type='MemoryError', reason='Dense disk workspace no longer fits')]
        failures[1.].dense_mesh_rejections = rejected
        def fail(frequency, in_worker, _directory):
            if in_worker and frequency in failures:
                raise failures[frequency]
        execution = self.run_sweep({3.: 0, 1.: 0, 2.: 0, 4.: 0}, 0, storage_action=fail)
        self.assertEqual(execution['units_deferred_for_memory'], 2)
        self.assertEqual(execution['memory_deferrals'], [
            dict(frequency_ghz=3., error='TileMemoryError', message='tile (17, 3) needs 320 bytes'),
            dict(frequency_ghz=1., error='MemoryError', message='', dense_mesh_rejections=rejected)])
        self.assertEqual(execution['units_deferred_for_scratch'], 1)
        self.assertEqual(execution['units_lost_to_worker_failure'], 0)
        self.assertCountEqual((f for f, where in self.attempts if where == 'parent'), failures)
        report = solver_report_text({'frequency_execution': execution})
        self.assertIn('Frequencies deferred to the parent after worker memory errors (2)\n'
                      '  3.0 GHz  TileMemoryError — tile (17, 3) needs 320 bytes\n'
                      '  1.0 GHz  MemoryError\n', report + '\n')
        self.assertEqual(report.count('Dense disk workspace no longer fits'), 1)
        # The terminal worker message can already contain the same rejection.
        execution['memory_deferrals'][1]['message'] = rejected[0]['reason']
        self.assertEqual(solver_report_text({'frequency_execution': execution}).count(rejected[0]['reason']), 1)

    def test_unconfirmed_worker_loss_is_not_a_memory_deferral(self):
        execution = self.run_sweep({1.: 0, 2.: 0}, 0, worker_failure=BrokenProcessPool('worker exited'))
        self.assertEqual(execution['units_lost_to_worker_failure'], 1)
        self.assertEqual(execution['units_deferred_for_memory'], 0)
        self.assertEqual(execution['memory_deferrals'], [])

    def test_growing_worker_spool_succeeds_after_sibling_closes(self):
        reserved = 256  # Four complex128 unknowns per side, per frequency.
        volume = 2 * reserved
        held = []

        def disk_probe(directory):
            return volume - sum(os.fstat(spool.file.fileno()).st_size for spool in held)

        with ExitStack() as cleanup:
            def write_spool(frequency, in_worker, directory):
                # Keep the first worker's real file live across the second
                # worker's attempt. Only free-space observations are simulated.
                n = 4 if frequency == 1. else 5
                matrix = np.eye(n, dtype=np.complex128)
                try:
                    spool = residual_spool.ResidualSpool(matrix, directory, lambda: None)
                    cleanup.callback(spool.close)
                    np.testing.assert_array_equal(spool @ np.ones(n), np.ones(n))
                    if frequency == 1. and in_worker:
                        held.append(spool)
                finally:
                    if frequency == 2. and held:
                        held.pop().close()

            self.run_sweep({1.: reserved, 2.: reserved}, volume, storage_action=write_spool,
                           disk_probe=disk_probe)
        self.assertCountEqual(self.attempts, [(1., 'worker'), (2., 'worker'), (2., 'parent')])

    def test_persistent_scratch_shortage_reaches_caller_after_one_parent_retry(self):
        error = residual_spool.DenseScratchCapacityError(errno.ENOSPC, 'full residual volume')

        def still_full(frequency, in_worker, directory):
            if frequency == 2.:
                raise error

        with self.assertRaises(residual_spool.DenseScratchCapacityError) as caught:
            self.run_sweep({1.: 120*MIB, 2.: 120*MIB}, 240*MIB, storage_action=still_full)
        self.assertIs(caught.exception, error)
        self.assertCountEqual(self.attempts, [(1., 'worker'), (2., 'worker'), (2., 'parent')])
        self.assertEqual(self.saved, {1.: 1.})
        self.assertEqual(self.published, [1.])

    def test_unrelated_filesystem_errors_propagate_without_retry(self):
        for code in (errno.ENOSPC, errno.EIO, errno.EACCES):
            with self.subTest(code=code):
                error = OSError(code, 'unrelated file failure')
                with self.assertRaises(OSError) as caught:
                    self.run_sweep({1.: 120*MIB, 2.: 120*MIB}, 240*MIB, worker_failure=error)
                self.assertIs(caught.exception, error)
                self.assertNotIn(1., self.published)
                self.assertNotIn((1., 'parent'), self.attempts)


if __name__ == '__main__':
    unittest.main()
