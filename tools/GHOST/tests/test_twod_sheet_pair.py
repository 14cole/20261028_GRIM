"""Mixed-sheet joint assembly, scratch ownership and storage admission."""
import gc
import os
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.compressed import hmatrix, memory, runtime
from ghost_backend.compressed.sheet_spool import BLOCK_READ_LIMIT, SheetSpool
from ghost_backend.execution.options import validate_options
from scripts import benchmark_twod_asymmetric as benchmark


class SheetSpoolChecks(unittest.TestCase):
    def setUp(self):
        self.spool = SheetSpool()
        self.addCleanup(self.spool.close)
        a = np.arange(72, dtype=np.complex128).reshape(8, 9)
        self.row = SimpleNamespace(u=a.copy(), v=None)
        self.far = SimpleNamespace(u=a[:, :2].copy(), v=a[:2, :].copy())
        size = a.nbytes*2 + self.far.u.nbytes + self.far.v.nbytes
        self.operator = SimpleNamespace(near=[self.row], far=[self.far], dense_far=[],
                                        sample_values=a.copy(), evidence={}, bytes=size+512,
                                        checkpoint=lambda: None)
        self.original = a
        self.spool.store_near(self.row)

    def test_restore_reuses_rows_and_preserves_every_byte(self):
        a = self.original
        with ThreadPoolExecutor(max_workers=3) as pool:
            samples = list(pool.map(lambda j: self.row.u[:, j], range(9)))
        np.testing.assert_array_equal(np.column_stack(samples), a)
        self.spool.store_far(self.far)
        np.testing.assert_array_equal(self.far.u[:], a[:, :2])
        self.spool.finish(self.operator)
        self.assertEqual(self.operator.evidence['streamed_far_bytes'], (8*2+2*9)*a.itemsize)
        self.assertEqual(self.spool.resident_bytes, 512)
        self.assertEqual(runtime.payload_bytes(self.operator), 512)
        self.assertEqual(self.operator.evidence['streamed_near_bytes'], a.nbytes)
        with patch('ghost_backend.execution.memory_budget.admit_reload') as admit:
            restored = self.spool.load()
            admit.assert_called_once_with(self.operator.bytes - 512)
        self.assertIs(restored.near[0], self.row)
        self.assertTrue(self.spool.file.closed)
        self.assertEqual(runtime.payload_bytes(restored), restored.bytes)
        for x, y in ((self.row.u, a), (self.far.u, a[:, :2]), (self.far.v, a[:2, :]),
                     (restored.sample_values, a)):
            self.assertEqual(x.tobytes(), y.tobytes())

    def test_bad_payload_is_rejected(self):
        self.spool.finish(self.operator)
        self.spool.file.seek(0)
        self.spool.file.write(b'bad')
        with self.assertRaisesRegex(OSError, 'checksum'):
            self.spool.load()
        self.assertTrue(self.spool.file.closed)

    def test_truncated_data_rejected_during_validation(self):
        self.spool.file.truncate(1)
        with self.assertRaisesRegex(OSError, 'Truncated'):
            self.row.u[:, :]

    def test_reload_needs_fresh_admission(self):
        self.spool.finish(self.operator)
        with patch.object(runtime, 'hmatrix_storage_budget', return_value=self.operator.bytes-1):
            with self.assertRaises(MemoryError):
                self.spool.load()
        self.assertTrue(self.spool.file.closed)

    def test_canceled_load_and_discarded_session_close_scratch(self):
        self.spool.finish(self.operator)
        def cancel():
            raise InterruptedError()
        self.operator.checkpoint = cancel
        with self.assertRaises(InterruptedError):
            self.spool.load()
        self.assertTrue(self.spool.file.closed)
        pending = SheetSpool()
        handle = pending.file
        del pending
        gc.collect()
        self.assertTrue(handle.closed)

    def test_large_near_blocks_defer_storage(self):
        row = SimpleNamespace(u=np.empty((1, BLOCK_READ_LIMIT//16+1), complex))
        self.spool.store_near(row)
        self.assertIsInstance(row.u, np.ndarray)


class PairedAssemblyChecks(unittest.TestCase):
    def test_forecast_charges_scratch_and_temporary_reads(self):
        xy = np.column_stack((np.arange(256), np.zeros(256)))
        model = hmatrix.forecast_storage(xy, None, 1.)
        def price(mode, paired=True):
            resources = dict(formulation='sheet_dielectric', hmatrix_pairing=paired)
            with patch.dict(os.environ, GHOST_HMATRIX_SHEET_PAIR=mode):
                return memory.hmatrix_forecast(256, 256, 12, 12, 2, resources, model, storage_limit=2**30)
        disk, ram = price('disk'), price('memory')
        self.assertEqual(disk['temporary_disk_bytes'], disk['operator_bytes'])
        self.assertEqual(price('disk', False)['temporary_disk_bytes'], 0)
        self.assertEqual(ram['temporary_disk_bytes'], 0)
        for name in ('nonstorage_phase_bytes', 'phase_bytes'):
            self.assertEqual(disk[name]['assembly']-ram[name]['assembly'], 2*BLOCK_READ_LIMIT)
            self.assertEqual(disk[name]['factorization'], ram[name]['factorization'])
        with patch.dict(os.environ, GHOST_HMATRIX_SHEET_PAIR='typo'):
            with self.assertRaisesRegex(ValueError, 'GHOST_HMATRIX_SHEET_PAIR'):
                validate_options({})

    def test_separate_admission_avoids_file_creation(self):
        ledger = SimpleNamespace(plan={'paired_assembly': False})
        with patch('ghost_backend.execution.memory_budget.current', return_value=ledger), \
             patch('tempfile.TemporaryFile', side_effect=AssertionError('unexpected scratch')):
            self.assertIsNone(SheetSpool.try_open())

    def test_paired_disk_and_memory_and_unavailable_scratch(self):
        path = 'ghost_backend/geometry/geometries/material_examples/type1_dielectric_bridge.geo'
        def run(mode, method='compressed'):
            with patch.dict(os.environ, GHOST_HMATRIX_SHEET_PAIR=mode, GHOST_HMATRIX_MIN_UNKNOWNS='1'), \
                 patch.dict(benchmark.CASES, bridge_test=(path, 1., 'meters')), \
                 patch.object(benchmark, 'ANGLES', [7., 42., 123.]):
                return benchmark.run('bridge_test', method, threads=2)
        baseline, plain = run('separate')
        # This exercises the same joint rejection as sheet40 P3, without
        # adding two large matrices to every test run.
        with patch.object(hmatrix, 'build_pair', side_effect=hmatrix.HMatrixRejected('joint fit')), \
             self.assertWarnsRegex(RuntimeWarning, 'Retrying TE and TM independently'):
            retried, fields = run('memory')
        self.assertEqual([v['shared_query_targets'] for v in retried['sampling']], [1, 1])
        np.testing.assert_array_equal(fields, plain)
        _, reference = run('separate', 'dense')
        memory_report, ram = run('memory')
        with patch('ghost_backend.execution.dense_memory.scratch_available', return_value=(True, None)):
            disk_report, disk = run('disk')
        for result, expected in ((baseline, 1), (memory_report, 2), (disk_report, 2)):
            self.assertEqual([s['shared_query_targets'] for s in result['sampling']], [expected]*2)
        np.testing.assert_array_equal(disk, ram)
        self.assertLess(max(benchmark.compare(disk, reference).values()), 1.e-10)
        with patch('ghost_backend.execution.dense_memory.scratch_available', return_value=(False, 'test')), \
             self.assertWarnsRegex(RuntimeWarning, 'TM scratch is unavailable'):
            _, fallback = run('disk')
        np.testing.assert_array_equal(fallback, plain)

    def test_scratch_failure_retries_and_cancellation_propagates(self):
        path = 'ghost_backend/geometry/geometries/material_examples/type1_dielectric_bridge.geo'
        def solve():
            with patch.dict(os.environ, GHOST_HMATRIX_SHEET_PAIR='disk', GHOST_HMATRIX_MIN_UNKNOWNS='1'), \
                 patch.dict(benchmark.CASES, bridge_test=(path, 1., 'meters')), \
                 patch('ghost_backend.execution.dense_memory.scratch_available', return_value=(True, None)), \
                 patch.object(benchmark, 'ANGLES', [7., 42.]):
                return benchmark.run('bridge_test', 'compressed')
        from ghost_backend.compressed import sheet_spool
        original = SheetSpool.finish
        def corrupt(spool, operator):
            original(spool, operator)
            spool.file.truncate(0)
        for target, method, failure, expected in (
            (sheet_spool._StoredBlock, '__init__', OSError(28, 'out of space'), [1, 1]),
            (SheetSpool, 'finish', corrupt, [2, 1]),
            (SheetSpool, 'load', MemoryError('reload denied'), [2, 1]),
        ):
            with self.subTest(method=method), patch.object(target, method, autospec=True, side_effect=failure), \
                 self.assertWarnsRegex(RuntimeWarning, 'Rebuilding'):
                report, fields = solve()
            self.assertTrue(np.isfinite(fields).all())
            self.assertEqual([v['shared_query_targets'] for v in report['sampling']], expected)
        with patch.object(sheet_spool._StoredBlock, '__init__', side_effect=InterruptedError()), \
             self.assertRaises(InterruptedError):
            solve()
