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


    def ordinary_disk_plan(self, n):
        # Public Automatic keeps its policy while the low-level solver runs as Dense.
        self.stack.enter_context(options.execution_scope(options.EFFICIENT_DEFAULTS))
        self.stack.enter_context(options.execution_scope({'factorization': 'dense'}))
        self.stack.enter_context(selection.request_selection_scope({'selected': 'compressed',
            'retry_order': ['dense']}))
        from ghost_backend.linalg.residual_spool import ResidualSpool
        rows = min(n, max(ResidualSpool.min_block_rows, ResidualSpool.block_bytes // (16*n)))
        plan = dict(self.ledger.plan, model=dense_memory.MODEL, system_dofs=n,
            residual_storage='disk', residual_spool_workspace_bytes=32*n*rows, angle_batch_size=180)
        memory_budget.record_plan(plan)
        return plan

    def test_ordinary_disk_refuses_before_first_matrix_if_one_rhs_cannot_fit(self):
        n = 1024
        self.ordinary_disk_plan(n)
        required = 16*n*n + dense_memory.factor_workspace(n, width=1)
        # Leave room for the whole matrix but one byte too little for the
        # matrix plus two spool buffers and one RHS block of width one.
        self.rss += 96*MIB - required + 1
        with patch.object(scatter.np, 'zeros') as allocate, patch.object(memory, 'release_free_heap') as trim, \
                self.assertRaisesRegex(MemoryError, 'matrix and minimum disk residual workspace'):
            scatter._prepare_system(None, None, 'TE', layout={'n_dof': n, 'ifaces': []})
        trim.assert_called_once_with()
        allocate.assert_not_called()
        last = self.ledger.events[-1]
        self.assertEqual(last['additional_allocation_gib']*1024**3, required)
        self.assertEqual(last['limit_gib']*1024**3, required-1)

    def test_ordinary_disk_remeasures_and_keeps_live_batch_adjustment(self):
        n = 1024
        plan = self.ordinary_disk_plan(n)
        required = 16*n*n + dense_memory.factor_workspace(n, width=1)
        self.rss += 96*MIB - required + 1
        with patch.object(memory, 'release_free_heap', side_effect=lambda: setattr(self, 'rss', self.rss-1)):
            dense_memory.admit_regional_matrices(n)
        self.assertEqual([e['admitted'] for e in self.ledger.events], [False, True])
        self.assertEqual(plan['angle_batch_size'], 180)

    def test_ordinary_disk_reused_destination_and_unrelated_plans(self):
        n = 16
        plan = self.ordinary_disk_plan(n)
        self.rss += 200*MIB
        with patch.object(regions, '_sparse_mass', return_value=None), \
                patch('ghost_backend.twod.formulations.combined_regions.fused_outputs', return_value={}):
            destination = np.empty((n, n), dtype=complex, order='F')
            result, _, _ = scatter._prepare_system(None, None, 'TM', destination=destination,
                                                    layout={'n_dof': n, 'ifaces': []})
        self.assertIs(result, destination)
        dense_memory.admit_regional_matrices(n+1)  # another mesh's forecast
        plan['residual_storage'] = 'memory'
        dense_memory.admit_regional_matrices(n)
        plan['residual_storage'] = 'disk'
        with options._AUTOMATIC_POLICY.override(False):
            dense_memory.admit_regional_matrices(n)
        self.assertEqual(self.ledger.events, [])


if __name__ == '__main__':
    unittest.main()
