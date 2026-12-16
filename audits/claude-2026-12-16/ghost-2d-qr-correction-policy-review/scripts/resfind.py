"""Locate a sharp internal resonance of a lossless dielectric cylinder (radius 0.14 m) from the series coefficients. usage: resfind.py EPS KA_MIN KA_MAX"""
import sys
import numpy as np
from scipy.special import jv, jvp, hankel2, h2vp
from scipy.optimize import minimize_scalar
eps, lo, hi = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]); q = np.sqrt(eps); best = []
def inner(ka, n, p):      # magnitude of the interior-field coefficient; large at a resonance
    eta = q/p; den = h2vp(n, ka)*jv(n, q*ka) - hankel2(n, ka)*eta*jvp(n, q*ka); return abs(2j/(np.pi*ka)/den)
grid = np.linspace(lo, hi, 40001)
for p, name in ((1., 'E-parallel'), (eps, 'H-parallel')):
    for n in range(0, 26):
        v = inner(grid, n, p); i = int(np.argmax(v))
        if 0 < i < len(grid)-1:
            r = minimize_scalar(lambda x: -inner(x, n, p), bounds=(grid[i-1], grid[i+1]), method='bounded', options=dict(xatol=1e-14))
            half = v > v[i]/np.sqrt(2); width = half.sum()*(grid[1]-grid[0])
            best.append((float(-r.fun), n, name, float(r.x), float(r.x/max(width, 1e-12))))
for amp, n, name, ka, qf in sorted(best, reverse=True)[:6]: print('interior amplitude %.3e  order %2d  %s  ka %.12f  f_GHz %.12f  Q~%.1e' % (amp, n, name, ka, ka*299792458./(2*np.pi*.14*1e9), qf))
