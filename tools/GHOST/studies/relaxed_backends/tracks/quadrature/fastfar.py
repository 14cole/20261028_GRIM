"""Gather-free vectorized far blocks at a chosen relative tolerance (see fastfar.c)."""
import ctypes as ct
from functools import lru_cache
from pathlib import Path
import subprocess
import threading
import numpy as np
from scipy.special import hankel2, hankel2e, jv, jve
HERE = Path(__file__).resolve().parent
MAXC = 24

class Model(ct.Structure):
    _fields_ = [('kr', ct.c_double), ('ki', ct.c_double), ('r1', ct.c_double), ('na', ct.c_int), ('ns', ct.c_int),
                ('a', ct.c_double*(2*MAXC)), ('b', ct.c_double*(2*MAXC)), ('uc', ct.c_double), ('us', ct.c_double)] + [
                (n, ct.c_double*(2*MAXC)) for n in 'pqrt'] + [('vs', ct.c_double), ('alpha', ct.c_double)]

@lru_cache(None)
def dll(flags='-march=native -mprefer-vector-width=512'):
    out = HERE/('libfast_%s.so' % ''.join(c for c in flags if c.isalnum()))
    src = HERE/'fastfar.c'
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        subprocess.run(['gcc', '-O3', '-std=gnu11', '-fno-math-errno', '-fno-trapping-math', '-ffp-contract=fast',
                        *flags.split(), '-shared', '-fPIC', str(src), '-o', str(out), '-lm'], check=True)
    lib = ct.CDLL(str(out))
    lib.model_size.restype = ct.c_int64
    assert lib.model_size() == ct.sizeof(Model)
    return lib

def _fit(x, values, weight, count):
    """Real-variable complex polynomial (highest power first) on x in [-1, 1], minimizing weighted relative error."""
    V = np.polynomial.chebyshev.chebvander(x, count-1)
    c = np.linalg.lstsq(V*weight[:, None], values*weight, rcond=None)[0]
    power = np.zeros(count, complex)
    p = np.polynomial.chebyshev.cheb2poly(c.real) + 1j*np.polynomial.chebyshev.cheb2poly(c.imag)
    power[:len(p)] = p
    return power[::-1]

def _nodes(n):
    return np.cos(np.pi*(np.arange(n)+.5)/n)

@lru_cache(64)
def model(kre, kim, tol):
    """Smallest coefficient counts meeting tol on dense check points, for this wavenumber (split at |k| r = 3)."""
    k = complex(kre, kim); split = 3.
    r1 = split/abs(k)
    m = Model(kr=kre, ki=kim, r1=r1)
    x, y = _nodes(200), _nodes(331)
    # large branch: u in [0, 1/r1]
    m.uc, m.us = .5/r1, 2.*r1
    def AB(x):
        u = np.maximum((x/m.us)+m.uc, 1e-9/r1); r = 1/u
        return .25j*hankel2e(0, k*r)*np.sqrt(r), .25j*k*hankel2e(1, k*r)*np.sqrt(r)
    def put(name, c):
        getattr(m, name)[:2*len(c)] = np.stack((c.real, c.imag), 1).ravel().tolist()
    fa, fb = AB(x); ca, cb = AB(y)
    for n in range(2, MAXC):
        a, b = _fit(x, fa, 1/abs(fa), n), _fit(x, fb, 1/abs(fb), n)
        err = max(np.max(abs(np.polyval(a, y)/ca-1)), np.max(abs(np.polyval(b, y)/cb-1)))
        if err <= tol: break
    m.na = n; put('a', a); put('b', b); large_err = err
    # small branch: s in [0, s1]; G = P + Q ln s, E = alpha/s + R + T ln s
    s1 = r1*r1; m.vs = 2./s1; m.alpha = -.5/np.pi*(-1.)
    def parts(x):
        s = np.maximum((x+1)/m.vs, 1e-16*s1); r = np.sqrt(s); z = k*r; ln = np.log(s)
        G = .25j*hankel2(0, z); q = jv(0, z)*.25/np.pi          # (j/4)(-j)(2/pi) ln r J0 = J0 ln s/(4 pi)
        E = .25j*k*hankel2(1, z)/r; t = .25/np.pi*k*jv(1, z)/r
        return s, G, q, E, t, ln
    alpha = None
    s, G, q, E, t, ln = parts(x); S, GG, _, EE, _, LN = parts(y)
    # (j/4) k H1(kr)/r -> (j/4)(2j/pi)/r^2 = -1/(2 pi r^2)
    m.alpha = -.5/np.pi
    for n in range(2, MAXC):
        Q, T = _fit(x, q, 1/np.maximum(abs(q), .2*abs(q).max()), n), _fit(x, t, 1/np.maximum(abs(t), .2*abs(t).max()), n)
        P, R = _fit(x, G-q*ln, np.ones(len(x)), n), _fit(x, E-m.alpha/s-t*ln, np.ones(len(x)), n)
        g = np.polyval(P, y)+np.polyval(Q, y)*LN; e = m.alpha/S+np.polyval(R, y)+np.polyval(T, y)*LN
        err = max(np.max(abs(g/GG-1)), np.max(abs(e/EE-1)))
        if err <= tol: break
    m.ns = n
    for name, c in zip('pqrt', (P, Q, R, T)): put(name, c)
    m.evidence = dict(k=k, tol=tol, large=m.na, small=m.ns, large_error=float(large_err), small_error=float(err))
    return m

