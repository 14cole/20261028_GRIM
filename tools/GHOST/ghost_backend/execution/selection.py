"""Shared, capability-aware planning before allocating solver operators."""
import math
import copy
import json
import hashlib
from ghost_backend.execution.options import execution_scope, validate_options
from ghost_backend.execution.runtime import ScopedValue
from ghost_backend.execution.policy import MODEL, BACKENDS, relative_cost, rank_candidates, ranking_reason, work_threads

DENSE_RETRY_CONTEXT = 'remaining_dense_on_stalled_mesh'
_BATCH_SELECTION = ScopedValue('ghost_batch_backend_selection', default=None)
_REQUEST_SELECTION = ScopedValue('ghost_request_backend_selection', default=None)


def rank_forecast(result, budget, diagnostics=None):
    if result.get('automatic_policy'):
        from ghost_backend.execution.policy import rank_automatic
        result['objective'] = 'memory_and_size'
        dense = result['candidates'].get('dense')
        if dense is not None:
            if all(r.get('backend_memory_plans', {}).get('dense', {}).get('nonlocal_layer_in_memory_lu') is True
                   for r in result['meshes']):
                dense['nonlocal_layer_in_memory_lu'] = True
            else:
                dense.pop('nonlocal_layer_in_memory_lu', None)
        largest = max(result['meshes'], key=lambda row: row['unknowns'])
        compressed = result['candidates'].get('compressed')
        if compressed is not None:
            plan = largest.get('backend_memory_plans', {}).get('compressed', {})
            compressed['fmm'] = plan.get('storage_method') == 'fmm_model'
        return rank_automatic(result['candidates'], budget, largest['unknowns'], diagnostics=diagnostics)
    return rank_candidates(result['candidates'], budget, diagnostics=diagnostics)


def request_selection_scope(value):
    """The forecast made at the public boundary of the running request (or None)."""
    return _REQUEST_SELECTION.override(value)


def current_request_selection():
    value = _REQUEST_SELECTION.get()
    return dict(value) if value is not None else None


def batch_selection_scope(value):
    if value is not None and (value.get('requested') != 'adaptive' or
                              value.get('selected') not in BACKENDS):
        raise ValueError('Invalid batch backend selection.')
    return _BATCH_SELECTION.override(value)


def dense_retry_active():
    forecast = _REQUEST_SELECTION.get()
    return forecast is not None and forecast.get('selection_context') == DENSE_RETRY_CONTEXT


def current_batch_selection():
    value = _BATCH_SELECTION.get()
    return dict(value) if value is not None else None


def select_backend(arguments, options, certified=False, checkpoint=None):
    from ghost_backend.twod.preparation import sweep_mesh_scope
    with execution_scope(options), sweep_mesh_scope(arguments['frequencies_ghz']):
        return _select_backend(arguments, options, certified, checkpoint)


