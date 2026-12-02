"""Resource-bound frequency admission for fresh 2D sweeps."""
from concurrent.futures import Future, ProcessPoolExecutor
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from ghost_backend.execution import frequency_sweep as sweep, options as execution_options


def child_thread_environment():
    return os.getenv('VECLIB_MAXIMUM_THREADS'), ('numpy' in sys.modules or 'scipy' in sys.modules)


class TestFrequencyPoolWidth(unittest.TestCase):
    def run_scheduler(self, budget, *, cpus=8, physical=None, count=6, cost=10, workers='auto',
                      solver='solve_monostatic_rcs_2d', store=None, options=None,
                      memory_per_frequency=1., abort=None):
        # Use the production planner and CPU scopes; only numerical forecasts
        # and the worker processes are substituted.
        def dense_forecast(*args):
            return dict(selected='dense', candidates={'dense': dict(peak_gb=memory_per_frequency/1.25, cost=cost)})

        def submit(_compute, payload):
            done = Future()
            done.set_result(dict(frequency=payload['frequency'], profile=None,
                                 result=None, warning=None))
            return done

        planner = '_plan_bor' if solver in sweep._BOR_SOLVERS else '_plan'
        profile = {} if solver in sweep._BOR_SOLVERS else execution_options.automatic_options()
        profile.update(options or {})
        arguments = {'frequencies_ghz': list(range(1, count+1)), 'elevations_deg': [0.],
                     'geometry_snapshot': {}, 'abort_event': abort}
        with patch.object(sweep, '_solver_name', return_value=solver), \
                patch.object(sweep, planner, wraps=getattr(sweep, planner)) as forecast, \
                patch('ghost_backend.execution.selection.select_backend', side_effect=dense_forecast), \
                patch('ghost_backend.bor.dispatch.estimate_bor_resources', return_value=dict(
                    estimated_peak_gb=.8, n_unknowns_estimate=1000, mode_cap_estimate=10)), \
                patch.object(execution_options, '_quota_cpu_budget', side_effect=lambda n: n), \
                patch.object(execution_options, '_usable_logical_cpus', return_value=cpus), \
                patch.object(execution_options, 'physical_core_count', return_value=physical or cpus), \
                patch.object(sweep, 'ProcessPoolExecutor') as pool:
            pool.return_value.submit.side_effect = submit
            results = sweep.compute_parallel(None, arguments,
                                             None, store, profile, 'double', False, workers, budget,
                                             recovery_directory='test-run' if store is None else None)
            self.initargs = pool.call_args.kwargs['initargs'] if pool.called else None
            if results is not None:
                self.grants = set()
                for call in pool.return_value.submit.call_args_list:
                    payload = call.args[1]
                    self.grants.add(payload['cpus'])
                    self.assertLessEqual(payload['cpus'] * results['details']['workers'], results['details']['cpu_budget'])
                    if store is None:
                        self.assertEqual(payload['recovery_directory'], 'test-run')
        return results, [call.args[4] for call in forecast.call_args_list]

    def test_downshift_and_reprice(self):
        for budget, expected in [(9., 6), (6., 4), (4.5, 3), (3., 2), (2.99, 1)]:
            with self.subTest(budget=budget):
                result, widths = self.run_scheduler(budget)
                if expected == 1:
                    self.assertIsNone(result)
                else:
                    self.assertIn(expected, widths)
                    self.assertEqual(result['completed'], list(range(1, 7)))
                    self.assertEqual(result['details']['maximum_active_workers'], expected)
                    self.assertLessEqual(result['details']['peak_reserved_gib'], budget)
                    self.assertEqual(self.grants, {max(1, 8 // expected)})

    def test_memory_bound_large_host_prices_few_widths(self):
        for memory_per_frequency, expected_workers in [(8., 3), (7.5, 4), (3.5, 8)]:
            with self.subTest(memory_per_frequency=memory_per_frequency):
                result, priced = self.run_scheduler(32., cpus=128, count=80,
                                                    memory_per_frequency=memory_per_frequency)
                self.assertLessEqual(len(priced), 10, priced)
                self.assertEqual(result['details']['maximum_active_workers'], expected_workers)
                self.assertLessEqual(result['details']['peak_reserved_gib'], 32.)

    def test_cancel_stops_repricing(self):
        aborted = Event()

        def cancel_during_forecast(*args):
            aborted.set()
            raise MemoryError('Width exceeds available RAM')

        with patch.object(sweep, '_plan', side_effect=cancel_during_forecast) as plan:
            with self.assertRaises(InterruptedError):
                self.run_scheduler(32., cpus=128, count=80, abort=aborted)
            plan.assert_called_once()

    def test_nonmonotone_forecast_preserves_small_viable_width(self):
        # A backend selection can change as its grant changes. Only one
        # width fits in this example, including among the small widths.
        original_plan = sweep._plan
        def price(*args, **kwargs):
            return original_plan(*args, **kwargs) if args[4] == 3 else []

        with patch.object(sweep, '_plan', side_effect=price):
            result, priced = self.run_scheduler(32., cpus=64, physical=8, count=80)
        self.assertIn(3, priced)
        self.assertEqual(result['details']['maximum_active_workers'], 3)

    def test_scratch_and_ram_must_fund_the_same_starting_group(self):
        def records(prices):
            return [dict(frequency=i, memory_gib=memory, temporary_disk_bytes=disk)
                    for i, (memory, disk) in enumerate(prices)]

        # The cheapest two RAM totals and the cheapest two disk totals fit
        # separately, but every actual pair exceeds at least one limit.
        unavailable = records([(6, 5), (6, 5), (2, 9), (2, 9)])
        self.assertIsNone(sweep._scratch_launch_order(unavailable, 2, 10, 10))

        # The highest-cost frequency can run alone. The other two can fill
        # the pool before that frequency runs.
        feasible = records([(8, 8), (6, 4), (4, 6)])
        launch = sweep._scratch_launch_order(feasible, 2, 10, 10)
        self.assertEqual({r['frequency'] for r in launch[:2]}, {1, 2})
        self.assertEqual(launch[2:], feasible[:1])

    def test_cpu_and_work_limits(self):
        result, widths = self.run_scheduler(100., cpus=2)
        self.assertEqual(widths, [2])
        self.assertEqual(result['details']['workers'], 2)
        self.assertIsNone(self.run_scheduler(100., cpus=1)[0])
        cheap, priced = self.run_scheduler(200., cpus=32, count=80, cost=.01)
        self.assertIsNone(cheap)
        self.assertEqual(priced, [32])

    def test_logical_slots_and_physical_thread_teams(self):
        for workers in ('auto', 12):
            with self.subTest(workers=workers):
                result, _ = self.run_scheduler(100., cpus=4, physical=2, workers=workers)
                self.assertEqual(result['details']['maximum_active_workers'], 4)
                self.assertEqual(self.grants, {1})
        result, _ = self.run_scheduler(100., cpus=12, physical=6, count=2)
        self.assertEqual(result['details']['workers'], 2)
        self.assertEqual(self.grants, {3})
        self.assertIsNone(self.run_scheduler(100., workers=1)[0])

    def test_desktop_allocation_is_consumed_once(self):
        with patch.object(execution_options, '_usable_logical_cpus', return_value=8), \
                patch.object(execution_options, '_quota_cpu_budget', side_effect=lambda n: n):
            for interactive, expected in [(True, 7), (False, 8)]:
                with self.subTest(interactive=interactive):
                    budget = execution_options.fresh_cpu_budget(interactive=interactive)
                    with execution_options.cpu_allocation_scope(budget):
                        result, _ = self.run_scheduler(100., cpus=8, physical=4, count=10)
                    self.assertEqual(result['details']['maximum_active_workers'], expected)
                    self.assertEqual(result['details']['cpu_budget'], expected)
                    self.assertEqual(self.grants, {1})

    def test_large_windows_pool_obeys_executor_limit(self):
        with patch.object(sweep, 'sys', SimpleNamespace(platform='win32')), \
                patch.object(execution_options, 'sys', SimpleNamespace(platform='win32')):
            for workers in ('auto', 80):
                with self.subTest(workers=workers):
                    result, _ = self.run_scheduler(200., cpus=128, physical=64, count=80, workers=workers)
                    self.assertEqual(result['details']['maximum_active_workers'], 61)

    def test_checkpoint_bor_and_explicit_workers(self):
        store = Mock()
        store.available.side_effect = lambda f: f == 1
        checkpoint, widths = self.run_scheduler(100., store=store)
        self.assertEqual(widths, [2])
        self.assertEqual(checkpoint['reused'], 1)
        self.assertEqual(checkpoint['completed'], list(range(1, 7)))
        self.assertEqual(self.run_scheduler(100., solver='solve_monostatic_rcs_bor')[1], [2])
        self.assertEqual(self.run_scheduler(100., workers=5)[1], [5])

    def test_accelerate_grant(self):
        with patch.object(sweep, 'sys', SimpleNamespace(platform='darwin')):
            for configured, expected in [('auto', 3), (1, 1), (8, 3)]:
                with self.subTest(configured=configured):
                    self.run_scheduler(100., cpus=12, count=4, options={'blas_threads': configured})
                    self.assertEqual(self.initargs[2], expected)
            self.run_scheduler(100., workers=4)
            self.assertEqual(self.initargs[2], 2)
            self.run_scheduler(100., solver='solve_monostatic_rcs_bor')
            self.assertIsNone(self.initargs[2])
        with patch.object(sweep, 'sys', SimpleNamespace(platform='linux')):
            self.run_scheduler(100.)
            self.assertIsNone(self.initargs[2])

    def test_spawned_accelerate_environment(self):
        from ghost_backend.compressed.tile_processes import _without_main_module
        key = 'VECLIB_MAXIMUM_THREADS'
        for inherited, expected in [(None, '2'), ('1', '1'), ('8', '2')]:
            with self.subTest(inherited=inherited), patch.dict(os.environ):
                if inherited is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = inherited
                with ProcessPoolExecutor(1, mp_context=sweep.mp.get_context('spawn'),
                                         initializer=sweep._initialize, initargs=(None, None, 2)) as pool:
                    with _without_main_module():
                        future = pool.submit(child_thread_environment)
                    self.assertEqual(future.result(timeout=30), (expected, False))
                    self.assertEqual(os.getenv(key), inherited)

    @patch.object(execution_options.sys, 'platform', 'linux')
    def test_linux_quota(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            proc = root / 'membership'
            proc.write_text('0::/job/step\n')
            leaf = root / 'job' / 'step'
            leaf.mkdir(parents=True)
            (root / 'job' / 'cpu.max').write_text('250000 100000')
            (leaf / 'cpu.max').write_text('max 100000')
            self.assertEqual(execution_options._quota_cpu_budget(8, proc, root), 2)
            proc.write_text('0::/../../job/unused/../step\n')
            self.assertEqual(execution_options._quota_cpu_budget(8, proc, root), 2)
            self.assertEqual(execution_options._quota_cpu_budget(1, proc, root), 1)
            (leaf / 'cpu.max').write_text('50000 100000')
            self.assertEqual(execution_options._quota_cpu_budget(8, proc, root), 1)
            proc.write_text('2:cpu,cpuacct:/job\n')
            legacy = root / 'cpu,cpuacct' / 'job'
            legacy.mkdir(parents=True)
            (legacy / 'cpu.cfs_quota_us').write_text('400000')
            (legacy / 'cpu.cfs_period_us').write_text('100000')
            self.assertEqual(execution_options._quota_cpu_budget(8, proc, root), 4)
            (legacy / 'cpu.cfs_quota_us').write_text('-1')
            self.assertEqual(execution_options._quota_cpu_budget(8, proc, root), 8)


if __name__ == '__main__':
    unittest.main()
