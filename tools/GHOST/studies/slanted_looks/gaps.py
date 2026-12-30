"""Straight filled gaps of finite length: exact 3-D against the line rules, at 10 GHz.

    python gaps.py 1        # gap width in mm; about two minutes
"""
import sys
import time

import numpy as np

from slot import *
rad = np.radians; F = 10.; TILT = np.array([0, 10, 20, 25, 30, 35, 40, 45, 50, 60, 70]); CUT = np.array([30, 60, 90, 120, 150])
FILL = dict(air=(1., 1.), foam=(1.5-.01j, 1.), resin=(3.4-.034j, 1.), high=(10-.1j, 1.), absorber=(6-1.5j, 1.6-.45j), lossy=(9-6j, 1.))

class Shared(Finite):
    """Outside solution of one width, kept for all lengths; fillings and depths then only change the box."""
    def __init__(self, w, f, lengths, modes, nmax):
        Slot.__init__(self, w, .001, 1., f, modes=modes); top = max(lengths); N = int(np.ceil(top*self.k0/np.pi*nmax))+12; self.N0 = N; self.top = top
        self.kz, self.dkz = contour(self.k0, min(.45*self.k0, 1.5/top), 5*N*np.pi/top, 2.5/top)
        half = len(self.kz)//2; A = np.array([self.outside(v) for v in self.kz[half:]]); sign = np.ones(A.shape[1:]); i = len(self.me); sign[:i, i:] = sign[i:, :i] = -1
        self.A2 = np.concatenate((A[::-1]*sign, A))              # odd in kz: only the coupling of Ex and Ez
    def outer(self, L):
        self.L = L; N = max(14, int(np.ceil(self.N0*L/self.top))); self.ne, self.nz = np.arange(1, N+1), np.arange(N+1); i, j = len(self.me), len(self.mz)
        T = [trans('sin', self.ne, L, self.kz), trans('cos', self.nz, L, self.kz)]; Tm = [trans('sin', self.ne, L, -self.kz), trans('cos', self.nz, L, -self.kz)]; n = [N]*i+[N+1]*j
        self.at = np.cumsum([0]+n); E = np.zeros((self.at[-1],)*2, complex)
        for p, q in ((0, 0), (0, 1), (1, 0), (1, 1)):
            a, b = slice(None, i) if p == 0 else slice(i, None), slice(None, i) if q == 0 else slice(i, None)
            M = np.einsum('nk,kab,mk->anbm', Tm[p], self.A2[:, a, b]*(self.dkz/(2*np.pi))[:, None, None], T[q], optimize=True)
            sa, sb = (0, i) if p == 0 else (i, i+j), (0, i) if q == 0 else (i, i+j); E[self.at[sa[0]]:self.at[sa[1]], self.at[sb[0]]:self.at[sb[1]]] = M.reshape(M.shape[0]*M.shape[1], -1)
        return E
    def solve(self, E, h, eps, mu):
        self.h, self.eps, self.mu = h, eps, mu; A = -E; L, w = self.L, self.w; i = len(self.me); N = len(self.ne); n = np.arange(N+1); q = n*np.pi/L
        for m in range(i):
            kx = m*np.pi/w; c, k2 = self.box(np.full(N+1, m), q); norm = c*w*(1 if m == 0 else .5)*L*np.where(n == 0, 1, .5); r = self.at[m]+np.arange(N); A[r, r] += (norm*(k2-q*q))[1:]
            if m: s = self.at[i+m-1]+n; A[s, s] += norm*(k2-kx*kx); A[r, s[1:]] += (norm*kx*q)[1:]; A[s[1:], r] += (norm*kx*q)[1:]
        self.A = np.linalg.inv(A); return self

