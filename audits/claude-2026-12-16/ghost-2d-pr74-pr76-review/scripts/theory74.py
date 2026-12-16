"""Independent study of the complementary (core) Robin resonances behind the PR #74 eligibility floor.  No GHOST code is used.

Interior problem of the PEC core D filled with the coating wavenumber k (time factor e^{+iwt}, Im k < 0):
    (Laplace + k^2) u = 0 in D,   du/dn = i k u on the boundary (outward normal)      <- standard coating potential S + D/(ik)
Nontrivial solutions are the resonances that the 'core' sign removes.  Part A: circle, zeros of J_n(z) + i J_n'(z), z = k a.
Part B: arbitrary smooth cores by a Nystrom discretisation (Kress logarithmic splitting) of (1/2 + K' - i k S) phi = 0, u = S phi,
verified against part A.  Every curve is scaled to perimeter 2 pi, so the PR criterion -Im(k) L / (2 pi) >= 1 reads -Im k >= 1.
usage: theory74.py OUT.json [part=A|B|AB] [n=96]"""
import json, sys
import numpy as np
from scipy import special as sp, optimize as so
out = sys.argv[1]; kw = dict(a.split('=', 1) for a in sys.argv[2:]); part = kw.get('part', 'AB')
rep = {}

def refine(f, z0, lo=None):
    try:
        z = so.newton(f, z0, tol=1e-13, maxiter=80)
        if not np.isfinite(z) or abs(f(z)) > 1e-8: return None
        return complex(z)
    except Exception: return None
def unique(zs, tol=1e-6):
    res = []
    for z in zs:
        if z is not None and all(abs(z-w) > tol for w in res): res.append(z)
    return res

if 'A' in part:
    zeros = []
    for n in range(0, 61):
        f = lambda z, n=n: sp.jv(n, z) + 1j*sp.jvp(n, z)
        x = np.linspace(.05, 70, 1400); y = -np.linspace(.02, 6, 240); Z = x[None]+1j*y[:, None]; F = abs(f(Z))/np.exp(abs(Z.imag))
        loc = (F < np.roll(F, 1, 0)) & (F < np.roll(F, -1, 0)) & (F < np.roll(F, 1, 1)) & (F < np.roll(F, -1, 1)); loc[[0, -1]] = False; loc[:, [0, -1]] = False
        for z in unique([refine(f, z0) for z0 in Z[loc]]):
            if z.real > 0 and -6.5 < z.imag < 0: zeros.append((n, z.real, z.imag, float(abs(sp.jv(n, z) - 1j*sp.jvp(n, z)))))
    zeros.sort(key=lambda r: -r[2])
    rep['circle_zeros'] = zeros; rep['circle_count'] = len(zeros)
    rep['circle_min_abs_im'] = zeros[0]; rep['circle_below_1'] = [z for z in zeros if -z[2] < 1]
    rep['circle_per_order_min'] = {n: min((-(z[2]), z[1]) for z in zeros if z[0] == n) for n in sorted({z[0] for z in zeros})}
    print('circle: %d zeros with 0<Re<70, -6.5<Im<0; smallest |Im z| = %.6f at n=%d z=%.6f%+.6fi; zeros with |Im z|<1: %d' % (len(zeros), -zeros[0][2], zeros[0][0], zeros[0][1], zeros[0][2], len(rep['circle_below_1'])))
    for n, (im, re) in list(rep['circle_per_order_min'].items())[:12]: print('  n=%2d smallest |Im z| %.4f at Re z %.4f' % (n, im, re))
    # asymptotic check: |Im z| ~ (1/2) ln(const * Re z)
    big = [z for z in zeros if z[0] == 0]; rep['n0_table'] = big[:40]

