"""One phase plan for CPU Dense admission and its execution choices.

Remote submissions keep the two-matrix forecast: the submitting host cannot
promise scratch space on a compute node. Each actual mesh replans locally.
Explicit memory storage, GPU, mixed precision and legacy HODLR keep their
existing conservative forecasts and fallback guards.
"""
import math
import os
from pathlib import Path
import tempfile

GIB = 1024**3
MIB = 1024**2
MODEL = 'dense_phase_v1'
# Twelve complex128 vectors of workspace per right-hand side.
RHS_BYTES_PER_DOF = 12 * 16


def current(dofs=None):
    from ghost_backend.execution.memory_budget import current as ledger
    owner = ledger()
    plan = owner.plan if owner is not None else None
    if plan and plan.get('model') == MODEL and (dofs is None or plan['system_dofs'] == dofs):
        return plan
    return None


def disk_backed_scratch(directory):
    """Do not buy a one-matrix RAM forecast with a RAM-backed temporary file."""
    try:
        if os.name == 'nt':
            import ctypes
            query = ctypes.windll.kernel32.GetDriveTypeW
            query.argtypes = [ctypes.c_wchar_p]
            query.restype = ctypes.c_uint
            return query(str(Path(directory).anchor)) not in (0, 1, 6)
        path = str(Path(directory).resolve())
        mounts = []
        for line in Path('/proc/self/mountinfo').read_text().splitlines():
            left, right = line.split(' - ', 1)
            mount = left.split()[4]
            for escaped, literal in ((r'\040', ' '), (r'\011', '\t'), (r'\012', '\n'), (r'\134', '\\')):
                mount = mount.replace(escaped, literal)
            if path == mount or path.startswith(mount.rstrip('/') + '/'):
                mounts.append((len(mount), right.split()[0]))
        return bool(mounts) and max(mounts)[1] not in ('tmpfs', 'ramfs', 'devtmpfs', 'hugetlbfs')
    except (OSError, ValueError, AttributeError):
        return False


def scratch_available(required, *, require_disk_backing=True):
    """Check writable spool capacity; a RAM discount also requires disk backing."""
    from ghost_backend.execution.options import temporary_directory
    from ghost_backend.linalg.residual_spool import require_spool_space
    try:
        directory = temporary_directory()
        if require_disk_backing and not disk_backed_scratch(directory):
            return False, 'scratch is RAM-backed or its backing filesystem is unknown'
        require_spool_space(required, directory)
        # A directory can exist but be unwritable. Recheck when creating the
        # real spool; disk availability is evidence, not a future reservation.
        with tempfile.TemporaryFile(prefix='ghost-scratch-check-', dir=directory):
            pass
        return True, None
    except (OSError, ValueError) as exc:
        return False, str(exc)


