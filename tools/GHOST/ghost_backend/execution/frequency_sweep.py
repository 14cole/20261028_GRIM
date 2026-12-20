"""Bounded spawned frequency workers for desktop 2-D and BoR solves.

Each worker owns one numerical solve. Desktop recovery runs save completed
fields directly in their unique run folder and return only completion metadata.
The API also supports in-memory results and legacy explicit checkpoints.
CPU reservations exclude nested tile pools; RAM includes idle interpreters,
active solves and any retained results. Concurrent Dense residual spools
share the free space on the requested scratch volume.
"""
import math
import multiprocessing as mp
import os
import queue
import sys
import time
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from concurrent.futures.process import BrokenProcessPool
from contextlib import nullcontext
from functools import partial


WORKER_GIB = .5
AUTO_MAX_WORKERS = 2
AUTO_MIN_COST = 8.
# The BoR score is N^2 times the modal cap, in millions, rather than the
# 2-D selector's factorization cost. Four 128-panel frequencies score ~4.
AUTO_MIN_BOR_COST = 1.
_STOP = None
_PROGRESS = None
_BISTATIC_FIXED_SOLVERS = ('solve_bistatic_rcs_2d', 'solve_bistatic_rcs_2d_survey')
_BISTATIC_SOLVERS = _BISTATIC_FIXED_SOLVERS + ('solve_bistatic_rcs_2d_certified',)
_ALLOWED_SOLVERS = ('solve_monostatic_rcs_2d', 'solve_monostatic_rcs_2d_survey',
                    'solve_monostatic_rcs_2d_certified') + _BISTATIC_SOLVERS
_BOR_SOLVERS = ('solve_monostatic_rcs_bor', 'solve_monostatic_rcs_bor_survey',
                'solve_monostatic_rcs_bor_certified')


def _initialize(stop, progress):
    global _STOP, _PROGRESS
    _STOP, _PROGRESS = stop, progress
    # Frequency workers own the CPU share. Do not multiply it by another pool.
    os.environ['GHOST_TILE_PROCESSES'] = '0'


def _compute(payload):
    recovery = None
    if payload.get('recovery_directory'):
        from ghost_backend.execution.recovery import RecoveryRun
        recovery = RecoveryRun.open(payload['recovery_directory'])
        recovery.verify_inputs()
    is_bor = payload['solver'] in _BOR_SOLVERS
    if is_bor:
        from ghost_backend.bor import dispatch as solver
    else:
        from ghost_backend.twod import solver
    from ghost_backend.twod.checkpoints import FrequencyCheckpoints
    from ghost_backend.twod.preparation import preparation_scope, sweep_mesh_scope
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.execution.selection import batch_selection_scope
    from ghost_backend.linalg.refined_lu import linear_precision
    if payload['solver'] not in _ALLOWED_SOLVERS + _BOR_SOLVERS:
        raise ValueError('Unsupported frequency worker entry point.')
    frequency = payload['frequency']
    last_report = [0.]
    def report(done, total, message):
        now = time.monotonic()
        if now - last_report[0] >= .15 or done == total:
            try:
                _PROGRESS.put_nowait((frequency, int(done), int(total), str(message)))
            except queue.Full:
                pass
            last_report[0] = now
    captured = recovery.arguments(payload['arguments']) if recovery is not None else payload['arguments']
    arguments = dict(captured, frequencies_ghz=[frequency],
                     abort_event=_STOP, progress_callback=report)
    if is_bor:
        # Each frequency's modal/near workers share this process's CPU grant.
        arguments['workers'] = min(int(arguments.get('workers') or payload['cpus']), payload['cpus'])
        arguments['bor_options'] = payload['options']
    worker_options = {} if is_bor else payload['options']
    if not is_bor and 'angle_batch_size' in payload:
        worker_options = dict(worker_options, angle_batch_size=min(
            int(worker_options.get('angle_batch_size', 256)), payload['angle_batch_size']))
    storage = compact_samples() if payload.get('compact_samples', True) else nullcontext()
    with preparation_scope(), sweep_mesh_scope(payload['frequencies']), storage, \
            linear_precision(payload['precision']), \
            execution_scope(worker_options, limit_blas=True,
                            assembly_threads=payload['cpus'], memory_budget_gib=payload['memory_gib']), \
            batch_selection_scope(payload['selection']):
        result = getattr(solver, payload['solver'])(**arguments)
    profile = result.get('metadata', {}).get('runtime_profile')
    result.setdefault('metadata', {})['frequency_worker'] = dict(
        cpus=payload['cpus'], memory_reservation_gib=payload['memory_gib'])
    if recovery is not None:
        recovery.save(frequency, result)
        return dict(frequency=frequency, profile=profile, result=None, warning=None)
    if payload.get('directory') is None:
        return dict(frequency=frequency, profile=profile, result=result, warning=None)
    try:
        store = FrequencyCheckpoints(payload['directory'], payload['identity'], payload['certified'])
        store.save(frequency, result)
    except OSError as exc:
        return dict(frequency=frequency, profile=profile, result=result,
                    warning='Frequency {:g} GHz computed but checkpoint could not be saved: {}'.format(frequency, exc))
    return dict(frequency=frequency, profile=profile, result=None, warning=None)