def shape(name, m):
    t = 2*np.pi*np.arange(m)/m
    def ell(ax, ay): return np.array([ax*np.cos(t), ay*np.sin(t)]), np.array([-ax*np.sin(t), ay*np.cos(t)]), np.array([-ax*np.cos(t), -ay*np.sin(t)])
    if name == 'circle': x, d, dd = ell(1, 1)
    elif name.startswith('ellipse'): x, d, dd = ell(float(name[7:]), 1.)
    elif name == 'kite':
        x = np.array([np.cos(t)+.65*np.cos(2*t)-.65, 1.5*np.sin(t)]); d = np.array([-np.sin(t)-1.3*np.sin(2*t), 1.5*np.cos(t)]); dd = np.array([-np.cos(t)-2.6*np.cos(2*t), -1.5*np.sin(t)])
    elif name == 'squircle':
        c, s_ = np.cos(t), np.sin(t); e = .5; x = np.array([2*np.sign(c)*abs(c)**e, np.sign(s_)*abs(s_)**e]); tt = t
        # superellipse |x/2|^4 + |y|^4 = 1 through a smooth reparametrisation to avoid the derivative singularity at the axes
        th = t - .25*np.sin(4*t)*.0; rr = (np.cos(t)**4 + np.sin(t)**4)**-.25; r1 = (np.cos(t)**4 + np.sin(t)**4)**-1.25*(np.cos(t)**3*np.sin(t) - np.sin(t)**3*np.cos(t))
        h = 1e-5; f = lambda q: (np.cos(q)**4 + np.sin(q)**4)**-.25; r2 = (f(t+h)-2*f(t)+f(t-h))/h**2
        c, s_ = np.cos(t), np.sin(t); x = np.array([2*rr*c, rr*s_]); d = np.array([2*(r1*c-rr*s_), r1*s_+rr*c]); dd = np.array([2*(r2*c-2*r1*s_-rr*c), r2*s_+2*r1*c-rr*s_])
    elif name.startswith('star') or name in ('egg', 'peanut'):
        if name == 'egg': r = 1+.25*np.cos(t)+.1*np.cos(2*t+.7); r1 = -.25*np.sin(t)-.2*np.sin(2*t+.7); r2 = -.25*np.cos(t)-.4*np.cos(2*t+.7); sy = .7
        elif name == 'peanut': r = 1+.45*np.cos(2*t); r1 = -.9*np.sin(2*t); r2 = -1.8*np.cos(2*t); sy = 1.
        elif name == 'star5': r = 1+.3*np.cos(5*t); r1 = -1.5*np.sin(5*t); r2 = -7.5*np.cos(5*t); sy = 1.
        else: r = 1+.22*np.cos(3*t+.4)+.08*np.sin(5*t); r1 = -.66*np.sin(3*t+.4)+.4*np.cos(5*t); r2 = -1.98*np.cos(3*t+.4)-2*np.sin(5*t); sy = .8
        c, s = np.cos(t), np.sin(t); x = np.array([r*c, sy*r*s]); d = np.array([r1*c-r*s, sy*(r1*s+r*c)]); dd = np.array([r2*c-2*r1*s-r*c, sy*(r2*s+2*r1*c-r*s)])
    else: raise ValueError(name)
    L = 2*np.pi/m*np.sum(np.hypot(*d)); s = 2*np.pi/L; x, d, dd = x*s, d*s, dd*s        # perimeter 2 pi
    area = .5*2*np.pi/m*np.sum(x[0]*d[1]-x[1]*d[0]); width = None
    return x, d, dd, float(abs(area))

def operator(x, d, dd):
    m = x.shape[1]; n = m//2; t = 2*np.pi*np.arange(m)/m; J = np.hypot(*d); nu = np.array([d[1], -d[0]])/J
    if np.sum(x[0]*d[1]-x[1]*d[0]) < 0: nu = -nu                                               # outward
    dt = t[:, None]-t[None]; mm = np.arange(1, n)
    R = -2*np.pi/n*np.sum(np.cos(mm[None, None]*dt[..., None])/mm, axis=2) - np.pi/n**2*np.cos(n*dt)
    dx = x[:, :, None]-x[:, None, :]; r = np.hypot(*dx); np.fill_diagonal(r, 1.); logt = np.log(4*np.sin(dt/2)**2 + np.eye(m)); ndot = np.einsum('ki,kij->ij', nu, dx)
    curv = np.einsum('ki,ki->i', nu, dd)/J; C = 0.5772156649015329; I = np.eye(m, dtype=bool); w = np.pi/n
    def A(k):
        kr = k*r; h0 = sp.hankel1(0, kr); h1 = sp.hankel1(1, kr)
        M = .25j*h0*J[None]; M1 = -1/(4*np.pi)*sp.jv(0, kr)*J[None]; M2 = M - M1*logt
        M2[I] = (.25j - C/(2*np.pi) - np.log(k*J/2)/(2*np.pi))*J; M1[I] = -J/(4*np.pi)
        Lk = -.25j*k*h1*ndot/r*J[None]; L1 = k/(4*np.pi)*sp.jv(1, kr)*ndot/r*J[None]; L2 = Lk - L1*logt
        L2[I] = curv/(4*np.pi)*J/J*1.0*1.0; L2[I] = (np.einsum('ki,ki->i', nu, dd)/J**2)/(4*np.pi)*J; L1[I] = 0.
        # use the H0^(2) fundamental solution (decaying for Im k < 0): subtracting the smooth (i/2) J0 terms removes the spurious
        # zeros of H_n^(1)(k a) that the H0^(1) kernel has in the lower half plane
        sm = .5j*sp.jv(0, kr)*J[None]; sm[I] = .5j*J; M2 = M2 - sm; Lsm = .5j*k*sp.jv(1, kr)*ndot/r*J[None]; Lsm[I] = 0.; L2 = L2 + Lsm
        S = R*M1 + w*M2; Kp = R*L1 + w*L2
        return .5*np.eye(m) + Kp - 1j*k*S
    return A