def _affordable_width(width, priced_bytes, capacity_bytes, dofs):
    column_bytes = RHS_BYTES_PER_DOF * dofs
    fixed_bytes = priced_bytes - width * column_bytes
    return min(width, (int(capacity_bytes) - fixed_bytes) // column_bytes)


def forecast(d, count, batch, assembly, solve, extra, eligible, submission=False, execution=False):
    from ghost_backend.execution.options import option, automatic_policy_requested
    from ghost_backend.twod.solver import _solve_memory_limit_gb
    from ghost_backend.linalg.residual_spool import ResidualSpool
    matrix = 16*d*d
    # Assembly and solve are phase peaks, not simultaneous. The process
    # baseline is explicit so live gates can credit it without crediting caches.
    overhead = int(extra) + 128*MIB
    storage = option('dense_residual_storage', 'auto')
    # Use the live limit, including owned-residency credit, not just the
    # original reservation: another process may have consumed RAM since then.
    capacity = None if submission else int(_solve_memory_limit_gb()*GIB)
    # Price the same lean plan before Automatic's headroom ranking and on
    # the actual mesh. Explicit storage requests retain their meaning.
    from ghost_backend.execution.policy import AUTOMATIC_MEMORY_MARGIN
    margin = AUTOMATIC_MEMORY_MARGIN if automatic_policy_requested() and storage == 'auto' else 0.
    target = int(capacity*(1.-margin)) if capacity is not None else None
    carried = None
    if execution and eligible and storage == 'auto':
        from ghost_backend.execution.selection import current_request_selection
        selection = current_request_selection() or {}
        matching = [record.get('backend_memory_plans', {}).get('dense', {})
                    for record in selection.get('meshes', ()) if record.get('unknowns') == d]
        disk = [plan for plan in matching if plan.get('residual_storage') == 'disk']
        if disk:
            carried = min(disk, key=lambda plan: plan['angle_batch_size'])
    scratch_ok, scratch_reason = False, None
    if eligible and not submission and storage != 'memory':
        scratch_ok, scratch_reason = scratch_available(matrix)
    row_count = min(d, max(ResidualSpool.min_block_rows, ResidualSpool.block_bytes//(16*d)))
    # One streaming buffer and one write conversion (not live together);
    # keep two buffers in the estimate as headroom for NumPy/BLAS products.
    spool_workspace = 2*16*d*row_count
    original_batch = batch

    def price(kind, width):
        execution = solve - RHS_BYTES_PER_DOF*d*(original_batch-width)
        if kind == 'disk':
            execution = execution-matrix+spool_workspace
        phases = dict(assembly=assembly+overhead, factorization=execution+overhead,
                      solve=execution+overhead)
        return phases, max(phases.values())

    if carried and not scratch_ok:
        raise MemoryError('Selected Dense disk residual plan is no longer available: '+str(scratch_reason))
    if carried:
        batch = min(batch, carried['angle_batch_size'])
    chosen = 'disk' if eligible and scratch_ok and (storage == 'disk' or carried) else 'memory'
    phases, peak = price(chosen, batch)
    initial_peak = price('memory', original_batch)[1]
    if eligible and target is not None and peak > target and storage == 'auto' and not carried:
        # Avoid spooling when a modest reduction keeps both matrices in RAM.
        # With no scratch, take any fitting width before refusing admission.
        affordable = _affordable_width(batch, phases['solve'], target, d)
        # copy_for_lu checks live RSS plus the LU copy, copy margin and
        # RHS workspace. Its margin can exceed the forecast's cache budget.
        # Do not narrow a batch for a RAM copy that already fails this test.
        from ghost_backend.linalg.residual_spool import COPY_MARGIN_BYTES
        copy_peak = (128*MIB + 2*matrix + max(COPY_MARGIN_BYTES, matrix//8)
                     + 64*MIB + RHS_BYTES_PER_DOF*d*batch)
        copy_width = _affordable_width(batch, copy_peak, capacity, d)
        if scratch_ok or copy_width >= 1:
            affordable = min(affordable, copy_width)
        if phases['assembly'] <= target and affordable >= (math.ceil(batch/2) if scratch_ok else 1):
            batch = affordable
        elif scratch_ok:
            chosen = 'disk'
        phases, peak = price(chosen, batch)
    if chosen == 'disk' and peak > target:
        # Every additional batch must reread the original. Use the widest
        # width within the target or the irreducible assembly peak.
        batch = max(1, _affordable_width(batch, phases['solve'], max(target, phases['assembly']), d))
        phases, peak = price(chosen, batch)
    constrained = bool(carried) or target is not None and initial_peak > target
    return dict(model=MODEL, system_dofs=d, matrix_bytes=matrix,
        peak_bytes=int(math.ceil(peak)), phase_bytes={k:int(v) for k,v in phases.items()},
        process_baseline_bytes=128*MIB, process_geometry_bytes=overhead,
        angle_batch_size=batch, requested_angle_batch_size=original_batch,
        residual_storage=chosen, residual_storage_requested=storage,
        residual_spool_workspace_bytes=spool_workspace if chosen == 'disk' else 0,
        # Explicit disk still writes the residual file on an unverified
        # backing filesystem; only the one-matrix RAM discount is withheld.
        temporary_disk_bytes=matrix if eligible and not submission and
            (chosen == 'disk' or storage == 'disk') else 0,
        scratch_checked=eligible and not submission and storage != 'memory',
        scratch_available=scratch_ok, scratch_failure=scratch_reason,
        submission_planning=bool(submission), capacity_bytes=capacity,
        selection_target_bytes=target, selection_margin_fraction=margin,
        selected_plan_carried=bool(carried),
        memory_recovery=constrained, assembly_tile=128 if constrained and eligible else 0,
        paired_assembly=False, partner_matrix_bytes=0,
        allow_optional_partner=((chosen == 'memory' and not constrained and storage != 'disk')
                                or (chosen == 'disk' and peak + matrix <= target)),
        forecast_is_hard_limit=False)


def pair(dofs, allowed):
    """Record the optional partner in the same plan used by execution."""
    plan = current(dofs)
    if plan is None:
        return allowed
    allowed = bool(allowed and plan['allow_optional_partner'])
    previous = plan['partner_matrix_bytes']
    target = plan.get('selection_target_bytes')
    if target is not None:
        allowed = allowed and plan['peak_bytes']-previous+plan['matrix_bytes'] <= target
    partner = plan['matrix_bytes'] if allowed else 0
    plan['phase_bytes'] = {k:v-previous+partner for k,v in plan['phase_bytes'].items()}
    plan.update(paired_assembly=allowed, partner_matrix_bytes=partner,
                peak_bytes=max(plan['phase_bytes'].values()))
    return allowed


def factor_workspace(dofs, width=None):
    """Bound the next RHS/residual work when a live factor allocation is admitted."""
    plan = current(dofs)
    if plan is None:
        return 0
    width = plan['angle_batch_size'] if width is None else width
    return 64*MIB + RHS_BYTES_PER_DOF*dofs*width + plan['residual_spool_workspace_bytes']


def admit_regional_matrices(dofs, count=1):
    """Check live headroom before allocating new regional Dense system arrays."""
    from ghost_backend.execution.options import automatic_policy_requested
    from ghost_backend.execution.selection import dense_retry_active
    recovery = dense_retry_active()
    plan = current(dofs) if not recovery and (automatic_policy_requested() or count > 1) else None
    ordinary_spool = plan is not None and plan['residual_storage'] == 'disk'
    if not recovery and not ordinary_spool:
        return
    from ghost_backend.execution.memory_budget import current as current_ledger
    from ghost_backend.execution.memory import release_free_heap
    ledger = current_ledger()
    if ledger is None:
        raise MemoryError('Dense recovery matrix allocation requires an active solve reservation.')
    matrix_bytes = 16 * dofs * dofs * count
    context = ('New regional Dense matrix allocation' if ordinary_spool else
               'New regional Dense recovery matrix allocation')

    def check(anticipate_spool):
        # The optional partner must not crowd out the admitted solve batch.
        extra = factor_workspace(dofs) if ordinary_spool and count > 1 else 0
        ledger.require_additional(matrix_bytes + extra, context, include_priced_baseline=True)
        if ordinary_spool and not ledger.shared_process:
            # Trim early if the final spool would lack room even at one RHS.
            # Assembly may release temporary pages. After trim, only refuse an
            # actual matrix allocation here; the final gate prices the spool.
            needed = matrix_bytes + (extra or (factor_workspace(dofs, width=1) if anticipate_spool else 0))
            available = _spool_headroom(0)
            # A peer can enroll while the OS is sampling the resident process.
            if needed > available and not ledger.shared_process:
                raise MemoryError(f'{context} requires {needed/GIB:.3f} GiB additional allocation; '
                                  f'{max(0., available/GIB):.3f} GiB is available before disk-backed LU.')

    try:
        check(anticipate_spool=True)
        return
    except MemoryError:
        pass
    release_free_heap()
    check(anticipate_spool=False)


def _spool_headroom(matrix_floor):
    from ghost_backend.twod.solver import _process_rss_bytes, _solve_memory_limit_gb
    from ghost_backend.compressed.worker_pool import retained_bytes
    resident = max(matrix_floor, _process_rss_bytes()) + retained_bytes()
    return _solve_memory_limit_gb(resident/GIB)*GIB-resident


def admit_spool(matrix):
    """Recheck current RAM before overwriting the only in-memory original."""
    plan = current(len(matrix))
    if plan is None:
        return
    available = _spool_headroom(matrix.nbytes)
    from ghost_backend.linalg.residual_spool import ResidualSpool
    n = len(matrix)
    rows = min(n, max(ResidualSpool.min_block_rows, ResidualSpool.block_bytes//(16*n)))
    needed = factor_workspace(n) + max(0, 32*n*rows-plan['residual_spool_workspace_bytes'])
    if available >= needed:
        return
    width = plan['angle_batch_size']
    affordable = _affordable_width(width, needed, available, n)
    if plan['residual_storage'] != 'disk' or affordable < 1:
        raise MemoryError('Dense disk residual workspace no longer fits the remaining solve RAM budget.')
    # Only a planned disk LU can change its width here. It runs this check
    # before forming a single RHS or overwriting its matrix.
    saved_bytes = (width - affordable) * RHS_BYTES_PER_DOF * n
    plan.setdefault('angle_batch_size_before_live_reduction', width)
    plan['angle_batch_size'] = affordable
    for phase in ('factorization', 'solve'):
        plan['phase_bytes'][phase] -= saved_bytes
    plan['peak_bytes'] = max(plan['phase_bytes'].values())


def assembly_tile_setting(default=0, planned=True):
    """Effective tile override, also part of retained-operator cache identities."""
    from ghost_backend.execution.options import option
    explicit = int(option('assembly_tile', default))
    plan = current() if planned else None
    return explicit if explicit > 0 else int(plan['assembly_tile']) if plan else 0
