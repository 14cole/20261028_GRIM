"""Candidate and stock single-layer blocks against 40-digit radial integration at the same angular nodes."""
import sys
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2])
import numpy as np, mpmath as mp
mp.mp.dps = 40
import kern
from ghost_backend.twod import operators as op
rng = np.random.default_rng(5)
v, w = op._get_quadrature(20); v = np.asarray(v, float); w = np.asarray(w, float)
print('weights sum-1', w.sum()-1, 'node vs leggauss', np.abs(np.sort(v)-np.sort(.5*(np.polynomial.legendre.leggauss(20)[0]+1))).max())
for c in kern.make(rng, 4, loss='real'):
    cs, ck = kern.call(kern.cand, c); ss, sk = kern.call(kern.stock, c)
    do = (c['p1']-c['p0'])*(1 if c['fo'] else -1); ds = (c['q1']-c['q0'])*(1 if c['fs'] else -1)
    k = mp.mpf(c['k'].real)
    S = [[mp.mpc(0)]*2 for _ in range(2)]
    for side in (0, 1):
        for vj, wj in zip(v, w):
            a, b = (1., vj) if side == 0 else (vj, 1.)
            d = a*do-b*ds; rho = mp.sqrt(mp.mpf(d[0])**2+mp.mpf(d[1])**2)
            mom = [mp.quad(lambda u: u**(p+1)*mp.mpc(0, .25)*mp.hankel2(0, k*u*rho), [0, 1]) for p in range(3)]
            for i in (0, 1):
                for j in (0, 1):
                    co = ((1, -a), (0, a)) if c['fo'] else ((0, a), (1, -a))
                    cs_ = ((1, -b), (0, b)) if c['fs'] else ((0, b), (1, -b))
                    (o0, o1), (s0, s1) = co[i], cs_[j]
                    S[i][j] += mp.mpf(wj)*(o0*s0*mom[0]+(o0*s1+o1*s0)*mom[1]+o1*s1*mom[2])
    R = np.array([[complex(S[i][j]) for j in (0, 1)] for i in (0, 1)])*c['ho']*c['hs']
    print('candidate', kern.err(cs, R), 'stock', kern.err(ss, R), 'kl', abs(c['k'])*(c['ho']+c['hs']))
