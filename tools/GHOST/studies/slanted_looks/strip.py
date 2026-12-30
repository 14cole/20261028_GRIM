"""A coating strip (w x h x L) on an infinite metal plane as a lattice of coupled electric and magnetic dipoles.
Finite strip against the infinitely long one of the same lattice: this isolates what the ends and the slant do.

    python strip.py resin 4 1        # resin, lossy or absorber; width and thickness in mm; about 20 s
"""
import sys
import time

import numpy as np

C0 = 299792458.; rad = np.radians
def dyad(r, k):
    """6 x 6 field matrix (E, eta H) of (P, M) at distance vectors r[..., 3], time exp(+jwt)."""
    R = np.sqrt((r*r).sum(-1)); n = r/R[..., None]; g = np.exp(-1j*k*R)/(4*np.pi*R); nn = n[..., :, None]*n[..., None, :]; I = np.eye(3)
    e = g[..., None, None]*(k*k*(I-nn)+(3*nn-I)*(1/R**2+1j*k/R)[..., None, None]); z = np.zeros_like(R)
    c = np.stack([np.stack([z, -n[..., 2], n[..., 1]], -1), np.stack([n[..., 2], z, -n[..., 0]], -1), np.stack([-n[..., 1], n[..., 0], z], -1)], -2)*(k*k*g*(1+1/(1j*k*R)))[..., None, None]
    return np.concatenate((np.concatenate((e, -c), -1), np.concatenate((c, e), -1)), -2)
IMG = np.diag([-1, 1, -1, 1, -1, 1.])
class Strip:
    def __init__(self, nx, ny, d, eps, mu, f):
        self.k = 2*np.pi*f*1e9/C0; self.d = d; x, y = np.meshgrid((np.arange(nx)-(nx-1)/2)*d, (np.arange(ny)+.5)*d, indexing='ij'); self.xy = np.stack((x.ravel(), y.ravel()), 1); self.n = nx*ny
        a = [3*d**3*(v-1)/(v+2) for v in (eps, mu)]; self.use = np.r_[0:3, 3:6] if mu != 1 else np.arange(3)
        self.inv = np.repeat([1/v+1j*self.k**3/(6*np.pi) if v != 0 else 0 for v in a], 3)[self.use]; self.m = len(self.use)
    def slab(self, z):
        """Coupling of all pairs in the cross-section at axial distances z: [z, i, j, 6, 6]; the self term is left out."""
        D = np.zeros((len(z), self.n, self.n, 3)); D[..., 0] = self.xy[:, None, 0]-self.xy[None, :, 0]; D[..., 1] = self.xy[:, None, 1]-self.xy[None, :, 1]; D[..., 2] = np.asarray(z)[:, None, None]
        same = (abs(D).max(-1) < 1e-9); D[same] = 1.; G = dyad(D, self.k); G[same] = 0; D[same] = 0; D[..., 1] = self.xy[:, None, 1]+self.xy[None, :, 1]
        return (G+dyad(D, self.k)@IMG)[..., self.use[:, None], self.use]
    def host(self, d, p, z=0.):
        out = np.zeros((self.n, 6), complex); h = -np.cross(d, p)
        for s, E, H in ((1, p, h), (-1, p*[-1, 1, -1], h*[1, -1, 1])): out += np.exp(1j*self.k*(d[0]*self.xy[:, 0]+s*d[1]*self.xy[:, 1]))[:, None]*np.concatenate((E, H))
        return out[:, self.use]
    def look(self, tau, phi): d = np.array([np.cos(tau)*np.cos(phi), np.cos(tau)*np.sin(phi), np.sin(tau)]); return d, np.array([(np.array([0, 0, 1])-d*d[2])/np.cos(tau), [-np.sin(phi), np.cos(phi), 0]])
    def line(self, tau, phis, reach=16000):
        """Per length (phi, TM/TE): received straight back, and on the cone."""
        b = self.k*np.sin(tau); q = np.arange(1, reach); t = q/reach; w = np.where(t < .2, 1, .5*(1+np.tanh(1/np.clip((t-.2)/.8, 1e-9, None)-1/np.clip(1-(t-.2)/.8, 1e-9, None)))) if True else 1
        A = -self.slab([0.])[0]
        for part in np.array_split(q, 40): z = part*self.d; W = w[part-1]; A -= np.einsum('zijab,z->ijab', self.slab(z), W*np.exp(-1j*b*z))+np.einsum('zijab,z->ijab', self.slab(-z), W*np.exp(1j*b*z))
        N = self.n*self.m; A = A.transpose(0, 2, 1, 3).reshape(N, N)+np.diag(np.tile(self.inv, self.n)); X = np.linalg.inv(A); sign = np.repeat([1, -1], 3)[self.use]; out = np.zeros((2, len(phis), 2), complex)
        for i, phi in enumerate(phis):
            d, pol = self.look(tau, phi); dm, pm = self.look(-tau, phi)
            for p in (0, 1): e = (X@self.host(d, pol[p]).ravel()).reshape(self.n, -1); out[:, i, p] = [(e*self.host(*v)*sign).sum()*self.k**2/(4*np.pi)/self.d for v in ((d, pol[p]), (dm, pm[p]))]
        return out
    def finite(self, nz, taus, phis):
        G = self.slab(np.arange(-(nz-1), nz)*self.d); N = self.n*self.m; G = G.transpose(0, 1, 3, 2, 4).reshape(2*nz-1, N, N); i, j = np.indices((nz, nz)); A = -G[(i-j)+nz-1].transpose(0, 2, 1, 3).reshape(nz*N, nz*N); A[np.diag_indices(nz*N)] += np.tile(self.inv, self.n*nz)
        z = (np.arange(nz)-(nz-1)/2)*self.d; B = np.array([[[(np.exp(1j*self.k*np.sin(t)*z)[:, None]*self.host(self.look(t, p)[0], self.look(t, p)[1][q]).ravel()).ravel() for q in (0, 1)] for p in phis] for t in taus]); X = np.linalg.solve(A, B.reshape(-1, nz*N).T).T.reshape(B.shape)
        return (B*np.tile(np.repeat([1, -1], 3)[self.use], self.n*nz)*X).sum(-1)*self.k**2/(4*np.pi)
