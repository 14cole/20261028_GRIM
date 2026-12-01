"""Monkeypatch for an isolated real near-field kernel experiment."""
import ctypes
import time
from pathlib import Path
import numpy as np

DLL = ctypes.CDLL(str(Path(__file__).parent / 'work/kernel.so'))
num = ctypes.c_size_t
ptr = ctypes.c_void_p
kernel = DLL.short_kernel
kernel.argtypes = [num, ptr, ctypes.c_double, ctypes.c_int, ptr, ptr]
kernel.restype = ctypes.c_int

def native(k, r, derivative):
    green = np.empty(r.shape, np.complex128)
    dout = np.empty(r.shape, np.complex128) if derivative else None
    code = kernel(r.size, r.ctypes.data, float(k), int(derivative), green.ctypes.data,
                  dout.ctypes.data if derivative else None)
    return None if code else (green, dout)

def install(mode, measure=False):
    from ghost_backend.twod import polynomial_quadrature as pq
    original = pq._kernels
    stats = {key:dict(calls=0, points=0, seconds=0.) for key in ['real-series','real-fallback','other']}
    def evaluate(k, r, derivative, table):
        if measure:
            now=time.thread_time()
        result=None
        k=complex(k)
        bucket='other'
        if k.imag == 0. and k.real > 0. and r.dtype==np.float64 and r.flags.c_contiguous:
            if mode=='trial':
                result = native(k.real, r, derivative)
                bucket='real-series' if result is not None else 'real-fallback'
            elif measure:
                bucket='real-unclassified'
        if result is None:
            result = original(k, r, derivative, table)
        if measure:
            elapsed=time.thread_time()-now
            if bucket=='real-unclassified':
                bucket='real-series' if np.all((r*k.real > 0) & (r*k.real <= 4)) else 'real-fallback'
            v=stats[bucket]
            v['calls']+=1; v['points']+=r.size; v['seconds']+=elapsed
        return result
    if mode=='trial' or measure:
        pq._kernels=evaluate
    return stats
