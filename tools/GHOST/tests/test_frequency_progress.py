"""Frequency progress must never hold a worker open or publish a result."""
from concurrent.futures import Future
from contextlib import ExitStack
import multiprocessing
import unittest
from unittest.mock import patch

from ghost_backend.execution import frequency_sweep as fs, options
from ghost_backend.twod import solver


class ProgressTests(unittest.TestCase):
    def test_bounded_latest_value(self):
        counters = multiprocessing.get_context('spawn').RawArray('H', 2)
        with patch.object(fs, '_PROGRESS', counters):
            self.assertIsNone(fs._worker_progress(None))
            report = fs._worker_progress(1)
            for i in range(10000):
                report(i, 10000, 'progress')
            self.assertEqual(list(counters), [0, 999])
            report(3, 8, 'new stage')
            self.assertEqual(counters[1], 375)
            report(-1, 0, 'empty')
            self.assertEqual(counters[1], 0)
            report(1, 1, 'done')
            self.assertEqual(counters[1], 999)

    def run_plan(self, callback, *, fail=None, on_complete=None):
        # Control exactly when the parent observes the completed futures. Two
        # concurrent frequencies and a third reusing the first released slot.
        frequencies = [2., 1., 3.]
        records = [dict(frequency=f, cpus=1, cost=10., memory_gib=.1) for f in frequencies]
        calls = []
        counters = None

        def submit(fn, payload):
            f = payload['frequency']
            slot = payload.get('progress_slot')
            if callback is None:
                self.assertIsNone(slot)
                self.assertIsNone(counters)
            else:
                self.assertEqual(len(counters), 2)
                self.assertEqual(counters[slot], 0)
                counters[slot] = 100 * int(f)
            calls.append(slot)
            future = Future()
            if f == 2. and fail:
                future.set_exception(fail)
            else:
                future.set_result(dict(frequency=f, result=None, profile=None))
            return future

        def wait_one(running, **kwargs):
            return {next(iter(running))}, set()

        with ExitStack() as stack:
            stack.enter_context(patch.object(options, 'fresh_cpu_budget', return_value=2))
            stack.enter_context(patch.object(fs, '_plan', return_value=records))
            stack.enter_context(patch.object(fs, 'wait', side_effect=wait_one))
            pool = stack.enter_context(patch.object(fs, 'ProcessPoolExecutor'))
            executor = pool.return_value
            executor.submit.side_effect = submit

            def start(**kw):
                nonlocal counters
                _, counters = kw['initargs']
                return executor

            pool.side_effect = start
            result = fs.compute_parallel(
                solver.solve_monostatic_rcs_2d,
                dict(frequencies_ghz=frequencies, progress_callback=callback),
                None, None, options.automatic_options(4.), 'double', False, 2, 4.,
                on_frequency_complete=on_complete)
            executor.shutdown.assert_called_once()
        if callback is not None:
            self.assertNotEqual(calls[0], calls[1])
            self.assertEqual(calls[0], calls[2])
        return result

    def test_no_listener(self):
        self.assertEqual(self.run_plan(None)['completed'], [2., 1., 3.])

    def test_slot_reuse_and_completion(self):
        progress, completed = [], []
        result = self.run_plan(lambda i, n, msg: progress.append((i, n)),
                               on_complete=lambda f, r: completed.append(f))
        self.assertEqual(progress, [(1100, 3000), (2300, 3000), (3000, 3000)])
        self.assertEqual(completed, result['completed'])
        self.assertEqual(result['pending'], [])

    def test_deferred_work_has_no_credit(self):
        progress = []
        result = self.run_plan(lambda i, n, msg: progress.append(i), fail=MemoryError('defer'))
        self.assertEqual(result['pending'], [2.])
        self.assertEqual(progress, [100, 1300, 2000])

    def test_progress_callback_error_is_preserved(self):
        def broken(i, n, msg):
            raise RuntimeError('progress failed')
        with patch.object(fs, '_close') as close:
            with self.assertRaisesRegex(RuntimeError, 'progress failed'):
                self.run_plan(broken)
            self.assertTrue(close.call_args[0][2])


# Use an importable helper so the spawned process needs no GUI main module.
def _burst(payload):
    report = fs._worker_progress(payload.get('progress_slot'))
    if report is None:
        if fs._PROGRESS is not None:
            raise AssertionError('unexpected channel')
    else:
        for i in range(50000):
            report(i, 50000, 'x' * 512)
        report(1, 1, 'done')
    return dict(frequency=payload['frequency'], result=None, profile=None)


class SpawnProgressTests(unittest.TestCase):
    def test_spawned_burst_without_polling_during_work(self):
        # Wait for worker results before the first read. A Queue feeder would
        # still have to flush its backlog on worker exit.
        ctx = multiprocessing.get_context('spawn')
        for listen in (True, False):
            ticks = ctx.RawArray('H', 2) if listen else None
            stop = ctx.Event()
            pool = fs.ProcessPoolExecutor(max_workers=2, mp_context=ctx,
                                          initializer=fs._initialize, initargs=(stop, ticks))
            failed = True
            try:
                work = [pool.submit(_burst, dict(frequency=i, progress_slot=i if listen else None))
                        for i in range(2)]
                self.assertEqual([f.result(timeout=30)['frequency'] for f in work], [0, 1])
                failed = False
            finally:
                fs._close(pool, stop, failed)
            if listen:
                self.assertEqual(list(ticks), [999, 999])
