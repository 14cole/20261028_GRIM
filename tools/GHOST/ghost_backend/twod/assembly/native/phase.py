"""Sums over the triangles of a body with the mean of exp(j k path) on each, in C; None where the library is not available.

The PO Solver has the same sums in NumPy and takes over then. Python's other threads run on while
the library works.
"""
import ctypes as ct
from functools import lru_cache
import numpy as np
from . import library_path

# Tests switch the native route off to compare the two.
ENABLED = True
# Look for a cancellation after this many triangles, each frequency counted.
_AT_ONCE = 2_000_000


@lru_cache(None)
def _dll():
    try:
        dll = ct.CDLL(str(library_path('phase')))
        sums = dll.ghost_phase_sums
    except (OSError, AttributeError):
        return None
    p, n = ct.c_void_p, ct.c_int64
    sums.argtypes, sums.restype = [n, p, n, p, p, p, p, n, n, n, ct.c_int, p, p], None
    return dll


def available():
    return ENABLED and _dll() is not None


def sums(corners, k, weight, order=None, first=None, last=None, cancel_check=None):
    """For each wave number of ``k`` the sum over the triangles of weight * mean of exp(j k path).

    ``corners`` (3, triangle) holds the path at the corners of each triangle. ``weight`` is (triangle,
    1 or frequency, ...). With ``order``, the frequencies in the order that ``first`` and ``last``
    count in, triangle i takes part only from number first[i] up to the one before last[i].
    """
    corners, k = np.ascontiguousarray(corners, float), np.ascontiguousarray(k, float)
    weight = np.ascontiguousarray(weight, complex)
    count, shape = corners.shape[1], weight.shape[2:]
    own = weight.shape[1] != 1
    order = np.arange(len(k)) if order is None else order
    whole = [np.ascontiguousarray(order, np.int64)]
    if first is not None:
        whole += [np.ascontiguousarray(first, np.int64), np.ascontiguousarray(last, np.int64)]
    if (corners.shape != (3, count) or k.shape != whole[0].shape or len(weight) != count
            or own and weight.shape[1] != len(k) or any(one.shape != (count,) for one in whole[1:])
            or len(k) and not 0 <= whole[0].min() <= whole[0].max() < len(k)):
        raise ValueError('The triangles, frequencies and weights do not fit each other.')
    out = np.empty((len(k), *shape), complex)
    pointers = [one.ctypes.data for one in whole] + [None] * (3 - len(whole))
    step = max(1, _AT_ONCE // max(1, count))
    for begin in range(0, len(k), step):
        if cancel_check is not None and cancel_check():
            raise InterruptedError('Phase sums canceled.')
        _dll().ghost_phase_sums(
            count, corners.ctypes.data, len(k), k.ctypes.data, *pointers, begin, min(begin + step, len(k)),
            int(np.prod(shape, dtype=int)), int(own), weight.ctypes.data, out.ctypes.data)
    return out
