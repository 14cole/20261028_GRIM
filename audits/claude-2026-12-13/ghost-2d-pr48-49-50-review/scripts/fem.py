"""Independent 2-D volume finite-element reference (reviewer's own code).
Tensor-product biquadratic (Q2) elements, complex-coordinate PML, geometric grading at
singular lines, split nodes across the sheet for TE.  e^{+jwt}.  u = Ez (TM/HH) or Hz (TE/VV).
Scene: rectangular bodies (x0,x1,y0,y1,eps,mu) and sheets on ONE horizontal line y=ys:
(xa, xb, Zs).  Bodies may straddle the line.
Far amplitude (GHOST normalisation): amp = -F,  F = <q, exp(jk r.x)>  (see REVIEW.md).
"""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spla, time
ETA0 = 376.730313668; C0 = 299792458.
GP, GW = np.polynomial.legendre.leggauss(4)
N3 = np.array([GP*(GP-1)/2, 1-GP**2, GP*(GP+1)/2]); D3 = np.array([GP-.5, -2*GP, GP+.5])

def mesh1d(breaks, sing, h, L):
    """sing: set of graded coordinates (depth L) or dict coordinate -> depth."""
    if not isinstance(sing, dict): sing = {v: L for v in sing}
    xs = [breaks[0]]
    for a, b in zip(breaks[:-1], breaks[1:]):
        n = b - a; left, right = [], []; hl = h(a, b) if callable(h) else h
        if a in sing:
            d = hl*2.**-sing[a]; t = 0
            while d < hl and t + d < n/2: t += d; left.append(t); d *= 2
        if b in sing:
            d = hl*2.**-sing[b]; t = 0
            while d < hl and t + d < n/2: t += d; right.append(n - t); d *= 2
        lo = left[-1] if left else 0.; hi = right[-1] if right else n
        hh = h(a, b) if callable(h) else h
        m = max(1, int(np.ceil((hi - lo)/hh - 1e-9)))
        mid = list(lo + (hi - lo)*np.arange(1, m)/m)
        xs += [a + v for v in left + mid + right[::-1]] + [b]
    v = np.array(xs)                              # element vertices
    nodes = np.empty(2*len(v) - 1); nodes[::2] = v; nodes[1::2] = .5*(v[:-1] + v[1:])
    return nodes

def mats1d(nodes, wk, wm):
    """1-D Q2 stiffness with weight wk(x) and mass with weight wm(x)."""
    ne = (len(nodes) - 1)//2; a = nodes[0:-1:2]; b = nodes[2::2]; hh = (b - a)/2
    xg = a[:, None] + hh[:, None]*(GP[None] + 1)
    K = np.einsum('eg,ig,jg->eij', wk(xg)*GW[None]/hh[:, None], D3, D3)
    M = np.einsum('eg,ig,jg->eij', wm(xg)*GW[None]*hh[:, None], N3, N3)
    idx = 2*np.arange(ne)[:, None] + np.arange(3)[None]
    I = np.repeat(idx, 3, axis=1).ravel(); J = np.tile(idx, (1, 3)).ravel(); n = len(nodes)
    return sp.csr_matrix((K.ravel(), (I, J)), (n, n)), sp.csr_matrix((M.ravel(), (I, J)), (n, n))

