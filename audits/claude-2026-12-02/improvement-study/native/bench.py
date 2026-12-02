"""Time ghost_far_block from several builds on captured real arguments; compare outputs bit for bit with the first library.
python bench.py call.npz lib1.so lib2.so ...   (optional --q N: re-generate quadrature points with N Gauss points per panel from the captured panels)"""
import sys, time, ctypes as ct
import numpy as np
z = np.load(sys.argv[1]); libs = [a for a in sys.argv[2:] if a.endswith((".so", ".dll", ".dylib"))]
c = lambda a, t=np.float64: np.ascontiguousarray(a, dtype=t)
obs, src, w, phi, on, sn, far = c(z["obs_pts"]), c(z["src_pts"]), c(z["weights"]), c(z["phi"]), c(z["obs_normals"]), c(z["src_normals"]), c(z["far"], np.uint8)
deriv, want_s, want_k, mirrored = (int(x) for x in z["flags"]); k = complex(z["k"]); bounds, coeff = c(z["bounds"]), np.ascontiguousarray(z["coeff"], np.complex128)
mb, q = obs.shape[:2]; nb, width = src.shape[0], phi.shape[1]; pairs = int(far.sum()); ref = None
print(f"tile {mb} x {nb}, far pairs {pairs}, q {q}, width {width}, S {want_s} K {want_k} mirrored {mirrored}, table degree {coeff.shape[1] - 1}")
for path in libs:
    fun = ct.CDLL("./" + path if "/" not in path else path).ghost_far_block; p = ct.c_void_p
    fun.argtypes = [ct.c_int64, ct.c_int64, ct.c_int, ct.c_int] + [p] * 7 + [ct.c_int] * 4 + [ct.c_double] * 2 + [ct.c_int, p, ct.c_int, p] + [p] * 3; fun.restype = ct.c_int
    best = 1e9
    for rep in range(7):
        acc = [np.zeros((width * width, mb, nb), np.complex128) for _ in range(3)]; t = time.perf_counter()
        st = fun(mb, nb, q, width, obs.ctypes.data, src.ctypes.data, w.ctypes.data, phi.ctypes.data, on.ctypes.data, sn.ctypes.data, far.ctypes.data, deriv, want_s, want_k, mirrored,
                 k.real, k.imag, len(bounds) - 1, bounds.ctypes.data, coeff.shape[1] - 1, coeff.ctypes.data, *(a.ctypes.data for a in acc))
        best = min(best, time.perf_counter() - t)
    if ref is None: ref = acc
    same = all(np.array_equal(a, b) for a, b in zip(acc, ref))
    print(f"  {path:26s} status {st}  {best * 1e3:8.2f} ms  {best / pairs * 1e9:7.1f} ns per far pair  {best / pairs / q / q * 1e9:6.2f} ns per kernel point  bit-identical to first: {same}")
