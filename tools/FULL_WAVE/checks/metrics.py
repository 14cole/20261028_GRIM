"""Per-look scores and portable process measurements, for reproducible checks."""
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter
import numpy as np


def processor():
    if sys.platform == 'win32':
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as reg:
            return winreg.QueryValueEx(reg, 'ProcessorNameString')[0].strip()
    info = Path('/proc/cpuinfo')
    if info.is_file():
        for line in info.read_text().splitlines():
            if line.startswith('model name'):
                return line.split(':', 1)[1].strip()
    return platform.processor()


def peak_mib():
    if sys.platform != 'win32':
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2**20 if sys.platform == 'darwin' else 1024)
    import ctypes as ct
    from ctypes import wintypes
    fields = [('cb', wintypes.DWORD), ('faults', wintypes.DWORD)]
    class Counters(ct.Structure):
        _fields_ = fields + [('peak', ct.c_size_t), ('other', ct.c_size_t * 7)]
    info = Counters()
    info.cb = ct.sizeof(info)
    ct.windll.kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    handle = wintypes.HANDLE(ct.windll.kernel32.GetCurrentProcess())
    if not ct.windll.psapi.GetProcessMemoryInfo(handle, ct.byref(info), info.cb):
        raise ct.WinError()
    return info.peak/2**20


def score(value, truth):
    """All channels together, one peak. Preserve absolute null error."""
    value, truth = np.broadcast_arrays(value, truth)
    if not np.isfinite(value).all() or not np.isfinite(truth).all():
        raise ValueError('Cannot score nonfinite fields')
    peak = float(np.max(np.abs(truth)))
    if peak == 0:
        return dict(null_max_m=float(np.abs(value).max()))
    d = 20*np.log10(np.maximum(np.abs(value)/peak, 1e-15)/np.maximum(np.abs(truth)/peak, 1e-15))
    err = np.abs(d)
    target = np.abs(truth) >= peak*.01
    worst = int(np.where(target, err, -1).argmax())
    return dict(looks=int(truth.size), above_floor=int(target.sum()),
                pct_1dB=float((err[target] <= 1).mean()*100),
                over_3dB=int((err[target] > 3).sum()), worst_dB=float(err.flat[worst]),
                index=worst, signed_dB=float(d.flat[worst]),
                weak_worst_dB=float(err[~target].max(initial=0)),
                weak_over_3dB=int((err[~target] > 3).sum()),
                relative_complex_peak=float(np.abs(value-truth).max()/peak))


def report(case, start, **data):
    elapsed = perf_counter() - start
    import scipy
    print(json.dumps(dict(case=case, seconds=elapsed, peak_MiB=peak_mib(), cpu=processor(),
                          threads=int(os.environ.get('OPENBLAS_NUM_THREADS', 0)),
                          system=sys.platform, numpy=np.__version__, scipy=scipy.__version__,
                          **data), allow_nan=False), flush=True)