_lock = threading.Lock()
def get(k, tol):
    k = complex(k)
    with _lock: return model(k.real, k.imag, tol)

def kernels(k, r, tol, flags=None):
    lib = dll(flags) if flags else dll()
    m = get(k, tol); s = np.ascontiguousarray(r, float).ravel()**2; n = len(s)
    out = np.empty((4, n)); scratch = np.empty(4*n)
    lib.fast_kernels(ct.byref(m), n, *(ct.c_void_p(v.ctypes.data) for v in (s, *out, scratch)))
    return (out[0]+1j*out[1]).reshape(np.shape(r)), (out[2]+1j*out[3]).reshape(np.shape(r))

def far_block(k, obs_pts, src_pts, weights, phi, on, sn, far, obs_normal_deriv, mirrored, tol, flags=None):
    lib = dll(flags) if flags else dll()
    m = get(k, tol)
    c = lambda v: np.ascontiguousarray(v, float)
    obs_pts, src_pts, weights, phi, on, sn = map(c, (obs_pts, src_pts, weights, phi, on, sn))
    far = np.ascontiguousarray(far, np.uint8)
    mb, q = obs_pts.shape[:2]; nb = len(src_pts)
    S, K = np.zeros((2, 4, mb, nb), complex); KT = np.zeros((4, mb, nb), complex) if mirrored else None
    status = lib.fast_far_p1(ct.byref(m), ct.c_int64(mb), ct.c_int64(nb), q,
        *(ct.c_void_p(v.ctypes.data) for v in (obs_pts, src_pts, weights, phi, on, sn, far)),
        int(bool(obs_normal_deriv)), int(bool(mirrored)),
        *(ct.c_void_p(None if v is None else v.ctypes.data) for v in (S, K, KT)))
    if status: raise MemoryError
    return S, K, KT

def install(a):
    """Route width-2 S+K far blocks through this kernel at a.param['fast'] relative tolerance."""
    tol = float(a.param['fast'])
    from ghost_backend.twod.assembly.native import far as native
    keep = native.far_block
    def block(table, k, obs_pts, src_pts, weights, phi, on, sn, far, nd, want_s, want_k, mirrored, *, direct_flux=False):
        if phi.shape[1] != 2 or not want_k or direct_flux:
            return keep(table, k, obs_pts, src_pts, weights, phi, on, sn, far, nd, want_s, want_k, mirrored,
                        **({'direct_flux': True} if direct_flux else {}))
        S, K, KT = far_block(k, obs_pts, src_pts, weights, phi, on, sn, far, nd, mirrored, tol)
        return (S if want_s else None), K, KT
    native.far_block = block

if __name__ == '__main__':
    import time
    for k in (30., 30-.5j, 80-60j, 5-200j):
        for tol in (1e-6, 1e-8, 1e-10):
            r = np.exp(np.random.default_rng(1).uniform(np.log(1e-3/abs(k)), np.log(min(2000/abs(k), 300/max(1e-9, -complex(k).imag))), 20000))
            g, e = kernels(k, r, tol)
            G, E = .25j*hankel2(0, k*r), .25j*k*hankel2(1, k*r)/r
            m = get(k, tol)
            print(k, tol, m.na, m.ns, 'fit %.1e %.1e' % (m.evidence['large_error'], m.evidence['small_error']),
                  'max rel err G %.1e E %.1e' % (abs(g/G-1).max(), abs(e/E-1).max()))
