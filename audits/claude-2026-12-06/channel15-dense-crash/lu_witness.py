"""Pure SciPy/NumPy LU witness, no GHOST code.  python lu_witness.py <mode> <n> <threads> <reps>
mode scipy   : scipy.linalg.lu_factor(A, overwrite_a=True, check_finite=False)   (SciPy's bundled LP64 OpenBLAS)
mode numpy64 : zgetrf from NumPy's bundled ILP64 OpenBLAS, called through ctypes
mode blocked : blocked_lu.lu_factor_blocked(A, nb=$LU_NB or 2048)                  (prototype mitigation, same SciPy OpenBLAS)
<n> may be a comma-separated list; every size gets <reps> fresh processes. Each child also solves A x = A x0 and prints the
solution error, so a factorization that returns without crashing but is wrong would show.
Each repeat is a fresh child process on a random complex128 Fortran-ordered n x n matrix; the parent records return codes."""
import json, os, subprocess, sys, time
if len(sys.argv) == 5:
    mode, sizes, threads, reps = sys.argv[1], [int(x) for x in sys.argv[2].split(",")], sys.argv[3], int(sys.argv[4])
    for n in sizes:
        rows = []
        for r in range(reps):
            t = time.monotonic()
            p = subprocess.run([sys.executable, __file__, mode, str(n), threads, str(r), "child"], capture_output=True, text=True,
                               env=dict(os.environ, OPENBLAS_NUM_THREADS=threads, OMP_NUM_THREADS=threads, PYTHONFAULTHANDLER="1"))
            rows.append(dict(n=n, rep=r, returncode=p.returncode, seconds=round(time.monotonic() - t, 1), out=p.stdout.strip()[-300:], err=p.stderr.strip()[:700]))
            print(json.dumps(rows[-1]), flush=True)
        bad = [r["returncode"] for r in rows if r["returncode"] != 0]
        print(f"SUMMARY mode={mode} n={n} threads={threads} reps={reps} abnormal={len(bad)} codes={bad}", flush=True)
    sys.exit(0)
mode, n, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[4])
import numpy as np
rng = np.random.default_rng(1000 + seed); a = np.empty((n, n), dtype=np.complex128, order="F")
for s in range(0, n, 512):
    blk = a[:, s:s + 512]; blk.real = rng.standard_normal(blk.shape); blk.imag = rng.standard_normal(blk.shape)
x0 = rng.standard_normal(n) + 1j * rng.standard_normal(n); b = a @ x0
import scipy.linalg
t = time.monotonic()
if mode == "scipy":
    lu, piv = scipy.linalg.lu_factor(a, overwrite_a=True, check_finite=False); info = 0
elif mode == "blocked":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from blocked_lu import lu_factor_blocked
    lu, piv = lu_factor_blocked(a, nb=int(os.environ.get("LU_NB", "2048"))); info = 0
else:
    import ctypes, glob
    lib = ctypes.CDLL(glob.glob(os.path.join(os.path.dirname(np.__file__), "..", "numpy.libs", "libscipy_openblas64_*"))[0])
    i64 = ctypes.c_int64; N = i64(n); info_c = i64(0); piv = np.zeros(n, dtype=np.int64)
    lib.scipy_zgetrf_64_(ctypes.byref(N), ctypes.byref(N), a.ctypes.data_as(ctypes.c_void_p), ctypes.byref(N), piv.ctypes.data_as(ctypes.c_void_p), ctypes.byref(info_c))
    lu, info = a, info_c.value; piv = piv - 1
seconds = time.monotonic() - t
x = scipy.linalg.lu_solve((lu, np.asarray(piv, dtype=np.intc)), b, check_finite=False)
print(f"ok mode={mode} n={n} lu_seconds={seconds:.1f} info={info} solve_error={float(np.abs(x - x0).max() / np.abs(x0).max()):.2e} piv_sum={int(np.asarray(piv, dtype=np.int64).sum())}")
