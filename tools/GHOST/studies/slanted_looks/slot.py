"""Filled slot in an infinite metal plane y = 0 (outside y > 0), along z: exact by matching at its opening.

Width w (x), depth h, filling eps, mu; time exp(+j w t), lengths in meters. ``line``: infinitely long, wave
exp(+j k0 dz z) along it (its 2-D problem for dz = 0). ``Finite``: length L, full 3-D. The field in the opening is
Ex = sum a cos(m pi (x+w/2)/w) ..., Ez = sum b sin(m pi (x+w/2)/w) ..., exact modes of the box below, and a
plane-wave spectrum above. No code of GHOST is used.
"""
import numpy as np
C0 = 299792458.


def trans(kind, order, width, k):
    """Integral over 0..width of cos or sin(order pi s/width) times exp(j k (s - width/2)); k is an array."""
    a = order[:, None]*np.pi/width; k = k[None, :]
    def e(q): x = q*width/2; return width*np.where(abs(x) < 1e-6, 1-x*x/6, np.sin(x)/np.where(abs(x) < 1e-6, 1, x))      # integral of exp(j q (s-width/2))
    up, down = np.exp(1j*a*width/2)*e(k+a), np.exp(-1j*a*width/2)*e(k-a)
    return (up+down)/2 if kind == 'cos' else (up-down)/2j


def contour(k0, bend, top, step, points=8):
    """Nodes and weights from -top to top, bent around the branch points at -k0..k0; panels no longer than step."""
    edge = [0., .01, .03, .07, .15, .3, .5, .7, .85, 1., 1.15, 1.3, 1.6, 2., 2.6, 3.3]
    edge = [v*k0 for v in edge]
    fine = []
    for a, b in zip(edge, edge[1:]): n = max(1, int(np.ceil((b-a)/step))); fine += list(np.linspace(a, b, n+1)[:-1])
    fine.append(edge[-1]); n = max(1, int(np.ceil((top-edge[-1])/step))); fine += list(np.linspace(edge[-1], top, n+1)[1:]) if top > edge[-1] else []
    g, u = np.polynomial.legendre.leggauss(points); fine = np.array(fine); half = np.diff(fine)/2; mid = (fine[1:]+fine[:-1])/2
    t = (mid[:, None]+half[:, None]*g).ravel(); q = (half[:, None]*u).ravel()
    s = t/k0; f = s*np.exp(-(s/1.4)**2)*2; df = (1-2*(s/1.4)**2)*np.exp(-(s/1.4)**2)*2/k0
    kx, dk = t+1j*bend*f, q*(1+1j*bend*df)
    return np.concatenate((-kx[::-1], kx)), np.concatenate((dk[::-1], dk))