def select_bistatic_backend(arguments, options, certified=False, *, compact_output=None, write_recovery=False):
    """Price the requested bistatic backend, receiver grid and publication buffers."""
    from ghost_backend.execution.options import validate_for_run
    from ghost_backend.twod.samples import (
        bistatic_channel_bytes, bistatic_grid_bytes, bistatic_publication_bytes, compact_samples_enabled,
    )
    options = validate_for_run(options, scattering='bistatic', certified=certified)
    incident = arguments['incidence_angles_deg']
    observed = arguments['observation_angles_deg']
    if incident is None or not len(incident):
        raise ValueError('At least one incidence angle is required.')
    if observed is None or not len(observed):
        raise ValueError('At least one observation angle is required.')
    incident = [float(angle) for angle in incident]
    if any(not math.isfinite(float(angle)) for angle in observed):
        raise ValueError('Observation angles must all be finite.')
    # Only incidence directions require solves. The global mesh, basis order, materials,
    # base/fine construction, Dense residual storage and CPU grants use the same
    # forecast as the other 2-D entry points.
    frequencies = [float(frequency) for frequency in arguments['frequencies_ghz']]
    forecast = select_backend(dict(arguments, elevations_deg=incident, frequencies_ghz=frequencies),
                              options, certified)
    points = len(incident) * len(observed)
    grid = bistatic_grid_bytes(len(incident), len(observed))
    if compact_output is None:
        compact_output = compact_samples_enabled()
    channel = bistatic_channel_bytes(len(incident), len(observed), compact_output=compact_output)
    # Publication follows the solves with no live LU. Recovery stages one
    # payload per incidence. Both channels' per-sample diagnostics are shared
    # JSON, encoded as wide Unicode by NumPy and copied to the zip writer.
    # Budget six KiB per pair for those buffers and the numerical fields,
    # and eight KiB per staged file for the Python payload/array headers.
    publication = bistatic_publication_bytes(len(incident), len(observed)) if write_recovery else 0
    mode = options['factorization']
    candidate = forecast['candidates'][mode]
    for mesh in forecast['meshes']:
        fine = mesh['phase'] == 'fine'
        # HH holds the completed VV channel, and both base channels remain live
        # on the refined mesh. Plain-list certification additionally compares
        # and rekeys both channels in Python rather than using compact columns.
        retained_channels = int(mesh['polarization'] == 'TM') + (2 if fine else 0)
        grid_bytes = grid + retained_channels * channel
        plan = mesh['backend_memory_plans'][mode]
        peak = mesh['backend_peak_gib'][mode] + grid_bytes / 1024**3
        if fine and not compact_output:
            peak = max(peak, 6 * channel / 1024**3)
        if publication:
            peak = max(peak, (plan.get('process_geometry_bytes', 0) + publication) / 1024**3)
        mesh.update(bistatic_grid_bytes=grid_bytes, bistatic_publication_bytes=publication)
        mesh['backend_peak_gib'][mode] = peak
        if mode == 'dense':
            mesh['dense_peak_gib'] = peak
        if mode == 'dense' and plan.get('paired_worker_reservation_bytes'):
            plan['paired_worker_reservation_bytes'] += math.ceil(
                grid_bytes / (1. - plan['selection_margin_fraction']))
        # The same matrix-vector work unit as the RHS prior, now for the
        # incidence by observation projection of the solved densities.
        _, blas = work_threads(mesh['unknowns'], options)
        candidate['cost'] += 2e-10 * mesh['resources']['nodes'] * points / blas
    candidate['peak_gb'] = max(mesh['backend_peak_gib'][mode] for mesh in forecast['meshes'])
    if mode == 'dense':
        forecast['dense_peak_gib'] = candidate['peak_gb']
    forecast.update(requested=mode, selected=mode, retry_order=[], candidates={mode: candidate})
    ranking = {}
    rank_forecast(forecast, forecast['admission_budget_gib'], diagnostics=ranking)
    forecast.update(ranking=ranking, reason=ranking_reason(ranking))
    return forecast


def dense_retry_selection(arguments, options):
    """Reprice this mesh after the sole admitted Compressed candidate failed."""
    forecast = select_backend(arguments, dict(options, factorization='automatic'), certified=False)
    candidate = forecast['candidates'].get('dense')
    if candidate is None:
        reason = forecast.get('exclusions', {}).get('dense', 'unavailable')
        raise MemoryError(f'Dense is incompatible with this mesh: {reason}')
    # Automatic prefers candidates inside the RAM margin, then considers the
    # hard limit if none remain. The failed backend is no longer a candidate.
    retry = dict(forecast, candidates={'dense': candidate})
    ranking = {}
    rank_forecast(retry, retry['admission_budget_gib'], diagnostics=ranking)
    if options.get('dense_residual_storage') == 'disk':
        from ghost_backend.execution.dense_memory import scratch_available
        # An unknown or RAM-backed volume can still hold an explicit spool. Its
        # two-matrix RAM quote alone cannot establish free space or writability.
        plans = (row['backend_memory_plans']['dense'] for row in retry['meshes'])
        required = max((p.get('temporary_disk_bytes', 0) for p in plans if not p.get('scratch_available')), default=0)
        if required:
            with execution_scope(options):
                writable, reason = scratch_available(required, require_disk_backing=False)
            if not writable:
                raise MemoryError(f'Explicit Dense disk residual storage is unavailable: {reason}')
    retry.update(selected='dense', retry_order=[], ranking=ranking,
                 selection_context=DENSE_RETRY_CONTEXT)
    return retry


