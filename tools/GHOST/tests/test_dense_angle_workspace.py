"""Dense RHS workspace across assembly, disk-backed LU and the angle loop."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from ghost_backend.execution import dense_memory, memory_budget, options
from ghost_backend.linalg.dense import DenseFactor
from ghost_backend.linalg.residual_spool import ResidualSpool
from ghost_backend.twod import solver
from ghost_backend.twod.fields import solve_fields


def disk_plan(n, width, assembly_peak, full_width_peak):
    # Supply phase costs before the process baseline and disk substitution.
    matrix = 16*n*n
    rows = min(n, max(ResidualSpool.min_block_rows, ResidualSpool.block_bytes // (16*n)))
    overhead = 128*dense_memory.MIB
    with patch.object(solver, '_solve_memory_limit_gb', return_value=1.), \
            patch.object(dense_memory, 'scratch_available', return_value=(True, None)):
        return dense_memory.forecast(n, width, width, assembly_peak-overhead,
            full_width_peak-overhead + matrix - 32*n*rows, 0, eligible=True)


class TestDenseAngleWorkspace(unittest.TestCase):
    def test_forecast_assembly_floor_and_column_boundaries(self):
        n, requested = 1936, 181
        assembly = 825*dense_memory.MIB  # above 80% of the 1 GiB lease
        column = dense_memory.RHS_BYTES_PER_DOF*n
        with options.execution_scope(options.automatic_options()):
            for excess, expected in ((-1, 181), (0, 181), (1, 180), (column, 180),
                                     (column+1, 179), (180*column+1, 1)):
                with self.subTest(excess=excess):
                    plan = disk_plan(n, requested, assembly, assembly+excess)
                    self.assertEqual(plan['residual_storage'], 'disk')
                    self.assertEqual(plan['angle_batch_size'], expected)
                    self.assertEqual(plan['peak_bytes'], max(assembly, assembly+excess-180*column))
                    self.assertEqual(plan['temporary_disk_bytes'], 16*n*n)
                    self.assertFalse(plan['allow_optional_partner'])
            # Assembly fits below the target: retain the existing conservative
            # solve-dominated narrowing.
            plan = disk_plan(n, requested, 780*dense_memory.MIB, 830*dense_memory.MIB)
            self.assertEqual(plan['angle_batch_size'], 64)

    def test_actual_rhs_batches_follow_live_budget(self):
        n, width = 20, 23
        assembly = 825*dense_memory.MIB
        settings = {'factorization':'dense', 'rhs_compression':'off', 'dense_residual_storage':'disk'}
        original = np.diag(np.arange(1, n+1, dtype=complex)) + 0.02j
        angles = np.arange(width)
        reference = np.exp(0.1j * np.arange(1, n+1)[:, None] * angles)
        mesh = SimpleNamespace(nodes=range(n))
        with options.execution_scope(settings), memory_budget.scope(wanted_gib=1.):
            for granted in (width, 5, 1):
                with self.subTest(granted=granted):
                    matrix = np.array(original, order='F', copy=True)
                    plan = disk_plan(n, width, assembly, 800*dense_memory.MIB)
                    memory_budget.record_plan(plan)
                    # Exactly enough for the allowed block; resident bytes
                    # and streaming buffers consume the other part of the lease.
                    live_bytes = matrix.nbytes + 64*dense_memory.MIB + 2*matrix.nbytes + 192*n*granted
                    batches = []
                    def rhs(batch):
                        batches.append(len(batch))
                        return original @ reference[:, batch.astype(int)]
                    with patch.object(solver, '_process_rss_bytes', return_value=matrix.nbytes), \
                            patch.object(solver, '_solve_memory_limit_gb', return_value=live_bytes/dense_memory.GIB):
                        _, _, residual, density = solve_fields(mesh, matrix, 1., angles, rhs, None, 'test',
                            coordinates=np.zeros((n, 2)), return_density=True, project=False)
                    self.assertEqual(batches, [min(granted, width-i) for i in range(0, width, granted)])
                    self.assertEqual(plan['angle_batch_size'], granted)
                    self.assertEqual(plan['phase_bytes']['solve'], 800*dense_memory.MIB-(width-granted)*192*n)
                    self.assertEqual(plan['peak_bytes'], assembly)
                    self.assertLess(residual, 1e-12)
                    np.testing.assert_allclose(density, reference, rtol=1e-12, atol=1e-12)

    def test_unplanned_spool_keeps_its_existing_rhs_width(self):
        # A fallback LU may be called with a batch of RHS columns already
        # allocated. Such a plan cannot fund the fallback by shrinking it.
        n, width = 20, 23
        matrix = np.eye(n, dtype=complex)
        five_columns = matrix.nbytes + 64*dense_memory.MIB + 2*matrix.nbytes + 192*n*5
        with options.execution_scope({'dense_residual_storage':'memory'}), memory_budget.scope(wanted_gib=1.):
            plan = disk_plan(n, width, 825*dense_memory.MIB, 800*dense_memory.MIB)
            self.assertEqual(plan['residual_storage'], 'memory')
            memory_budget.record_plan(plan)
            with patch.object(solver, '_process_rss_bytes', return_value=matrix.nbytes), \
                    patch.object(solver, '_solve_memory_limit_gb', return_value=five_columns/dense_memory.GIB), \
                    self.assertRaisesRegex(MemoryError, 'disk residual workspace'):
                dense_memory.admit_spool(matrix)
            self.assertEqual(plan['angle_batch_size'], width)

    def test_single_column_shortfall_precedes_spool_and_factor(self):
        n, width = 20, 23
        matrix = np.array(np.diag(np.arange(1, n+1, dtype=complex)) + 0.02j, order='F')
        original = matrix.copy()
        live_bytes = matrix.nbytes + 64*dense_memory.MIB + 2*matrix.nbytes + 192*n - 1
        with options.execution_scope({'factorization':'dense', 'dense_residual_storage':'disk'}), \
                memory_budget.scope(wanted_gib=1.):
            plan = disk_plan(n, width, 825*dense_memory.MIB, 800*dense_memory.MIB)
            memory_budget.record_plan(plan)
            with patch.object(solver, '_process_rss_bytes', return_value=matrix.nbytes), \
                    patch.object(solver, '_solve_memory_limit_gb', return_value=live_bytes/dense_memory.GIB), \
                    patch.object(ResidualSpool, '__init__', side_effect=AssertionError('spool started')), \
                    self.assertRaisesRegex(MemoryError, 'disk residual workspace'):
                DenseFactor(matrix, owned_matrix=True)
            self.assertEqual(plan['angle_batch_size'], width)
            np.testing.assert_array_equal(matrix, original)


if __name__ == '__main__':
    unittest.main()
