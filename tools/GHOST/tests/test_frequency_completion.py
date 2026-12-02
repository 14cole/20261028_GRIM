"""Report a frequency only after a successful solve and recovery export."""
from concurrent.futures import Future
from threading import Event
import unittest
from unittest.mock import Mock, patch

from ghost_backend.execution import frequency_sweep, options
from ghost_backend.execution.fresh_sweep import run_fresh


class TestFrequencyCompletion(unittest.TestCase):
    @staticmethod
    def recovery():
        recovery = Mock(directory='example-run')
        recovery.arguments.side_effect = lambda arguments: arguments
        recovery.result.return_value = {}
        return recovery

    def test_single_frequency(self):
        result = {'metadata': {}}
        events = []
        solve = Mock(return_value=result)
        final = run_fresh(solve, {'frequencies_ghz': [2.]}, {}, 'double', False,
                          on_frequency_complete=lambda f, r: events.append((f, r)))
        self.assertEqual(events, [(2., result)])
        self.assertIs(final, result)

    def test_serial_headless_uses_full_allocation_and_honors_quota(self):
        for quota in (1, 4, 12):
            with self.subTest(quota=quota), \
                    patch.object(options, '_usable_logical_cpus', return_value=8), \
                    patch.object(options, '_quota_cpu_budget', side_effect=lambda n: min(n, quota)):
                grants = []
                def solve(**arguments):
                    grants.append(options.allocated_cpu_budget())
                    return {'metadata': {}}
                with options.cpu_allocation_scope(6):
                    run_fresh(solve, {'frequencies_ghz': [1.]}, {}, 'double', False,
                              frequency_workers=1)
                    self.assertEqual(grants, [min(6, quota)])
                    self.assertEqual(options.allocated_cpu_budget(), 6)

    def test_failed_save_and_cancel(self):
        for cancel in (False, True):
            with self.subTest(cancel=cancel):
                recovery, abort, completed, saved = self.recovery(), Event(), [], []

                def save(frequency, _result):
                    if frequency == 3.:
                        raise OSError('failed export')
                    saved.append(frequency)

                def observer(frequency, _result):
                    self.assertEqual(saved, [frequency])
                    completed.append(frequency)
                    if cancel:
                        abort.set()

                recovery.save.side_effect = save
                with self.assertRaises(InterruptedError if cancel else OSError):
                    run_fresh(Mock(return_value={}),
                              {'frequencies_ghz': [2., 3.], 'abort_event': abort},
                              {}, 'double', False, frequency_workers=1, recovery=recovery,
                              on_frequency_complete=observer)
                self.assertEqual(completed, [2.])
                self.assertEqual(recovery.status.call_args.args[0],
                                 'interrupted' if cancel else 'failed')

    def test_parallel_retry_emits_once_after_success(self):
        recovery = self.recovery()
        retried_result = {'metadata': {}}
        def solve_again(**kwargs):
            self.assertEqual(options.allocated_cpu_budget(), 3)
            return retried_result
        solve = Mock(side_effect=solve_again)
        events = []
        records = [dict(frequency=f, cpus=1, memory_gib=.1, cost=1, selection=None)
                   for f in (3., 2.)]

        def submit(_compute, payload):
            self.assertNotIn('on_frequency_complete', payload['arguments'])
            future = Future()
            if payload['frequency'] == 2.:
                future.set_exception(MemoryError('retry in parent'))
            else:
                future.set_result(dict(frequency=3., result=None, profile=None, warning=None))
            return future

        with patch.object(frequency_sweep, '_solver_name', return_value='solve_monostatic_rcs_2d'), \
                patch.object(frequency_sweep, '_plan', return_value=records), \
                patch.object(options, '_usable_logical_cpus', return_value=8), \
                patch.object(options, '_quota_cpu_budget', side_effect=lambda n: min(n, 4)), \
                patch('ghost_backend.twod.solver._solve_memory_limit_gb', return_value=4.), \
                patch.object(frequency_sweep, 'ProcessPoolExecutor') as pool:
            pool.return_value.submit.side_effect = submit
            with options.cpu_allocation_scope(3):
                run_fresh(solve, {'frequencies_ghz': [2., 3.]}, {}, 'double', False,
                          frequency_workers=2, recovery=recovery,
                          on_frequency_complete=lambda f, r: events.append((f, r)))
        self.assertEqual(events, [(3., None), (2., retried_result)])
        solve.assert_called_once()
        recovery.save.assert_called_once_with(2., retried_result)


if __name__ == '__main__':
    unittest.main()