MAT = dict(resin=(3.4-.034j, 1.), lossy=(9-6j, 1.), absorber=(6-1.5j, 1.6-.45j)); TILT = np.array([0, 10, 20, 30, 40, 50, 60]); CUT = np.array([30, 60, 90, 120, 150])
if __name__ == '__main__':
    name, nx, ny = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); eps, mu = MAT[name]; d = 1e-3; t0 = time.time(); s = Strip(nx, ny, d, eps, mu, 10.); NZ = np.arange(40, 101, 8) if mu != 1 and nx*ny > 8 else np.arange(60, 121, 8)
    x = np.array([s.finite(n, rad(TILT), rad(CUT)) for n in NZ]); full = [s.line(rad(t), rad(CUT)) for t in TILT]; base = full[0][0]; st = np.sin(rad(TILT)); k = s.k; conv = abs(s.line(rad(60), rad(CUT), 9000)/full[-1]-1).max()
    p = rad(CUT); c2 = np.cos(p)**2; m, n0, e = base[2, 0], base[2, 1], (base[0, 1]+base[4, 1]-2*base[2, 1])/(2*c2[0]); dip = np.array([np.stack((base[:, 0]*(1+q*q*e/m), n0*(1-q*q)+c2*(e+q*q*m)), 1) for q in st])
    rule = np.array([[base]*len(TILT), [Strip(nx, ny, d, eps, mu, 10*np.cos(rad(t))).line(0, p)[0] for t in TILT], [v[1] for v in full], [v[0] for v in full], dip])
    S2 = np.array([np.mean([(np.sin(k*n*d*q/1)/(k*q))**2 if q else (n*d)**2 for n in NZ]) for q in st]); px = (abs(x)**2).mean(axis=0); err = 10*np.log10(abs(rule)**2*S2[None, :, None, None]/px)
    print(f'\n{name} {nx} x {ny} mm: {time.time()-t0:.0f} s, infinite sum converged to {conv:.0e}; |level error| dB median, worst over 5 cuts: today | f cos | cone | straight back | dipoles;  TM || TE; level re broadside')
    for i, t in enumerate(TILT): print(f'{t:3d} ', ' || '.join(' | '.join(f'{np.median(abs(err[r, i, :, p])):5.1f}{abs(err[r, i, :, p]).max():5.1f}' for r in range(5)) for p in (0, 1)), np.round(10*np.log10(px[i].max(0)/px[0].max(0)), 0))
