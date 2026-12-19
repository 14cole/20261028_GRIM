"""Validated, serializable execution settings scoped to one solve."""
from contextlib import contextmanager, ExitStack, nullcontext
from functools import wraps
import inspect
import math
import ntpath
import os
import posixpath
from pathlib import Path
import sys
import tempfile
import threading
import time

from ghost_backend.execution.runtime import ScopedValue

DEFAULTS = {
    'version': 1,
    'factorization': 'dense',
    'mesh_strategy': 'global',
    'basis_order': 1,
    'mesh_grading': True,
    'enforce_mesh_density': True,
    'compressed_storage_mib': 2048,
    'ram_budget_gib': None,
    'temporary_directory': '',
    'assembly_threads': 1,
    'blas_threads': 1,
    'rhs_compression': 'auto',
    'angle_batch_size': 256,
    'assembly_tile': 0,
    'far_quadrature_order': 0,
    'far_grading': True,
    'dense_residual_storage': 'auto',
    'compressed_far_method': 'full',
}
# compressed_storage_mib 0 sizes compressed storage from the solve's RAM limit at run time.
AUTOMATIC_STORAGE_MIB = 0
# The automatic profile resolves assembly threads on the executing host (see
# effective_assembly_threads): the physical cores available to this process,
# bounded by the scheduler's per-solve CPU allocation when one is set (batch
# workers, whose per-unit counts the drivers compute).
EFFICIENT_DEFAULTS = dict(DEFAULTS, factorization='automatic', mesh_strategy='adaptive',
                          compressed_storage_mib=AUTOMATIC_STORAGE_MIB, assembly_threads='auto', blas_threads='auto')
# SMT siblings add no assembly throughput, tile parallelism saturates, and
# every thread is priced 128 MiB of workspace in the memory forecasts, so
# 'auto' never exceeds this many threads.
AUTOMATIC_ASSEMBLY_THREAD_LIMIT = 16
_ACTIVE = ScopedValue('ghost_execution_options', default=None)
_ASSEMBLY_ALLOCATION = ScopedValue('ghost_assembly_allocation', default=None)
_MEMORY_ALLOCATION = ScopedValue('ghost_memory_allocation', default=None)
_SERIAL_RESULT_ALLOWANCE = ScopedValue('ghost_serial_result_allowance', default=False)
_BLAS_LOCK = threading.RLock()
_BLAS_HOLD = threading.local()
_BLAS_EVENTS = ScopedValue('ghost_blas_events', default=None)
_PUBLIC_DEPTH = ScopedValue('ghost_public_execution_depth',default=0)
_AUTOMATIC_REQUEST = ScopedValue('ghost_automatic_backend_request', default=False)
_AUTOMATIC_POLICY = ScopedValue('ghost_automatic_backend_policy', default=False)
sheet_tile_retry = ScopedValue('ghost_sheet_tile_retry', default=None)
integrity_tile_retry = ScopedValue('ghost_integrity_tile_retry', default=None)
_FACTOR_EVIDENCE = ScopedValue('ghost_measured_factor_evidence', default=None)


def automatic_policy_requested():
    return _AUTOMATIC_POLICY.get()


def automatic_backend_requested():
    return _AUTOMATIC_REQUEST.get()

_ENV_FIELDS = {
    'GHOST_CPU_FACTORIZATION': 'factorization',
    'GHOST_COMPRESSED_STORAGE_MIB': 'compressed_storage_mib',
    'GHOST_CPU_RHS_COMPRESSION': 'rhs_compression',
    'GHOST_CPU_ANGLE_BATCH_SIZE': 'angle_batch_size',
    'GHOST_ASSEMBLY_THREADS': 'assembly_threads',
    'GHOST_ASSEMBLY_TILE': 'assembly_tile',
    'GHOST_FAR_QUAD_ORDER': 'far_quadrature_order',
    'GHOST_MAX_SOLVE_GB': 'ram_budget_gib',
}


def sheet_pairing():
    """Opt-in joint assembly of adjacent compressed sheet polarizations."""
    mode = os.environ.get('GHOST_HMATRIX_SHEET_PAIR', '').strip().lower() or 'separate'
    if mode not in ('separate', 'memory', 'disk'):
        raise ValueError('GHOST_HMATRIX_SHEET_PAIR must be separate, memory or disk.')
    return mode


def hmatrix_experiment():
    """Check launch spelling before a run chooses its linear backend."""
    mode = os.environ.get('GHOST_HMATRIX_EXPERIMENT', '').strip().lower() or 'standard'
    if mode not in ('standard', 'contact', 'weighted', 'both'):
        raise ValueError('GHOST_HMATRIX_EXPERIMENT must be standard, contact, weighted or both.')
    return mode


_COATING_POTENTIAL = ScopedValue('ghost_coating_potential', default=None)


def coating_potential():
    """Freeze the launch setting for an entire solve, including retries."""
    mode = _COATING_POTENTIAL.get()
    if mode is None:
        mode = os.environ.get('GHOST_2D_COATING_POTENTIAL', '').strip().lower() or 'standard'
        if mode not in ('standard', 'absorbing', 'core'):
            raise ValueError('GHOST_2D_COATING_POTENTIAL must be standard, absorbing or core.')
    return mode


def direct_flux_enabled():
    """Opt-in smooth W integration for finely resolved closed dielectric meshes."""
    flag = os.environ.get('GHOST_2D_DIRECT_FLUX', '').strip() or '0'
    if flag not in ('0', '1'):
        raise ValueError('GHOST_2D_DIRECT_FLUX must be 0 or 1.')
    return flag == '1'


def hmatrix_compact_sampling():
    """Opt in to reusing the disposable row stack for pivoted QR."""
    mode = os.environ.get('GHOST_HMATRIX_COMPACT_SAMPLING', '').strip() or '0'
    if mode not in ('0', '1'):
        raise ValueError('GHOST_HMATRIX_COMPACT_SAMPLING must be 0 or 1.')
    return mode == '1'


