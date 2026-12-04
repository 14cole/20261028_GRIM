"""Live admission of new regional Dense matrices for recovery and planned disk LU."""
from contextlib import ExitStack
from contextvars import Context
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.execution import dense_memory, memory, memory_budget, options, selection
from ghost_backend.twod import solver
from ghost_backend.twod.assembly import scatter
from ghost_backend.twod.formulations import regions


MIB = 2**20
N = 2048  # One complex128 system requires 64 MiB.


class MatrixSize:
    def __init__(self, n):
        self.n = n
        self.nbytes = 16*n*n

    def __len__(self):
        return self.n


class DenseRetryMatrixAdmission(unittest.TestCase):
    def setUp(self):
        # The real ledger enrolls under the same per-frequency cap the fresh
        # runner would supply after saving room for prior fields and their merge.
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.rss = 400*MIB
        self.stack.enter_context(patch.object(memory_budget, 'process_memory', side_effect=lambda: (self.rss, None)))
        self.stack.enter_context(patch.object(solver, '_detect_available_gb', return_value=8.))
        self.stack.enter_context(patch.object(memory, 'windows_available_commit_bytes', return_value=None))
        self.stack.enter_context(patch.object(memory, 'windows_system_commit', return_value=None))
        self.stack.enter_context(options.execution_scope(dict(options.EFFICIENT_DEFAULTS, factorization='dense')))
        self.stack.enter_context(options.memory_allocation_scope(224/1024., serial_result_allowance=True))
        self.ledger = self.stack.enter_context(memory_budget.scope())
        self.ledger.stable()
        memory_budget.record_plan(dict(process_baseline_bytes=128*MIB, process_geometry_bytes=128*MIB))
        self.stack.enter_context(selection.request_selection_scope({'selection_context': selection.DENSE_RETRY_CONTEXT}))

    def test_credit_only_the_priced_baseline_and_remeasure_after_release(self):
        # The existing 400 MiB is already present at frequency entry. Its
        # budgeted share is 128 MiB. Another 80 MiB accumulated before Dense.
        self.rss += 80*MIB
        with patch.object(memory, 'release_free_heap', side_effect=lambda: setattr(self, 'rss', 400*MIB)) as trim:
            dense_memory.admit_regional_matrices(N)
        trim.assert_called_once_with()
        checks = self.ledger.events
        self.assertEqual([e['admitted'] for e in checks], [False, True])
        self.assertEqual([e['limit_gib']*1024 for e in checks], [16., 96.])
        self.assertEqual(checks[-1]['additional_allocation_gib']*1024, 64.)

    def test_genuinely_unaffordable_matrix_is_refused_before_allocating(self):
        self.rss += 80*MIB
        with patch.object(memory, 'release_free_heap') as trim, patch.object(scatter.np, 'zeros') as allocate, \
                self.assertRaisesRegex(MemoryError, 'New regional Dense recovery matrix allocation'):
            scatter._prepare_system(None, None, 'TE', layout={'n_dof': N, 'ifaces': []})
        trim.assert_called_once_with()
        allocate.assert_not_called()
        self.assertEqual([e['admitted'] for e in self.ledger.events], [False, False])

    def test_actual_new_array_is_charged_but_reused_destination_is_not(self):
        layout = {'n_dof': 12, 'ifaces': []}
        with patch.object(regions, '_sparse_mass', return_value=None), \
                patch('ghost_backend.twod.formulations.combined_regions.fused_outputs', return_value={}):
            arr, _, _ = scatter._prepare_system(None, None, 'TE', layout=layout)
            arr.fill(1)
            self.rss += 200*MIB
            reused, _, _ = scatter._prepare_system(None, None, 'TM', destination=arr, layout=layout)
        self.assertIs(reused, arr)
        self.assertTrue(arr.flags.f_contiguous)
        np.testing.assert_array_equal(arr, 0)
        self.assertEqual(len(self.ledger.events), 1)
        self.assertEqual(self.ledger.events[0]['additional_allocation_gib']*1024**3, arr.nbytes)

    def test_overlapping_requests_cannot_claim_process_growth(self):
        # A second, independently enrolled request overlaps in this interpreter.
        # The ledger can still charge registered arrays and live host headroom.
        other = Context()
        def enter_other():
            resources = ExitStack()
            resources.enter_context(options.execution_scope(dict(options.EFFICIENT_DEFAULTS, ram_budget_gib=1.)))
            peer = resources.enter_context(memory_budget.scope(wanted_gib=1.))
            peer.stable()
            return resources
        resources = other.run(enter_other)
        try:
            self.assertTrue(self.ledger.shared_process)
            self.rss += 192*MIB
            dense_memory.admit_regional_matrices(N)
            with patch.object(memory, 'release_free_heap'), self.assertRaises(MemoryError):
                dense_memory.admit_regional_matrices(N, count=2)
        finally:
            other.run(resources.close)
        self.assertEqual(self.ledger.events[0]['limit_gib']*1024, 96.)

    def test_explicit_dense_and_legacy_reload_keep_their_accounting(self):
        self.rss += 80*MIB
        for existing in (None, {'selected': 'dense'}, {'selected': 'dense', 'failed_attempts': ['compressed']}):
            with self.subTest(existing=existing), selection.request_selection_scope(existing):
                dense_memory.admit_regional_matrices(N)
        self.assertEqual(self.ledger.events, [])
        self.ledger.require_reload(64*MIB)
        self.assertEqual(self.ledger.events[0]['context'], 'Compressed spool reload')
        self.assertEqual(self.ledger.events[0]['reserved_usage_after_reload_gib']*1024, 192.)



