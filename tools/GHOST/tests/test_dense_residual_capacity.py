"""Classify space failures on Dense residual files and preserve the input matrix."""
import errno
from io import BytesIO
import pickle
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np

from ghost_backend.execution import dense_memory, options
from ghost_backend.linalg import residual_spool as spool
from ghost_backend.linalg.dense import DenseFactor


class TestResidualCapacity(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = folder.name
        self.matrix = np.array([[3, 1j], [2, 4]], dtype=np.complex128, order='F')

    def test_exact_space_and_serializable_one_byte_shortage(self):
        needed = self.matrix.nbytes
        disk = SimpleNamespace(free=64 * 1024**2 + needed)
        with patch.object(spool.shutil, 'disk_usage', return_value=disk):
            store = spool.ResidualSpool(self.matrix, self.directory, lambda: None)
            try:
                np.testing.assert_array_equal(store @ np.ones(2), self.matrix @ np.ones(2))
            finally:
                store.close()
            disk.free -= 1
            with self.assertRaises(spool.DenseScratchCapacityError) as caught, \
                    patch.object(spool.tempfile, 'TemporaryFile', side_effect=AssertionError('opened')):
                spool.ResidualSpool(self.matrix, self.directory, lambda: None)
            recovered = pickle.loads(pickle.dumps(caught.exception))
            self.assertIs(type(recovered), spool.DenseScratchCapacityError)
            self.assertEqual((recovered.errno, recovered.filename), (errno.ENOSPC, self.directory))
            self.assertIn('63 bytes', str(recovered))
            disk.free = 0
            self.assertEqual(spool.available_spool_bytes(self.directory), 0)

    def test_creation_write_and_flush_failures(self):
        capacity_codes = [errno.ENOSPC] + ([errno.EDQUOT] if hasattr(errno, 'EDQUOT') else [])
        for code in capacity_codes + [errno.EACCES, errno.EIO]:
            for stage in ('open', 'write', 'flush'):
                with self.subTest(code=code, stage=stage):
                    scratch = Mock(wraps=BytesIO())
                    open_file = Mock(return_value=scratch)
                    source = OSError(code, 'filesystem error')
                    operation = open_file if stage == 'open' else getattr(scratch, stage)
                    operation.side_effect = source
                    if stage == 'flush':
                        # Closing a partially flushed file may also fail.
                        scratch.close.side_effect = OSError(errno.ENOSPC, 'failed again')
                    with patch.object(spool.tempfile, 'TemporaryFile', open_file), \
                            self.assertRaises(OSError) as caught:
                        spool.ResidualSpool(self.matrix, self.directory, lambda: None)
                    if code in capacity_codes:
                        self.assertIsInstance(caught.exception, spool.DenseScratchCapacityError)
                        self.assertEqual(caught.exception.errno, code)
                    else:
                        self.assertIs(caught.exception, source)
                    if stage != 'open':
                        scratch.close.assert_called_once()

    def test_explicit_spool_reports_disk_even_without_ram_discount(self):
        n, gib = 20, 1024**3
        with patch.object(dense_memory, 'scratch_available', return_value=(False, 'unknown backing')):
            for storage, eligible, submission, expect_spool in (
                    ('disk', True, False, True), ('auto', True, False, False),
                    ('disk', False, False, False), ('disk', True, True, False)):
                with self.subTest(storage=storage, eligible=eligible, submission=submission), \
                        options.execution_scope({'dense_residual_storage':storage}):
                    plan = dense_memory.forecast(n, 10, 10, gib, 2*gib, 0, eligible, submission=submission)
                    self.assertEqual(plan['temporary_disk_bytes'], 16*n*n if expect_spool else 0)
                    self.assertEqual(plan['residual_storage'], 'memory')
                    self.assertEqual(plan['phase_bytes']['solve'], 2*gib + 128*1024**2)

    def test_automatic_can_recover_from_an_unwritable_spool(self):
        original = self.matrix.copy()
        settings = {'factorization':'dense', 'dense_residual_storage':'auto',
                    'temporary_directory':self.directory}
        with options.execution_scope(settings), patch.object(spool, 'selected', return_value=True), \
                patch.object(spool.tempfile, 'TemporaryFile', side_effect=PermissionError(errno.EACCES, 'denied')), \
                patch.object(spool, 'copy_fits', return_value=True) as checked:
            factor = DenseFactor(self.matrix, owned_matrix=True)
            np.testing.assert_allclose(factor.solve(original @ np.ones(2)), np.ones(2), atol=1e-14)
            checked.assert_called_once()
        np.testing.assert_array_equal(self.matrix, original)

    def test_external_checkpoint_no_space_is_not_a_residual_failure(self):
        source = OSError(errno.ENOSPC, 'recovery volume full')
        scratch = Mock(wraps=BytesIO())
        # DenseFactor checkpoints once on entry, then again inside ResidualSpool.
        checkpoint = Mock(side_effect=[None, source])
        with options.execution_scope({'factorization':'dense', 'dense_residual_storage':'auto'}), \
                patch.object(spool, 'selected', return_value=True), \
                patch.object(spool.tempfile, 'TemporaryFile', return_value=scratch), \
                patch.object(spool, 'copy_for_lu', side_effect=AssertionError('copy attempted')), \
                self.assertRaises(OSError) as caught:
            DenseFactor(self.matrix, owned_matrix=True, checkpoint=checkpoint)
        self.assertIs(caught.exception, source)
        scratch.close.assert_called_once()

    def test_explicit_disk_and_automatic_ram_fallback(self):
        original = self.matrix.copy()
        with patch.object(spool, 'available_spool_bytes', return_value=0), \
                options.execution_scope({'factorization':'dense', 'dense_residual_storage':'disk'}), \
                patch.object(spool, 'copy_for_lu', side_effect=AssertionError('copy attempted')), \
                self.assertRaises(spool.DenseScratchCapacityError):
            DenseFactor(self.matrix, owned_matrix=True)
        np.testing.assert_array_equal(self.matrix, original)
        with patch.object(spool, 'selected', return_value=True), \
                patch.object(spool, 'available_spool_bytes', return_value=0), \
                options.execution_scope({'factorization':'dense', 'dense_residual_storage':'auto'}):
            with patch.object(spool, 'copy_fits', return_value=False), \
                    self.assertRaisesRegex(MemoryError, 'In-memory LU fallback') as caught:
                DenseFactor(self.matrix, owned_matrix=True)
            self.assertIsInstance(caught.exception.__cause__, spool.DenseScratchCapacityError)
            np.testing.assert_array_equal(self.matrix, original)
            with patch.object(spool, 'copy_fits', return_value=True) as checked:
                factor = DenseFactor(self.matrix, owned_matrix=True)
                rhs = self.matrix @ np.ones(2)
                np.testing.assert_allclose(factor.solve(rhs), np.ones(2), atol=1e-14)
                checked.assert_called_once()
        np.testing.assert_array_equal(self.matrix, original)


if __name__ == '__main__':
    unittest.main()
