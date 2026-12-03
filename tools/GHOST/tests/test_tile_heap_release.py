import ctypes
import gc
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ghost_backend.compressed import memory as tile_memory, runtime, worker_pool
from ghost_backend.execution import cpu, memory, options
from ghost_backend.twod import solver


class TestTileHeapRelease(unittest.TestCase):
    def test_optional_allocator_is_resolved_once_and_only_collected_when_supported(self):
        self.addCleanup(memory._malloc_trim.cache_clear)
        for platform, library, expected_loads in (
                ('win32', None, 0), ('darwin', None, 0), ('linux', SimpleNamespace(), 1),
                ('linux', SimpleNamespace(malloc_trim=Mock(return_value=0)), 1)):
            with self.subTest(platform=platform, library=library):
                memory._malloc_trim.cache_clear()
                with patch.object(sys, 'platform', platform), patch.object(ctypes, 'CDLL', return_value=library) as load, \
                        patch.object(gc, 'collect') as collect:
                    memory.release_free_heap()
                    memory.release_free_heap()
                self.assertEqual(load.call_count, expected_loads)
                if getattr(library, 'malloc_trim', None) is not None:
                    self.assertEqual(collect.call_count, 2)
                    self.assertEqual(library.malloc_trim.call_count, 2)
                    library.malloc_trim.assert_called_with(0)
                else:
                    collect.assert_not_called()

    def test_fallback_prices_observed_residency_and_preserves_the_cap(self):
        mib = tile_memory.MIB
        state = cpu.CPUState()
        state.n_rhs = 1
        source = SimpleNamespace(n=8192, kind='thin', mesh=SimpleNamespace(nodes=range(4096)))
        sample = dict(method='sampled', operator_bytes=1024*mib, operator_allowance_bytes=1024*mib,
                      groups=64, sampled=True, samples=4)
        with options.execution_scope(dict(factorization='compressed', compressed_storage_mib=0,
                                          assembly_threads=1, rhs_compression='off')), \
                cpu._STATE.override(state), patch.object(solver, '_solve_memory_limit_gb', return_value=2.), \
                patch.object(tile_memory, 'sample_operator', return_value=sample), \
                patch.object(worker_pool, 'retained_bytes', return_value=64*mib):
            plans = []
            for observed in (1200*mib, 200*mib):
                rss = [1800*mib]
                def release():
                    rss[0] = observed
                with patch.object(memory, 'release_free_heap', side_effect=release) as trim, \
                        patch.object(solver, '_process_rss_bytes', side_effect=lambda: rss[0]):
                    self.assertIsNone(runtime.admit_tile_fallback(source, None, None))
                    trim.assert_not_called()
                    plan, = runtime.admit_tile_fallback(source, None, 'tile fallback')['forecasts']
                    trim.assert_called_once_with()
                self.assertGreaterEqual(plan['process_geometry_bytes'], observed+64*mib)
                self.assertEqual(plan['retained_worker_allowance_bytes'], 64*mib)
                self.assertLessEqual(plan['peak_bytes'], 2*1024*mib)
                plans.append(plan)
            occupied, freed = plans
            self.assertEqual(occupied['process_geometry_bytes'], (1200+64)*mib)
            self.assertEqual(freed['live_residency_adjustment_bytes'], 0)
            self.assertLess(occupied['storage_limit_bytes'], sample['operator_bytes'])
            self.assertGreater(freed['storage_limit_bytes'], sample['operator_bytes'])
            # A release request does not bypass the sampler's hard admission.
            with patch.object(memory, 'release_free_heap', return_value=True), \
                    patch.object(solver, '_process_rss_bytes', return_value=2*1024*mib):
                with self.assertRaisesRegex(MemoryError, 'sampling does not fit'):
                    runtime.admit_tile_fallback(source, None, 'tile fallback')


if __name__ == '__main__':
    unittest.main()
