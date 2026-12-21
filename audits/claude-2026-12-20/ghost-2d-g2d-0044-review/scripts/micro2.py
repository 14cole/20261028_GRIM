"""Isolated block timing, shipped library against the corrected kernel, called directly through ctypes (no Python wrapper in the timed region beyond the call).
micro.py TREE LIBDIR ; prints one JSON line per configuration. Alternating order, 9 repeats, best-of and median."""
import sys, ctypes as ct, json, time, statistics as st
tree, libdir = sys.argv[1:3]; sys.path.insert(0, tree)
import numpy as np
from ghost_backend.twod.assembly.kernels import KernelTable
from ghost_backend.twod import operators as op
from ghost_backend.twod.basis import values
P = ct.c_void_p; sig = [ct.c_int64, ct.c_int64, ct.c_int, ct.c_int] + [P]*7 + [ct.c_int]*4 + [ct.c_double]*2 + [ct.c_int, P, ct.c_int, P, P, P, P]
L = dict(main=ct.CDLL(tree+'/ghost_backend/twod/assembly/native/libghost_far.so'), safe=ct.CDLL(libdir+'/safe.so'), count=ct.CDLL(libdir+'/count.so'))
for l in L.values(): l.ghost_far_block.argtypes = sig; l.ghost_far_block.restype = ct.c_int
L['count'].count_at.restype = ct.c_uint64
rng = np.random.default_rng(7)
def block(q, k, klen, gap_in_lengths, jitter, m=132, n=139):
    """Two rows of panels facing each other. klen = |k| times panel length. gap in panel lengths. jitter: random rotation of panels."""
    t, w = op._get_quadrature(q); t = np.asarray(t, float); length = klen/abs(k)
    def row(cnt, y):
        c = np.stack([np.arange(cnt)*length, np.full(cnt, y)], 1); a = rng.uniform(-jitter, jitter, cnt); d = np.stack([np.cos(a), np.sin(a)], 1)
        return np.ascontiguousarray(c[:, None]+.5*length*t[None, :, None]*d[:, None]), np.ascontiguousarray(np.stack([-d[:, 1], d[:, 0]], 1))
    po, no = row(m, 0.); ps, ns = row(n, gap_in_lengths*length); tab = KernelTable(k, 1.3*(gap_in_lengths+140)*length)
    return (m, n, q, po, ps, np.ascontiguousarray(w, float), np.ascontiguousarray(values(t, 1), float), no, ns, np.ones((m, n), 'u1'), k, np.ascontiguousarray(tab.bounds, float), np.ascontiguousarray(tab.normalized_power))
def call(lib, a, kt, out):
    m, n, q, po, ps, w, phi, no, ns, mask, k, b, c = a
    return lib.ghost_far_block(m, n, q, 2, po.ctypes.data, ps.ctypes.data, w.ctypes.data, phi.ctypes.data, no.ctypes.data, ns.ctypes.data, mask.ctypes.data, 1, 1, 1, kt, k.real, k.imag, len(b)-1, b.ctypes.data, c.shape[1]-1, c.ctypes.data, *[x.ctypes.data for x in out])
for q in (5, 7):
    for k in (1152.+0j,):
        for klen in (.02, .1, .13, .149):
            for gap in (30., 300., 1000., 3000., 10000.):
                for kt in (0, 1):
                    a = block(q, k, klen, gap, .3); m, n = a[0], a[1]; z = lambda: [np.zeros((4, m, n, 2)) for _ in range(3)]
                    c0 = [L['count'].count_at(i) for i in range(5)]; call(L['count'], a, kt, z()); c1 = [L['count'].count_at(i) for i in range(5)]; d = [y-x for x, y in zip(c0, c1)]
                    ref = z(); call(L['main'], a, kt, ref); new = z(); call(L['safe'], a, kt, new); same = all(np.array_equal(x, y) for x, y in zip(ref, new))
                    T = dict(main=[], safe=[])
                    for rep in range(9):
                        for name in (('main', 'safe') if rep % 2 else ('safe', 'main')):
                            out = z(); t0 = time.perf_counter()
                            for _ in range(4): call(L[name], a, kt, out)
                            T[name].append((time.perf_counter()-t0)/4)
                    print(json.dumps(dict(q=q, k=str(k), klen=klen, gap=gap, kt=kt, pairs=d[0], attempted=d[2], accelerated=d[3], same=same, main_ms=1e3*st.median(T['main']), safe_ms=1e3*st.median(T['safe']),
                                          median_pct=100*(st.median(T['safe'])/st.median(T['main'])-1), best_pct=100*(min(T['safe'])/min(T['main'])-1))), flush=True)