def _select_backend(arguments, options, certified=False, checkpoint=None):
    """Reuse immutable run forecasts, but make every admission against live RAM."""
    from ghost_backend.twod.preparation import forecast_cache, mesh_frequencies
    from ghost_backend.twod import solver as s
    from ghost_backend.runs.quality import validate_mesh_convergence_policy
    cache = forecast_cache()
    if checkpoint:
        checkpoint()
    event = arguments.get('abort_event')
    if event is not None and event.is_set():
        raise InterruptedError('Backend planning canceled.')
    fields = ('geometry_snapshot', 'frequencies_ghz', 'elevations_deg', 'polarization')
    inputs = {key: arguments[key] for key in fields if key in arguments}
    if 'observation_angles_deg' in arguments:
        inputs['scattering'] = 'bistatic'
    inputs.update(geometry_units=arguments.get('geometry_units', 'inches'),
                  material_base_dir=arguments.get('material_base_dir'),
                  max_panels=arguments.get('max_panels', s.MAX_PANELS_DEFAULT),
                  mesh_reference_ghz=arguments.get('mesh_reference_ghz'),
                  fine_factor=validate_mesh_convergence_policy(arguments.get('mesh_convergence_policy'))['fine_factor'] if certified else 1.)
    if arguments.get('mesh_reference_ghz') is not None:
        inputs['mesh_frequencies_ghz'] = mesh_frequencies(arguments['frequencies_ghz'])
    normalized = validate_options(options)
    from ghost_backend.linalg.refined_lu import requested_precision
    # Retain only a digest: large geometry snapshots and angle grids must not be
    # repeated in every frequency's cache key.  The CPU/RAM allocation is not
    # part of the key: a reused forecast is repriced under the current
    # allocation (_refresh_memory_forecast), so the sweep planner, which
    # selects under each worker's share, reuses the preview's records instead
    # of building every candidate mesh again.
    from ghost_backend.execution.options import automatic_policy_requested
    key = hashlib.sha256(json.dumps([inputs, normalized, requested_precision(), automatic_policy_requested()], sort_keys=True).encode('utf-8')).digest() if cache is not None else None
    if cache is not None and key in cache:
        cached, resource_records = cache[key]
        result = copy.deepcopy(cached)
        _refresh_memory_forecast(result, resource_records, arguments, normalized, checkpoint)
        result['forecast_reused'] = True
        return result
    frequencies = list(arguments['frequencies_ghz'])
    if cache is not None and len(frequencies) > 1 and 'polarization' not in arguments:
        if len(set(frequencies)) != len(frequencies):
            raise ValueError('Duplicate frequencies are not supported.')
        # Setup previews each frequency independently. An uncheckpointed API
        # sweep may choose one backend for the whole sweep; combine the same
        # forecasts instead of constructing every candidate mesh again.
        parts = [select_backend(dict(arguments, frequencies_ghz=[frequency]),
                                normalized, certified, checkpoint) for frequency in frequencies]
        result = copy.deepcopy(parts[0])
        result['meshes'] = [row for part in parts for row in part['meshes']]
        result['candidates'] = {
            mode: dict(cost=sum(part['candidates'][mode]['cost'] for part in parts),
                       peak_gb=max(part['candidates'][mode]['peak_gb'] for part in parts),
                       **({'hmatrix': True} if any(part['candidates'][mode].get('hmatrix') for part in parts) else {}))
            for mode in result['candidates']}
        batch = min(part.get('angle_batch_size', normalized['angle_batch_size']) for part in parts)
        # Every frequency executes under one request scope. Reprice all records
        # before ranking: different frequencies may have admitted different
        # modes, so their unadjusted combined peaks need not admit either mode.
        resources = [(r['resources'], dict(normalized, basis_order=r['polynomial_degree']))
                     for r in result['meshes']]
        _refresh_memory_forecast(result, resources, arguments,
                                 dict(normalized, angle_batch_size=batch), checkpoint)
        result['forecast_reused'] = all(part.get('forecast_reused', False) for part in parts)
        if batch != normalized['angle_batch_size']:
            result['resource_adjustment'] = dict(result.get('resource_adjustment', {}),
                requested_angle_batch_size=normalized['angle_batch_size'],
                angle_batch_size=result['angle_batch_size'], reason='Common admitted batch for all frequencies.')
        describe_batch_adjustment(result, len(arguments['elevations_deg']))
        return result
    resource_records = []
    result = _forecast_backend(arguments, normalized, certified, checkpoint, resource_records)
    if cache is not None:
        cache[key] = (copy.deepcopy(result), resource_records)
    return result


