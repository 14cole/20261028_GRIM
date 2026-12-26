"""The compiled parts of the FMM, and the BLAS that they call.

The three libraries lie beside GHOST's other native kernels (``twod/assembly/native``). They have
no replacement in Python: without them, Compressed's own operator solves the system.
"""
import ctypes as ct
from functools import lru_cache

import numpy as np
from scipy.linalg import cython_blas, cython_lapack

from ghost_backend.execution.memory import _malloc_trim
from ghost_backend.fmm.errors import Unsupported
from ghost_backend.twod.assembly.native import library_path

_trim = _malloc_trim() or (lambda _: None)


def trim():
    """Return freed memory to the system, without the search for reference cycles in ``release_free_heap``."""
    _trim(0)


@lru_cache(None)
def _load(name):
    path = library_path(name)
    try:
        return ct.CDLL(str(path))
    except OSError as error:
        raise Unsupported('The compiled FMM library {} is not available here ({}).'.format(path.name, error)) from error


def _entries(name, **signatures):
    """The library with each entry's (result, arguments) set."""
    library = _load(name)
    for entry, (result, arguments) in signatures.items():
        try:
            function = getattr(library, entry)
        except AttributeError as error:
            raise Unsupported('The compiled FMM library {} is of another version.'.format(library_path(name).name)) from error
        function.restype, function.argtypes = result, arguments
    return library


@lru_cache(None)
def blas(name, module=cython_blas):
    """Address of the BLAS (or LAPACK) routine that SciPy itself uses."""
    capsule, api = module.__pyx_capi__[name], ct.pythonapi
    api.PyCapsule_GetName.restype, api.PyCapsule_GetName.argtypes = ct.c_char_p, [ct.py_object]
    api.PyCapsule_GetPointer.restype, api.PyCapsule_GetPointer.argtypes = ct.c_void_p, [ct.py_object, ct.c_char_p]
    signature = api.PyCapsule_GetName(capsule)
    if b'int *' not in signature:           # the libraries pass 32-bit sizes
        raise Unsupported("SciPy's BLAS has an interface that the FMM does not know.")
    return api.PyCapsule_GetPointer(capsule, signature)


@lru_cache(None)
def passes():
    p, i, u = ct.c_void_p, ct.c_int64, ct.c_uint64
    return _entries('fmm_passes', ghost_fmm_run=(ct.c_int, [i, p, p, p, p, i, i, i, p, p, p]),
                    ghost_fmm_sizes=(None, [p, p, p, p, i, i, p]), ghost_fmm_digest=(u, [p, i, u]))


@lru_cache(None)
def nearfield():
    p = ct.c_void_p
    return _entries('fmm_nearfield', ghost_fmm_nearfield=(ct.c_int, [p]*2), ghost_fmm_expansions=(ct.c_int, [p]*3))


@lru_cache(None)
def inverse():
    """(library, addresses of the routines that it calls)"""
    p, i = ct.c_void_p, ct.c_int64
    library = _entries('fmm_inverse', ghost_fmm_eliminate=(ct.c_int, [p, p, p]), ghost_fmm_blocks=(ct.c_int, [p, i, p, p, p]),
                       ghost_fmm_free=(None, [p]))
    return library, np.array([blas('zgemm'), blas('ztrsm'), blas('zgetrf', cython_lapack)], 'i8')


def load():
    """Load everything, so that a missing library shows before any work is done."""
    passes(), nearfield(), inverse(), blas('zgemm'), blas('ztrsm')