def hmatrix_projection_check():
    """Optional independent check of the final far-list transformation."""
    mode = os.environ.get('GHOST_HMATRIX_PROJECTION_CHECK', '').strip() or '0'
    if mode not in ('0', '1'):
        raise ValueError('GHOST_HMATRIX_PROJECTION_CHECK must be 0 or 1.')
    return mode == '1'


def validate_options(value):
    """Return a complete independent JSON record; reject unsupported values."""
    hmatrix_experiment()
    hmatrix_projection_check()
    hmatrix_compact_sampling()
    direct_flux_enabled()
    coating_potential()
    sheet_pairing()
    # Older saved GUI profiles included this disabled experimental setting.
    # Normalize those profiles, but never silently accept a request to reuse.
    if isinstance(value, dict) and 'frequency_preconditioner' in value:
        if value['frequency_preconditioner'] != 'off':
            raise ValueError('Frequency preconditioner reuse has been removed. '
                             'Remove frequency_preconditioner from execution settings.')
        value = {key: item for key, item in value.items() if key != 'frequency_preconditioner'}
    if not isinstance(value, dict) or set(value) - set(DEFAULTS):
        raise ValueError('Execution settings must contain supported fields only.')
    result = dict(DEFAULTS)
    result.update(value)
    if type(result['version']) is not int or result['version'] != 1:
        raise ValueError('Unsupported execution settings version.')
    if result['factorization'] not in ('dense', 'hierarchical', 'auto', 'compressed', 'adaptive', 'automatic'):
        raise ValueError('Choose automatic, dense, hierarchical, auto, compressed, or adaptive factorization.')
    if type(result['basis_order']) is not int or result['basis_order'] not in (1, 2, 3):
        raise ValueError('Boundary polynomial degree must be 1, 2 or 3.')
    if result['mesh_strategy'] not in ('global', 'local', 'adaptive'):
        raise ValueError('Mesh strategy must be global, local or adaptive.')
    for key in ('mesh_grading', 'enforce_mesh_density'):
        if type(result[key]) is not bool:
            raise ValueError('{} must be true or false.'.format(key))
    if result['rhs_compression'] not in ('off', 'auto', 'on'):
        raise ValueError('RHS compression must be off, auto, or on.')
    if result['dense_residual_storage'] not in ('auto', 'memory', 'disk'):
        raise ValueError('Dense residual storage must be auto, memory, or disk.')
    if result['compressed_far_method'] not in ('full', 'verified_cur'):
        raise ValueError('Compressed far method must be full or verified_cur (experimental).')
    storage = result['compressed_storage_mib']
    if type(storage) is not int or not (storage == AUTOMATIC_STORAGE_MIB or 16 <= storage <= 1048576):
        raise ValueError('compressed_storage_mib must be 0 for automatic or an integer from 16 to 1048576.')
    for key, lower, upper in [('angle_batch_size', 1, 256),
                              ('assembly_tile', 0, 65536), ('far_quadrature_order', 0, 64)]:
        number = result[key]
        if type(number) is not int or not lower <= number <= upper:
            raise ValueError('{} must be an integer from {} to {}.'.format(key, lower, upper))
    threads = result['assembly_threads']
    if threads != 'auto' and (type(threads) is not int or not 1 <= threads <= 1024):
        raise ValueError('Assembly threads must be auto or an integer from 1 to 1024.')
    threads = result['blas_threads']
    if threads != 'auto' and (type(threads) is not int or not 1 <= threads <= 1024):
        raise ValueError('BLAS threads must be auto or an integer from 1 to 1024.')
    ram = result['ram_budget_gib']
    if ram is not None and (type(ram) not in (int, float) or not math.isfinite(ram) or ram <= 0):
        raise ValueError('RAM budget must be positive GiB or null for available memory.')
    if type(result['far_grading']) is not bool:
        raise ValueError('Far grading must be true or false.')
    directory = result['temporary_directory']
    if not isinstance(directory, str) or any(c in directory for c in '\r\n\x00'):
        raise ValueError('Temporary directory must be a path string.')
    if directory and not (os.path.isabs(directory) or ntpath.isabs(directory)):
        raise ValueError('Temporary directory must be absolute or empty for the system temporary directory.')
    return result


def efficient_defaults():
    """Return the automatic run profile.

    Thread counts are ``'auto'`` so that a serialized profile (a GUI request,
    a batch manifest built on a login node) is resolved on the host that runs
    the solve; an integer count is still bounded by this host's CPU count.
    """
    values = dict(EFFICIENT_DEFAULTS)
    cores = max(1, os.cpu_count() or 1)
    for key in ('assembly_threads',):
        if values[key] != 'auto':
            values[key] = min(values[key], cores)
    return values


_PSUTIL_MISSING = False
_PSUTIL_IMPORT_LOCK = threading.Lock()


def _optional_psutil():
    """Avoid repeatedly searching for an absent optional package.

    Only module absence is cached, never CPU counts or affinity. An already
    loaded module (including one loaded after an earlier miss) takes priority.
    Other import failures remain retryable and keep the native fallback.
    """
    global _PSUTIL_MISSING
    if 'psutil' in sys.modules:
        return sys.modules['psutil']
    if _PSUTIL_MISSING:
        return None
    with _PSUTIL_IMPORT_LOCK:
        if 'psutil' in sys.modules:
            return sys.modules['psutil']
        if _PSUTIL_MISSING:
            return None
        try:
            import psutil
        except ModuleNotFoundError as exc:
            if exc.name == 'psutil':
                _PSUTIL_MISSING = True
            return None
        except Exception:
            return None
        return psutil


