"""Resource-bound frequency admission for fresh 2D sweeps."""
from concurrent.futures import Future, ProcessPoolExecutor
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from ghost_backend.execution import frequency_sweep as sweep


def child_thread_environment():
    return os.getenv('VECLIB_MAXIMUM_THREADS'), ('numpy' in sys.modules or 'scipy' in sys.modules)


class TestFrequencyPoolWidth(unittest.TestCase):
    def run_scheduler(self, budget, *, cpus=8, cost=10, workers='auto',
                      solver='solve_monostatic_rcs_2d', store=None, options=None):
        def plan(arguments, options, certified, missing, width, available, cores, **kwargs):
            return [dict(frequency=f, cpus=cores // width, memory_gib=1., cost=cost,
                         selection=None) for f in reversed(missing)]

        def submit(_compute, payload):
            done = Future()
            done.set_result(dict(frequency=payload['frequency'], profile=None,
                                 result=None, warning=None))
            return done

        planner = '_plan_bor' if solver in sweep._BOR_SOLVERS else '_plan'
        with patch.object(sweep, '_solver_name', return_value=solver), \
                patch.object(sweep, planner, side_effect=plan) as forecast, \
                patch.object(sweep, '_quota_cpu_budget', side_effect=lambda n: n), \
                patch('ghost_backend.execution.options.blas_core_budget', return_value=cpus), \
                patch.object(sweep, 'ProcessPoolExecutor') as pool:
            pool.return_value.submit.side_effect = submit
            results = sweep.compute_parallel(None, {'frequencies_ghz': list(range(1, 7))},
                                             None, store, options or {}, 'double', False, workers, budget,
                                             recovery_directory='test-run' if store is None else None)
            self.initargs = pool.call_args.kwargs['initargs'] if pool.called else None
            if results is not None:
                for call in pool.return_value.submit.call_args_list:
                    payload = call.args[1]
                    self.assertLessEqual(payload['cpus'] * results['details']['workers'], cpus)
                    if store is None:
                        self.assertEqual(payload['recovery_directory'], 'test-run')
        return results, [call.args[4] for call in forecast.call_args_list]

    def test_downshift_and_reprice(self):
        for budget, expected, priced in [(6., 4, [4]), (4.5, 3, [4, 3]),
                                        (3., 2, [4, 3, 2]), (2.99, 1, [4, 3, 2])]:
            with self.subTest(budget=budget):
                result, widths = self.run_scheduler(budget)
                self.assertEqual(widths, priced)
                if expected == 1:
                    self.assertIsNone(result)
                else:
                    self.assertEqual(result['completed'], list(range(1, 7)))
                    self.assertEqual(result['details']['maximum_active_workers'], expected)
                    self.assertLessEqual(result['details']['peak_reserved_gib'], budget)

    def test_cpu_and_work_limits(self):
        result, widths = self.run_scheduler(100., cpus=2)
        self.assertEqual(widths, [2])
        self.assertEqual(result['details']['workers'], 2)
        self.assertIsNone(self.run_scheduler(100., cpus=1)[0])
        self.assertIsNone(self.run_scheduler(100., cost=.1)[0])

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
                    self.run_scheduler(100., cpus=12, options={'blas_threads': configured})
                    self.assertEqual(self.initargs[2], expected)
            self.run_scheduler(100., workers=4)
            self.assertIsNone(self.initargs[2])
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

    @patch.object(sweep.sys, 'platform', 'linux')
    def test_linux_quota(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            proc = root / 'membership'
            proc.write_text('0::/job/step\n')
            leaf = root / 'job' / 'step'
            leaf.mkdir(parents=True)
            (root / 'job' / 'cpu.max').write_text('250000 100000')
            (leaf / 'cpu.max').write_text('max 100000')
            self.assertEqual(sweep._quota_cpu_budget(8, proc, root), 2)
            proc.write_text('0::/../../job/unused/../step\n')
            self.assertEqual(sweep._quota_cpu_budget(8, proc, root), 2)
            self.assertEqual(sweep._quota_cpu_budget(1, proc, root), 1)
            (leaf / 'cpu.max').write_text('50000 100000')
            self.assertEqual(sweep._quota_cpu_budget(8, proc, root), 1)
            proc.write_text('2:cpu,cpuacct:/job\n')
            legacy = root / 'cpu,cpuacct' / 'job'
            legacy.mkdir(parents=True)
            (legacy / 'cpu.cfs_quota_us').write_text('400000')
            (legacy / 'cpu.cfs_period_us').write_text('100000')
            self.assertEqual(sweep._quota_cpu_budget(8, proc, root), 4)
            (legacy / 'cpu.cfs_quota_us').write_text('-1')
            self.assertEqual(sweep._quota_cpu_budget(8, proc, root), 8)


if __name__ == '__main__':
    unittest.main()
