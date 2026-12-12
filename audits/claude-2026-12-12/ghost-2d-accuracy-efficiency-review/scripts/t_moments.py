import sys, numpy as np
from scipy.special import roots_legendre
sys.path.insert(0, sys.argv[1])
from ghost_backend.twod import basis as B
rng = np.random.default_rng(1)
x, w = roots_legendre(200); t = (x+1)/2; w = w/2
worst = {}
for degree in (2, 3):
    phi = B.values(t, degree)            # (nq, degree+1)
    for scale in (1e-9, 1e-3, .3, 1., 2.9, 2.999999, 3.0, 3.0000001, 6., 40.):
        n = 50
        centers = rng.normal(size=(n, 2)); ang = rng.uniform(0, 2*np.pi, n)
        k = 2.0
        lengths = np.full(n, scale/k) * rng.uniform(.2, 1., n); lengths[0] = scale/k
        edges = lengths[:, None]*np.c_[np.cos(ang), np.sin(ang)]
        d = rng.uniform(0, 2*np.pi, 7); dirs = np.c_[np.cos(d), np.sin(d)]; dirs[0] = edges[0]/lengths[0]
        got = B.plane_wave_moments(centers, edges, lengths, k, dirs, degree)
        z = k*(edges @ dirs.T)
        ref = np.einsum('q,qj,nqd->njd', w, phi, np.exp(1j*(t[None, :, None]-.5)*z[:, None, :]))
        ref = ref*(np.exp(1j*k*(centers @ dirs.T))*lengths[:, None])[:, None, :]
        err = np.abs(got-ref).max()/np.abs(ref).max()
        worst[(degree, scale)] = err
        print(degree, scale, '%.2e' % err)