def _usable_logical_cpus():
    """Logical CPUs this process may use: affinity mask and SLURM task allocation."""
    count = os.cpu_count() or 1
    if hasattr(os, 'sched_getaffinity'):
        try:
            count = min(count, len(os.sched_getaffinity(0)))
        except OSError:
            pass
    else:
        # Windows has no sched_getaffinity. Respect a restricted desktop/job
        # affinity too, while keeping psutil optional for headless installs.
        affinity = None
        try:
            psutil = _optional_psutil()
            if psutil is not None:
                affinity = psutil.Process().cpu_affinity()
        except Exception:
            pass
        if affinity:
            count = min(count, len(affinity))
        elif os.name == 'nt':
            try:
                import ctypes
                kernel = ctypes.windll.kernel32
                kernel.GetCurrentProcess.restype = ctypes.c_void_p
                kernel.GetProcessAffinityMask.argtypes = (ctypes.c_void_p,
                    ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t))
                process_mask, system_mask = ctypes.c_size_t(), ctypes.c_size_t()
                if kernel.GetProcessAffinityMask(kernel.GetCurrentProcess(),
                        ctypes.byref(process_mask), ctypes.byref(system_mask)) and process_mask.value:
                    count = min(count, bin(process_mask.value).count('1'))
            except (AttributeError, OSError):
                pass
    for name in ('SLURM_CPUS_PER_TASK', 'SLURM_CPUS_ON_NODE'):
        raw = os.environ.get(name, '').strip()
        if raw.isdigit() and int(raw) > 0:
            count = min(count, int(raw))
            break
    return max(1, int(count))


_PHYSICAL_CORES = []


def physical_core_count():
    """Physical cores of this host (psutil), else the logical CPU count."""
    if not _PHYSICAL_CORES:
        count = None
        try:
            psutil = _optional_psutil()
            if psutil is not None:
                count = psutil.cpu_count(logical=False)
        except Exception:
            count = None
        _PHYSICAL_CORES.append(max(1, int(count or os.cpu_count() or 1)))
    return _PHYSICAL_CORES[0]


def host_assembly_threads():
    """'auto' assembly threads on this host (before any scheduler allocation).

    The physical core count, bounded by the logical CPUs this process may use
    (affinity mask, SLURM task allocation) and by
    ``AUTOMATIC_ASSEMBLY_THREAD_LIMIT``.  The solve's BLAS pool stays at its
    reservation (``blas_thread_reservation``) while assembly threads run.
    """
    return max(1, min(physical_core_count(), _usable_logical_cpus(), AUTOMATIC_ASSEMBLY_THREAD_LIMIT))


# Every 2D GUI and batch run uses the automatic profile: the backend, mesh and
# polynomial degree are chosen per solve; numerical precision stays double.
AUTOMATIC_SOLVER_METHOD = 'auto'
AUTOMATIC_LU_PRECISION = 'double'


def automatic_options(ram_budget_gib=None):
    """The single 2D run profile, optionally bounded by a per-solve RAM budget."""
    values = efficient_defaults()
    if ram_budget_gib is not None:
        values['ram_budget_gib'] = float(ram_budget_gib)
    return validate_options(values)


def automatic_run(scattering='monostatic', ram_budget_gib=None):
    """Solver method, LU precision and execution settings for a 2D run.

    Automatic backend and mesh selection are available for monostatic runs.
    Bistatic defaults to Dense with global sizing.
    """
    options = automatic_options(ram_budget_gib)
    if scattering == 'monostatic':
        return dict(solver_method=AUTOMATIC_SOLVER_METHOD, lu_precision=AUTOMATIC_LU_PRECISION,
                    execution_options=options)
    if scattering != 'bistatic':
        raise ValueError('Scattering must be monostatic or bistatic.')
    options = validate_options(dict(options, factorization='dense', mesh_strategy='global'))
    return dict(solver_method='direct', lu_precision=AUTOMATIC_LU_PRECISION, execution_options=options)


def from_environment(defaults=None):
    """Capture launch defaults once, for callers without an explicit profile."""
    values = validate_options(defaults if defaults is not None else {})
    for name, key in _ENV_FIELDS.items():
        raw = os.environ.get(name, '').strip()
        if not raw:
            continue
        if key == 'ram_budget_gib':
            values[key] = float(raw)
        elif key in ('factorization', 'rhs_compression') or (key == 'assembly_threads' and raw == 'auto'):
            values[key] = raw.lower()
        else:
            values[key] = int(raw)
    explicit_blas = os.environ.get('OPENBLAS_NUM_THREADS', '') or os.environ.get('MKL_NUM_THREADS', '')
    if explicit_blas:
        values['blas_threads'] = int(explicit_blas)
    values['far_grading'] = os.environ.get('GHOST_FAR_GRADED', '1') != '0'
    return validate_options(values)


def current_options():
    """Return a copy of the active settings, or None outside a configured run."""
    value = _ACTIVE.get()
    return dict(value) if value is not None else None


def option(name, fallback=None):
    active = _ACTIVE.get()
    return active[name] if active is not None else fallback


def effective_assembly_threads(fallback=1):
    """Resolve requested concurrency against the scheduler's CPU allocation.

    ``'auto'`` is this host's physical cores (``host_assembly_threads``),
    bounded by the allocation when one is set: a batch worker runs with at
    most the per-unit count its driver computed, so concurrent units never
    oversubscribe the node, and a lone unit handed every logical CPU still
    uses no more threads than physical cores.  An integer request is capped
    by the allocation.
    """
    active = _ACTIVE.get()
    if active is None:
        return min(max(1, int(fallback)), allocated_cpu_budget())
    requested = active['assembly_threads']
    allocation = allocated_cpu_budget()
    if requested == 'auto':
        host = host_assembly_threads()
        return min(allocation, host)
    return min(requested, allocation)


def allocated_memory_budget():
    return _MEMORY_ALLOCATION.get()


def has_memory_booking():
    """A worker or caller owns this grant. Serial result accounting does not book a worker."""
    return allocated_memory_budget() is not None and not _SERIAL_RESULT_ALLOWANCE.get()