class Slot:
    def __init__(self, w, h, eps, f, mu=1., modes=10, reach=900.):
        self.w, self.h, self.eps, self.mu, self.k0 = w, h, eps, mu, 2*np.pi*f*1e9/C0
        self.me, self.mz = np.arange(modes+1), np.arange(1, modes+1)
        self.kx, self.dk = contour(self.k0, .45*self.k0, reach/w, 2.5/w)
        self.X, self.Z = trans('cos', self.me, w, self.kx), trans('sin', self.mz, w, self.kx)
        self.Xm, self.Zm = trans('cos', self.me, w, -self.kx), trans('sin', self.mz, w, -self.kx)

    def outside(self, kz):
        """Reaction matrix (times eta0) of the fields above, for exp(-j kz z)."""
        k0, kx = self.k0, self.kx; ky = -1j*np.sqrt(kx*kx+kz*kz-k0*k0+0j); q = self.dk/(2*np.pi*ky*k0)
        xx, xz, zz = (k0*k0-kz*kz)*q, kx*kz*q, (k0*k0-kx*kx)*q
        return np.block([[(self.Xm*xx)@self.X.T, (self.Xm*xz)@self.Z.T], [(self.Zm*xz)@self.X.T, (self.Zm*zz)@self.Z.T]])

    def box(self, m, kz):
        """The factor j cot(beta h)/(beta k0 mu) of the modes below, and k^2."""
        k2 = self.k0**2*self.eps*self.mu; beta = np.sqrt(k2-(m*np.pi/self.w)**2-kz**2+0j)
        return 1j*np.cos(beta*self.h)/np.sin(beta*self.h)/(beta*self.k0*self.mu) if abs(beta*self.h).max() < 30 else 1j/np.tan(beta*self.h)/(beta*self.k0*self.mu), k2

    def look(self, tau, phi):
        """Direction to the radar, and its polarizations along (TM, HH of 2-D) and across the line (TE, VV of 2-D)."""
        d = np.array([np.cos(tau)*np.cos(phi), np.cos(tau)*np.sin(phi), np.sin(tau)])
        return d, np.array([(np.array([0, 0, 1])-d*d[2])/np.cos(tau), [-np.sin(phi), np.cos(phi), 0]])

    def drive(self, d, p):
        """What a wave from d with the field p does on Ex and Ez (times eta0), without the part along z."""
        c = np.cross(d, p); k = np.array([self.k0*d[0]])
        return np.concatenate((2*c[2]*trans('cos', self.me, self.w, k)[:, 0], -2*c[0]*trans('sin', self.mz, self.w, k)[:, 0]))

    def line(self, tau, phis, coupled=True):
        """Response per length to the radar's own direction: array (phi, received TM/TE, sent TM/TE)."""
        k0 = self.k0; kz = -k0*np.sin(tau); m = self.me; kx = m*np.pi/self.w
        c, k2 = self.box(m, kz); n = self.w*np.where(m == 0, 1, .5)
        inside = np.diag(np.concatenate((c*n*(k2-kz*kz), (c*n*(k2-kx*kx))[1:]))).astype(complex); r = np.arange(len(self.mz)); q = len(m)
        inside[r+1, q+r] = (1j*c*n*kx*kz)[1:]; inside[q+r, r+1] = (-1j*c*n*kx*kz)[1:]
        A = np.linalg.inv(inside-self.outside(kz)); out = []
        for phi in phis:
            d, pol = self.look(tau, phi); b = np.array([self.drive(d, p) for p in pol])
            out.append(-1j*k0/(4*np.pi)*b@A@b.T)
        return np.array(out)


class Finite(Slot):
    def __init__(self, w, h, eps, f, L, along=None, **options):
        super().__init__(w, h, eps, f, **options); self.L = L
        N = along or int(np.ceil(L*self.k0/np.pi*max(1, abs(np.sqrt(eps*self.mu)))))+14
        self.ne, self.nz = np.arange(1, N+1), np.arange(N+1)      # sin for Ex, cos for Ez
        kz, dk = contour(self.k0, min(.45*self.k0, 1.5/L), 6*N*np.pi/L, 2.5/L)
        A2 = np.array([self.outside(v) for v in kz]); i, j = len(self.me), len(self.mz)
        T = [trans('sin', self.ne, L, kz)]*i+[trans('cos', self.nz, L, kz)]*j; Tm = [trans('sin', self.ne, L, -kz)]*i+[trans('cos', self.nz, L, -kz)]*j
        self.at = np.cumsum([0]+[len(t) for t in T]); A = np.zeros((self.at[-1],)*2, complex)
        for a in range(i+j):
            for b in range(i+j): A[self.at[a]:self.at[a+1], self.at[b]:self.at[b+1]] = -(Tm[a]*(A2[:, a, b]*dk/(2*np.pi)))@T[b].T
        self.ext = -A.copy()
        for m in range(i):                                       # the box: modes m, n
            kx = m*np.pi/w; n = np.arange(N+1); q = n*np.pi/L; c, k2 = self.box(np.full(N+1, m), q)
            norm = c*w*(1 if m == 0 else .5)*L*np.where(n == 0, 1, .5); r = self.at[m]+np.arange(N); A[r, r] += (norm*(k2-q*q))[1:]
            if m:
                s = self.at[i+m-1]+n; A[s, s] += norm*(k2-kx*kx); A[r, s[1:]] += (norm*kx*q)[1:]; A[s[1:], r] += (norm*kx*q)[1:]
        self.A = np.linalg.inv(A)

    def field(self, tau, phi):
        d, pol = self.look(tau, phi); k = np.array([self.k0*d[2]]); s, c = trans('sin', self.ne, self.L, k)[:, 0], trans('cos', self.nz, self.L, k)[:, 0]
        i = len(self.me); b = np.array([np.concatenate([v*(s if a < i else c) for a, v in enumerate(self.drive(d, p))]) for p in pol])
        return -1j*self.k0/(4*np.pi)*b@self.A@b.T
