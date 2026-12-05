"""Keep a rejected mesh's Dense failure across backend and whole-request retries."""
from contextlib import ExitStack
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ghost_backend.execution import options, selection
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.linalg.hierarchical import HierarchicalRejected
from ghost_backend.runs.quality import solver_report_text
from ghost_backend.twod import solver


class AdaptiveRejectionDiagnosticsTests(unittest.TestCase):
    def test_ordinary_dense_refusal_survives_request_retry(self):
        for outcome in ('failed', 'published', 'cancelled'):
            with self.subTest(outcome=outcome), TemporaryDirectory() as directory, ExitStack() as stack:
                progress = []
                cubic_attempts = []
                dense_reasons = []
                profile = dict(options.EFFICIENT_DEFAULTS, ram_budget_gib=6.)
                args = dict(geometry_snapshot={'segments': []}, frequencies_ghz=[3.], elevations_deg=[0.],
                            progress_callback=lambda done, total, text: progress.append(text))
                recovery = RecoveryRun.create(directory, args, profile, 'double', True)
                plan = dict(selected='compressed', retry_order=['dense'], angle_batch_size=16)

                def solve_mesh(**kwargs):
                    degree = options.current_options()['basis_order']
                    mode = options.current_options()['factorization']
                    if degree == 3:
                        cubic_attempts.append(mode)
                        if mode == 'dense':
                            if outcome == 'cancelled' and dense_reasons:
                                raise InterruptedError('cancelled during Dense solve')
                            message = f'Disk residual workspace refused on Dense attempt {len(dense_reasons)+1}'
                            dense_reasons.append(message)
                            raise MemoryError(message)
                        if len(cubic_attempts) == 1 or outcome == 'failed':
                            raise HierarchicalRejected('condition probe stalled')
                    rows = [dict(frequency_ghz=3., theta_inc_deg=0., theta_scat_deg=0., polarization=pol,
                                 rcs_linear=0., rcs_amp_real=0., rcs_amp_imag=0.) for pol in ('VV', 'HH')]
                    return dict(metadata={'mesh_convergence_certified': True}, samples=rows,
                                co_solved_samples={r['polarization']: [r] for r in rows},
                                polarizations=['VV', 'HH'], polarization_mapping={'VV': 'TE', 'HH': 'TM'})

                stack.enter_context(options.execution_scope(profile))
                stack.enter_context(patch('ghost_backend.twod.preparation.prepare_geometry',
                                          return_value=(None, None, {}, 1.)))
                stack.enter_context(patch('ghost_backend.twod.adaptive_geometry.eligible_snapshot',
                                          return_value=(True, '')))
                stack.enter_context(patch('ghost_backend.twod.adaptive_geometry.initial_coarsening', return_value=4.))
                stack.enter_context(patch.object(selection, 'select_backend', return_value=plan))
                stack.enter_context(patch.object(solver, 'solve_monostatic_rcs_2d', side_effect=solve_mesh))
                stack.enter_context(patch.object(solver, '_finish_certified_2d_pair',
                                                 side_effect=lambda base, fine, policy: fine))
                stack.enter_context(patch.object(solver, '_run_certified_2d_pair_impl',
                                                 side_effect=MemoryError('reference mesh exceeds budget')))
                request = (solver.solve_monostatic_rcs_2d_certified, args, profile, 'double', True)
                if outcome == 'cancelled':
                    with self.assertRaisesRegex(InterruptedError, 'cancelled during Dense solve') as caught:
                        run_fresh(*request, frequency_workers=1, recovery=recovery)
                    self.assertFalse(hasattr(caught.exception, 'dense_mesh_rejections'))
                    self.assertEqual(recovery.manifest['state'], 'interrupted')
                    self.assertNotIn('dense_mesh_rejections', recovery.manifest)
                    continue
                if outcome == 'published':
                    live = run_fresh(*request, frequency_workers=1, recovery=recovery)
                    metadata = RecoveryRun.open(recovery.directory).result()['metadata']
                    records = metadata['dense_mesh_rejections']
                    self.assertEqual(live['metadata']['dense_mesh_rejections'], records)
                    for reason in dense_reasons:
                        self.assertIn(reason, solver_report_text(metadata))
                else:
                    with self.assertRaisesRegex(HierarchicalRejected, 'condition probe stalled') as caught:
                        run_fresh(*request, frequency_workers=1, recovery=recovery)
                    records = RecoveryRun.open(recovery.directory).manifest['dense_mesh_rejections']
                    self.assertEqual(caught.exception.solver_diagnostics['dense_mesh_rejections'], records)

                self.assertEqual(cubic_attempts, ['compressed', 'dense', 'dense', 'compressed'])
                self.assertEqual(records, [dict(polynomial_degree=3, coarsening=4., frequency_ghz=3.,
                                               error_type='MemoryError', reason=reason) for reason in dense_reasons])
                self.assertTrue(any('Adaptive candidate rejected' in line and dense_reasons[0] in line
                                    for line in progress))