def rules(w, h, eps, mu, modes=12):
    """Response per length, (rule, tilt, cut, TM/TE): B(f), B(f cos), B(f cos) with replaced material, coupled."""
    out = np.zeros((4, len(TILT), len(CUT), 2), complex); co = lambda v: np.array([[x[0, 0], x[1, 1]] for x in v]); base = co(Slot(w, h, eps, F, mu, modes=modes).line(0, rad(CUT)))
    for a, t in enumerate(rad(TILT)):
        c, s2 = np.cos(t), np.sin(t)**2; out[0, a] = base; out[1, a] = co(Slot(w, h, eps, F*c, mu, modes=modes).line(0, rad(CUT)))
        q = (eps*mu-s2)/c**2; out[2, a, :, 0] = co(Slot(w, h, eps, F*c, q/eps, modes=modes).line(0, rad(CUT)))[:, 0]; out[2, a, :, 1] = co(Slot(w, h, q/mu, F*c, mu, modes=modes).line(0, rad(CUT)))[:, 1]
        out[3, a] = co(Slot(w, h, eps, F, mu, modes=modes).line(t, rad(CUT)))
    return out

def closed(s, tau, phis):
    """Coupled infinite-line solution, but the opening's field is closed at the ends (its potential part ends at a wall)."""
    k0 = s.k0; kz = -k0*np.sin(tau); m = s.me; kx = m*np.pi/s.w; c, k2 = s.box(m, kz); n = s.w*np.where(m == 0, 1, .5); r = np.arange(len(s.mz)); q = len(m)
    I = np.diag(np.concatenate((c*n*(k2-kz*kz), (c*n*(k2-kx*kx))[1:]))).astype(complex); I[r+1, q+r] = (1j*c*n*kx*kz)[1:]; I[q+r, r+1] = (-1j*c*n*kx*kz)[1:]; A = np.linalg.inv(I-s.outside(kz)); out = []
    for phi in phis:
        d, pol = s.look(tau, phi); b = np.array([s.drive(d, p) for p in pol]); e = A@b.T; rec = b.copy(); rec[:, 1:q] += -2j*k0*d[2]/kx[1:]*b[:, q:]; out.append(-1j*k0/(4*np.pi)*rec@e)
    return np.array(out)

if __name__ == '__main__':
    w = float(sys.argv[1])*1e-3; depths = [1, 2, 5, 10]; t0 = time.time(); lengths = np.arange(.060, .1205, .0075); modes = 5 if w < .004 else 7
    s = Shared(w, F, lengths, modes, 2.2); print(w, 'outside', s.A2.shape, round(time.time()-t0, 1), flush=True); exact = np.zeros((len(FILL), len(depths), len(lengths), len(TILT), len(CUT), 2), complex)
    for l, L in enumerate(lengths):
        E = s.outer(L)
        for a, (eps, mu) in enumerate(FILL.values()):
            for b, h in enumerate(depths):
                s.solve(E, h*1e-3, eps, mu)
                for i, t in enumerate(TILT):
                    for j, p in enumerate(CUT): v = s.field(rad(t), rad(p)); exact[a, b, l, i, j] = v[0, 0], v[1, 1]
        print(w, L, len(E), round(time.time()-t0, 1), flush=True)
    k0 = s.k0; reach = np.array([[np.sin(k0*L*np.sin(q))/(k0*np.sin(q)) if q else L for q in rad(TILT)] for L in lengths])
    names = ('B(f)', 'B(f cos)', 'replaced material', 'coupled', 'coupled, closed ends'); err = np.zeros((len(FILL), len(depths), 5, len(TILT), len(CUT), 2))
    for a, (eps, mu) in enumerate(FILL.values()):
        for b, h in enumerate(depths):
            own = Slot(w, h*1e-3, eps, F, mu, modes=10); ends = np.array([[[v[0, 0], v[1, 1]] for v in closed(own, q, rad(CUT))] for q in rad(TILT)])
            line = np.concatenate((rules(w, h*1e-3, eps, mu), ends[None])); power = (abs(exact[a, b])**2).mean(axis=0); err[a, b] = abs(10*np.log10(abs(line)**2*(reach**2).mean(axis=0)[None, :, None, None]/power))
    for p, pol in enumerate(('TM (HH of the 2-D run)', 'TE (VV of the 2-D run)')):
        for b, h in enumerate(depths):
            print(f'\n{pol}, {sys.argv[1]} x {h} mm: median and 90 % of |error| in dB over six fillings and five cuts\ntilt ' + ' '.join(f'{n:>22s}' for n in names))
            for i, q in enumerate(TILT): print(f'{q:4d} ' + ' '.join('         {:6.1f} {:6.1f}'.format(*np.percentile(err[:, b, r, i, :, p], (50, 90))) for r in range(5)))