class OrdinaryDiskAdmission(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.grant = 445*MIB
        self.rss = 280*MIB
        self.stack.enter_context(patch.object(memory_budget, 'process_memory', side_effect=lambda: (self.rss, None)))
        self.stack.enter_context(patch.object(solver, '_process_rss_bytes', side_effect=lambda: self.rss))
        self.stack.enter_context(patch.object(solver, '_detect_available_gb', return_value=8.))
        self.stack.enter_context(patch.object(memory, 'windows_available_commit_bytes', return_value=None))
        self.stack.enter_context(patch.object(memory, 'windows_system_commit', return_value=None))
        self.stack.enter_context(options.memory_allocation_scope(self.grant/1024**3, serial_result_allowance=True))
        self.ledger = self.stack.enter_context(memory_budget.scope())
        self.ledger.stable()
        self.plan = dict(model=dense_memory.MODEL, system_dofs=N, residual_storage='disk',
            residual_spool_workspace_bytes=8*MIB, angle_batch_size=180,
            process_baseline_bytes=128*MIB, process_geometry_bytes=128*MIB)
        memory_budget.record_plan(self.plan)

    def ordinary_automatic(self):
        # The public Automatic policy survives the backend switch inside a mesh.
        self.stack.enter_context(options.execution_scope(options.EFFICIENT_DEFAULTS))
        self.stack.enter_context(options.execution_scope({'factorization': 'dense'}))
        self.stack.enter_context(selection.request_selection_scope({'selected': 'compressed',
            'retry_order': ['dense']}))

    def test_whole_process_shortfall_refuses_before_first_matrix(self):
        self.ordinary_automatic()
        # RSS at entry already exceeded the forecast's 128 MiB baseline.
        # The matrix fits the incremental ledger but would immediately cross
        # the resident-process limit used by the imminent disk-backed LU.
        matrix_bytes = 16*N*N
        self.rss = self.grant-matrix_bytes+1
        with patch.object(scatter.np, 'zeros') as allocate, patch.object(memory, 'release_free_heap') as trim, \
                self.assertRaisesRegex(MemoryError, 'New regional Dense matrix allocation'):
            scatter._prepare_system(None, None, 'TE', layout={'n_dof': N, 'ifaces': []})
        trim.assert_called_once_with()
        allocate.assert_not_called()
        self.assertTrue(all(e['admitted'] for e in self.ledger.events))
        self.assertEqual(self.ledger.events[-1]['additional_allocation_gib']*1024**3, matrix_bytes)

    def test_exactly_funded_after_release_with_retained_workers(self):
        self.ordinary_automatic()
        matrix_bytes = 16*N*N
        retained = 8*MIB
        required = matrix_bytes + dense_memory.factor_workspace(N, width=1)
        self.rss = self.grant-required-retained+1
        with patch('ghost_backend.compressed.worker_pool.retained_bytes', return_value=retained), \
                patch.object(memory, 'release_free_heap', side_effect=lambda: setattr(self, 'rss', self.rss-1)) as trim:
            dense_memory.admit_regional_matrices(N)
            trim.assert_called_once_with()
            self.assertEqual(self.plan['angle_batch_size'], 180)
            # The exact same admission floor holds at the final spool gate.
            self.rss += matrix_bytes
            self.plan['phase_bytes'] = {'assembly': self.grant, 'factorization': self.grant, 'solve': self.grant}
            dense_memory.admit_spool(MatrixSize(N))
            self.assertEqual(self.plan['angle_batch_size'], 1)

    def test_transient_workspace_pressure_can_clear_during_assembly(self):
        self.ordinary_automatic()
        matrix = MatrixSize(N)
        required = matrix.nbytes + dense_memory.factor_workspace(N, width=1)
        self.rss = self.grant-required+8*MIB
        with patch.object(memory, 'release_free_heap') as trim:
            dense_memory.admit_regional_matrices(N)
        trim.assert_called_once_with()
        self.rss += matrix.nbytes
        with self.assertRaisesRegex(MemoryError, 'disk residual workspace'):
            dense_memory.admit_spool(matrix)
        self.rss -= 8*MIB
        self.plan['phase_bytes'] = dict(assembly=self.grant, factorization=self.grant, solve=self.grant)
        dense_memory.admit_spool(matrix)
        self.assertEqual(self.plan['angle_batch_size'], 1)

    def test_repriced_recovery_keeps_its_matrix_admission(self):
        self.ordinary_automatic()
        self.rss = self.grant
        with selection.request_selection_scope({'selection_context': selection.DENSE_RETRY_CONTEXT}), \
                patch.object(dense_memory, '_spool_headroom') as spool_check:
            dense_memory.admit_regional_matrices(N)
        spool_check.assert_not_called()
        self.assertEqual(self.ledger.events[-1]['context'], 'New regional Dense recovery matrix allocation')

    def test_overlapping_requests_use_owned_bytes_at_matrix_allocation(self):
        self.ordinary_automatic()
        # Enrol a second live request and grow the process outside this lease.
        other = Context()
        resources = ExitStack()
        def enrol_other():
            peer = resources.enter_context(memory_budget.scope(wanted_gib=1.))
            peer.stable()
        try:
            with patch.object(memory, 'release_free_heap') as trim:
                def sample(_floor):
                    if trim.called:
                        # The peer arrives during the final resident-process read.
                        other.run(enrol_other)
                        self.rss += self.grant
                    return -1
                with patch.object(dense_memory, '_spool_headroom', side_effect=sample):
                    dense_memory.admit_regional_matrices(N)
            trim.assert_called_once_with()
            self.assertTrue(self.ledger.shared_process)
            with patch.object(dense_memory, '_spool_headroom') as process_read:
                dense_memory.admit_regional_matrices(N)
            process_read.assert_not_called()
            self.assertEqual(self.ledger.events[-1]['additional_allocation_gib']*1024**3, 16*N*N)
        finally:
            other.run(resources.close)

    def test_reused_destination_and_unrelated_plans(self):
        self.rss = self.grant
        # A caller that explicitly chose Dense keeps its existing disk checks.
        with options.execution_scope({'factorization': 'dense'}):
            dense_memory.admit_regional_matrices(N)
        self.ordinary_automatic()
        n = 16
        self.plan['system_dofs'] = n
        with patch.object(regions, '_sparse_mass', return_value=None), \
                patch('ghost_backend.twod.formulations.combined_regions.fused_outputs', return_value={}):
            destination = np.empty((n, n), dtype=complex, order='F')
            result, _, _ = scatter._prepare_system(None, None, 'TM', destination=destination,
                                                    layout={'n_dof': n, 'ifaces': []})
        self.assertIs(result, destination)
        dense_memory.admit_regional_matrices(n+1)
        self.plan['residual_storage'] = 'memory'
        dense_memory.admit_regional_matrices(n)
        self.assertEqual(self.ledger.events, [])


if __name__ == '__main__':
    unittest.main()
