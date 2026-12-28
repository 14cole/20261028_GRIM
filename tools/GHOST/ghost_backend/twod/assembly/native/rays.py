"""Rays against the triangles of a body, in C; None where the library is not available.

``Occluder`` (ghost_backend/geometry/occlusion.py) has the same test in NumPy and takes
over then. Python's other threads run on while the library works.
"""
import ctypes as ct
from functools import lru_cache
import numpy as np
from . import library_path

# Tests switch the native route off to compare the two.
ENABLED = True
# Look for a cancellation after this many rays.
_AT_ONCE = 16384


class _Body(ct.Structure):
    _fields_ = ([('base', ct.c_int64)] + [(name, ct.c_void_p) for name in (
        'low', 'high', 'corner', 'edge1', 'edge2', 'normal')]
        + [(name, ct.c_double) for name in ('widen', 'parallel', 'same')])


@lru_cache(None)
def _dll():
    try:
        dll = ct.CDLL(str(library_path('rays')))
        clear, nearest = dll.ghost_rays_clear, dll.ghost_rays_nearest
    except (OSError, AttributeError):
        return None
    p = ct.c_void_p
    clear.argtypes, clear.restype = [p, ct.c_int64, p, p, p, p], None
    nearest.argtypes, nearest.restype = [p, ct.c_int64, p, p, p, p, p], None
    return dll


def available():
    return ENABLED and _dll() is not None


class Rays:
    """The triangles of one body, laid out for the library."""

    def __init__(self, tree, corner, edge1, edge2, normal, diagonal):
        self._order = tree.order
        # Kept here: the library reads them.
        self._arrays = [np.ascontiguousarray(a, float) for a in (
            tree.low, tree.high, *(a[tree.order] for a in (corner, edge1, edge2, normal)))]
        self._body = _Body(tree.base, *(a.ctypes.data for a in self._arrays),
                           4e-9 * diagonal, 1e-14 * diagonal ** 2, 1e-6 * diagonal)

    def _parts(self, origins, directions, minimum_t, cancel_check):
        origins, directions = (np.ascontiguousarray(a, float) for a in (origins, directions))
        minimum_t = np.ascontiguousarray(np.broadcast_to(np.asarray(minimum_t, float), len(origins)))
        if origins.shape != (len(origins), 3) or directions.shape != origins.shape:
            raise ValueError('Rays need one start and one direction each.')
        for at in range(0, len(origins), _AT_ONCE):
            if cancel_check is not None and cancel_check():
                raise InterruptedError('Surface search canceled.')
            part = slice(at, at + _AT_ONCE)
            rays = [a[part] for a in (origins, directions, minimum_t)]
            yield part, [ct.byref(self._body), len(rays[0]), *(a.ctypes.data for a in rays)]

    def clear(self, origins, directions, minimum_t, cancel_check=None):
        """See ``Occluder._rays_clear``."""
        clear = np.empty(len(origins), np.uint8)
        for part, rays in self._parts(origins, directions, minimum_t, cancel_check):
            _dll().ghost_rays_clear(*rays, clear[part].ctypes.data)
        return clear.astype(bool)

    def nearest(self, origins, directions, minimum_t, cancel_check=None):
        """See ``Occluder.nearest``."""
        leaf, reach = np.empty(len(origins), np.int64), np.empty(len(origins))
        for part, rays in self._parts(origins, directions, minimum_t, cancel_check):
            _dll().ghost_rays_nearest(*rays, leaf[part].ctypes.data, reach[part].ctypes.data)
        return np.where(leaf < 0, -1, self._order[leaf]), reach
