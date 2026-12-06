"""Prototype: Dense double-precision LU through the blocked routine instead of one whole-matrix zgetrf.
python build_lu_overlay.py <overlay root containing tools/GHOST>   (text patch on a disposable copy; CRLF kept)

Adds ghost_backend/linalg/blocked_lu.py (copy of the audit prototype) and changes the two lu_factor calls in
linalg/dense.py DenseFactor._factor_double to _lu_in_place(), which uses lu_factor_blocked for a writable
Fortran-ordered complex128 matrix of order > 2048 and SciPy's lu_factor otherwise. Return values are interchangeable
(same pivots, same lu_solve). Nothing else in the product is touched."""
import sys
from pathlib import Path
here = Path(__file__).resolve().parent
backend = Path(sys.argv[1]) / "tools/GHOST/ghost_backend"
(backend / "linalg/blocked_lu.py").write_bytes((here / "blocked_lu.py").read_text().replace("\n", "\r\n").encode())
p = backend / "linalg/dense.py"
t = p.read_bytes().decode()
calls = [("timed_stage('factorization')(rcs._SCIPY_LINALG.lu_factor)(\r\n"
          "                            self._scale_lu_buffer(original), overwrite_a=True, check_finite=False)",
          "timed_stage('factorization')(_lu_in_place)(\r\n"
          "                            self._scale_lu_buffer(original), self.checkpoint)"),
         ("timed_stage('factorization')(rcs._SCIPY_LINALG.lu_factor)(\r\n"
          "                self._scale_lu_buffer(lu_buffer), overwrite_a=True, check_finite=False)",
          "timed_stage('factorization')(_lu_in_place)(\r\n"
          "                self._scale_lu_buffer(lu_buffer), self.checkpoint)")]
for old, new in calls:
    assert t.count(old) == 1, old
    t = t.replace(old, new)
helper = (
    "def _lu_in_place(buffer, checkpoint=None):\r\n"
    "    \"\"\"LU of a double-precision Dense matrix in place.\r\n"
    "\r\n"
    "    A single zgetrf over the whole matrix crashed (SIGSEGV inside OpenBLAS 0.3.30\r\n"
    "    zgetrf_parallel, Haswell kernels, two BLAS threads, order 23,319).  The blocked\r\n"
    "    routine never gives LAPACK more than 2,048 columns and returns the same factors.\r\n"
    "    \"\"\"\r\n"
    "    import numpy as np\r\n"
    "    import ghost_backend.twod.solver as rcs\r\n"
    "    if (buffer.dtype == np.complex128 and buffer.ndim == 2 and buffer.shape[0] == buffer.shape[1]\r\n"
    "            and buffer.shape[0] > 2048 and buffer.flags.f_contiguous and buffer.flags.writeable):\r\n"
    "        from ghost_backend.linalg.blocked_lu import lu_factor_blocked\r\n"
    "        return lu_factor_blocked(buffer, 2048, checkpoint)\r\n"
    "    return rcs._SCIPY_LINALG.lu_factor(buffer, overwrite_a=True, check_finite=False)\r\n"
    "\r\n\r\n")
anchor = "class DenseFactor:"
assert t.count("\r\n" + anchor) == 1
p.write_bytes(t.replace("\r\n" + anchor, "\r\n" + helper + anchor, 1).encode())
print("patched", p)
