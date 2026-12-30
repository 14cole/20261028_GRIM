"""Automatic h/p candidates with modal marking and independent field checks.

Modal tails guide where to spend work; they are not rigorous error bounds.
Acceptance uses every requested complex far field and the existing residual,
condition and mesh-convergence gates. Geometry and material values are unchanged.
"""
from contextlib import nullcontext
import copy
import gc
import time
from functools import lru_cache
import numpy as np
from ghost_backend.execution.runtime import ScopedValue
from ghost_backend.execution.options import current_options, execution_scope, automatic_backend_requested
from ghost_backend.execution.angle_batch import limit as angle_batch_limit
from ghost_backend.twod.basis import abscissae
from ghost_backend.execution.failure import adaptive_failure, record_dense_rejection

_INDICATORS = ScopedValue('ghost_hp_indicators', None)


@lru_cache(maxsize=2)
def _legendre_transform(degree):
    result = np.linalg.inv(np.polynomial.legendre.legvander(2*abscissae(degree)-1, degree))
    result.flags.writeable = False
    return result


# Scores this close count as equal. The compressed solvers change them by less.
MARKING_TIE = 1e-3


class Indicators:
    def __init__(self):
        self.scores = {}

    def observe(self, mesh, density):
        degree = len(mesh.elements[0].node_ids)-1
        if degree < 2: return
        ids = np.asarray([element.node_ids for element in mesh.elements])
        # Coefficients in a shifted Legendre basis give a mesh-local smoothness
        # indicator. Angle batches are discarded; only one scalar per primitive
        # survives, including contributions from both sides of material interfaces.
        transform = _legendre_transform(degree)
        magnitude = np.max(abs(density), axis=0)
        scale = np.maximum(magnitude, np.finfo(float).tiny)
        for first in range(0, len(ids), 256):
            last = min(first+256, len(ids))
            local = density[ids[first:last]] / scale[None, None, :]
            tail = np.einsum('a,ear->er', transform[-1], local)
            # Sum individual angle energies, not maxima of arbitrary batches.
            # This makes refinement independent of RAM-driven RHS batch sizes.
            scores = np.sum(abs(tail)**2, axis=1)
            for element, score in zip(mesh.elements[first:last], scores):
                key = getattr(element, 'primitive_key', '')
                if key:
                    self.scores[key] = self.scores.get(key, 0.) + float(score)*element.length

    def marked(self):
        """The primitives with the largest scores, 60 percent of the sum, and those that tie with the last one.

        Mirror images on a symmetric body have the same score except for the
        rounding of the solver. Taking only one of them would make the mesh
        depend on that rounding, and so on the backend.
        """
        ordered = sorted(self.scores.items(), key=lambda item: (-item[1], item[0]))
        target = .6 * sum(value for _, value in ordered)
        result, total, least = [], 0., 0.
        for key, value in ordered:
            if value <= 0 or value < least: break
            result.append(key); total += value
            if not least and total >= target: least = value*(1-MARKING_TIE)
        return result


def observe(mesh, solution, density, routes=None):
    indicators = _INDICATORS.get()
    if indicators is None: return
    n = len(mesh.nodes)
    if routes is not None:
        for nodes, offset in routes:
            component = np.zeros((n, solution.shape[1]), complex)
            component[nodes] = solution[offset:offset+len(nodes)]
            indicators.observe(mesh, component)
    elif solution.shape[0] % n == 0:
        for start in range(0, solution.shape[0], n):
            indicators.observe(mesh, solution[start:start+n])
    else:
        indicators.observe(mesh, density)


def _request_forecast_covering(forecast, degree, frequencies):
    """The request forecast when it priced this candidate degree at every frequency of the step."""
    if not forecast or forecast.get('requested') != 'adaptive':
        return None
    records = forecast.get('meshes') or []
    wanted = {float(f) for f in frequencies}
    priced = {float(r.get('frequency_ghz')) for r in records
              if r.get('polynomial_degree') == degree and r.get('phase') in ('base', 'fine')}
    return forecast if wanted and wanted <= priced else None


