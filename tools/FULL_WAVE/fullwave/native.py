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
    lib.fw_spectrum.argtypes = [I,I,P,P]
    lib.fw_spectrum.restype = I
    lib.fw_octant.argtypes = [I,I,I,I,P,P]
    lib.fw_octant.restype = I
    lib.fw_clearance.argtypes = [I, P, I, P, P, D, P, P, P]
    lib.fw_clearance.restype = I
    lib.fw_independent.argtypes = [I, I, P, P, P, P]
    lib.fw_independent.restype = I
    return lib


@lru_cache(maxsize=1)
def remainder_kernel():
    """Request the static-free curl explicitly. Reject an older library."""
    lib = library()
    try:
        kernel = lib.fw_remainder
    except AttributeError as error:
        raise RuntimeError("Restore the matching fullwave/lib for low-frequency material solves") from error
    kernel.argtypes = lib.fw_assemble.argtypes
    kernel.restype = I
    return kernel


@lru_cache(maxsize=1)
def mean_kernels():
    """Load the two static polarization operations only when requested."""
    lib = library()
    try:
        prep,charge = lib.fw_mean_faces,lib.fw_mean_charge
    except AttributeError as error:
        raise ValueError("Restore the matching fullwave/lib for the mean polarization operator") from error
    prep.argtypes = [I,P,P,P]
    prep.restype = I
    charge.argtypes = [I,I,I,P,P,I,P,P]
    charge.restype = I
    return prep,charge


def multiply_spectrum(operator,data,*,octant=False):
    """In-place product of a padded 3-D Fourier grid and its Green dyad."""
    if (not isinstance(data,np.ndarray) or not isinstance(operator,np.ndarray) or
            data.ndim!=4 or data.shape[0] not in (3,6) or
            data.dtype!=np.complex128 or operator.dtype!=np.complex128 or
            not data.flags.writeable or not data.flags.aligned or not operator.flags.aligned or
            not data.flags.c_contiguous or not operator.flags.c_contiguous or
            np.shares_memory(operator,data)):
        raise ValueError("The Fourier dyad needs independent contiguous complex double arrays")
    shape = data.shape[1:]
    required = tuple(n//2+1 for n in shape) if octant else shape
    if operator.shape!=(data.shape[0]+3,*required):
        raise ValueError("Fourier dyad storage does not match the padded grid")
    cells = data.size//data.shape[0]
    if not 0<cells<2**31:
        raise ValueError("Invalid size of Fourier grid")
    args = data.shape[0],operator.ctypes.data,data.ctypes.data
    error = library().fw_octant(*shape,*args) if octant else library().fw_spectrum(cells,*args)
    if error:
        raise ValueError("Unable to apply the volume Green operator")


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
