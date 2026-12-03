"""The paired polarization spool releases free pages once, before live admission."""
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.compressed.polarization_cache import SpooledOperator
from ghost_backend.compressed import runtime
from ghost_backend.execution import memory, memory_budget
from ghost_backend.twod import solver


class TestSpooledPartnerReload(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.ids = np.arange(8)
        rng = np.random.default_rng(123)
        self.matrix = rng.normal(size=(8, 8)) + 1j*rng.normal(size=(8, 8))
        def values(rows, cols):
            block = self.matrix[np.ix_(rows, cols)]
            return block, np.zeros(block.shape)
        oracle = SimpleNamespace(n=8, get_with_error=values, calls=0, entries=0, dropped_routes=0)
        self.partner = SpooledOperator(oracle, self.ids[:, None], tile=4, directory=directory.name)
        self.addCleanup(self.partner.close)

    def test_release_precedes_live_admission_and_preserves_every_tile_check(self):
        partner = self.partner
        payload = partner.spool_bytes
        calls = []
        rss = [1020 * 1024**2]
        def reclaim():
            calls.append('release')
            rss[0] = 1000 * 1024**2
        admit = memory_budget.admit_reload
        def record(remaining):
            calls.append(remaining)
            admit(remaining)
        with patch.object(memory, 'release_free_heap', side_effect=reclaim), \
                patch.object(memory_budget, 'admit_reload', side_effect=record), \
                patch.object(solver, '_process_rss_bytes', side_effect=lambda: rss[0]), \
                patch.object(solver, '_solve_memory_limit_gb', return_value=1.):
            partner.load()
            # A second use must neither reclaim again nor re-read the file.
            partner.load()
        self.assertEqual(calls, ['release', payload, payload, 3*payload//4, payload//2, payload//4])
        self.assertFalse(partner.path.exists())
        self.assertEqual(partner.loaded_bytes, payload)
        np.testing.assert_array_equal(partner.get(self.ids, self.ids), self.matrix)

    def test_storage_cap_and_closed_file_refuse_before_release(self):
        partner = self.partner
        with patch.object(memory, 'release_free_heap') as release, \
                patch.object(memory_budget, 'admit_reload') as admit, \
                patch.object(runtime, 'storage_budget', return_value=partner.bytes-1):
            with self.assertRaisesRegex(MemoryError, 'retained-storage cap'):
                partner.load()
            with self.assertRaisesRegex(ValueError, 'spool is closed'):
                partner.load()
            release.assert_not_called()
            admit.assert_not_called()

    def test_live_pressure_after_one_tile_refuses_and_discards_partial_payload(self):
        partner = self.partner
        # First check and first tile fit. Before the second tile, only 4 MiB
        # remain of the reservation, below the existing 16 MiB reload workspace.
        with patch.object(memory, 'release_free_heap') as release, \
                patch.object(solver, '_process_rss_bytes', side_effect=[0, 0, 1020*1024**2]), \
                patch.object(solver, '_solve_memory_limit_gb', return_value=1.):
            with self.assertRaisesRegex(MemoryError, 'remaining RAM reservation'):
                partner.load()
            release.assert_called_once_with()
        self.assertFalse(partner.loaded)
        self.assertEqual(partner.loaded_bytes, 0)
        self.assertEqual(partner.tiles, {})
        self.assertFalse(partner.path.exists())


if __name__ == '__main__':
    unittest.main()
