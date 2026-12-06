"""Certified Automatic can admit Dense on the same stalled mesh after cleanup."""
from contextlib import ExitStack, contextmanager
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import weakref

import numpy as np

from ghost_backend.compressed import factor
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
from ghost_backend.execution import options, selection
from ghost_backend.linalg.hierarchical import HierarchicalProbeStall, HierarchicalRejected
from ghost_backend.twod import adaptivity, solver


def forecast(degree, dense_peak=5.):
    return dict(requested='adaptive', automatic_policy=True, selected='compressed', retry_order=[],
                dense_peak_gib=dense_peak, admission_budget_gib=6., angle_batch_size=16,
                candidates={'compressed': dict(cost=1., peak_gb=2.),
                            'dense': dict(cost=2., peak_gb=dense_peak)},
                meshes=[dict(unknowns=degree * 5000, polarization=pol,
                             backend_memory_plans={'dense': {'residual_storage': 'disk'}})
                        for pol in ('TE', 'TM')])


@contextmanager
def certified_context(requested='automatic', frequencies=(3.,), booking=None):
    kwargs = dict(frequencies_ghz=list(frequencies), elevations_deg=[0., 90.])
    with ExitStack() as stack:
        stack.enter_context(patch('ghost_backend.twod.preparation.prepare_geometry', return_value=(None, None, {}, 1.)))
        stack.enter_context(patch('ghost_backend.twod.adaptive_geometry.eligible_snapshot', return_value=(True, '')))
        stack.enter_context(patch.object(solver, '_finish_certified_2d_pair', side_effect=lambda base, fine, policy: fine))
        stack.enter_context(options.execution_scope(dict(options.EFFICIENT_DEFAULTS, factorization=requested),
                                                     memory_budget_gib=booking))
        stack.enter_context(options.execution_scope(dict(options.current_options(), factorization='compressed')))
        stack.enter_context(options._AUTOMATIC_REQUEST.override(requested in ('automatic', 'adaptive')))
        yield lambda solve: adaptivity._run_certified(solve, {}, kwargs, None, None, initial_coarsening=4.)