def run_certified(low_level_solver, geometry_snapshot, solver_kwargs,
                  mesh_convergence_policy, progress_callback, shared_discretization_caches=None):
    # Quadratic and cubic candidates share panels, so near-pair kernel moments
    # computed for one are reused by the next.
    from ghost_backend.twod.polynomial_quadrature import moment_cache_scope
    with moment_cache_scope():
        return _run_certified(low_level_solver, geometry_snapshot, solver_kwargs,
                              mesh_convergence_policy, progress_callback, shared_discretization_caches)


def _run_certified(low_level_solver, geometry_snapshot, solver_kwargs,
                   mesh_convergence_policy, progress_callback, shared_discretization_caches=None,
                   initial_coarsening=None):
    from ghost_backend.twod import solver as s
    from ghost_backend.twod.preparation import prepare_geometry, mesh_frequencies
    from ghost_backend.twod.adaptive_geometry import starting_coarsening, HP_COARSENING
    from ghost_backend.execution.errors import BackendNumericalError
    from ghost_backend.linalg.hierarchical import HierarchicalProbeStall
    from ghost_backend.execution.options import automatic_policy_requested, has_memory_booking
    from ghost_backend.execution.selection import (current_batch_selection, dense_retry_selection,
                                                    request_selection_scope)
    from ghost_backend.runs.quality import validate_mesh_convergence_policy
    options = current_options()
    _, _, materials, scale = prepare_geometry(geometry_snapshot, solver_kwargs.get('material_base_dir'),
                                         solver_kwargs.get('geometry_units', 'inches'))
    frequencies = (mesh_frequencies(solver_kwargs['frequencies_ghz']) if solver_kwargs.get('mesh_reference_ghz') is not None
                   else solver_kwargs['frequencies_ghz'])
    forced_initial_coarsening = initial_coarsening is not None
    first_coarsening, reason = starting_coarsening(geometry_snapshot, materials, frequencies,
        scale, solver_kwargs.get('mesh_reference_ghz'), coarsening=initial_coarsening)
    initial_coarsening = first_coarsening or initial_coarsening
    # A small body starts with all reference panels. Whatever stops its P2/P3
    # candidate, the P1 pair is still tried.
    small = initial_coarsening == 1.
    policy = validate_mesh_convergence_policy(mesh_convergence_policy)

    def reference_solve(reselect):
        fallback_options = dict(options, mesh_strategy='global', basis_order=1)
        if reselect and automatic_backend_requested():
            from ghost_backend.execution.selection import select_backend
            arguments = dict(solver_kwargs, geometry_snapshot=geometry_snapshot, mesh_convergence_policy=policy)
            fallback_selection = select_backend(arguments, fallback_options, certified=True)
            fallback_options['factorization'] = fallback_selection['selected']
            fallback_options['angle_batch_size'] = min(fallback_options['angle_batch_size'],
                fallback_selection.get('angle_batch_size', fallback_options['angle_batch_size']))
            notice = fallback_selection.get('resource_adjustment', {}).get('notice')
            if notice and progress_callback is not None:
                progress_callback(0, 1, notice)
        with execution_scope(fallback_options):
            result = s._run_certified_2d_pair_impl(low_level_solver, geometry_snapshot, solver_kwargs,
                policy, progress_callback, shared_discretization_caches)
            from ghost_backend.execution.cpu import configured_batch_size
            fallback_options['angle_batch_size'] = configured_batch_size()
        return result, fallback_options

    if first_coarsening is None:
        # The initial request was planned on this reference path already. A
        # conservative retry can instead arrive from an admitted HP8 mesh;
        # admit the larger P1 pair again if HP4 cannot repay its own cost.
        try:
            result, fallback_options = reference_solve(forced_initial_coarsening)
        except Exception as exc:
            if forced_initial_coarsening and not isinstance(exc, InterruptedError):
                adaptive_failure(exc, initial_coarsening, reason, [], 'ineligible_reference_fallback')
            raise
        result['metadata']['adaptive_mesh'] = dict(used=False, reason=reason)
        if forced_initial_coarsening:
            result['metadata']['adaptive_mesh'].update(strategy='hp', fallback=True, steps=[],
                initial_coarsening=initial_coarsening, final_backend=fallback_options['factorization'],
                angle_batch_size=fallback_options['angle_batch_size'])
        return result
    # Coarsening must not consume the permissive legacy default error budget.
    # Honor any stricter requested limits and retain the user's reference policy
    # if a candidate fails. These are convergence tolerances, not error bounds.
    candidate_policy = dict(policy)
    for key, ceiling in dict(rms_limit_db=.05, max_abs_limit_db=.25,
                             complex_rms_limit=.001, complex_max_limit=.002,
                             phase_rms_limit_deg=.5, phase_max_limit_deg=2.).items():
        candidate_policy[key] = min(candidate_policy[key], ceiling)
    common = dict(solver_kwargs, strict_quality_gate=True, compute_condition_number=True)
    steps = []
    start = time.perf_counter()

    def solve(snapshot, degree, label, *, after_quadratic_probe_stall=False):
        if progress_callback is not None: progress_callback(0, 1, label)
        indicators = Indicators()
        kwargs = dict(common, geometry_snapshot=snapshot, progress_callback=progress_callback)
        kwargs.pop('_shared_discretization_cache', None)
        before = time.perf_counter()
        selected_options = dict(options, mesh_strategy='local', basis_order=degree)
        selection = None
        retry_diagnostics = {}
        if automatic_backend_requested():
            from ghost_backend.execution.selection import select_backend, current_request_selection
            prior = None
            if len(steps) < 2 and not forced_initial_coarsening:
                # The two initial candidates are exactly the meshes the request
                # (or the batch planner) forecast and admitted moments ago:
                # reuse that admission instead of rebuilding and re-pricing
                # them here (two hidden forecasts per certified solve).
                prior = current_batch_selection()
                if prior is None:
                    prior = _request_forecast_covering(current_request_selection(), degree,
                                                       common['frequencies_ghz'])
            if prior is not None:
                selection = dict(prior, forecast_reused=True,
                    selection_context='reused_request_forecast',
                    reason='Reused the admitted request forecast. '+prior.get('reason',''))
                selection.pop('meshes', None)
                if 'admission_budget_gib' not in selection:
                    # A batch plan carries its candidates' peaks, not the live
                    # admission figures a request forecast records; report them.
                    with execution_scope(dict(selected_options, factorization='dense')):
                        selection['admission_budget_gib'] = s._solve_memory_limit_gb()
                    peak = (selection.get('candidates') or {}).get('dense', {}).get('peak_gb')
                    if peak is not None and 'dense_peak_gib' not in selection:
                        selection['dense_peak_gib'] = peak
            else:
                selection = select_backend(kwargs, selected_options, certified=False)
            admitted = [selection['selected']] + list(selection.get('retry_order', []))
            preferred = options['factorization']
            if len(steps) < 2 and preferred in admitted:
                # Retain whole-request timing evidence and the scheduler's
                # concurrency choice, after admission on this actual mesh.
                selection = dict(selection, selected=preferred,
                    retry_order=[mode for mode in admitted if mode != preferred],
                    selection_context='retained_request_or_batch_preference',
                    selection_override=dict(source='request_or_batch', selected=preferred,
                        previous_selected=selection['selected'],changed=preferred!=selection['selected']),
                    reason=('Retained request or batch preference after memory admission. '
                            'Underlying forecast: '+selection.get('reason','')))
            if (after_quadratic_probe_stall and selection['selected'] == 'compressed'
                    and 'dense' in selection.get('retry_order', ()) and automatic_policy_requested()
                    and len(common['frequencies_ghz']) == 1 and current_batch_selection() is None
                    and not has_memory_booking()):
                override = dict(source='quadratic_hierarchical_probe_stall', selected='dense',
                                previous_selected='compressed', changed=True)
                selection = dict(selection, selected='dense', retry_order=['compressed'],
                    selection_context='same_panel_quadratic_result', selection_override=override,
                    reason='Trying admitted Dense first after the quadratic Compressed condition-probe stall.')
                retry_diagnostics['backend_order_override'] = override
            selected_options['factorization'] = selection['selected']
            selected_options['angle_batch_size'] = min(selected_options['angle_batch_size'],
                selection.get('angle_batch_size', selected_options['angle_batch_size']))
            notice = selection.get('resource_adjustment', {}).get('notice')
            if notice and progress_callback is not None:
                progress_callback(0, 1, notice)
        modes = [selected_options['factorization']] + (selection.get('retry_order', []) if selection else [])
        failures = []
        retry_forecast = None
        quadratic_probe_stalled = False

        def record_failure(error):
            steps.append(dict(polynomial_degree=degree, coarsening=snapshot['_2d_hp_coarsening'],
                backend=mode, seconds=time.perf_counter()-before, status='failed',
                error_type=type(error).__name__, reason=str(error), **retry_diagnostics))

        for index, mode in enumerate(modes):
            stalled = None
            selected_options['factorization'] = mode
            indicators = Indicators()
            try:
                # Only the cubic solution can drive the next refinement. The
                # quadratic pass is retained solely for the full-field check.
                with (request_selection_scope(retry_forecast) if retry_forecast is not None else nullcontext(),
                      execution_scope(selected_options), _INDICATORS.override(indicators if degree > 2 else None)):
                    result = low_level_solver(**kwargs)
                break
            except (MemoryError, BackendNumericalError, np.linalg.LinAlgError) as exc:
                from ghost_backend.twod.assembly.polynomial_pair import discard_backend
                if mode == 'dense' and selection is not None:
                    record_dense_rejection(degree, snapshot['_2d_hp_coarsening'], kwargs['frequencies_ghz'], exc)
                discard_backend(mode)
                if degree == 2 and mode == 'compressed' and isinstance(exc, HierarchicalProbeStall):
                    quadratic_probe_stalled = True
                if (isinstance(exc, HierarchicalProbeStall) and modes == ['compressed']
                        and selection is not None and automatic_policy_requested()
                        and len(kwargs['frequencies_ghz']) == 1 and current_batch_selection() is None
                        and not has_memory_booking()):
                    # The traceback owns the failed factor. End its lifetime before the
                    # live memory check, retaining the original error and scalar evidence.
                    stalled = exc.with_traceback(None)
                    stalled.__cause__ = stalled.__context__ = None
                elif index == len(modes)-1:
                    record_failure(exc)
                    raise
                failures.append(dict(backend=mode, reason=str(exc)))
            except (ValueError, OSError) as exc:
                if mode == 'dense' and selection is not None:
                    record_dense_rejection(degree, snapshot['_2d_hp_coarsening'], kwargs['frequencies_ghz'], exc)
                if (mode == 'dense' and 'backend_order_override' in retry_diagnostics
                        and getattr(exc, 'dense_residual_file_error', False)
                        and not isinstance(exc, InterruptedError)):
                    # The admitted Compressed alternative can still run
                    # without the failed Dense residual file.
                    from ghost_backend.twod.assembly.polynomial_pair import discard_backend
                    discard_backend(mode)
                    failures.append(dict(backend=mode, reason=str(exc)))
                else:
                    if retry_diagnostics and not isinstance(exc, InterruptedError):
                        from ghost_backend.execution.failure import attach
                        record_failure(exc)
                        key = 'dense_retry_failure' if retry_forecast is not None else 'cubic_order_failure'
                        attach(exc, key, steps[-1])
                    raise
            gc.collect()
            if stalled is not None:
                retry = dict(trigger='hierarchical_condition_probe_stall', reason=str(stalled))
                retry_diagnostics['dense_retry'] = retry
                try:
                    retry_forecast = dense_retry_selection(kwargs, selected_options)
                except MemoryError as denied:
                    retry.update(status='declined', admission_reason=str(denied))
                if retry_forecast is None:
                    record_failure(stalled)
                    raise stalled
                ranking = retry_forecast['ranking']
                retry.update(status='admitted', unknowns=ranking['unknowns'],
                    dense_peak_gib=retry_forecast['dense_peak_gib'],
                    budget_gib=retry_forecast['admission_budget_gib'], margin_applied=ranking['margin_applied'],
                    requested_residual_storage=selected_options['dense_residual_storage'],
                    forecast_residual_storage={row['polarization']: row['backend_memory_plans']['dense'].get('residual_storage')
                                               for row in retry_forecast['meshes']})
                modes.append('dense')
                selected_options['angle_batch_size'] = min(selected_options['angle_batch_size'],
                                                           retry_forecast['angle_batch_size'])
                if progress_callback is not None:
                    progress_callback(0, 1, f"Dense retry on mesh P{degree}: {retry['unknowns']} unknowns, "
                        f"forecast {retry['dense_peak_gib']:.2f} GiB under {retry['budget_gib']:.2f} GiB")
        metadata = result['metadata']
        if failures:
            selected_forecast = selection if retry_forecast is None else {
                key: value for key, value in retry_forecast.items() if key != 'meshes'}
            selection = dict(selected_forecast, initial_selection=selection['selected'], selected=mode,
                failed_attempts=failures, retry_order=modes[index+1:],
                reason='Selected after an admitted backend retry on the adaptive mesh.')
        # Co-polarized metadata preserves the per-channel discretization counts.
        steps.append(dict(polynomial_degree=degree, panels=metadata.get('panel_count'),
                          coarsening=snapshot['_2d_hp_coarsening'],
                          nodes=metadata.get('linear_node_count'), seconds=time.perf_counter()-before,
                          backend=selected_options['factorization'], backend_selection=selection,
                          angle_batch_size=min(selected_options['angle_batch_size'],
                              metadata.get('execution_options', {}).get('angle_batch_size', 256),
                              angle_batch_limit()),
                          failed_backends=failures, marked_primitives=len(indicators.marked()),
                          indicators_computed=degree > 2, **retry_diagnostics))
        return result, indicators, quadratic_probe_stalled and mode == 'dense'

    snapshot = copy.deepcopy(geometry_snapshot)
    snapshot['_2d_hp_coarsening'] = initial_coarsening
    snapshot['_2d_hp_refinements'] = {}
    polynomial_pair_evidence = []
    try:
        # One frequency bounds retained cubic storage. Every shared operator is
        # released before h refinement or a conservative restart can begin.
        from ghost_backend.twod.assembly.polynomial_pair import polynomial_pair_scope
        sharing = (polynomial_pair_scope(len(common['elevations_deg']), common.get('solver_method', 'experimental_cpu'))
                   if len(common['frequencies_ghz']) == 1 else nullcontext(None))
        with sharing as pair:
            base, _, quadratic_probe_stall = solve(snapshot, 2, 'Adaptive mesh: quadratic candidate')
            # A global increase of polynomial degree tests every primitive,
            # including ones whose modal indicator happened to be small.
            fine, indicators, _ = solve(snapshot, 3, 'Adaptive mesh: cubic accuracy check',
                                         after_quadratic_probe_stall=quadratic_probe_stall)
            if pair is not None:
                polynomial_pair_evidence = list(pair.evidence)
                if not polynomial_pair_evidence:
                    polynomial_pair_evidence = [dict(action='independent_assembly',
                        reason='no compatible regional operator requested')]
        for attempt in range(3):
            try:
                with execution_scope(dict(options, mesh_strategy='adaptive', basis_order=3)):
                    result = s._finish_certified_2d_pair(base, fine, candidate_policy)
                result['metadata']['adaptive_mesh'] = dict(used=True, strategy='hp', steps=steps,
                    initial_coarsening=initial_coarsening,
                    elapsed_seconds=time.perf_counter()-start, accepted_degree=3,
                    final_backend=steps[-1]['backend'],
                    angle_batch_size=steps[-1]['angle_batch_size'],
                    acceptance_policy=candidate_policy,
                    polynomial_pair=polynomial_pair_evidence,
                    estimator='normalized Legendre tail marking; full-field convergence acceptance',
                    geometry_preserved=True, fallback=False)
                return result
            except ValueError as exc:
                if not str(exc).startswith('Certified 2-D mesh convergence failed:'): raise
                reason = str(exc)
            if attempt == 2: break
            base = fine
            snapshot = copy.deepcopy(snapshot)
            # Global h enrichment supplies an independent comparison; marked
            # primitives receive an additional local refinement.
            finer = snapshot['_2d_hp_coarsening'] / policy['fine_factor']
            snapshot['_2d_hp_coarsening'] = max(.25 if small else 1., finer)
            refinements = snapshot['_2d_hp_refinements']
            for key in indicators.marked(): refinements[key] = min(4., 1.5*refinements.get(key, 1.))
            fine, indicators, _ = solve(snapshot, 3, 'Adaptive mesh: local refinement and global accuracy check')
    except MemoryError as exc:
        reason = 'Adaptive refinement exceeded the execution reservation: ' + str(exc)
    except (BackendNumericalError, np.linalg.LinAlgError) as exc:
        if initial_coarsening <= HP_COARSENING and not small:
            adaptive_failure(exc, initial_coarsening, str(exc), steps, 'numerical_failure')
            raise
        reason = 'Adaptive candidate numerical failure: ' + str(exc)
    except ValueError as exc:
        if not small and not str(exc).startswith(('Polynomial near quadrature did not converge',
                                                  'Certified 2-D mesh refinement failed:', 'Quality gate failed:')):
            raise
        reason = str(exc)
    if initial_coarsening > HP_COARSENING:
        # A cheaper initial candidate must not bypass a previously successful
        # factor-four path. This retry is bounded: its initial factor equals
        # HP_COARSENING, so it falls back to the reference mesh as before.
        if progress_callback is not None:
            progress_callback(0, 1, f"Adaptive candidate rejected: {reason.rstrip('.')}. Retrying conservative polynomial mesh.")
        rejected = dict(from_coarsening=initial_coarsening, to_coarsening=HP_COARSENING,
                        reason=reason, seconds=time.perf_counter()-start, completed_steps=len(steps))
        try:
            result = _run_certified(low_level_solver, geometry_snapshot, solver_kwargs,
                mesh_convergence_policy, progress_callback, shared_discretization_caches,
                initial_coarsening=HP_COARSENING)
        except Exception as exc:
            if not isinstance(exc, InterruptedError):
                adaptive_failure(exc, initial_coarsening, reason, steps, 'conservative_retry')
            raise
        adaptation = result['metadata']['adaptive_mesh']
        adaptation['steps'] = steps + adaptation.get('steps', [])
        adaptation['conservative_retry'] = rejected
        adaptation['initial_coarsening'] = initial_coarsening
        adaptation['elapsed_seconds'] = time.perf_counter()-start
        return result
    if progress_callback is not None:
        progress_callback(0, 1, f"Adaptive candidate rejected: {reason.rstrip('.')}. Checking the reference mesh.")
    try:
        result, fallback_options = reference_solve(True)
    except Exception as exc:
        if not isinstance(exc, InterruptedError):
            adaptive_failure(exc, initial_coarsening, reason, steps, 'reference_fallback')
        raise
    result['metadata']['adaptive_mesh'] = dict(used=False, strategy='hp', steps=steps, fallback=True, reason=reason,
        initial_coarsening=initial_coarsening,
        final_backend=fallback_options['factorization'],
        angle_batch_size=fallback_options['angle_batch_size'],
        elapsed_seconds=time.perf_counter()-start)
    return result
