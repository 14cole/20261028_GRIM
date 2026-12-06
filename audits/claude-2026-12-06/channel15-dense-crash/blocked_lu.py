"""Prototype: blocked in-place LU that never hands LAPACK more than `nb` columns at once.

lu, piv = lu_factor_blocked(a, nb=2048)      # a: complex128, Fortran-ordered, square; overwritten; same return convention
                                              # as scipy.linalg.lu_factor (piv 0-based), usable with scipy.linalg.lu_solve
Right-looking LAPACK-style algorithm: zgetrf on a tall (m x nb) panel, zlaswp, ztrsm, zgemm, through the BLAS/LAPACK that
SciPy already ships (scipy.linalg.cython_lapack / cython_blas function pointers called with ctypes, so sub-blocks are
addressed in place with the full leading dimension and nothing is copied)."""
import ctypes
import numpy as np
from scipy.linalg import cython_blas, cython_lapack

def _pointer(module, name):
    capsule = module.__pyx_capi__[name]
    get_name = ctypes.pythonapi.PyCapsule_GetName; get_name.restype = ctypes.c_char_p; get_name.argtypes = [ctypes.py_object]
    get = ctypes.pythonapi.PyCapsule_GetPointer; get.restype = ctypes.c_void_p; get.argtypes = [ctypes.py_object, ctypes.c_char_p]
    return get(capsule, get_name(capsule))

_P, _I, _C = ctypes.c_void_p, ctypes.POINTER(ctypes.c_int), ctypes.c_char_p
_zgetrf = ctypes.CFUNCTYPE(None, _I, _I, _P, _I, _P, _I)(_pointer(cython_lapack, "zgetrf"))
_zlaswp = ctypes.CFUNCTYPE(None, _I, _P, _I, _I, _I, _P, _I)(_pointer(cython_lapack, "zlaswp"))
_ztrsm = ctypes.CFUNCTYPE(None, _C, _C, _C, _C, _I, _I, _P, _P, _I, _P, _I)(_pointer(cython_blas, "ztrsm"))
_zgemm = ctypes.CFUNCTYPE(None, _C, _C, _I, _I, _I, _P, _P, _I, _P, _I, _P, _P, _I)(_pointer(cython_blas, "zgemm"))

def lu_factor_blocked(a, nb=2048, checkpoint=None):
    if a.dtype != np.complex128 or a.ndim != 2 or a.shape[0] != a.shape[1] or not a.flags.f_contiguous or not a.flags.writeable:
        raise ValueError("lu_factor_blocked needs a writable Fortran-ordered square complex128 matrix.")
    n = a.shape[0]
    if n >= 2**31 - 1:
        raise ValueError("Matrix order exceeds the LAPACK integer range.")
    base, piv = a.ctypes.data, np.zeros(n, dtype=np.intc)
    at = lambda i, j: ctypes.c_void_p(base + 16 * (i + j * n))
    ref = lambda v: ctypes.byref(ctypes.c_int(v))
    one, minus = np.array([1.0 + 0j]), np.array([-1.0 + 0j])
    lda, inc, info = ref(n), ref(1), ctypes.c_int(0)
    singular = None
    for j in range(0, n, nb):
        if checkpoint is not None:
            checkpoint()
        jb, m = min(nb, n - j), n - j
        _zgetrf(ref(m), ref(jb), at(j, j), lda, ctypes.c_void_p(piv.ctypes.data + 4 * j), ctypes.byref(info))
        if info.value < 0:
            raise ValueError(f"zgetrf argument {-info.value} is invalid.")
        if info.value > 0 and singular is None:
            singular = j + info.value                        # first exactly zero pivot, 1-based like LAPACK
        piv[j:j + jb] += j                                   # panel-relative to global, still 1-based
        if j:
            _zlaswp(ref(j), at(0, 0), lda, ref(j + 1), ref(j + jb), piv.ctypes.data_as(_P), inc)
        rest = n - j - jb
        if rest:
            _zlaswp(ref(rest), at(0, j + jb), lda, ref(j + 1), ref(j + jb), piv.ctypes.data_as(_P), inc)
            _ztrsm(b"L", b"L", b"N", b"U", ref(jb), ref(rest), one.ctypes.data_as(_P), at(j, j), lda, at(j, j + jb), lda)
            _zgemm(b"N", b"N", ref(rest), ref(rest), ref(jb), minus.ctypes.data_as(_P), at(j + jb, j), lda, at(j, j + jb), lda,
                   one.ctypes.data_as(_P), at(j + jb, j + jb), lda)
    if singular is not None:                                 # same report as scipy.linalg.lu_factor
        import warnings
        from scipy.linalg import LinAlgWarning
        warnings.warn(f"Diagonal number {singular} is exactly zero. Singular matrix.", LinAlgWarning, stacklevel=2)
    return a, piv - 1

if __name__ == "__main__":   # self-check against scipy.linalg.lu_factor:  python blocked_lu.py [n] [nb]
    import sys, time, scipy.linalg
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000; nb = int(sys.argv[2]) if len(sys.argv) > 2 else 512
    rng = np.random.default_rng(7); a = np.asfortranarray(rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n))); b = rng.standard_normal((n, 3)) + 0j
    t = time.monotonic(); ref_lu, ref_piv = scipy.linalg.lu_factor(a.copy(order="F"), overwrite_a=True, check_finite=False); t_ref = time.monotonic() - t
    work = a.copy(order="F"); t = time.monotonic(); lu, piv = lu_factor_blocked(work, nb); t_blk = time.monotonic() - t
    x = scipy.linalg.lu_solve((lu, piv), b, check_finite=False)
    print(f"n={n} nb={nb} scipy {t_ref:.2f}s blocked {t_blk:.2f}s pivots_equal={bool(np.array_equal(piv, ref_piv))} "
          f"max|lu-ref|/max|ref|={np.abs(lu - ref_lu).max() / np.abs(ref_lu).max():.2e} residual={np.abs(a @ x - b).max() / (np.abs(a).max() * np.abs(x).max() * n):.2e}")