def _solver_name(solve):
    from ghost_backend.twod import solver
    name = getattr(solve, '__name__', '')
    if name in _ALLOWED_SOLVERS and getattr(solver, name) is solve:
        return name
    if name in _BOR_SOLVERS:
        from ghost_backend.bor import dispatch
        if getattr(dispatch, name) is solve:
            return name
    return None


def _plan_bor(arguments, options, certified, frequencies, workers, budget, cores, output_frequency_count=None):
    """Use the solve's resource preview; convert decimal BoR GB to scheduler GiB."""
    from ghost_backend.bor.dispatch import estimate_bor_resources
    from ghost_backend.runs.quality import validate_mesh_convergence_policy
    from ghost_backend.execution.options import execution_scope
    cpus = max(1, cores // workers)
    mode_workers = min(int(arguments.get('workers') or cpus), cpus)
    keys = ('geometry_units', 'material_base_dir', 'n_modes', 'max_elements',
            'table_precision', 'assembly', 'stream_budget_gb', 'expand_to_360')
    controls = {key: arguments[key] for key in keys if key in arguments}
    controls['fine_factor'] = validate_mesh_convergence_policy(
        arguments.get('mesh_convergence_policy'))['fine_factor']
    records = []
    abort = arguments.get('abort_event')
    for frequency in frequencies:
        if abort is not None and abort.is_set():
            raise InterruptedError('Frequency sweep planning canceled.')
        try:
            with execution_scope({}, assembly_threads=cpus, memory_budget_gib=budget):
                candidate = estimate_bor_resources(arguments['geometry_snapshot'], frequency,
                    arguments['elevations_deg'], workers=mode_workers, mesh_certification=certified,
                    frequency_count=(len(arguments['frequencies_ghz']) if output_frequency_count is None
                                     else output_frequency_count), bor_options=options, **controls)
        except MemoryError:
            continue
        # Keep the preview's safety margin, plus room for run-time cap extension.
        # If extension cannot fit this reservation, the parent retries after
        # the pool drains; explicit n_modes and all convergence gates are intact.
        memory = float(candidate['estimated_peak_gb']) * 1e9 / 1024**3 * 1.25
        cost = float(candidate['n_unknowns_estimate'])**2 * (candidate['mode_cap_estimate']+1) / 1e6
        records.append(dict(frequency=frequency, cpus=cpus, memory_gib=memory,
                            cost=cost, selection=None))
    return sorted(records, key=lambda r: (-r['cost'], r['frequency']))


def _plan(arguments, options, certified, frequencies, workers, budget, cores, *, bistatic_options=None):
    from ghost_backend.compressed.tile_processes import without_tile_processes
    from ghost_backend.execution.options import execution_scope
    if bistatic_options is None:
        from ghost_backend.execution.selection import select_backend as forecast
    else:
        from ghost_backend.execution.selection import select_bistatic_backend
        forecast = partial(select_bistatic_backend, **bistatic_options)
    cpus = max(1, cores // workers)
    records = []
    for frequency in frequencies:
        try:
            # _initialize disables nested tile processes in every frequency worker.
            # Parent retries re-enter the solver after this scoped forecast ends.
            with without_tile_processes(), execution_scope(options, assembly_threads=cpus, memory_budget_gib=budget):
                selection = forecast(dict(arguments, frequencies_ghz=[frequency]), options, certified)
        except MemoryError:
            # A large high-frequency unit must not prevent two smaller ones
            # from sharing the machine. The parent retries omitted units with
            # its full reservation after the worker pool has been released.
            continue
        except ValueError:
            if bistatic_options is None:
                raise
            # A panel or material limit can be valid at one frequency and
            # invalid at another. Let the actual solve report the error in
            # request order after completed frequencies have been saved.
            continue
        mode = options['factorization']
        mode = selection['selected'] if mode in ('adaptive', 'automatic') else ('compressed' if mode == 'compressed' else 'dense')
        candidate = selection['candidates'][mode]
        if candidate['peak_gb'] > budget:
            # A forecast may admit only the other backend. Fixed requests stay
            # fixed; retry this unit in the parent after the pool drains.
            continue
        # The ordinary memory gate uses an admission margin; leave that margin
        # inside the worker reservation too, and price the worker separately.
        memory = float(candidate['peak_gb']) * 1.25
        # Mesh candidates and polarizations run sequentially in one
        # frequency. Only simultaneous frequencies add their disk footprints.
        spool_bytes = 0
        paired_bytes = 0
        if mode == 'dense' and options['factorization'] != 'hierarchical':
            for mesh in selection.get('meshes', ()):
                plan = mesh.get('backend_memory_plans', {}).get('dense', {})
                spool_bytes = max(spool_bytes, plan.get('temporary_disk_bytes', 0))
                paired_bytes = max(paired_bytes, plan.get('paired_worker_reservation_bytes', 0))
        selection = dict(selection, retry_order=[m for m in selection.get('retry_order', [])
                         if selection['candidates'][m]['peak_gb'] <= candidate['peak_gb']])
        record = dict(frequency=frequency, cpus=cpus, memory_gib=memory,
                      cost=float(candidate['cost']), temporary_disk_bytes=spool_bytes,
                      angle_batch_size=min(options['angle_batch_size'],
                          selection.get('angle_batch_size', options['angle_batch_size'])),
                      selection=selection if options['factorization'] in ('adaptive', 'automatic') else None)
        paired_gib = paired_bytes / 1024**3
        if not spool_bytes and paired_gib > memory:
            record['paired_memory_gib'] = paired_gib
        records.append(record)
    return sorted(records, key=lambda r: (-r['cost'], r['frequency']))


def _prefer_serial_dense(records, available, cores, arguments, options, budget):
    """Choose the full CPU team only when isolated dense work dominates.

    An expensive frequency that cannot fit beside even the smallest other
    reservation must run alone. Its worker would still get only a fraction
    of the cores. Compare the *sum* of these unavoidable serial costs with
    the price of the *entire* sweep on the parent team. Never extrapolate
    dense scaling to hierarchical jobs, disk traffic or missing forecasts.
    """
    if len(records) != len(arguments['frequencies_ghz']) or len(records) < 2:
        return False

    def in_memory_dense(job):
        return (job['selection']['selected'] == 'dense'
                and not job['temporary_disk_bytes'])

    if not all(map(in_memory_dense, records)):
        return False
    smallest = min(r['memory_gib'] for r in records)
    isolated = sum(r['cost'] for r in records if r['memory_gib'] + smallest > available)
    team = min(cores, max(cores if options[k] == 'auto' else options[k]
                          for k in ('assembly_threads', 'blas_threads')))
    # Even ideal linear scaling cannot repay the change in this case.
    if isolated * team <= sum(r['cost'] for r in records) * records[0]['cpus']:
        return False
    proposal = _plan(arguments, options, False, arguments['frequencies_ghz'], 1, budget, cores)
    if len(proposal) != len(records) or not all(map(in_memory_dense, proposal)):
        return False
    batches = {r['frequency']: r['angle_batch_size'] for r in records}
    if any(max(r['memory_gib'], r.get('paired_memory_gib', 0)) > budget
           or r['angle_batch_size'] != batches[r['frequency']]
           for r in proposal):
        return False
    return sum(r['cost'] for r in proposal) < isolated


def _fund_dense_partners(records, workers, available):
    """Fund optional paired assembly only if every possible wave still fits."""
    if not any('paired_memory_gib' in r for r in records):
        return
    targets = [r.get('paired_memory_gib', r['memory_gib']) for r in records]
    if sum(sorted(targets, reverse=True)[:workers]) <= available:
        for record, target in zip(records, targets):
            record['memory_gib'] = target


def _scratch_capacity(options):
    from ghost_backend.execution.options import execution_scope, temporary_directory
    from ghost_backend.linalg.residual_spool import available_spool_bytes
    try:
        with execution_scope(options):
            return available_spool_bytes(temporary_directory())
    except (OSError, ValueError):
        # Leave disk-dependent work to the parent if the volume cannot be
        # checked. Workers using RAM can still run.
        return 0


def _scratch_launch_order(records, width, ram, disk):
    """Find a starting group that simultaneously fits both resources."""
    eligible = [r for r in records if r['memory_gib'] <= ram and r['temporary_disk_bytes'] <= disk]
    if len(eligible) < width:
        return None

    def group(ordered):
        chosen = []
        memory_left, disk_left = ram, disk
        for r in ordered:
            if r['memory_gib'] <= memory_left and r['temporary_disk_bytes'] <= disk_left:
                chosen.append(r)
                memory_left -= r['memory_gib']
                disk_left -= r['temporary_disk_bytes']
                if len(chosen) == width:
                    return chosen
        return None

    # Keep cost priority if it fills the pool. Try cheap combinations before
    # probing a smaller width when RAM and disk favor different frequencies.
    chosen = group(eligible)
    if not chosen:
        by_ram = sorted(eligible, key=lambda r: (r['memory_gib'], r['temporary_disk_bytes']))
        by_disk = sorted(eligible, key=lambda r: (r['temporary_disk_bytes'], r['memory_gib']))
        chosen = group(by_ram) or group(by_disk)
        if not chosen:
            chosen = group(sorted(eligible, key=lambda r:
                r['memory_gib'] / ram + r['temporary_disk_bytes'] / max(disk, 1)))
    if not chosen:
        return None
    ids = {r['frequency'] for r in chosen}
    return chosen + [r for r in records if r['frequency'] not in ids]


def _close(executor, stop, failed):
    if failed:
        stop.set()
        processes = list((getattr(executor, '_processes', None) or {}).values())
        # Give cancellation checkpoints a short chance to leave native work.
        deadline = time.monotonic() + 2.
        for process in processes:
            process.join(max(0., deadline-time.monotonic()))
        for process in processes:
            if process.is_alive():
                process.terminate()
        # A killed reader can otherwise strand a queued argument pipe on Windows.
        from ghost_backend.hpc.common import ExecutorPool
        ExecutorPool._release_feeder(executor, limit_seconds=5.)
    try:
        executor.shutdown(wait=True, cancel_futures=failed)
    except TypeError:  # Python 3.6-3.8
        executor.shutdown(wait=True)


def compute_parallel(solve, arguments, directory, store, options, precision, certified,
                     requested_workers, budget, recovery_directory=None, on_frequency_complete=None):
    """Return completed work, or None when the sequential path is preferable."""
    if requested_workers != 'auto' and (type(requested_workers) is not int or requested_workers < 1):
        raise ValueError('Frequency workers must be auto or a positive integer.')
    if requested_workers == 1 or len(arguments['frequencies_ghz']) < 2 or mp.current_process().daemon:
        return None
    name = _solver_name(solve)
    if name is None:
        return None  # Custom API callables retain their existing in-process contract.
    from ghost_backend.execution.options import blas_core_budget, fresh_cpu_budget, process_pool_width, validate_options
    from ghost_backend.linalg.residual_spool import DenseScratchCapacityError
    is_bor = name in _BOR_SOLVERS
    is_bistatic = name in _BISTATIC_SOLVERS
    if is_bor:
        from ghost_backend.bor.options import validate_options
    from ghost_backend.twod.checkpoints import _retained_sweep_bytes
    options = validate_options(options)
    standard_bistatic = (name in _BISTATIC_FIXED_SOLVERS and not certified and
                         options['factorization'] == 'compressed' and on_frequency_complete is None)
    if is_bistatic:
        from ghost_backend.linalg.refined_lu import requested_precision
        from ghost_backend.twod.solver import _requested_dense_backend
        # Per-frequency forecasts price each supported CPU backend and the
        # complete bistatic grid. Legacy and other precision paths run sequentially.
        if (store is not None or precision != 'double' or requested_precision() != 'double'
                or options['factorization'] not in ('dense', 'compressed') or _requested_dense_backend()[0] != 'cpu'):
            return None
    # BoR permits duplicate requested frequencies: solve each once, then the
    # checkpoint merger restores every occurrence in the requested grid.
    frequencies = list(dict.fromkeys(arguments['frequencies_ghz']))
    fresh = store is None
    existing = [] if fresh else [f for f in frequencies if store.available(f)]
    missing = [f for f in frequencies if f not in existing]
    fresh_2d = fresh and not is_bor
    # Independent single-thread jobs can use SMT. When a job gets a thread
    # team, divide only the physical-core budget among those teams.
    slots = fresh_cpu_budget()
    team_cores = min(slots, blas_core_budget())
    if not fresh_2d:
        slots = team_cores
    max_workers = process_pool_width(min(slots, len(missing)))
    if requested_workers != 'auto':
        max_workers = min(max_workers, requested_workers)
    elif not fresh_2d:
        max_workers = min(max_workers, AUTO_MAX_WORKERS)
    if fresh_2d and budget <= max_workers * WORKER_GIB:
        # Interpreters alone would exhaust RAM, even before pricing a solve.
        max_workers = math.ceil(budget / WORKER_GIB) - 1
    if max_workers < 2:
        return None
    fallback_limit = (max(0., budget)*1024**3 if fresh
                      else min(64*1024**2, max(0., budget)*1024**3*.02))
    planner = _plan_bor if is_bor else _plan
    planning = {'output_frequency_count': 1} if is_bor and recovery_directory is not None else {}
    if is_bistatic:
        from ghost_backend.twod.samples import compact_samples_enabled
        # In-memory Python callers can request ordinary row dictionaries.
        # Returning their native representation also lets the parent price
        # the retained rows before launching another wave or merging results.
        planning = {'bistatic_options': dict(compact_output=recovery_directory is not None or compact_samples_enabled(),
                                             write_recovery=recovery_directory is not None)}
    minimum_cost = AUTO_MIN_BOR_COST if is_bor else AUTO_MIN_COST
    abort = arguments.get('abort_event')
    # Probe the widest pool first. On large hosts, bisect the width range
    # instead of repricing every frequency at every possible width. A change
    # in per-job CPU grant can change the selected backend and its RAM price:
    # keep a fully priced, funded plan at each successful probe.
    low, high = 2, max_workers
    workers = high
    funded = None
    scratch_capacity = None
    while low <= high:
        if abort is not None and abort.is_set():
            raise InterruptedError('Frequency sweep planning canceled.')
        available = budget - workers*WORKER_GIB - (0. if fresh else fallback_limit/1024**3)
        records = []
        if available > 0:
            try:
                records = planner(arguments, options, certified, missing, workers, available, team_cores, **planning)
            except MemoryError:
                pass
        too_small = requested_workers == 'auto' and sum(r['cost'] for r in records) < minimum_cost
        if too_small and len(records) == len(missing):
            # Even the complete workload is too small to justify spawn.
            break
        required = workers if fresh_2d else 2
        if any(r.get('temporary_disk_bytes', 0) for r in records):
            if scratch_capacity is None:
                scratch_capacity = _scratch_capacity(options)
            records = _scratch_launch_order(records, required, available, scratch_capacity) or []
            fits = bool(records)
        else:
            smallest = sorted(r['memory_gib'] for r in records)[:required]
            fits = len(smallest) == required and sum(smallest) <= available
        if not too_small and fits:
            funded = workers, available, records
            low = workers + 1
        else:
            high = workers - 1
        if not fresh_2d:
            break
        # Try small contiguous ranges widest-first, including 4, 3 and 2
        # when large pools cannot be funded.
        workers = high if high-low <= 2 else (low+high+1)//2
    if funded is None:
        return None
    workers, available, records = funded
    if (requested_workers == 'auto' and fresh_2d and not certified
            and name == 'solve_monostatic_rcs_2d' and precision == 'double'
            and options['factorization'] == 'automatic'
            and _prefer_serial_dense(records, available, team_cores, arguments, options, budget)):
        # Reuse normal sequential dispatch, including live admission, callbacks,
        # cancellation, retained-result accounting and checkpoint handling.
        return None
    can_fund_partners = fresh_2d and precision == 'double'
    if can_fund_partners and recovery_directory is not None:
        # Completed recovery fields live on disk, so later waves keep this allowance.
        _fund_dense_partners(records, workers, available)
    progress = arguments.get('progress_callback')
    clean = {k: v for k, v in arguments.items() if k not in ('progress_callback', 'abort_event')}
    context = mp.get_context('spawn')
    stop, messages = context.Event(), context.Queue(maxsize=256)
    pending = list(records)
    running, fractions = {}, {}
    scratch_capacity = None
    deferred = set()
    memory_deferrals = {}
    completed = set(existing)
    unsaved, warnings, profiles = {}, [], []
    peak_workers, peak_reserved, retained = 0, 0., 0
    peak_scratch, scratch_failures = 0, 0
    lost_workers = 0
    failed = True
    executor = ProcessPoolExecutor(max_workers=workers, mp_context=context,
                                   initializer=_initialize, initargs=(stop, messages))
    try:
        while pending or running:
            if abort is not None and abort.is_set():
                raise InterruptedError('Solve canceled; no result was published.' if fresh else
                                       'Solve canceled; completed frequency checkpoints were retained.')
            used = sum(r['memory_gib'] for r in running.values())
            used_cpus = sum(r['cpus'] for r in running.values())
            used_scratch = sum(r.get('temporary_disk_bytes', 0) for r in running.values())
            if (can_fund_partners and recovery_directory is None and len(pending) <= workers - len(running)
                    and not any(r.get('temporary_disk_bytes') for r in pending)):
                # In-memory results grow between waves. Only spend today's headroom
                # once all remaining frequencies can launch together.
                _fund_dense_partners(pending, workers - len(running), available - used - retained/1024**3)
            for record in list(pending):
                if abort is not None and abort.is_set():
                    raise InterruptedError('Solve canceled; no result was published.' if fresh else
                                           'Solve canceled; completed frequency checkpoints were retained.')
                if retained > fallback_limit:
                    pending.clear()
                    break
                if (len(running) >= workers or used_cpus+record['cpus'] > slots or
                        used+record['memory_gib']+retained/1024**3 > available):
                    continue
                spool_bytes = record.get('temporary_disk_bytes', 0)
                if spool_bytes:
                    # Read free space before a cohort starts writing. While
                    # leases are live, a new free-space sample would already
                    # exclude the written bytes and count them a second time.
                    if scratch_capacity is None:
                        scratch_capacity = _scratch_capacity(options)
                    if used_scratch + spool_bytes > scratch_capacity:
                        continue
                payload = dict(record, solver=name, arguments=clean, frequencies=frequencies,
                               options=options, precision=precision,
                               directory=None if fresh else str(directory),
                               identity=None if fresh else store.identity, certified=certified)
                if is_bistatic:
                    payload['compact_samples'] = planning['bistatic_options']['compact_output']
                if recovery_directory is not None:
                    payload['recovery_directory'] = str(recovery_directory)
                # Workers import only the backend, never replay a GUI __main__.
                from ghost_backend.compressed.tile_processes import _without_main_module
                from ghost_backend.execution.runtime import single_thread_worker_environment
                try:
                    with _without_main_module(), single_thread_worker_environment():
                        future = executor.submit(_compute, payload)
                except BrokenProcessPool:
                    # The pool noticed a dead worker before this unit was
                    # queued.  Nothing more can be submitted: leave this unit
                    # and every pending one to the parent, and collect what
                    # the units already running report (see below).
                    deferred.add(record['frequency'])
                    lost_workers += 1
                    pending.clear()
                    break
                running[future] = record
                pending.remove(record)
                used += record['memory_gib']
                used_cpus += record['cpus']
                used_scratch += spool_bytes
                peak_scratch = max(peak_scratch, used_scratch)
                peak_workers = max(peak_workers, len(running))
                peak_reserved = max(peak_reserved, used + workers*WORKER_GIB + retained/1024**3)
            if not running:
                if pending:
                    # A unit too large for a spawned share keeps the normal
                    # in-process path, after completed checkpoints are retained.
                    break
                continue
            done, _ = wait(running, timeout=.05, return_when=FIRST_COMPLETED)
            for future in done:
                record = running.pop(future)
                if record.get('temporary_disk_bytes', 0):
                    used_scratch -= record['temporary_disk_bytes']
                    if not used_scratch:
                        scratch_capacity = None
                try:
                    value = future.result()
                except (MemoryError, DenseScratchCapacityError) as exc:
                    # A later mesh or an external writer can invalidate the
                    # forecast. Retry only this unit after the pool drains.
                    if isinstance(exc, DenseScratchCapacityError):
                        if is_bor:
                            raise
                        scratch_failures += 1
                    else:
                        frequency = record['frequency']
                        memory_deferrals[frequency] = dict(frequency_ghz=float(frequency),
                                                           error=type(exc).__name__, message=str(exc))
                        if getattr(exc, 'dense_mesh_rejections', None):
                            memory_deferrals[frequency]['dense_mesh_rejections'] = exc.dense_mesh_rejections
                    fractions.pop(record['frequency'], None)
                    deferred.add(record['frequency'])
                    continue
                except BrokenProcessPool:
                    # A worker process died (on Linux typically the kernel's
                    # out-of-memory killer, which raises no MemoryError).  The
                    # pool is unusable, and every unit still running in it
                    # reports the same error.  Keep the frequencies that
                    # completed and leave the rest to the parent's sequential
                    # path, exactly as a deferred MemoryError does.
                    fractions.pop(record['frequency'], None)
                    deferred.add(record['frequency'])
                    lost_workers += 1
                    pending.clear()
                    continue
                frequency = value['frequency']
                completed.add(frequency)
                fractions.pop(frequency, None)
                if value['profile']:
                    profiles.append(value['profile'])
                if value['result'] is not None:
                    unsaved[frequency] = value['result']
                    if value['warning']:
                        warnings.append(value['warning'])
                    if pending:
                        retained = _retained_sweep_bytes(unsaved, standard_bistatic=standard_bistatic) * (2 if fresh else 1)
                if on_frequency_complete is not None:
                    # Run parent-side only. A recovery worker has already verified
                    # its files and deliberately did not transfer the field arrays.
                    on_frequency_complete(frequency, value['result'])
                # Future objects retain their result even after it has been
                # transferred into the run's output collection.
                del value
            done.clear()
            while True:
                try:
                    frequency, done_count, total, message = messages.get_nowait()
                except queue.Empty:
                    break
                if frequency not in completed and frequency not in deferred:
                    fractions[frequency] = min(1., max(0., done_count/max(total, 1)))
            if progress:
                progress(int(1000*(len(completed)+sum(fractions.values()))), 1000*len(frequencies),
                         'Frequency sweep: {} of {} complete; {} workers active.'.format(len(completed), len(frequencies), len(running)))
        failed = False
    finally:
        _close(executor, stop, failed)
        messages.close()
        messages.join_thread()
    return dict(completed=[f for f in frequencies if f in completed], unsaved=unsaved,
                warnings=warnings, profiles=profiles, reused=len(existing),
                worker_peaks={key: max((p[key] for p in profiles if p.get(key) is not None), default=None)
                              for key in ('sampled_peak_process_rss_bytes', 'sampled_peak_process_tree_rss_bytes',
                                          'sampled_peak_process_tree_private_bytes')},
                pending=[f for f in frequencies if f not in completed],
                details=dict(mode='parallel', workers=workers, maximum_active_workers=peak_workers,
                             cpu_budget=slots, memory_budget_gib=budget,
                             peak_reserved_gib=peak_reserved, interpreter_reservation_gib=workers*WORKER_GIB,
                             peak_reserved_scratch_bytes=peak_scratch, units_deferred_for_scratch=scratch_failures,
                             units_lost_to_worker_failure=lost_workers,
                             units_deferred_for_memory=len(memory_deferrals),
                             memory_deferrals=[memory_deferrals[f] for f in frequencies if f in memory_deferrals]))
