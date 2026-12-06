"""Record the library SciPy binds to before running the public GHOST solver."""
import ctypes
import functools
import hashlib
import json
import os
from pathlib import Path
import platform
import runpy
import sys
import time

import numpy
import scipy
import scipy.linalg
from scipy.linalg import _flapack
from threadpoolctl import threadpool_info


class DlInfo(ctypes.Structure):
    _fields_ = [("filename", ctypes.c_char_p), ("base", ctypes.c_void_p),
                ("symbol", ctypes.c_char_p), ("address", ctypes.c_void_p)]


expected = "b2dfe24b9aa11cf1d1cec8edbca9423b50cfd186b486d59dd4efe45826261a98"
logfile = Path(os.environ["GHOST_QUALIFICATION_TRACE"])
start = time.monotonic()


def record(event, **values):
    with logfile.open("a") as stream:
        print(json.dumps(dict(event=event, seconds=time.monotonic()-start, **values)), file=stream, flush=True)


fmod = ctypes.CDLL(_flapack.__file__)
libdl = ctypes.CDLL(None)
libdl.dladdr.argtypes = [ctypes.c_void_p, ctypes.POINTER(DlInfo)]
libdl.dladdr.restype = ctypes.c_int
info = DlInfo()
if not libdl.dladdr(ctypes.cast(fmod.scipy_zgetrf_, ctypes.c_void_p), ctypes.byref(info)):
    raise RuntimeError("SciPy zgetrf binding could not be identified")
path = Path(os.fsdecode(info.filename)).resolve()
with path.open("rb") as stream:
    actual = hashlib.file_digest(stream, "sha256").hexdigest()
if actual != expected:
    raise RuntimeError(f"SciPy zgetrf linked an unqualified provider {path} {actual}")


def blas_info():
    providers = threadpool_info()
    target, = [entry for entry in providers if Path(entry["filepath"]).resolve() == path]
    if (target["version"], target["architecture"], target["num_threads"]) != ("0.3.34.0.0", "Haswell", 2):
        raise RuntimeError(f"Unexpected SciPy provider settings {target}")
    return target


record("verified_provider", dladdr=str(path), sha256=actual, pid=os.getpid(), host=platform.platform(),
       python=sys.version, scipy=scipy.__version__, numpy=numpy.__version__, pools=threadpool_info(),
       cpus=sorted(os.sched_getaffinity(0)), blas=blas_info())
original = scipy.linalg.lu_factor


@functools.wraps(original)
def observed_lu(matrix, *args, **kwargs):
    shape = list(matrix.shape)
    settings = blas_info()
    record("lu_enter", shape=shape, dtype=str(matrix.dtype), blas=settings)
    result = original(matrix, *args, **kwargs)
    record("lu_return", shape=shape, dtype=str(matrix.dtype))
    return result


scipy.linalg.lu_factor = observed_lu
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