def _refresh_memory_forecast(result, resource_records, arguments, options, checkpoint=None, recover=True):
    """Reprice saved geometry resources with current RAM, storage and CPU limits.

    Automatic compressed storage and dense residual storage depend on live
    memory, so retaining the old peak and merely re-ranking is insufficient;
    the work prior depends on the thread allocation, so the cost is summed
    again under the current one (same records, same formula as the forecast).
    Only small geometry resource counts are cached; no meshes or operators.
    """
    from ghost_backend.twod import solver as s
    result.pop('resource_adjustment', None)
    for candidate in result['candidates'].values():
        candidate['peak_gb'] = 0.
        candidate['cost'] = 0.
    dense = dict(options, factorization='dense')
    n_rhs = len(arguments['elevations_deg'])
    with execution_scope(dense):
        budget = s._solve_memory_limit_gb()
        for record, (resources, mesh_options) in zip(result['meshes'], resource_records):
            mesh_options = dict(mesh_options, angle_batch_size=options['angle_batch_size'])
            if checkpoint is not None:
                checkpoint()
            event = arguments.get('abort_event')
            if event is not None and event.is_set():
                raise InterruptedError('Backend planning canceled.')
            peaks = {}
            plans = {}
            for mode in result['candidates']:
                measured = dict(resources)
                with execution_scope(dict(mesh_options, factorization=mode)):
                    peaks[mode] = s._estimate_memory_gb(resources['nodes'], False,
                        n_regions=resources['n_regions'], system_dofs=resources['system_dofs'],
                        operator_matrices=resources['operator_matrices'], dense_resources=measured,
                        n_rhs=len(arguments['elevations_deg']), solver_method='experimental_cpu')
                plans[mode] = measured.get('memory_estimate', {})
                result['candidates'][mode]['peak_gb'] = max(result['candidates'][mode]['peak_gb'], peaks[mode])
            with execution_scope(mesh_options):
                threads = work_threads(resources['system_dofs'], mesh_options)
            for mode in result['candidates']:
                result['candidates'][mode]['cost'] += relative_cost(resources, n_rhs, mode, *threads)
            record.update(dense_peak_gib=peaks['dense'], backend_peak_gib=peaks, backend_memory_plans=plans)
    result['admission_budget_gib'] = budget
    result['angle_batch_size'] = options['angle_batch_size']
    describe_mesh_scope(result)
    decision = {}
    try:
        ranked = rank_forecast(result, budget, diagnostics=decision)
    except MemoryError:
        if not recover:
            raise
        _recover_memory_forecast(result, resource_records, arguments, options, checkpoint)
        return
    result.update(selected=ranked[0], retry_order=ranked[1:], admission_budget_gib=budget,
                  dense_peak_gib=max(record['dense_peak_gib'] for record in result['meshes']),
                  ranking=decision, reason=ranking_reason(decision),cost_source='stage_work_prior')