def allocated_cpu_budget():
    """Usable affinity/SLURM CPUs, bounded by this solve's reservation."""
    usable = _usable_logical_cpus()
    return max(1, min(usable, int(_ASSEMBLY_ALLOCATION.get() or usable)))


def _quota_cpu_budget(cores, membership='/proc/self/cgroup', root='/sys/fs/cgroup'):
    """Bound this allocation by its Linux CPU bandwidth, including ancestor limits."""
    if not sys.platform.startswith('linux'):
        return cores
    try:
        groups = Path(membership).read_text().splitlines()
    except OSError:
        return cores
    for group in groups:
        fields = group.split(':', 2)
        if len(fields) != 3:
            continue
        _, controllers, relative = fields
        if controllers == '':
            mounts = (Path(root),)
        elif 'cpu' in controllers.split(','):
            mounts = (Path(root, 'cpu'), Path(root, controllers))
        else:
            continue
        for mount in mounts:
            # Also inspect ancestors. A leaf may say "max" while its parent
            # limits the whole group. Namespaced mounts expose the limit at root.
            leaf = mount / posixpath.normpath('/' + relative.lstrip('/')).lstrip('/')
            for directory in (leaf, *leaf.parents):
                try:
                    if controllers:
                        quota = int((directory / 'cpu.cfs_quota_us').read_text())
                        period = int((directory / 'cpu.cfs_period_us').read_text())
                    else:
                        quota, period = map(int, (directory / 'cpu.max').read_text().split())
                    if quota > 0 and period > 0:
                        cores = min(cores, max(1, quota // period))
                except (OSError, ValueError):
                    pass
                if directory == mount:
                    break
    return cores


def fresh_cpu_budget(*, interactive=False):
    """Logical slots within affinity, scheduler, inherited grant and OS quota."""
    allocated = _quota_cpu_budget(allocated_cpu_budget())
    return max(1, allocated - 1) if interactive else allocated


def process_pool_width(requested):
    """ProcessPoolExecutor can wait on at most 61 worker handles on Windows."""
    return min(61, requested) if sys.platform == 'win32' else requested


@contextmanager
def cpu_allocation_scope(cpus):
    """Temporarily lend part of a CPU reservation without changing the profile."""
    count = min(allocated_cpu_budget(), max(1, int(cpus)))
    with _ASSEMBLY_ALLOCATION.override(count):
        yield count


@contextmanager
def memory_allocation_scope(memory_gib, *, serial_result_allowance=False):
    """Bound one solve's RAM; accounting for retained results preserves any outer booking."""
    if memory_gib is None:
        yield allocated_memory_budget()
        return
    memory = float(memory_gib)
    if not math.isfinite(memory) or memory <= 0.0:
        raise ValueError('Allocated solve memory must be positive and finite.')
    inherited = allocated_memory_budget()
    if inherited is not None:
        memory = min(memory, inherited)
    serial = serial_result_allowance and not has_memory_booking()
    with _MEMORY_ALLOCATION.override(memory), _SERIAL_RESULT_ALLOWANCE.override(serial):
        yield memory


def blas_core_budget():
    """Threads for dense linear algebra: the CPU allocation, at most the physical cores.

    OpenBLAS on the SMT threads of an 8-core, 16-thread host was slower for
    LU (complex N = 8,000: 3.06 s on 16 threads against 2.19 s on 8) and
    pathological for products of fewer than about 256 rows: 0.5 to 2.1 s
    against 1.4 to 3.7 ms on 8 threads (a disk-spooled residual, 47-row
    blocks, took over 20 minutes instead of seconds).
    """
    return max(1, min(allocated_cpu_budget(), physical_core_count()))


_POOL_BLAS_LOCK = threading.Lock()
_POOL_BLAS_USERS = 0
_POOL_BLAS_LIMITS = None


@contextmanager
def single_thread_blas():
    """BLAS on one thread while a pool of Python threads issues BLAS calls.

    OpenBLAS's threaded server (0.3.31, pthreads layer, Windows) faulted with
    an access violation in its own threads when eight far-tile threads issued
    multithreaded products at once: a streamed BoR range rebuilt inside a mode
    worker, whose BLAS share was two threads, crashed the process in two of
    three 5 GHz dielectric solves and in the first of a series of smaller ones,
    and never with one BLAS thread.  Such pools already occupy the cores, so
    their calls lose nothing on one thread.  Sections may nest and overlap
    across threads: the first to start sets the process-wide limit, the last
    to finish restores the limits it found.
    """
    global _POOL_BLAS_USERS, _POOL_BLAS_LIMITS
    with _POOL_BLAS_LOCK:
        if _POOL_BLAS_USERS == 0:
            from ghost_backend.execution.thread_control import threadpool_info, threadpool_limits
            threaded = any(int(pool.get('num_threads') or 1) > 1 for pool in threadpool_info()
                           if pool.get('user_api') == 'blas')
            _POOL_BLAS_LIMITS = threadpool_limits(limits=1, user_api='blas') if threaded else None
        _POOL_BLAS_USERS += 1
    try:
        yield
    finally:
        with _POOL_BLAS_LOCK:
            _POOL_BLAS_USERS -= 1
            if _POOL_BLAS_USERS == 0:
                limits, _POOL_BLAS_LIMITS = _POOL_BLAS_LIMITS, None
                if limits is not None:
                    limits.restore_original_limits()


def blas_thread_reservation(options=None):
    """Initial BLAS pool and batch CPU reservation; auto may borrow idle assembly cores."""
    value = (options or current_options() or DEFAULTS)['blas_threads']
    return min(2 if value == 'auto' else int(value), allocated_cpu_budget())


def environment_value(name, default=''):
    """Read a captured solver setting, with launch-environment compatibility."""
    active = _ACTIVE.get()
    if active is not None:
        if name == 'GHOST_DENSE_BACKEND':
            return 'cpu'
        key = _ENV_FIELDS.get(name)
        if key is not None:
            value = active[key]
            return '' if value is None else str(value)
    return os.environ.get(name, default)


def validate_for_run(options, method='direct', precision='double', scattering='monostatic', kind='2d', *, certified=False):
    value = validate_options(options)
    mode = value['factorization']
    if value['basis_order'] > 1 and kind != '2d':
        raise ValueError('Higher polynomial orders are available only for 2D solves.')
    if value['mesh_strategy'] == 'adaptive' and (kind != '2d' or scattering != 'monostatic'):
        raise ValueError('Adaptive polynomial meshing supports 2D monostatic runs only.')
    if scattering == 'bistatic' and mode == 'compressed':
        if (kind != '2d' or certified or value['mesh_strategy'] != 'global'
                or method not in ('direct', 'auto') or precision != 'double'):
            raise ValueError('Bistatic Compressed requires Solve specified mesh with global sizing and double-precision CPU execution.')
        return value
    if scattering == 'bistatic' and value['basis_order'] > 1:
        if certified:
            raise ValueError('Checked bistatic solves require Dense P1. Select Solve specified mesh to use P2 or P3.')
        if value['mesh_strategy'] != 'global' or mode != 'dense' or precision != 'double':
            raise ValueError('For bistatic P2 or P3, select Solve specified mesh with global sizing and double-precision Dense or Compressed.')
    if value['mesh_strategy'] == 'local' and (kind != '2d' or scattering != 'monostatic'):
        raise ValueError('Local material meshing supports 2D monostatic runs only.')
    if kind != '2d' and mode != 'dense':
        raise ValueError('Hierarchical and compressed selections apply to the 2D solver only.')
    if mode != 'dense' and (precision != 'double' or scattering != 'monostatic'):
        raise ValueError('Hierarchical and compressed runs require monostatic scattering and double precision.')
    if mode in ('compressed', 'adaptive', 'automatic') and method not in ('auto','experimental_cpu'):
        raise ValueError('Compressed assembly requires CPU streaming kernel evaluation.')
    if method == 'experimental_cpu' and (precision != 'double' or scattering != 'monostatic'):
        raise ValueError('CPU streaming requires monostatic scattering and double precision.')
    return value


def temporary_directory():
    """Return and check the configured local directory for compressed spooling."""
    directory = option('temporary_directory', '') or tempfile.gettempdir()
    path = Path(directory)
    if not path.is_absolute() or not path.is_dir():
        raise ValueError('Temporary directory is not available on this host: {}'.format(directory))
    return str(path)


@contextmanager
def _held_blas_lock():
    """Hold ``_BLAS_LOCK`` and record that this thread does."""
    with _BLAS_LOCK:
        _BLAS_HOLD.depth = getattr(_BLAS_HOLD, 'depth', 0) + 1
        try:
            yield
        finally:
            _BLAS_HOLD.depth -= 1


def blas_lock_held():
    """True while the calling thread holds the process BLAS lock.

    A solve needs that lock for its linear algebra.  A thread that holds it,
    for example from ``execution_scope(limit_blas=True)`` around a public
    solve, must therefore never wait for another solve to finish.
    """
    return getattr(_BLAS_HOLD, 'depth', 0) > 0


@contextmanager
def execution_scope(value, limit_blas=False, assembly_threads=None, memory_budget_gib=None):
    """Restore settings after completion or failure; optionally control native BLAS."""
    checked = validate_options(value)
    allocation = assembly_threads if assembly_threads is not None else _ASSEMBLY_ALLOCATION.get()
    if allocation is not None:
        allocation = max(1, int(allocation))
        inherited_allocation = _ASSEMBLY_ALLOCATION.get()
        if inherited_allocation is not None:
            allocation = min(allocation, inherited_allocation)
    memory=memory_budget_gib if memory_budget_gib is not None else _MEMORY_ALLOCATION.get()
    if memory is not None and (not math.isfinite(memory) or memory <= 0):
        raise ValueError('Allocated solve memory must be positive and finite.')
    inherited_memory=_MEMORY_ALLOCATION.get()
    if inherited_memory is not None:
        memory=min(memory,inherited_memory)
    serial = _SERIAL_RESULT_ALLOWANCE.get() and memory_budget_gib is None
    with _COATING_POTENTIAL.override(coating_potential()), \
            _ACTIVE.override(checked), _ASSEMBLY_ALLOCATION.override(allocation), _MEMORY_ALLOCATION.override(memory), \
            _SERIAL_RESULT_ALLOWANCE.override(serial), _AUTOMATIC_POLICY.override(_AUTOMATIC_POLICY.get() or checked['factorization'] == 'automatic'):
        if not limit_blas:
            yield checked
            return
        import numpy
        import scipy.linalg
        from ghost_backend.execution.thread_control import threadpool_limits
        with _held_blas_lock():
            with threadpool_limits(limits=blas_thread_reservation(checked), user_api='blas'):
                yield checked


@contextmanager
def linear_algebra_threads(matrix_size=None):
    """Honor explicit caps; auto uses matrix size within the solve's CPU allocation."""
    active = _ACTIVE.get()
    if active is None:
        yield None
        return
    setting = active['blas_threads']
    if setting == 'auto':
        n = max(0, int(matrix_size or 0))
        desired = 1 if n <= 256 else 4 if n <= 1024 else 8 if n <= 2048 else blas_core_budget()
        desired = min(desired, blas_core_budget())
    else:
        desired = int(setting)
    target = min(desired, allocated_cpu_budget())
    from ghost_backend.execution.thread_control import threadpool_info, threadpool_limits
    with _held_blas_lock():
        with threadpool_limits(limits=target, user_api='blas'):
            events = _BLAS_EVENTS.get()
            if events is not None:
                events.append(dict(matrix_size=matrix_size, policy=setting, requested_threads=target,
                    pools=[{key: row.get(key) for key in ('internal_api', 'prefix', 'num_threads')}
                           for row in threadpool_info() if row.get('user_api') == 'blas']))
            yield target


def factor_blas_threads(function):
    """Apply a factor's small-product policy within the requested BLAS cap.

    Hold the same process-wide lock as ordinary linear algebra. Nested scopes
    restore their caller's limits even after a rejected solve or cancellation.
    """
    @wraps(function)
    def call(factor, *args, **kwargs):
        if getattr(factor, 'small_product_blas_threads', None) == 1:
            with _held_blas_lock(), single_thread_blas():
                return function(factor, *args, **kwargs)
        return function(factor, *args, **kwargs)
    return call


def configured_execution(function):
    """Accept execution_options at public solver entry points."""
    signature = inspect.signature(function)
    def invoke_configured(args, kwargs, admission=None):
        execution_start=time.perf_counter()
        def admit(value, arguments):
            nonlocal execution_start
            if admission is None:
                return  # Nested calls share their outer request's ledger.
            from ghost_backend.execution.memory_budget import scope as memory_scope, reservation_caps
            # Use the already resolved profile and the live gate's cap logic.
            # A profile's explicit None masks the launch cap; the scheduler
            # reservation remains a hard upper bound in every case.
            with _ACTIVE.override(value):
                wanted = min(reservation_caps().values(), default=None)
            started = time.perf_counter()
            admission.enter_context(memory_scope(arguments.get('abort_event'), wanted_gib=wanted))
            # Queueing time must not become numerical timing-history evidence.
            execution_start += time.perf_counter()-started
        requested = kwargs.pop('execution_options', None)
        inherited = current_options()
        # Public convenience spelling; internally retain the existing CPU
        # kernel/field lifecycle, with an explicitly matrix-free factorization.
        supplied=signature.bind(*args,**kwargs)
        # Normalize at the public boundary before planners or nested solves use
        # sequence truth tests. Keep dimensionality and finite-value validation.
        import numpy as np
        for name in ('frequencies_ghz','elevations_deg','incidence_angles_deg','observation_angles_deg'):
            if name not in supplied.arguments or supplied.arguments[name] is None:
                continue
            raw=np.asarray(supplied.arguments[name])
            if raw.ndim != 1 or raw.dtype.kind not in 'iuf':
                raise ValueError('{} must be a one-dimensional real numeric sequence.'.format(name))
            supplied.arguments[name]=raw.tolist()
        args,kwargs=supplied.args,supplied.kwargs
        method_parameter=signature.parameters.get('solver_method')
        public_method=str(supplied.arguments.get('solver_method',method_parameter.default if method_parameter else '')).strip().lower()
        automatic=public_method=='auto' and 'monostatic' in function.__name__
        if automatic:
            from ghost_backend.linalg.refined_lu import requested_precision
            if requested is not None and not isinstance(requested,dict):
                raise ValueError('Execution settings must be an object.')
            if inherited is None:
                # Explicit old profiles and launch overrides retain their meaning.
                base=from_environment()
                if not os.environ.get('GHOST_CPU_FACTORIZATION','').strip():
                    base['factorization']='automatic' if requested_precision()=='double' else 'dense'
                if requested is None and not os.environ.get('GHOST_ASSEMBLY_THREADS','').strip():
                    # A bare automatic request runs on the host's physical cores,
                    # as the GUI and batch profiles do (the former one-thread
                    # default made a direct API solve 4x slower than the GUI's).
                    base['assembly_threads']='auto'
                    base['blas_threads']='auto'
                if requested is None or 'mesh_strategy' not in requested:
                    base['mesh_strategy']='adaptive'
                requested=dict(base,**(requested or {}))
            supplied.arguments['solver_method']='experimental_cpu' if requested_precision()=='double' else 'direct'
            if requested_precision()!='double' and inherited is None and requested['factorization'] in ('adaptive', 'automatic'):
                requested['factorization']='dense'
            if 'max_panels' in signature.parameters and 'max_panels' not in supplied.arguments:
                supplied.arguments['max_panels']=100_000
            args,kwargs=supplied.args,supplied.kwargs
        if requested is not None and inherited is not None and validate_options(requested) != inherited:
            raise ValueError('A nested solve must use the active execution settings.')
        value = requested if requested is not None else inherited
        if value is None:
            launch_mode = os.environ.get('GHOST_CPU_FACTORIZATION', '').strip().lower()
            if launch_mode in ('adaptive', 'automatic') or (launch_mode == 'compressed' and 'bistatic' in function.__name__):
                value = from_environment()
        if value is None:
            admit(None, supplied.arguments)
            return function(*args, **kwargs)
        bound = signature.bind(*args, **kwargs)
        bound.apply_defaults()
        from ghost_backend.linalg.refined_lu import requested_precision
        value = validate_for_run(value, method=bound.arguments.get('solver_method', 'direct'),
                         precision=requested_precision(),
                         scattering='bistatic' if 'bistatic' in function.__name__ else 'monostatic',
                         certified='certified' in function.__name__)
        admit(value, bound.arguments)
        # Keep one public memory ledger, but plan and retry each complete
        # VV/HH unit separately. Nested, certified and fixed profiles retain
        # their existing request and admission boundaries.
        if (admission is not None and automatic and value['factorization'] == 'automatic'
                and function.__name__ == 'solve_monostatic_rcs_2d'
                and len(bound.arguments['frequencies_ghz']) > 1):
            from ghost_backend.execution.frequency_retry import solve_frequencies
            with execution_scope(value, limit_blas=requested is not None and inherited is None):
                return solve_frequencies(invoke_configured, bound.arguments, value)
        timing_key=None
        # Historical timing-based backend/factor selection is retained only for
        # explicitly requested legacy adaptive profiles. Fixed modes do not read
        # or write timing history and cannot silently change the user's backend.
        if (_PUBLIC_DEPTH.get()==1 and 'monostatic' in function.__name__
                and value['factorization'] == 'adaptive'):
            from ghost_backend.execution.timing_history import request_key
            try:
                with execution_scope(value):
                    timing_key=request_key(bound.arguments,value,function.__name__)
            except (OSError,TypeError,ValueError):
                pass  # Optional timing evidence never replaces input validation.
        timing_entries=None
        if timing_key is not None and _PUBLIC_DEPTH.get()==1:
            from ghost_backend.execution.timing_history import read, MAX_AGE, with_factor_choices
            from ghost_backend.execution.factor_timing import choices
            from ghost_backend.linalg.crossover import install
            from ghost_backend.execution.selection import current_batch_selection
            timing_entries=read()
            factor_choices,factor_evidence=choices(timing_key,timing_entries,MAX_AGE)
            # A batch reservation was priced outside this request scope. Keep
            # its original factor policy rather than introduce a larger LU
            # workspace without repricing that already admitted worker plan.
            if current_batch_selection() is None and not os.environ.get('GHOST_HIERARCHICAL_MIN_UNKNOWNS'):
                install(factor_choices)
                _FACTOR_EVIDENCE.get().update(factor_evidence)
                timing_key=with_factor_choices(timing_key,factor_choices)
        selection = None
        requested_value = value
        if value['factorization'] in ('adaptive', 'automatic'):
            if 'cfie_alpha' in bound.arguments:
                from ghost_backend.twod.solver import _validate_disabled_2d_cfie_alpha
                _validate_disabled_2d_cfie_alpha(bound.arguments['cfie_alpha'])
            from ghost_backend.execution.selection import select_backend, current_batch_selection
            selection = current_batch_selection()
            batch_planned=selection is not None
            if selection is None:
                planning_start=time.perf_counter()
                selection = select_backend(bound.arguments, value, certified='certified' in function.__name__)
                selection['planning_seconds']=time.perf_counter()-planning_start
            if timing_key is not None:
                from ghost_backend.execution.timing_history import adjust
                selection=adjust(selection,timing_key,batch=batch_planned,entries=timing_entries)
            value = dict(value, factorization=selection['selected'],
                         angle_batch_size=min(value['angle_batch_size'],
                                              selection.get('angle_batch_size', value['angle_batch_size'])))
        if ('monostatic' in function.__name__ and bound.arguments.get('solver_method') == 'auto'
                and value['factorization'] == 'compressed'):
            bound.arguments['solver_method']='experimental_cpu'
            args,kwargs=bound.args,bound.kwargs
        def invoke():
            from ghost_backend.execution.policy import layer_lu_attempt
            nonlocal value,selection
            from ghost_backend.execution.errors import BackendNumericalError, OperatorIntegrityError
            from ghost_backend.execution.selection import request_selection_scope, current_request_selection
            from numpy.linalg import LinAlgError
            failures=[]
            modes=[value['factorization']]+(selection.get('retry_order',[]) if selection else [])
            attempts = [(mode, None, None) for mode in modes]
            integrity_cause = None
            configured_threads = value['assembly_threads']
            # The forecast of this request (its candidate meshes, priced and
            # admitted) is visible to the adaptive controller, which would
            # otherwise rebuild and re-price the same meshes per candidate step.
            forecast=selection if selection is not None and selection.get('meshes') else current_request_selection()
            # A failed correction or integrity check can occur after angles were
            # projected. Replay the request with a fresh assembly session so no
            # partial fields, adaptive indicators or shared TM operator survive.
            for index, (mode, tile_reason, retry) in enumerate(attempts):
                # With automatic worker sizing, leave more of the reservation
                # for retained tiles and the inverse. Honor explicit limits.
                serial = tile_reason is not None and configured_threads == 'auto'
                value = dict(value, factorization=mode,
                             assembly_threads=1 if serial else configured_threads)
                retry_scope = retry.override(tile_reason) if retry is not None else nullcontext()
                attempt_start=time.perf_counter()
                try:
                    with (execution_scope(value), request_selection_scope(forecast),
                          layer_lu_attempt(selection, mode), retry_scope):
                        result=function(*args,**kwargs)
                except (MemoryError, BackendNumericalError, LinAlgError, OperatorIntegrityError) as exc:
                    if selection is None:
                        raise
                    if (mode == 'compressed' and automatic_policy_requested()
                            and _PUBLIC_DEPTH.get() == 1 and tile_reason is None):
                        from ghost_backend.compressed.hmatrix import SheetCorrectionRejected
                        if isinstance(exc, (SheetCorrectionRejected, OperatorIntegrityError)):
                            if isinstance(exc, OperatorIntegrityError):
                                import warnings
                                # Keep the original error without a traceback that
                                # would pin the failed operator through the retry.
                                integrity_cause = OperatorIntegrityError(str(exc))
                                reason = 'OperatorIntegrityError: ' + str(exc)
                                warnings.warn('Discarding the damaged operator and replaying the request. '
                                              + reason, RuntimeWarning, stacklevel=2)
                                retry = integrity_tile_retry
                            else:
                                reason = 'HMatrixRejected: ' + str(exc)
                                retry = sheet_tile_retry
                            # Keep all remaining admitted candidates (including
                            # dense LU) ahead of the more expensive tile replay.
                            # Never add an unpriced dense attempt or repeat it.
                            attempts.append(('compressed', reason, retry))
                    if index == len(attempts)-1:
                        if integrity_cause is not None:
                            raise exc from integrity_cause
                        raise
                    failures.append(dict(backend=mode,error=type(exc).__name__,message=str(exc),
                                         wall_seconds=time.perf_counter()-attempt_start))
                else:
                    if failures:
                        selection=dict(selection,initial_selection=selection['selected'],selected=mode,
                                       failed_attempts=failures,reason='Selected after an admitted numerical/resource retry.')
                    if tile_reason:
                        key = 'integrity_tile_retry' if retry is integrity_tile_retry else 'sheet_tile_retry'
                        selection[key] = dict(reason=tile_reason, assembly_threads=value['assembly_threads'])
                    return result
                # Exception tracebacks no longer own failed native workspaces.
                import gc
                gc.collect()
            raise RuntimeError('Automatic backend retry exhausted.')

        events = _BLAS_EVENTS.get()
        if events is None:
            events = []
        event_start = len(events)
        from ghost_backend.execution import angle_batch
        batch_event_start = len(angle_batch.events())
        from ghost_backend.compressed.preconditioner_hints import scope as inverse_hint_scope
        hint_scope = inverse_hint_scope(bound.arguments.get('frequencies_ghz', ()),
            bound.arguments.get('geometry_snapshot'), bound.arguments.get('material_base_dir'),
            bound.arguments.get('geometry_units'))
        with hint_scope, _AUTOMATIC_POLICY.override(_AUTOMATIC_POLICY.get() or requested_value['factorization'] == 'automatic'), _BLAS_EVENTS.override(events), _AUTOMATIC_REQUEST.override(selection is not None or _AUTOMATIC_REQUEST.get()), execution_scope(value, limit_blas=requested is not None and inherited is None):
            adjustment = (selection or {}).get('resource_adjustment', {})
            if adjustment.get('notice') and bound.arguments.get('progress_callback'):
                bound.arguments['progress_callback'](0, len(bound.arguments.get('frequencies_ghz', ())), adjustment['notice'])
            result = invoke()
            if isinstance(result, dict):
                metadata = result.setdefault('metadata', {})
                from ghost_backend.execution.memory_budget import report as memory_report
                accounting = memory_report() if _PUBLIC_DEPTH.get()==1 else None
                if accounting is not None:
                    metadata['memory_accounting'] = accounting
                metadata['linear_algebra_execution'] = list(events[event_start:])
                if _FACTOR_EVIDENCE.get():
                    metadata['measured_factor_choices']=dict(_FACTOR_EVIDENCE.get())
                adaptation = metadata.get('adaptive_mesh', {})
                actual = dict(value, basis_order=metadata.get('polynomial_degree', value['basis_order']))
                per_frequency = metadata.get('frequency_metadata', [])
                if per_frequency:
                    actual = dict(value)
                    metadata['execution_options_scope'] = 'request; effective settings are in frequency_metadata'
                if adaptation.get('final_backend') and not per_frequency:
                    actual['factorization'] = adaptation['final_backend']
                    if 'angle_batch_size' in adaptation:
                        actual['angle_batch_size'] = adaptation['angle_batch_size']
                    elif adaptation.get('steps'):
                        actual['angle_batch_size'] = adaptation['steps'][-1].get('angle_batch_size', actual['angle_batch_size'])
                    if selection is not None and selection['selected'] != actual['factorization']:
                        selection = dict(selection, initial_selection=selection['selected'],
                            selected=actual['factorization'],
                            reason='Backend reselected on the adaptive mesh; see adaptive_mesh steps for admission evidence.')
                if angle_batch.limit() < actual['angle_batch_size']:
                    actual['angle_batch_size'] = angle_batch.limit()
                if len(angle_batch.events()) > batch_event_start:
                    metadata['angle_batch_recovery'] = list(angle_batch.events()[batch_event_start:])
                metadata['execution_options'] = actual
                result['metadata'].setdefault('polynomial_degree', value['basis_order'])
                result['metadata']['execution_wall_seconds']=time.perf_counter()-execution_start
                if allocated_memory_budget() is not None:
                    result['metadata']['execution_memory_reservation_gib']=allocated_memory_budget()
                if selection is not None:
                    if per_frequency and metadata.get('backend_selection'):
                        metadata['request_backend_selection'] = selection
                    else:
                        metadata['backend_selection'] = selection
                    result['metadata']['requested_execution_options'] = requested_value
                if automatic:
                    result['metadata']['solver_method_requested']='auto'
                result['metadata']['execution_threads'] = dict(
                    assembly=effective_assembly_threads(), blas=current_options()['blas_threads'])
                if timing_key is not None:
                    from ghost_backend.execution.timing_history import record
                    record(timing_key,actual['factorization'],result['metadata']['execution_wall_seconds'],result['metadata'])
            return result
    @wraps(function)
    def call(*args,**kwargs):
        if _PUBLIC_DEPTH.get():
            with _PUBLIC_DEPTH.override(_PUBLIC_DEPTH.get()+1):
                return invoke_configured(args,kwargs)
        from ghost_backend.linalg.crossover import scope
        from ghost_backend.execution.angle_batch import scope as batch_scope
        from ghost_backend.execution.errors import BackendNumericalError
        from ghost_backend.execution.failure import dense_mesh_rejections
        from numpy.linalg import LinAlgError
        rejections = []
        # Resolve/validate options before enrolling, then retain the resulting
        # memory scope through the full request, including any numerical retry.
        with _PUBLIC_DEPTH.override(1), scope({}), _FACTOR_EVIDENCE.override({}), batch_scope(), \
                dense_mesh_rejections.override(rejections), ExitStack() as admission:
            try:
                result = invoke_configured(args, kwargs, admission)
            except (MemoryError, BackendNumericalError, LinAlgError, ValueError, OSError) as exc:
                if rejections and not isinstance(exc, InterruptedError):
                    # No traceback, array or prior exception enters this record.
                    exc.dense_mesh_rejections = rejections
                    details = getattr(exc, 'solver_diagnostics', None)
                    if details is None:
                        exc.solver_diagnostics = {'dense_mesh_rejections': rejections}
                    elif isinstance(details, dict):
                        details['dense_mesh_rejections'] = rejections
                raise
            if rejections:
                result['metadata']['dense_mesh_rejections'] = rejections
            return result
    parameters = list(signature.parameters.values())
    parameters.append(inspect.Parameter('execution_options', inspect.Parameter.KEYWORD_ONLY, default=None))
    call.__signature__ = signature.replace(parameters=parameters)
    return call