class DenseRetryTests(unittest.TestCase):
    def test_finite_prefield_hierarchical_probe_only(self):
        # Exhaust the GMRES cap immediately to isolate classification from iteration.
        b = np.ones((1, 1))
        cases = [(HMatrixFactor, 'condition_probe', 0, .1, HierarchicalProbeStall),
                 (HMatrixFactor, 'condition_probe', 1, .1, HierarchicalRejected),
                 (HMatrixFactor, 'field_solve', 0, .1, HierarchicalRejected),
                 (HMatrixFactor, 'condition_probe', 0, np.nan, HierarchicalRejected),
                 (factor.CompressedFactor, 'condition_probe', 0, .1, HierarchicalRejected)]
        for cls, phase, batches, error, expected in cases:
            with self.subTest(cls=cls, phase=phase, batches=batches, error=error):
                instance = cls.__new__(cls)
                instance.checkpoint = lambda: None
                instance.a = SimpleNamespace(matmul=lambda x, trans: x)
                instance._backward_errors = lambda *unused: (np.array([error]), b)
                instance._solve_phase = phase
                instance.event = {'rhs_batches': batches}
                with patch.object(factor, 'GMRES_ITERATION_CAP', 0), self.assertRaises(HierarchicalRejected) as raised:
                    instance._gmres(b, np.zeros_like(b), 0)
                self.assertIs(type(raised.exception), expected)

    def test_same_mesh_admission_after_traceback_released(self):
        attempts = []
        factors = []

        def plan(kwargs, opts, certified):
            if opts['factorization'] == 'automatic':
                self.assertIsNone(factors[-1]())
            return forecast(opts['basis_order'])

        def solve(**kwargs):
            opts = options.current_options()
            degree, mode = opts['basis_order'], opts['factorization']
            attempts.append((degree, mode))
            if mode == 'compressed':
                work = np.empty(1)
                factors.append(weakref.ref(work))
                raise HierarchicalProbeStall('capped')
            admitted = selection.current_request_selection()
            self.assertEqual(admitted['selected'], 'dense')
            self.assertEqual(admitted['meshes'][0]['unknowns'], degree * 5000)
            self.assertEqual(opts['angle_batch_size'], 16)
            return {'metadata': {}}

        with certified_context() as run, patch.object(selection, 'select_backend', side_effect=plan):
            steps = run(solve)['metadata']['adaptive_mesh']['steps']
        self.assertEqual(attempts, [(2, 'compressed'), (2, 'dense'), (3, 'compressed'), (3, 'dense')])
        for step in steps:
            retry = step['dense_retry']
            self.assertEqual((retry['status'], retry['dense_peak_gib'], retry['budget_gib']), ('admitted', 5., 6.))
            self.assertFalse(retry['margin_applied'])  # Dense is the sole remaining candidate.
            self.assertEqual(retry['requested_residual_storage'], 'auto')
            self.assertEqual(retry['forecast_residual_storage'], {'TE': 'disk', 'TM': 'disk'})
            self.assertEqual(step['failed_backends'], [{'backend': 'compressed', 'reason': 'capped'}])
        self.assertIsNone(selection.current_request_selection())

    def test_unfunded_or_cancelled_reprice_does_not_start_dense(self):
        for cancel in (False, True):
            def plan(kwargs, opts, certified):
                if cancel and opts['factorization'] == 'automatic':
                    raise InterruptedError('planning cancelled')
                return forecast(opts['basis_order'], dense_peak=7.)

            def solve(**kwargs):
                self.assertEqual(options.current_options()['factorization'], 'compressed')
                raise HierarchicalProbeStall('capped')

            expected = InterruptedError if cancel else HierarchicalProbeStall
            with self.subTest(cancel=cancel), certified_context() as run, \
                    patch.object(selection, 'select_backend', side_effect=plan), self.assertRaises(expected) as caught:
                run(solve)
            if not cancel:
                step = caught.exception.solver_diagnostics['adaptive_failures'][0]['steps'][0]
                self.assertEqual(step['dense_retry']['status'], 'declined')
                self.assertIn('6.00 GiB', step['dense_retry']['admission_reason'])

    def test_existing_dense_retry_or_batch_plan_is_authoritative(self):
        for booked in (False, True):
            prior = forecast(2)
            prior['retry_order'] = [] if booked else ['dense']

            def solve(**kwargs):
                if options.current_options()['factorization'] == 'compressed':
                    raise HierarchicalProbeStall('capped')
                return {'metadata': {}}

            with self.subTest(booked=booked), certified_context() as run, \
                    selection.batch_selection_scope(prior if booked else None), \
                    patch.object(selection, 'select_backend', return_value=prior), \
                    patch.object(selection, 'dense_retry_selection') as reprice:
                if booked:
                    with self.assertRaises(HierarchicalProbeStall):
                        run(solve)
                else:
                    steps = run(solve)['metadata']['adaptive_mesh']['steps']
                    self.assertTrue(all(step['backend'] == 'dense' for step in steps))
                    self.assertTrue(all('dense_retry' not in step for step in steps))
                reprice.assert_not_called()

    def test_quadratic_probe_stall_prefers_admitted_dense_on_the_same_panels_only(self):
        for dense_fails in (False, True):
            calls = []

            def solve(**kwargs):
                opts = options.current_options()
                degree, backend = opts['basis_order'], opts['factorization']
                calls.append((id(kwargs['geometry_snapshot']), degree, backend))
                if degree == 2 and backend == 'compressed':
                    raise HierarchicalProbeStall('prefield probe capped')
                if dense_fails and degree == 3 and backend == 'dense':
                    raise MemoryError('workspace no longer fits')
                return {'metadata': {}}

            prior = dict(forecast(2), retry_order=['dense'])
            with self.subTest(dense_fails=dense_fails), certified_context() as run, \
                    patch.object(selection, 'select_backend', return_value=prior), \
                    patch.object(selection, 'dense_retry_selection') as reprice, \
                    patch.object(solver, '_finish_certified_2d_pair', side_effect=[
                        ValueError('Certified 2-D mesh convergence failed: refine'), {'metadata': {}}]):
                steps = run(solve)['metadata']['adaptive_mesh']['steps']
            expected = [(2, 'compressed'), (2, 'dense'), (3, 'dense')]
            if dense_fails:
                expected.append((3, 'compressed'))
            self.assertEqual([row[1:] for row in calls], expected + [(3, 'compressed')])
            self.assertEqual(len(set(row[0] for row in calls[:-1])), 1)
            self.assertNotEqual(calls[-1][0], calls[0][0])
            quadratic, cubic, refined = steps
            self.assertNotIn('backend_order_override', quadratic)
            self.assertNotIn('backend_order_override', refined)
            self.assertEqual(cubic['backend_order_override']['source'], 'quadratic_hierarchical_probe_stall')
            published = 'compressed' if dense_fails else 'dense'
            self.assertEqual((cubic['backend'], cubic['backend_selection']['selected']), (published, published))
            self.assertEqual(cubic['backend_selection']['retry_order'], [] if dense_fails else ['compressed'])
            self.assertEqual(cubic['failed_backends'], [{'backend': 'dense', 'reason': 'workspace no longer fits'}]
                             if dense_fails else [])
            reprice.assert_not_called()

    def test_cubic_order_respects_the_policy_and_the_scheduler(self):
        for requested, frequencies, booking, batch in (
                ('adaptive', (3.,), None, False), ('automatic', (3., 4.), None, False),
                ('automatic', (3.,), 5., False), ('automatic', (3.,), None, True)):
            calls = []
            def solve(**kwargs):
                opts = options.current_options()
                call = (opts['basis_order'], opts['factorization'])
                calls.append(call)
                if call == (2, 'compressed'):
                    raise HierarchicalProbeStall('capped')
                return {'metadata': {}}

            prior = dict(forecast(2), retry_order=['dense'])
            with self.subTest(requested=requested, frequencies=frequencies, booking=booking, batch=batch), \
                    certified_context(requested, frequencies, booking) as run, \
                    selection.batch_selection_scope(prior if batch else None), \
                    patch.object(selection, 'select_backend', return_value=prior):
                steps = run(solve)['metadata']['adaptive_mesh']['steps']
            self.assertEqual(calls, [(2, 'compressed'), (2, 'dense'), (3, 'compressed')])
            self.assertNotIn('backend_order_override', steps[-1])

    def test_cubic_dense_scratch_failure_uses_compressed_but_other_io_errors_propagate(self):
        from ghost_backend.linalg.residual_spool import DenseScratchCapacityError
        for error in (DenseScratchCapacityError('residual volume full'), OSError('saving checkpoint failed'),
                      InterruptedError('job cancelled')):
            calls = []
            def solve(**kwargs):
                opts = options.current_options()
                call = (opts['basis_order'], opts['factorization'])
                calls.append(call)
                if call == (2, 'compressed'):
                    raise HierarchicalProbeStall('capped')
                if call == (3, 'dense'):
                    raise error
                return {'metadata': {}}

            prior = dict(forecast(2), retry_order=['dense'])
            with self.subTest(error=type(error)), certified_context() as run, \
                    patch.object(selection, 'select_backend', return_value=prior):
                if isinstance(error, DenseScratchCapacityError):
                    step = run(solve)['metadata']['adaptive_mesh']['steps'][-1]
                    self.assertEqual(step['backend'], 'compressed')
                    self.assertEqual(step['failed_backends'], [dict(backend='dense', reason=str(error))])
                    self.assertEqual(calls[-2:], [(3, 'dense'), (3, 'compressed')])
                else:
                    with self.assertRaises(type(error)) as caught:
                        run(solve)
                    self.assertIs(caught.exception, error)
                    self.assertEqual(calls[-1], (3, 'dense'))

    def test_cubic_preference_does_not_mask_dense_quality_refusal(self):
        calls = []
        def solve(**kwargs):
            opts = options.current_options()
            call = (opts['basis_order'], opts['factorization'])
            calls.append(call)
            if call == (2, 'compressed'):
                raise HierarchicalProbeStall('capped')
            if call == (3, 'dense'):
                raise ValueError('Quality gate failed: condition estimate exceeds limit')
            return {'metadata': {}}

        prior = dict(forecast(2), retry_order=['dense'])
        with certified_context() as run, patch.object(selection, 'select_backend', return_value=prior), \
                patch.object(solver, '_run_certified_2d_pair_impl', return_value={'metadata': {}}):
            adaptive = run(solve)['metadata']['adaptive_mesh']
        self.assertTrue(adaptive['fallback'])
        self.assertEqual(calls, [(2, 'compressed'), (2, 'dense'), (3, 'dense')])
        refused = adaptive['steps'][-1]
        self.assertEqual((refused['backend'], refused['status']), ('dense', 'failed'))
        self.assertEqual(refused['backend_order_override']['previous_selected'], 'compressed')

    def test_linalg_error_uses_already_admitted_dense(self):
        attempts = []
        prior = dict(forecast(2), retry_order=['dense'])

        def solve(**kwargs):
            opts = options.current_options()
            attempts.append((opts['basis_order'], opts['factorization']))
            if opts['factorization'] == 'compressed':
                raise np.linalg.LinAlgError('singular block')
            return {'metadata': {}}

        with certified_context() as run, patch.object(selection, 'select_backend', return_value=prior), \
                patch.object(selection, 'dense_retry_selection') as reprice:
            steps = run(solve)['metadata']['adaptive_mesh']['steps']
        self.assertEqual(attempts, [(2, 'compressed'), (2, 'dense'), (3, 'compressed'), (3, 'dense')])
        for step in steps:
            self.assertEqual(step['failed_backends'], [{'backend': 'compressed', 'reason': 'singular block'}])
        reprice.assert_not_called()

    def test_repriced_dense_can_still_fail(self):
        def solve(**kwargs):
            if options.current_options()['factorization'] == 'compressed':
                raise HierarchicalProbeStall('capped')
            raise HierarchicalRejected('Dense rejected')

        with certified_context() as run, patch.object(selection, 'select_backend', return_value=forecast(2)), \
                self.assertRaisesRegex(HierarchicalRejected, 'Dense rejected') as caught:
            run(solve)
        step = caught.exception.solver_diagnostics['adaptive_failures'][0]['steps'][0]
        self.assertEqual((step['backend'], step['status']), ('dense', 'failed'))
        self.assertEqual(step['dense_retry']['reason'], 'capped')

    def test_explicit_disk_needs_space_even_on_a_memory_priced_filesystem(self):
        prior = forecast(2)
        for row in prior['meshes']:
            row['backend_memory_plans']['dense'].update(residual_storage='memory', temporary_disk_bytes=100,
                                                       scratch_available=False)
        with TemporaryDirectory() as directory, patch.object(selection, 'select_backend', return_value=prior), \
                patch('ghost_backend.execution.dense_memory.disk_backed_scratch', return_value=False):
            opts = dict(options.EFFICIENT_DEFAULTS, dense_residual_storage='disk', temporary_directory=directory)
            with patch('ghost_backend.linalg.residual_spool.available_spool_bytes', return_value=99), \
                    self.assertRaisesRegex(MemoryError, 'Explicit Dense disk residual storage is unavailable'):
                selection.dense_retry_selection({}, opts)
            with patch('ghost_backend.linalg.residual_spool.available_spool_bytes', return_value=100):
                self.assertEqual(selection.dense_retry_selection({}, opts)['selected'], 'dense')

    def test_explicit_spool_write_failure_keeps_its_os_error_and_mesh_record(self):
        def solve(**kwargs):
            if options.current_options()['factorization'] == 'compressed':
                raise HierarchicalProbeStall('capped')
            exc = OSError('scratch filled after preflight')
            exc.dense_residual_file_error = True
            raise exc

        with certified_context() as run, patch.object(selection, 'select_backend', return_value=forecast(2)), \
                self.assertRaisesRegex(OSError, 'scratch filled') as caught:
            run(solve)
        step = caught.exception.solver_diagnostics['dense_retry_failure']
        self.assertEqual((step['backend'], step['status']), ('dense', 'failed'))
        self.assertEqual(step['dense_retry']['reason'], 'capped')

    def test_dense_quality_refusal_is_visible_after_reference_fallback(self):
        def solve(**kwargs):
            if options.current_options()['factorization'] == 'compressed':
                raise HierarchicalProbeStall('capped')
            raise ValueError('Quality gate failed: condition estimate exceeds limit')

        with certified_context() as run, patch.object(selection, 'select_backend', return_value=forecast(2)), \
                patch.object(solver, '_run_certified_2d_pair_impl', return_value={'metadata': {}}) as reference:
            adaptation = run(solve)['metadata']['adaptive_mesh']
        reference.assert_called_once()
        step, = adaptation['steps']
        self.assertTrue(adaptation['fallback'])
        self.assertEqual((step['backend'], step['status']), ('dense', 'failed'))
        self.assertIn('Quality gate failed', step['reason'])
        self.assertEqual(step['dense_retry']['reason'], 'capped')

    def test_fresh_serial_sweep_reprices_with_remaining_ram_and_preserves_outer_bookings(self):
        from ghost_backend.execution.fresh_sweep import run_fresh
        profile = dict(options.EFFICIENT_DEFAULTS, ram_budget_gib=6.)

        for frequencies, booking in (([3.], None), ([3., 4.], None), ([3.], 4.5)):
            attempts = []
            def plan(kwargs, opts, certified=False, checkpoint=None):
                result = forecast(opts['basis_order'])
                result['admission_budget_gib'] = options.allocated_memory_budget()
                return result

            def phase(**kwargs):
                setting = options.current_options()
                attempts.append((kwargs['frequencies_ghz'][0], setting['basis_order'], setting['factorization'],
                                 options.allocated_memory_budget()))
                if setting['factorization'] == 'compressed':
                    raise HierarchicalProbeStall('synthetic pre-field stall')
                return dict(samples=[], co_solved_samples={'VV': [], 'HH': []}, metadata={})

            with self.subTest(frequencies=frequencies, booking=booking), ExitStack() as stack:
                stack.enter_context(options.execution_scope(profile, memory_budget_gib=booking))
                stack.enter_context(patch.object(solver, '_detect_available_gb', return_value=16.))
                stack.enter_context(patch('ghost_backend.twod.preparation.prepare_geometry', return_value=(None, None, {}, 1.)))
                stack.enter_context(patch('ghost_backend.twod.adaptive_geometry.eligible_snapshot', return_value=(True, '')))
                stack.enter_context(patch('ghost_backend.twod.adaptive_geometry.initial_coarsening', return_value=4.))
                stack.enter_context(patch.object(selection, 'select_backend', side_effect=plan))
                stack.enter_context(patch.object(solver, 'solve_monostatic_rcs_2d', side_effect=phase))
                stack.enter_context(patch.object(solver, '_finish_certified_2d_pair', side_effect=lambda base, fine, policy: fine))
                arguments = dict(geometry_snapshot={}, frequencies_ghz=frequencies, elevations_deg=[0., 90.])
                if booking is not None:
                    with self.assertRaises(HierarchicalProbeStall):
                        run_fresh(solver.solve_monostatic_rcs_2d_certified, arguments, profile, 'double', True,
                                  frequency_workers=1)
                    self.assertEqual([(freq, mode) for freq, _, mode, _ in attempts], [(3., 'compressed')])
                    self.assertLessEqual(attempts[0][-1], booking)
                    continue
                result = run_fresh(solver.solve_monostatic_rcs_2d_certified, arguments, profile, 'double', True,
                                   frequency_workers=1)
            self.assertEqual(result['metadata']['frequency_execution']['computed_frequencies'], len(frequencies))
            expected = [(freq, degree, mode) for freq in frequencies for degree in (2, 3) for mode in ('compressed', 'dense')]
            self.assertEqual([row[:3] for row in attempts], expected)
            self.assertTrue(all(0 < row[3] <= 6. for row in attempts))
            if len(frequencies) == 2:
                self.assertLess(attempts[-1][3], attempts[0][3])  # Fields retained from the first frequency.

    def test_booking_nested_inside_serial_result_allowance_remains_authoritative(self):
        with options.memory_allocation_scope(5., serial_result_allowance=True):
            self.assertFalse(options.has_memory_booking())
            for booking in (options.memory_allocation_scope(4.), options.execution_scope({}, memory_budget_gib=4.)):
                with booking, options.memory_allocation_scope(4.5, serial_result_allowance=True):
                    self.assertTrue(options.has_memory_booking())
                    self.assertEqual(options.allocated_memory_budget(), 4.)
            self.assertFalse(options.has_memory_booking())
        self.assertIsNone(options.allocated_memory_budget())

    def test_other_failures_policies_and_worker_bookings_keep_existing_path(self):
        cases = [('automatic', (3.,), None, HierarchicalRejected),
                 ('adaptive', (3.,), None, HierarchicalProbeStall),
                 ('compressed', (3.,), None, HierarchicalProbeStall),
                 ('automatic', (3., 4.), None, HierarchicalProbeStall),
                 ('automatic', (3.,), 6., HierarchicalProbeStall)]
        for requested, frequencies, booking, error in cases:
            def solve(**kwargs):
                raise error('no new attempt')
            with self.subTest(requested=requested, frequencies=frequencies, booking=booking, error=error), \
                    certified_context(requested, frequencies, booking) as run, \
                    patch.object(selection, 'select_backend', return_value=forecast(2)), \
                    patch.object(selection, 'dense_retry_selection') as reprice, self.assertRaises(error):
                run(solve)
            reprice.assert_not_called()


if __name__ == '__main__':
    unittest.main()