def _recover_memory_forecast(result, resource_records, arguments, options, checkpoint=None):
    """Retry only resource settings: every angle and numerical gate is retained."""
    from ghost_backend.compressed.worker_pool import release_idle
    released = release_idle()
    requested = int(options['angle_batch_size'])
    candidates = ([requested] if released else [])
    batch = requested
    while batch > 1:
        batch = max(1, batch//2)
        candidates.append(batch)
    attempted = []
    for batch in candidates:
        try:
            _refresh_memory_forecast(result, resource_records, arguments,
                dict(options, angle_batch_size=batch), checkpoint, recover=False)
        except MemoryError:
            attempted.append(batch)
            continue
        result['resource_adjustment'] = dict(requested_angle_batch_size=requested,
            angle_batch_size=batch, released_worker_allowance_bytes=released,
            rejected_batch_sizes=attempted,
            reason='Retain one factor and solve all angles in smaller admitted batches.')
        describe_batch_adjustment(result, len(arguments['elevations_deg']))
        return
    # Return the final, most restrictive forecast's failure, not a timing claim.
    try:
        rank_forecast(result, result['admission_budget_gib'])
    except MemoryError as exc:
        formulations = sorted({r.get('formulation', r.get('resources', {}).get('formulation', 'unknown'))
                               for r in result['meshes']})
        raise MemoryError('{} Formulations: {}. Final angle batch: {}.'.format(
            exc, ', '.join(formulations), result.get('angle_batch_size', requested))) from exc


def describe_batch_adjustment(result, n_angles):
    adjustment = result.get('resource_adjustment')
    if adjustment is None:
        return
    requested, batch = adjustment['requested_angle_batch_size'], result['angle_batch_size']
    original, effective = math.ceil(n_angles/requested), math.ceil(n_angles/batch)
    adjustment.update(requested_angle_batches=original, effective_angle_batches=effective,
        batch_count_scope='per system and polarization', predicted_extra_seconds=None)
    if batch < requested:
        adjustment['notice'] = ('Memory recovery: using {} angles per batch ({} batches instead of {} per system). '
            'All angles are retained and the factor is reused; extra passes may take longer.').format(batch,effective,original)


def describe_mesh_scope(result):
    result['cost_scope'] = dict(kind='aggregate_forecast_meshes',
        systems=len(result['meshes']),
        polynomial_degrees=sorted({r['polynomial_degree'] for r in result['meshes']
                                   if 'polynomial_degree' in r}))
    sizes = [r['unknowns'] for r in result['meshes'] if 'unknowns' in r]
    if sizes:
        result['mesh_forecast_scope'] = dict(initial_candidate_unknowns_min=min(sizes),
            initial_candidate_unknowns_max=max(sizes), final_size_guaranteed=False,
            note='Initial candidate meshes only; later refinement is admitted again. This is not a likely final-size range.')


def _forecast_backend(arguments, options, certified=False, checkpoint=None, resource_records=None):
    """Forecast both polarizations and certification meshes before allocating A.

    Rank compatible backends using mesh-specific work and memory forecasts.
    This is a deterministic resource heuristic, not a promise of minimum time.
    Explicit backend choices never call this function.
    """
    from ghost_backend.twod import solver as s
    from ghost_backend.twod.preparation import prepare_geometry, mesh_frequencies as sizing_frequencies
    from ghost_backend.runs.quality import validate_mesh_convergence_policy, scale_snapshot_panel_density
    snapshot = arguments['geometry_snapshot']
    frequencies = list(arguments['frequencies_ghz'])
    if not frequencies or any(not math.isfinite(f) or f <= 0 for f in frequencies):
        raise ValueError('Frequencies must be a nonempty list of finite positive GHz values.')
    if len(set(frequencies)) != len(frequencies):
        raise ValueError('Duplicate frequencies are not supported.')
    if not arguments['elevations_deg'] or any(not math.isfinite(a) for a in arguments['elevations_deg']):
        raise ValueError('Angles must be a nonempty list of finite values.')
    units = arguments.get('geometry_units', 'inches')
    _, _, materials, scale = prepare_geometry(snapshot, arguments.get('material_base_dir'), units)
    from ghost_backend.twod.adaptive_geometry import candidate_meshes
    factor = validate_mesh_convergence_policy(arguments.get('mesh_convergence_policy'))['fine_factor'] if certified else 1.
    records = []
    bistatic = 'observation_angles_deg' in arguments
    # A specified Compressed frequency must be able to pass the first admission
    # even when the Dense estimate exceeds the whole grant.
    modes = ('dense',) if bistatic and options['factorization'] == 'dense' else BACKENDS
    candidates={m:dict(cost=0.,peak_gb=0.) for m in modes}
    exclusions={}
    dense = dict(validate_options(options), factorization='dense')
    with execution_scope(dense):
        budget = s._solve_memory_limit_gb()
        for freq in arguments['frequencies_ghz']:
            if checkpoint:
                checkpoint()
            event = arguments.get('abort_event')
            if event is not None and event.is_set():
                raise InterruptedError('Backend planning canceled.')
            ref = arguments.get('mesh_reference_ghz') or freq
            # Fixed-reference requests use the whole sweep for conservative
            # material sizing, even though operators remain frequency-local.
            mesh_frequencies = (sizing_frequencies(frequencies) if arguments.get('mesh_reference_ghz') is not None
                                else frequencies if 'polarization' in arguments else [freq])
            geometries = candidate_meshes(snapshot, materials, factor, options['mesh_strategy']=='adaptive',
                                         mesh_frequencies, scale, arguments.get('mesh_reference_ghz'))
            if options['mesh_strategy']!='adaptive':
                geometries = [(phase, geometry, options['basis_order']) for phase, geometry, _ in geometries]
            for phase, geometry, degree in geometries:
                mesh_options=dict(dense,basis_order=degree,mesh_strategy='local' if '_2d_hp_coarsening' in geometry else dense['mesh_strategy'])
                with execution_scope(mesh_options):
                    wavelength, _, _ = s._conservative_mesh_wavelength_for_frequencies(
                        geometry, materials, set(mesh_frequencies) | {ref}) if arguments.get('mesh_reference_ghz') else s._mesh_wavelength_for_snapshot(geometry, materials, ref)
                    # Conservative global mesh bounds local-material candidate sizes.
                    served = set(mesh_frequencies) | {ref} if arguments.get('mesh_reference_ghz') else [ref]
                    panels = s._build_panels(geometry, scale, wavelength, max_panels=arguments.get('max_panels', s.MAX_PANELS_DEFAULT),
                        segment_wavelengths=s.segment_wavelengths(geometry,materials,served,scale,wavelength),
                        materials=materials, frequencies_ghz=served)
                    k0 = 2 * math.pi * freq * 1e9 / s.C0
                    pols=(s._normalize_polarization(arguments['polarization']),) if 'polarization' in arguments else ('TE','TM')
                    thin_mesh = None
                    for pol in pols:
                        infos = s._build_coupled_panel_info(panels, materials, freq, pol, k0)
                        if thin_mesh is None:
                            mesh, _ = s._build_linear_mesh_interface_aware(panels, infos, polarization=pol)
                            coupled = s._build_linear_coupled_infos(mesh, materials, freq, pol, k0)
                        else:
                            # A homogeneous thin layer shares its physical midsurface. The new
                            # channel's panel-order material records follow its saved permutation.
                            mesh, coupled = thin_mesh, infos
                        mesh, coupled, layer = s._prepare_formulation_mesh(mesh, coupled, materials, freq)
                        if layer is not None and not bistatic:
                            thin_mesh = mesh
                        resources = s._dense_formulation_resources(mesh, coupled, pol, layer, sample_compression=False)
                        if resource_records is not None:
                            resource_records.append((dict(resources), dict(mesh_options)))
                        peaks={}
                        plans={}
                        for mode in modes:
                            with execution_scope(dict(dense,factorization=mode)):
                                measured=dict(resources)
                                peaks[mode]=s._estimate_memory_gb(resources['nodes'], False,
                                    n_regions=resources['n_regions'], system_dofs=resources['system_dofs'],
                                    operator_matrices=resources['operator_matrices'], dense_resources=measured,
                                    n_rhs=len(arguments['elevations_deg']), solver_method='experimental_cpu')
                            plans[mode] = measured.get('memory_estimate', {})
                            threads=work_threads(resources['system_dofs'],mesh_options)
                            candidates[mode]['cost']+=relative_cost(resources,len(arguments['elevations_deg']),mode,*threads)
                            candidates[mode]['peak_gb']=max(candidates[mode]['peak_gb'],peaks[mode])
                            if mode=='compressed' and 'hmatrix_storage' in resources:
                                candidates[mode]['hmatrix']=True
                        records.append(dict(frequency_ghz=float(freq), phase=phase, polarization=pol,
                            polynomial_degree=degree, panels=len(panels), unknowns=resources['system_dofs'], dense_peak_gib=peaks['dense'],
                            formulation=resources['formulation'],backend_peak_gib=peaks, backend_memory_plans=plans, resources=dict(resources)))
    peak = max(r['dense_peak_gib'] for r in records)
    candidates={m:c for m,c in candidates.items() if m not in exclusions}
    from ghost_backend.execution.options import automatic_policy_requested
    result = dict(requested='adaptive', automatic_policy=automatic_policy_requested(), dense_peak_gib=peak,
        model=MODEL,objective='predicted_solve_completion',candidates=candidates,
        cost_source='stage_work_prior',
        exclusions=exclusions,optimality_guaranteed=False,
        admission_budget_gib=budget, dense_margin_fraction=.2,
        angle_batch_size=options['angle_batch_size'],
        meshes=records)
    describe_mesh_scope(result)
    decision={}
    try:
        ranked=rank_forecast(result,budget,diagnostics=decision)
    except MemoryError:
        repricing = [(r['resources'], dict(options, basis_order=r['polynomial_degree'])) for r in records]
        _recover_memory_forecast(result, repricing, arguments, options, checkpoint)
    else:
        result.update(selected=ranked[0], retry_order=ranked[1:],
                      ranking=decision,reason=ranking_reason(decision))
    return result
