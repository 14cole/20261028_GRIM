"""Compressed phase forecasts must price the worker team that can actually run."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ghost_backend.compressed import tile_processes, worker_pool
from ghost_backend.execution import frequency_sweep, options, selection
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver
from ghost_backend.twod.preparation import preparation_scope


class TestCompressedWorkerReservation(unittest.TestCase):
    def test_geometry_and_parent_retry_share_only_geometry_cache(self):
        directory = Path(solver.__file__).resolve().parents[1] / 'geometry/geometries/material_examples'
        profile = options.validate_options(dict(factorization='compressed', assembly_threads=2))
        allowance = 2 * tile_processes.WORKER_BYTES
        for filename, expected in [('type4_pec_backed_coating.geo', allowance),
                                   ('type1_thin_dielectric.geo', 0)]:
            with self.subTest(fixture=filename):
                snapshot, base = load_geometry_snapshot(str(directory / filename), {})
                arguments = dict(geometry_snapshot=snapshot, material_base_dir=base, geometry_units='meters',
                                 frequencies_ghz=[1.], elevations_deg=[0., 90.], solver_method='experimental_cpu')
                # Lower only the startup crossover so tiny real meshes exercise both providers.
                with preparation_scope(), patch.object(tile_processes, 'MIN_TILES', 1), \
                        patch.dict(os.environ, {'GHOST_HMATRIX_MIN_UNKNOWNS': '0', 'GHOST_TILE_PROCESSES': '2'}), \
                        patch.object(solver, '_detect_available_gb', return_value=32.), \
                        patch.object(options, '_usable_logical_cpus', return_value=4), \
                        options.execution_scope(profile, assembly_threads=2, memory_budget_gib=8.):
                    parent = selection.select_backend(arguments, profile)
                    for mesh in parent['meshes']:
                        self.assertEqual(mesh['backend_memory_plans']['compressed']['retained_worker_allowance_bytes'],
                                         expected)
                    worker, = frequency_sweep._plan(arguments, profile, False, [1.], 2, 8., 4)
                    peak = parent['candidates']['compressed']['peak_gb']
                    self.assertAlmostEqual(worker['memory_gib'], (peak - expected / 1024**3) * 1.25)
                    retry = selection.select_backend(arguments, profile)
                    self.assertTrue(retry['forecast_reused'])
                    self.assertEqual(retry['candidates']['compressed']['peak_gb'], peak)

    def test_forecast_scope_is_thread_local_and_restores_on_exception(self):
        with patch.dict(os.environ, {'GHOST_TILE_PROCESSES': '3'}), \
                patch.object(worker_pool, 'retained_bytes', return_value=0):
            def price():
                return worker_pool.forecast_bytes(8192, 4, groups=16)
            self.assertEqual(price(), 3 * tile_processes.WORKER_BYTES)
            with self.assertRaises(InterruptedError), tile_processes.without_tile_processes():
                self.assertEqual(price(), 0)
                with ThreadPoolExecutor(max_workers=1) as executor:
                    self.assertEqual(executor.submit(price).result(), 3 * tile_processes.WORKER_BYTES)
                raise InterruptedError()
            self.assertEqual(price(), 3 * tile_processes.WORKER_BYTES)

    def test_live_allowance_and_unknown_geometry_remain_conservative(self):
        live = 707 * 1024**2
        with patch.dict(os.environ, {'GHOST_TILE_PROCESSES': '3'}), \
                patch.object(worker_pool, 'retained_bytes', return_value=live):
            self.assertEqual(worker_pool.forecast_bytes(8192, 4), 3 * tile_processes.WORKER_BYTES)
            self.assertEqual(worker_pool.forecast_bytes(8192, 4, process_capable=False), live)
            self.assertEqual(worker_pool.forecast_bytes(8192, 1), live)
            self.assertEqual(worker_pool.forecast_bytes(8192, 4, groups=15), live)
            with tile_processes.without_tile_processes():
                self.assertEqual(worker_pool.forecast_bytes(8192, 4), live)

    def test_fallback_uses_traversal_oracle_even_if_cached_resources_disagree(self):
        from ghost_backend.compressed import memory, runtime
        from ghost_backend.execution import cpu
        from ghost_backend.twod import operators
        sample = dict(method='sampled', operator_bytes=64, operator_allowance_bytes=64,
                      groups=16, sampled=True, samples=1)
        source = SimpleNamespace(n=32, mesh=SimpleNamespace(nodes=range(32)))
        for process_capable in (False, True):
            with self.subTest(process_capable=process_capable):
                # These paired sources use the capability of the traversal handed to prepare().
                oracle = SimpleNamespace(oracles=[source, source], process_tiles=process_capable)
                state = cpu.CPUState()
                state.n_rhs = 1
                state.current_resources = {'process_tiles': not process_capable}
                with patch.dict(os.environ, {'GHOST_TILE_PROCESSES': '2'}), \
                        patch.object(operators, 'get_assembly_threads', return_value=2), \
                        cpu._STATE.override(state), \
                        patch.object(memory, 'sample_operator', return_value=sample), \
                        patch.object(solver, '_solve_memory_limit_gb', return_value=8.), \
                        patch.object(solver, '_process_rss_bytes', return_value=0):
                    result = runtime.admit_tile_fallback(oracle, None, 'rank gate')
                    expected = 2 * tile_processes.WORKER_BYTES if process_capable else 0
                    for plan in result['forecasts']:
                        self.assertEqual(plan['retained_worker_allowance_bytes'], expected)

    def test_rejected_hmatrix_cannot_readmit_an_unfunded_tile_fallback(self):
        from ghost_backend.compressed import memory, runtime
        from ghost_backend.execution import cpu
        from ghost_backend.twod import operators
        mib = 1024**2
        sample = dict(method='sampled', operator_bytes=128*mib, operator_allowance_bytes=128*mib,
                      groups=16, sampled=True, samples=1)
        cheap = dict(coefficients=8192, inverse_rank=8, method='wavelength_rank_forecast',
                     operator_bytes=3*mib, inverse_bytes=4*mib, inverse_peak_bytes=7*mib,
                     assembly_workspace_bytes=8*mib)
        source = SimpleNamespace(n=2048, mesh=SimpleNamespace(nodes=range(2048)), process_tiles=True)
        state = cpu.CPUState()
        state.n_rhs = 1
        state.current_resources = {'hmatrix_pressure_candidate': cheap}
        with options.execution_scope({'factorization': 'compressed', 'rhs_compression': 'off'}), \
                patch.dict(os.environ, {'GHOST_TILE_PROCESSES': '2', 'GHOST_HMATRIX_MIN_UNKNOWNS': ''}), \
                cpu._STATE.override(state), patch.object(operators, 'get_assembly_threads', return_value=2), \
                patch.object(memory, 'sample_operator', return_value=sample), \
                patch.object(solver, '_solve_memory_limit_gb', return_value=.6), \
                patch.object(solver, '_process_rss_bytes', return_value=0):
            with self.assertRaisesRegex(MemoryError, 'Hierarchical-to-tile fallback'):
                runtime.admit_tile_fallback(source, None, 'rank gate')
        self.assertIs(state.current_resources['hmatrix_pressure_candidate'], cheap)
