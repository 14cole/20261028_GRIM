"""Local process containment and telemetry. Nothing installs a desktop service."""
from contextlib import contextmanager
import ctypes as ct
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import time

import numpy as np
import psutil
import scipy

HERE = Path(__file__).resolve().parent
def require(test, reason):
    if not test:
        raise RuntimeError(reason)

WINDOWS = os.name == 'nt'
MIB = 2**20


def machine():
    proc = psutil.Process()
    return dict(system=platform.system(), os_version=platform.version(),
                cpu=platform.processor() or platform.machine(),
                logical=psutil.cpu_count(), physical=psutil.cpu_count(logical=False),
                affinity=sorted(proc.cpu_affinity()), ram_mib=psutil.virtual_memory().total//MIB,
                python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                psutil=psutil.__version__, bits=ct.sizeof(ct.c_void_p)*8)


def headroom():
    """Windows system commit headroom, not page-file space or free RAM."""
    free = psutil.virtual_memory().available // MIB
    if not WINDOWS:
        return free, None
    class PerformanceInfo(ct.Structure):
        _fields_ = ([('size', ct.c_uint32)] +
                    [(key, ct.c_size_t) for key in
                     'commit limit peak total available cache kernel paged nonpaged page'.split()] +
                    [(key, ct.c_uint32) for key in ('handles', 'processes', 'threads')])
    info = PerformanceInfo()
    info.size = ct.sizeof(info)
    if not ct.windll.psapi.GetPerformanceInfo(ct.byref(info), info.size):
        raise ct.WinError()
    return free, (info.limit-info.commit)*info.page//MIB


@contextmanager
def exclusive(directory):
    """One writer per local campaign. OS releases locks even after a crash."""
    with (directory/'owner.lock').open('a+b') as handle:
        if WINDOWS:
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


@contextmanager
def containment(proc):
    """Keep the child behind its stdin barrier until the Job is attached."""
    if not WINDOWS:
        try:
            yield
        except BaseException:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            raise
        return

    # x64 JOBOBJECT_EXTENDED_LIMIT_INFORMATION (basic + IO + four SIZE_Ts).
    class Limits(ct.Structure):
        _fields_ = [('times', ct.c_int64 * 2), ('flags', ct.c_uint32),
                    ('working_set', ct.c_size_t * 2), ('processes', ct.c_uint32),
                    ('affinity', ct.c_size_t), ('priority', ct.c_uint32),
                    ('scheduling', ct.c_uint32), ('io', ct.c_uint64 * 6),
                    ('memory', ct.c_size_t * 4)]
    kernel = ct.WinDLL('kernel32', use_last_error=True)
    handle = ct.c_void_p
    kernel.CreateJobObjectW.restype = handle
    kernel.SetInformationJobObject.argtypes = (handle, ct.c_int, handle, ct.c_uint32)
    kernel.AssignProcessToJobObject.argtypes = (handle, handle)
    kernel.CloseHandle.argtypes = (handle,)
    limits = Limits()
    limits.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        raise ct.WinError(ct.get_last_error())
    try:
        if not (kernel.SetInformationJobObject(job, 9, ct.byref(limits), ct.sizeof(limits))
                and kernel.AssignProcessToJobObject(job, int(proc._handle))):
            raise ct.WinError(ct.get_last_error())
        yield
    finally:
        kernel.CloseHandle(job)


def admitted(cap, free, commit):
    # Leave a desktop reserve at start, and keep monitoring during the job.
    return min(free, commit if commit is not None else free) >= cap*1024 + 1024


def measure(root, log, cap, timeout, args):
    free, commit = headroom()
    require(admitted(cap, free, commit), 'insufficient RAM or commit headroom')
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(
        ('GHOST_', 'SLURM_', 'OMP_', 'MKL_', 'OPENBLAS_', 'PYTHON'))}
    env.update(GHOST_2D_MIRROR_LU='0', OMP_NUM_THREADS='1',
               OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    started = time.perf_counter()
    rss = private = samples = incomplete = 0
    cpu = {}
    low_ram, low_commit = free, commit
    command = [sys.executable, '-I', '-B', str(HERE/'admit.py'), *args, str(cap)]
    with log.open('xb') as output:
        proc = subprocess.Popen(command, cwd=root, env=env, stdin=subprocess.PIPE,
                                stdout=output, stderr=subprocess.STDOUT,
                                start_new_session=not WINDOWS)
        try:
            with containment(proc):
                parent = psutil.Process(proc.pid)
                proc.stdin.write(b'1')
                proc.stdin.close()
                while proc.poll() is None:
                    if time.perf_counter()-started > timeout:
                        raise TimeoutError('worker exceeded time allowance')
                    ram, available = headroom()
                    low_ram = min(low_ram, ram)
                    if WINDOWS:
                        low_commit = min(low_commit, available)
                    require(ram >= 512 and (available is None or available >= 512),
                            'resource reserve depleted')
                    try:
                        memory = []
                        for child in [parent, *parent.children(recursive=True)]:
                            with child.oneshot():
                                memory.append(child.memory_info())
                                times = child.cpu_times()
                                cpu[child.pid, child.create_time()] = times.user + times.system
                        rss = max(rss, sum(m.rss for m in memory))
                        if WINDOWS:
                            private = max(private, sum(m.private for m in memory))
                            require(private <= cap*1024*MIB, 'private commit above budget')
                        samples += 1
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        incomplete += 1
                    time.sleep(.1)
                require(proc.returncode == 0, 'worker failed, inspect the private log')
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            proc.stdin.close()
    require(rss and samples and (not WINDOWS or private), 'missing resource samples')
    return dict(wall_s=time.perf_counter()-started, sampled_cpu_s=sum(cpu.values()),
                peak_tree_rss_mib=rss/MIB, peak_private_mib=private/MIB if WINDOWS else None,
                ram_start_mib=free, commit_start_mib=commit, min_ram_mib=low_ram,
                min_commit_mib=low_commit, samples=samples, incomplete_samples=incomplete)
