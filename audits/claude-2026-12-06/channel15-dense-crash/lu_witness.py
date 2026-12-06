"""Pure SciPy/NumPy LU witness, no GHOST code.  python lu_witness.py <mode> <n> <threads> <reps>
mode scipy   : scipy.linalg.lu_factor(A, overwrite_a=True, check_finite=False)   (SciPy's bundled LP64 OpenBLAS)
mode numpy64 : zgetrf from NumPy's bundled ILP64 OpenBLAS, called through ctypes
Each repeat is a fresh child process on a random complex128 Fortran-ordered n x n matrix; the parent records return codes."""
import json, os, subprocess, sys, time
if len(sys.argv) == 5:
    mode, n, threads, reps = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]); rows = []
    for r in range(reps):
        t = time.monotonic()
        p = subprocess.run([sys.executable, __file__, mode, str(n), threads, str(r), "child"], capture_output=True, text=True,
                           env=dict(os.environ, OPENBLAS_NUM_THREADS=threads, OMP_NUM_THREADS=threads, PYTHONFAULTHANDLER="1"))
        rows.append(dict(rep=r, returncode=p.returncode, seconds=round(time.monotonic() - t, 1), out=p.stdout.strip()[-300:], err=p.stderr.strip()[:1800]))
        print(json.dumps(rows[-1]), flush=True)
    bad = [r["returncode"] for r in rows if r["returncode"] != 0]
    print(f"SUMMARY mode={mode} n={n} threads={threads} reps={reps} abnormal={len(bad)} codes={bad}", flush=True)
    sys.exit(0)
mode, n, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[4])
import numpy as np
rng = np.random.default_rng(1000 + seed); a = np.empty((n, n), dtype=np.complex128, order="F")
for s in range(0, n, 512):
    blk = a[:, s:s + 512]; blk.real = rng.standard_normal(blk.shape); blk.imag = rng.standard_normal(blk.shape)
t = time.monotonic()
if mode == "scipy":
    import scipy.linalg
    lu, piv = scipy.linalg.lu_factor(a, overwrite_a=True, check_finite=False); info = 0
else:
    import ctypes, glob
    lib = ctypes.CDLL(glob.glob(os.path.join(os.path.dirname(np.__file__), "..", "numpy.libs", "libscipy_openblas64_*"))[0])
    i64 = ctypes.c_int64; N = i64(n); info_c = i64(0); piv = np.zeros(n, dtype=np.int64)
    lib.scipy_zgetrf_64_(ctypes.byref(N), ctypes.byref(N), a.ctypes.data_as(ctypes.c_void_p), ctypes.byref(N), piv.ctypes.data_as(ctypes.c_void_p), ctypes.byref(info_c))
    lu, info = a, info_c.value
print(f"ok mode={mode} n={n} lu_seconds={time.monotonic() - t:.1f} info={info} diag_abs_sum={float(np.abs(np.diagonal(lu)).sum()):.6e} piv_sum={int(np.asarray(piv, dtype=np.int64).sum())}")