if 'B' in part:
    m = int(kw.get('n', 96)); rep['shapes'] = {}; rng = np.random.default_rng(1)
    for name in kw.get('shapes', 'circle,ellipse2,ellipse5,kite,star,egg,peanut,squircle,ellipse10,star5').split(','):
        mm = int(m*1.5) if name in ('ellipse10', 'star5', 'squircle') else m
        x, d, dd, area = shape(name, mm); A = operator(x, d, dd); u, v = rng.normal(size=(2, mm))+1j*rng.normal(size=(2, mm))
        g = lambda k: 1/(u@np.linalg.solve(A(k), v))                                         # analytic in k, zero at a resonance
        re = np.arange(float(kw.get('remin', .3)), float(kw.get('remax', 14))+1e-9, .1); im = -np.arange(.05, float(kw.get('immax', 4))+1e-9, .08); G = np.array([[abs(g(a+1j*b)) for a in re] for b in im])
        loc = (G < np.roll(G, 1, 0)) & (G < np.roll(G, -1, 0)) & (G < np.roll(G, 1, 1)) & (G < np.roll(G, -1, 1)); loc[[0, -1]] = False; loc[:, [0, -1]] = False
        starts = [re[j]+1j*im[i] for i, j in zip(*np.nonzero(loc))] + [a+1j*b for a in re[::3] for b in im[::3] if -b < 1.25]    # exhaustive starts in and just above the strip below the floor
        zs = unique([refine(g, z0) for z0 in starts], 1e-5)
        zs = [z for z in zs if z.real > .2 and -float(kw.get('immax', 4))-.2 < z.imag < -1e-3 and z.real < float(kw.get('remax', 14))+.2 and np.linalg.svd(A(z), compute_uv=False)[-1] < 1e-7]
        strip = [(a_, b_) for a_ in re for b_ in im if -b_ <= 1.0]; sv = np.array([np.linalg.svd(A(a_+1j*b_), compute_uv=False)[-1] for a_, b_ in strip]); j_ = int(sv.argmin())
        near = [float(np.linalg.svd(A(z+.07*np.exp(1j*ph)), compute_uv=False)[-1]) for z in zs[:12] for ph in (0., 2.1, 4.2)]
        strip_scan = dict(points=len(strip), min_sigma=float(sv.min()), at=strip[j_], median_sigma=float(np.median(sv)), sigma_at_0p07_from_true_zeros=[min(near), max(near)] if near else None)
        zs.sort(key=lambda z: -z.imag); hyd = 2*area/(2*np.pi)                               # 2A/L (equals the radius for a circle); perimeter radius is 1
        rep['shapes'][name] = dict(strip_scan=strip_scan, points=mm, area=area, two_area_over_perimeter=hyd, count=len(zs), zeros=[(z.real, z.imag) for z in zs],
                                   min_abs_im=-zs[0].imag if zs else None, below_floor=[(z.real, z.imag) for z in zs if -z.imag < 1],
                                   min_abs_im_times_2A_over_L=min(-z.imag for z in zs)*hyd if zs else None)
        print('%-10s pts %3d  2A/L %.3f  zeros %3d  smallest -Im k (floor is 1): %s  ; in units of 2A/L: %s ; zeros below the floor: %d %s' % (
            name, mm, hyd, len(zs), '%.4f at Re k %.3f' % (-zs[0].imag, zs[0].real) if zs else '-', '%.3f' % (-zs[0].imag*hyd) if zs else '-',
            len(rep['shapes'][name]['below_floor']), ['%.3f%+.3fi' % z for z in rep['shapes'][name]['below_floor'][:6]]), '| strip sigma_min %.3f (0.07 from a true zero: %s)' % (strip_scan['min_sigma'], strip_scan['sigma_at_0p07_from_true_zeros'] and '%.3f..%.3f' % tuple(strip_scan['sigma_at_0p07_from_true_zeros'])), flush=True)
        json.dump(rep, open(out, 'w'), indent=1)
json.dump(rep, open(out, 'w'), indent=1)
