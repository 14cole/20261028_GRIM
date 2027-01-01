"""Typed interfaces to the portable, thread-safe native library."""
import ctypes as ct
from functools import lru_cache
from pathlib import Path
import platform
import numpy as np

P = ct.c_void_p
I = ct.c_int
D = ct.c_double


@lru_cache(maxsize=1)
def library():
    system = platform.system()
    if platform.machine().lower() not in ('x86_64', 'amd64') or system not in ('Windows', 'Linux'):
        raise RuntimeError("Full wave requires x64 Linux or Windows and 64-bit Python")
    file = Path(__file__).parent/'lib'/('wave.dll' if system=='Windows' else 'wave.so')
    try:
        lib = ct.CDLL(str(file))
    except OSError as error:
        raise RuntimeError(f"Cannot load the bundled {file.name}. Restore fullwave/lib or rebuild with Zig") from error
    lib.fw_lanes.argtypes = []
    lib.fw_lanes.restype = I
    lib.fw_panels.argtypes = [I,P,P]
    lib.fw_panels.restype = I
    lib.fw_assemble.argtypes = [I, P, I, P, I, P, P, P, I, P, P, P, P, P, P, P]
    lib.fw_assemble.restype = I
    lib.fw_waves.argtypes = [I, P, P, P, I, D, D, P, I, I, P, P, P, P, P]
    lib.fw_waves.restype = I
    lib.fw_probe.argtypes = [I,P,P,P,I,D,P,I,I,P,P,P]
    lib.fw_probe.restype = I
    lib.fw_reduce.argtypes = [I, I, I, P, P, P, I, P, P]
    lib.fw_reduce.restype = I
    lib.fw_grouped.argtypes = [I, I, I, P, P, P, P, I, P, P]
    lib.fw_grouped.restype = I
    lib.fw_forward.argtypes = [I, I, I, P, P, P, P, I, I, P, P]
    lib.fw_forward.restype = I
    lib.fw_orbits.argtypes = [I,I,I,I,P,I,P,I,P]
    lib.fw_orbits.restype = I
    lib.fw_pack24.argtypes = [I,P,P]
    lib.fw_pack24.restype = D
    lib.fw_unpack24.argtypes = [I,P,P]
    lib.fw_unpack24.restype = I
    lib.fw_project.argtypes = [I, P, I, P, P, P, P]
    lib.fw_project.restype = I
    lib.fw_cells.argtypes = [I,P,I,I,I,P]
    lib.fw_cells.restype = I
    lib.fw_clearance.argtypes = [I, P, I, P, P, D, P, P, P]
    lib.fw_clearance.restype = I
    lib.fw_independent.argtypes = [I, I, P, P, P, P]
    lib.fw_independent.restype = I
    return lib


def cell_flux(t,shape,cancel):
    """Grid-relative signed column flux per band. Poll between triangle batches."""
    from .topology import check
    if len(shape)!=3 or any(not isinstance(n,(int,np.integer)) or not 0<n<2**30 for n in shape):
        raise ValueError("Expected positive Cartesian grid dimensions")
    nx,ny,nz = map(int,shape)
    if nx*ny*nz>2**31:
        raise ValueError("Cell grid exceeds the native index budget")
    a = np.ascontiguousarray(t,dtype=np.float64)
    if a.ndim!=3 or a.shape[1:]!=(3,3) or not len(a) or not np.isfinite(a).all():
        raise ValueError("Cell integration needs finite triangles in grid coordinates")
    if np.max(abs(a))>1.e12:
        raise ValueError("Grid and surface are too far apart for accurate cell integration")
    levels = np.zeros((nx,ny,nz+1))
    step = max(1,min(2048,3000000//max(nx*ny,nx*nz,ny*nz)))
    kernel = library().fw_cells
    for first in range(0,len(a),step):
        check(cancel)
        group = a[first:first+step]
        if kernel(len(group),group.ctypes.data,nx,ny,nz,levels.ctypes.data):
            raise ValueError("Cell clipping failed on a nearly degenerate polygon")
    return levels


def project(t, x, normal=None):
    """Return closest surface points and original triangle indices."""
    a, b = (np.ascontiguousarray(v, dtype=np.float64) for v in (t, x))
    if a.shape != (len(a), 3, 3) or b.shape != (len(b), 3) or not len(a):
        raise ValueError("Projection requires triangles and 3-D points")
    if len(a)>100_000_000 or len(b)>100_000_000:
        raise ValueError("Projection array exceeds native index budget")
    q, i = np.empty_like(b), np.empty(len(b), dtype=np.int32)
    if normal is not None:
        normal = np.ascontiguousarray(normal, float)
        if normal.shape != b.shape:
            raise ValueError("Need one reference normal per point")
    direction = None if normal is None else normal.ctypes.data
    if library().fw_project(len(a), a.ctypes.data, len(b), b.ctypes.data, direction, q.ctypes.data, i.ctypes.data):
        raise MemoryError("Cannot allocate surface projection tree")
    q[i<0] = b[i<0]
    return q, i


def independent(pairs, adjacency):
    pairs = np.ascontiguousarray(pairs, np.int32)
    offset = np.ascontiguousarray(adjacency.indptr, np.int32)
    neighbor = np.ascontiguousarray(adjacency.indices, np.int32)
    out = np.empty(len(pairs), np.int32)
    k = library().fw_independent(len(offset)-1, len(pairs), pairs.ctypes.data,
                                 offset.ctypes.data, neighbor.ctypes.data, out.ctypes.data)
    if k<0:
        raise MemoryError("Cannot allocate vertex marks")
    return out[:k]
