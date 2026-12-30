"""The study's exact gap with ends (tools/GHOST/studies/slanted_looks/slot.py, Finite) against a second solution of my own.

slot_rwg.py CHECKOUT RWG_SO [across=6] [cells=2.5] [only=NUMBER]

A box w wide, h deep and L long under an infinite metal plane y = 0, open at the top, filled with eps, mu; 10 GHz. Here
the opening carries magnetic currents on small triangles (RWG). Above the plane they act like electric currents in free
space by duality and are doubled by the mirror image; that matrix comes from the spatial integral of
fifth_round/scripts/po/rwg.c (compiled copy RWG_SO), not from a spectrum. Below, the field of the box is summed over its
modes. The two solutions share no code and no basis functions. Levels straight back to the radar, dBsm.
"""
import ctypes
import sys
import time

import numpy as np

T = sys.argv[1]
sys.path[:0] = [T+'/tools/GHOST/studies/slanted_looks']
import slot  # noqa: E402

LIB = ctypes.CDLL(sys.argv[2])
OPTION = dict(a.split('=') for a in sys.argv[3:])


def rwg(tri):
    """Edges shared by two triangles: for each corner the number of the edge opposite, and its signed length."""
    points, c = np.unique(np.round(tri.reshape(-1, 3)/1e-9).astype(np.int64), axis=0, return_inverse=True)
    c = c.reshape(-1, 3)
    sides = np.sort(np.stack([c[:, [1, 2]], c[:, [2, 0]], c[:, [0, 1]]], 1).reshape(-1, 2), axis=1)
    _, e, u = np.unique(sides, axis=0, return_inverse=True, return_counts=True)
    e = e.ravel()
    number = np.full(len(u), -1)
    number[u == 2] = np.arange((u == 2).sum())
    first = np.zeros(len(u), int)
    first[e[::-1]] = np.arange(len(e))[::-1]
    sign = np.where(first[e] == np.arange(len(e)), 1., -1.)
    length = np.linalg.norm(tri[:, [1, 2, 0]]-tri[:, [2, 0, 1]], axis=2).ravel()
    n = int((u == 2).sum())
    place = number[e]
    return np.where(place < 0, n, place).astype(np.int64), np.where(place < 0, 0., sign*length), n


def above(tri, place, signed, n, k):
    """<f_m, f_n G> - <div f_m, div f_n G>/k^2 with G = exp(-jkR)/(4 pi R)."""
    U = np.zeros((n+1, n+1), complex)
    p = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t))
    t = np.ascontiguousarray(tri)
    LIB.fill(ctypes.c_long(len(tri)), p(t, ctypes.c_double), p(place, ctypes.c_long), p(signed, ctypes.c_double),
             ctypes.c_long(n+1), ctypes.c_double(k), U.ctypes.data_as(ctypes.c_void_p), ctypes.c_int(2))
    return (U+U.T)[:n, :n]


