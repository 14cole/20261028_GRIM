"""Smallest examples for the S-parameter branch (noise-free, my own slab formula). Run with and without OLD=1."""
import sys
import numpy as np
from freddy_slab import slab
from ibc.s_parameters import extract, SParameters, SampleSetup
def one(e, dm, f0, gam, d, lo=8.2, hi=12.4, fc=6.557, n=101, show=True):
    q = np.linspace(lo, hi, n); eps = np.full(n, e*(1-.002j)); mu = 1+dm*f0**2/(f0**2-q**2+1j*gam*q); s11, s21 = slab(q, eps, mu, d, fc); x = extract(SParameters(q, s11, s21), SampleSetup(d, cutoff_ghz=fc, s_error=1e-4)); k = n//2
    if show: print(f'eps {e:g}(1-0.002j), mu = 1+{dm:g}*{f0:g}^2/({f0:g}^2-f^2+{gam:g}jf), {d*1e3:g} mm, WR-90, |S21| from {abs(s21).min():.3f}; at {q[k]:.2f} GHz exact {eps[k]:.3f}, {mu[k]:.3f}; extracted {x.eps[k]:.3f}, {x.mu[k]:.3f}, branch {x.branch}'); [print('     note:', t) for t in x.notes]
    return np.median(abs(x.eps*x.mu-eps*mu)/abs(eps*mu)) > .1, any('ncertain' in t for t in x.notes), any('show gain' in t for t in x.notes)
one(12., 1., 10., 8., .008); one(4., 3., 14., 2., .003)
print('first sample, thickness -> (wrong, "uncertain", gain):'); print('  ', {d: one(12., 1., 10., 8., d/1e3, show=False) for d in (5, 6, 7, 7.5, 8, 8.5, 9, 10)})
print('first sample, rows:', {n: one(12., 1., 10., 8., .008, n=n, show=False) for n in (21, 51, 201, 401)})