class Scene:
    def __init__(self, freq_hz, bodies, sheets, ys, te, h, L=8, buffer=None, pml=None, sigma=None, verbose=False, Lc=None, h_body=None):
        self.k = k = 2*np.pi*freq_hz/C0; lam = 2*np.pi/k; self.te = te
        buffer = lam/6 if buffer is None else buffer; pml = lam/2 if pml is None else pml
        xs = sorted({v for b in bodies for v in b[:2]} | {v for s in sheets for v in s[:2]})
        yv = sorted({v for b in bodies for v in b[2:4]} | {ys})
        self.xi = (xs[0] - buffer, xs[-1] + buffer); self.yi = (yv[0] - buffer, yv[-1] + buffer)
        bx = [self.xi[0] - pml, self.xi[0]] + xs + [self.xi[1], self.xi[1] + pml]
        # deep grading (depth L) only at sheet end points and on the sheet line; other material edges use Lc
        Lc = L if Lc is None else min(Lc, L); ends = {v for s in sheets for v in s[:2]}
        sx_ = {v: (L if v in ends else Lc) for v in xs}; sy_ = {v: (L if v == ys else Lc) for v in yv}
        if h_body is not None:        # finer elements only in the coordinate ranges covered by bodies
            hx = lambda a, b: h_body if any(a >= q[0] - 1e-12 and b <= q[1] + 1e-12 for q in bodies) else h
            hy = lambda a, b: h_body if any(a >= q[2] - 1e-12 and b <= q[3] + 1e-12 for q in bodies) else h
        else: hx = hy = h
        x = mesh1d(bx, sx_, hx, L)
        ylo = mesh1d([self.yi[0] - pml, self.yi[0]] + [v for v in yv if v < ys] + [ys], sy_, hy, L)
        yup = mesh1d([ys] + [v for v in yv if v > ys] + [self.yi[1], self.yi[1] + pml], sy_, hy, L)
        smax = (sigma if sigma is not None else 12.)*3/pml     # integral of sigma over the layer = `sigma` (default 12)
        def stretch(lim):
            def s(t):
                d = np.maximum(0, np.maximum(lim[0] - t, t - lim[1]))/pml
                return 1 - 1j*smax*d**2/k*1.0
            return s
        sx, sy = stretch(self.xi), stretch(self.yi)
        def chi(lo, hi): return lambda t: ((t > lo) & (t < hi)).astype(float)
        one = lambda t: np.ones_like(t)
        terms = [(1., 1., one, one)] + [((1/(eps if te else mu)) - 1, (mu if te else eps) - 1, chi(b[0], b[1]), chi(b[2], b[3]))
                                         for b in bodies for eps, mu in [b[4:6]]]
        def half(y):
            A = 0; C = 0
            for n, (da, db, cx, cy) in enumerate(terms):
                Kx, Mx = mats1d(x, lambda t: cx(t)/sx(t), lambda t: cx(t)*sx(t))
                Ky, My = mats1d(y, lambda t: cy(t)/sy(t), lambda t: cy(t)*sy(t))
                T = da*(sp.kron(Kx, My) + sp.kron(Mx, Ky)) - k*k*db*sp.kron(Mx, My)
                A = A + T
                if n: C = C + T
            return A.tocsr(), (C.tocsr() if len(terms) > 1 else sp.csr_matrix(A.shape, dtype=complex))
        Al, Cl = half(ylo); Au, Cu = half(yup)
        nx, nl, nu = len(x), len(ylo), len(yup)
        # global numbering: lower block, then upper rows iy>=1, then duplicated sheet nodes (TE)
        low = np.arange(nx*nl).reshape(nx, nl); up = np.empty((nx, nu), int)
        up[:, 1:] = nx*nl + np.arange(nx*(nu - 1)).reshape(nx, nu - 1); up[:, 0] = low[:, -1]
        ntot = nx*nl + nx*(nu - 1)
        self.sheet_nodes = []; Ms = sp.csr_matrix((nx, nx), dtype=complex); self.split = np.zeros(nx, bool)
        for xa, xb, zs in sheets:
            zf = zs if callable(zs) else (lambda t, z=zs: z + 0*t)      # constant or tapered Zs(x)
            cf = (lambda t, zf=zf: 1j*k*zf(t)/ETA0) if te else (lambda t, zf=zf: 1j*k*ETA0/zf(t))
            _, m = mats1d(x, one, lambda t, cf=cf, w=chi(xa, xb): np.where(w(t) > 0, cf(t), 0)); Ms = Ms + m
            self.split |= (x > xa + 1e-12) & (x < xb - 1e-12)
        if te:
            ids = np.flatnonzero(self.split); up[ids, 0] = ntot + np.arange(len(ids)); ntot += len(ids)
        self.x, self.ylo, self.yup, self.low, self.up = x, ylo, yup, low, up
        Pl = sp.csr_matrix((np.ones(low.size), (np.arange(low.size), low.ravel())), (low.size, ntot))
        Pu = sp.csr_matrix((np.ones(up.size), (np.arange(up.size), up.ravel())), (up.size, ntot))
        A = Pl.T@Al@Pl + Pu.T@Au@Pu; self.C = (Pl.T@Cl@Pl + Pu.T@Cu@Pu).tocsr()
        lineL = sp.csr_matrix((np.ones(nx), (np.arange(nx), low[:, -1])), (nx, ntot))
        lineU = sp.csr_matrix((np.ones(nx), (np.arange(nx), up[:, 0])), (nx, ntot))
        if te:
            J = lineU - lineL; self.S = (J.T@Ms@J).tocsr(); self.J = J
            _, self.m1 = mats1d(x, one, lambda t: sum(chi(xa, xb)(t) for xa, xb, _ in sheets) if sheets else 0*t)
        else:
            self.S = (lineL.T@Ms@lineL).tocsr()
        A = (A + self.S).tocsr(); self.ys = ys
        X = np.empty(ntot); Y = np.empty(ntot)
        X[low] = x[:, None]; Y[low] = ylo[None]; X[up] = x[:, None]; Y[up] = yup[None]
        self.X, self.Y = X, Y
        fixed = np.zeros(ntot, bool)
        fixed[low[[0, -1]].ravel()] = True; fixed[up[[0, -1]].ravel()] = True; fixed[low[:, 0]] = True; fixed[up[:, -1]] = True
        self.free = np.flatnonzero(~fixed); self.ntot = ntot
        t0 = time.time()
        self.lu = spla.splu(A[self.free][:, self.free].tocsc())
        if verbose: print('fem dofs', ntot, 'lu s', round(time.time() - t0, 1), flush=True)

    def wave(self, deg):
        c, s = np.cos(np.deg2rad(deg)), np.sin(np.deg2rad(deg))
        w = np.exp(1j*self.k*(self.X*c + self.Y*s)); return w, 1j*self.k*s*w

    def amplitudes(self, inc, obs=None):
        """Returns array [len(inc), len(obs)] (or monostatic vector if obs is None)."""
        out = []; self.us = []
        for a in inc:
            ui, dyi = self.wave(a)
            rhs = -(self.C@ui)
            rhs = rhs + (self.J.T@(self.m1@dyi[self.low[:, -1]]) if self.te else -(self.S@ui))
            us = np.zeros(self.ntot, complex); us[self.free] = self.lu.solve(rhs[self.free]); u = ui + us; self.us.append(us)
            row = []
            for o in ([a] if obs is None else obs):
                w, dyw = self.wave(o)
                F = -(w@(self.C@u))
                F += (dyw[self.low[:, -1]]@(self.m1@(self.J@u))) if self.te else -(w@(self.S@u))
                row.append(-F)
            out.append(row)
        out = np.array(out); return out[:, 0] if obs is None else out

BRIDGE = dict(bodies=[(-.12, -.045, -.022, .032, 3.4-.08j, 1+0j), (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j)],
              sheets=[(-.045, .055, 120-35j)], ys=0.)