class Opening:
    def __init__(self, w, h, eps, mu, L, ghz, across, cells):
        self.k = k0 = 2*np.pi*ghz*1e9/slot.C0
        x = np.sin(np.linspace(-np.pi/2, np.pi/2, across+1))*w/2                 # closer to the rims, where the field is singular
        z = np.linspace(-L/2, L/2, int(round(L*1e3*cells))+1)
        tri = []
        for i in range(len(x)-1):
            for j in range(len(z)-1):
                a, b, c, d = [(x[i], 0, z[j]), (x[i+1], 0, z[j]), (x[i+1], 0, z[j+1]), (x[i], 0, z[j+1])]
                tri += [(a, b, c), (a, c, d)] if (i+j) % 2 else [(a, b, d), (b, c, d)]
        self.tri = tri = np.array(tri, float)
        place, signed, self.n = rwg(tri)
        A = 2j*k0*above(tri, place, signed, self.n, k0)
        # Gauss points (Duffy) for the modes of the box and for the incident wave
        g, u = np.polynomial.legendre.leggauss(8)
        g, u = (g+1)/2, u/2
        s, t = np.meshgrid(g, g, indexing='ij')
        weight = (u[:, None]*u*(1-s)).ravel()*2
        corner = np.stack([(1-s)*(1-t), s, (1-s)*t], -1).reshape(-1, 3)
        self.q = q = np.einsum('ga,tax->tgx', corner, tri)
        self.f = signed.reshape(-1, 3)[:, None, :, None]*.5*(q[:, :, None]-tri[:, None])*weight[None, :, None, None]   # f dA, by point and corner
        self.place = place
        k2 = k0**2*eps*mu
        modes, along = int(OPTION.get('modes', 5*across)), int(OPTION.get('along', 3*(len(z)-1)))
        nz = np.arange(along+1)
        kz = nz*np.pi/L
        phase = np.pi/L*(q[:, :, 2]+L/2)
        cos, sin = np.cos(phase[..., None]*nz), np.sin(phase[..., None]*nz)
        for m in range(modes+1):
            kx = m*np.pi/w
            sx, cx = np.sin(kx*(q[:, :, 0]+w/2)), np.cos(kx*(q[:, :, 0]+w/2))
            X = self.gather(np.einsum('tga,tg,tgn->tan', self.f[..., 0], sx, cos, optimize=True))
            Z = self.gather(np.einsum('tga,tg,tgn->tan', self.f[..., 2], cx, sin, optimize=True))
            beta = np.sqrt(k2-kx**2-kz**2+0j)
            beta = np.where(beta.imag > 0, -beta, beta)
            deep = abs((beta*h).imag) > 30
            cot = np.where(deep, 1j, np.cos(np.where(deep, 1, beta*h))/np.sin(np.where(deep, 1, beta*h)))
            with np.errstate(all='ignore'):
                c = cot/beta/(1j*k0*mu)
            px = 0*kz if m == 0 else 1/(w/2*L*np.where(nz == 0, 1, .5))
            pz = np.where(nz == 0, 0, 1/((w if m == 0 else w/2)*L/2))
            both = np.where(nz == 0, 0, px)
            A += (X*(c*(k2-kx**2)*px))@X.T+(Z*(c*(k2-kz**2)*pz))@Z.T
            cross = (X*(c*kx*kz*both))@Z.T
            A -= cross+cross.T
        self.inverse = np.linalg.inv(A)

    def gather(self, each):
        whole = np.zeros((self.n+1, each.shape[-1]))
        np.add.at(whole, self.place, each.reshape(-1, each.shape[-1]))
        return whole[:self.n]

    def field(self, tau, phi):
        d, pol = slot.Slot.look(None, tau, phi)
        wave = np.exp(1j*self.k*(self.q@d))
        g = []
        for e in pol:
            value = np.zeros(self.n+1, complex)
            np.add.at(value, self.place, np.einsum('tgax,x,tg->ta', self.f, -np.cross(d, e), wave).ravel())
            g.append(value[:self.n])
        g = np.array(g)
        return 1j*self.k/np.pi*g@self.inverse@g.T


CASES = [('empty 3 x 2 mm, 55 mm long', 3e-3, 2e-3, 1., 1., .055), ('resin 3 x 2 mm, 55 mm long', 3e-3, 2e-3, 3.4-.034j, 1., .055),
         ('resin 2 x 2.5 mm, 45 mm long', 2e-3, 2.5e-3, 3.4-.034j, 1., .045), ('absorber 3 x 1.5 mm, 50 mm long', 3e-3, 1.5e-3, 6-1.2j, 1.6-.5j, .050)]
db = lambda v: 20*np.log10(abs(v))+10*np.log10(4*np.pi)
for number, (name, w, h, eps, mu, L) in enumerate(CASES):
    if int(OPTION.get('only', number)) != number:
        continue
    start = time.time()
    mine = Opening(w, h, eps, mu, L, 10., int(OPTION.get('across', 6)), float(OPTION.get('cells', 2.5)))
    middle = time.time()
    theirs = slot.Finite(w, h, eps, 10., L, mu=mu, modes=6)
    print(f'{number} {name}: {mine.n} unknowns, {middle-start:.0f} s, the study {time.time()-middle:.0f} s')
    for tilt in (0, 30, 45, 60):
        for cut in (90, 60, 30):
            a, b = (s.field(np.radians(tilt), np.radians(cut)) for s in (mine, theirs))
            print(f'   tilt {tilt:2} cut {cut:2}: along the gap (TM) {db(a[0, 0]):7.2f} {db(b[0, 0]):7.2f} ({db(a[0, 0])-db(b[0, 0]):+5.2f})'
                  f'   across it (TE) {db(a[1, 1]):7.2f} {db(b[1, 1]):7.2f} ({db(a[1, 1])-db(b[1, 1]):+5.2f})'
                  f'   crossed {db(a[0, 1]+1e-12):7.2f} {db(b[0, 1]+1e-12):7.2f}', flush=True)
