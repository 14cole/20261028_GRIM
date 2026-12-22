"""Independent reference for a two-interface penetrable cylinder: method of fundamental solutions.
Fields in each region are sums of point sources placed off the analytic interfaces (complex-parameter
continuation of the curves); interface conditions are enforced by least squares at more collocation
points than sources. No boundary integrals, no singular quadrature, no GHOST or cloud solver code.
Time convention exp(+i w t), outgoing H0^(2). Channel 0: beta=eps (VV), channel 1: beta=mu (HH).
Far field F(d) = int exp(i k0 d.x)(du/dn - i k0 d.n u) ds = -4i sum_j c_j exp(i k0 d.y_j)."""
import numpy as np
from scipy.special import hankel2
from scipy.linalg import lstsq
C0 = 299792458.0

def params(family):
    if family == 'ring': return None
    j = {'skew': 13, 'lobes': 0}[family]
    angle, phase = np.random.default_rng(39000+j).uniform(-np.pi, np.pi, size=2)
    return [(.137, .098, 0., 4+j % 6, [.123, .053][j % 6], 0., 0., angle, phase),
            (.049, .016+.004*(j % 5), .71+phase, 3+j % 4, .12, .019, -.012, angle, phase)]

def curve(family, i, t):
    """complex z(t), z'(t) for (possibly complex) t; counterclockwise for increasing real t"""
    t = np.asarray(t, complex)
    if family == 'ring':
        a = (.10, .045)[i]; return a*np.exp(1j*t), 1j*a*np.exp(1j*t)
    a, b, phi, p, w, dx, dy, ang, ph = params(family)[i]
    r = 1+w*(np.cos(p*t+ph)+.38*np.sin(3*t-.6)); dr = w*(-p*np.sin(p*t+ph)+1.14*np.cos(3*t-.6))
    X, Y = a*r*np.cos(t), b*r*np.sin(t); dX, dY = a*(dr*np.cos(t)-r*np.sin(t)), b*(dr*np.sin(t)+r*np.cos(t))
    z = ((X+1j*Y)*np.exp(1j*phi)+dx+1j*dy)*np.exp(1j*ang); dz = (dX+1j*dY)*np.exp(1j*(phi+ang))
    return z, dz

def materials(family, core, loss):
    if family == 'ring': return [1., 3.4-.08j, complex(core, -loss)], [1., 1., 1.]
    if family == 'lobes': return [1., 3.07-.063j, complex(core, -1.2-loss)], [1., 1., 1.36-.08j]
    return [1., 3.07-.063j, complex(core, -loss)], [1., 1., 1.]

def G(k, x, y, n=None):
    """H0^(2)(k|x-y|) and, with n given, its derivative along n at x (points as complex numbers)"""
    d = x[:, None]-y[None, :]; r = abs(d)
    if n is None: return hankel2(0, k*r)
    return hankel2(0, k*r), -k*hankel2(1, k*r)*(d.real*n.real[:, None]+d.imag*n.imag[:, None])/r

def solve(family, f_ghz, core=400., loss=0., N=(220, 420), over=2.5, delta=(None, None), tau=(4., 4.), look=None, detail=False):
    eps, mu = materials(family, core, loss); k0 = 2*np.pi*f_ghz*1e9/C0
    kk = [k0*np.sqrt(complex(e*m)) for e, m in zip(eps, mu)]
    kk = [k if k.imag <= 0 else -k for k in kk]
    look = np.deg2rad(np.arange(361.)) if look is None else look; d = np.exp(1j*look)
    col, nor, wts, src = [], [], [], []
    for i in (0, 1):
        M = int(over*N[i]); t = 2*np.pi*np.arange(M)/M; z, dz = curve(family, i, t)
        col.append(z); nor.append(-1j*dz/abs(dz)); wts.append(abs(dz)*2*np.pi/M)
        s = 2*np.pi*(np.arange(N[i])+.5)/N[i]; dl = delta[i] if delta[i] else tau[i]*2*np.pi/N[i]
        src.append((curve(family, i, s+1j*dl)[0], curve(family, i, s-1j*dl)[0]))
    # which continuation is inside: compare distance to an interior reference point
    cen = [c.mean() for c in col]
    ins = [(a, b) if abs(a-c).mean() < abs(b-c).mean() else (b, a) for (a, b), c in zip(src, cen)]
    (a_in, a_out), (b_in, b_out) = ins
    za, zb, na, nb = col[0], col[1], nor[0], nor[1]
    out = []; info = []
    for beta in (eps, mu):
        g0, d0 = G(kk[0], za, a_in, na); g1o, d1o = G(kk[1], za, a_out, na); g1i, d1i = G(kk[1], za, b_in, na)
        h1o, e1o = G(kk[1], zb, a_out, nb); h1i, e1i = G(kk[1], zb, b_in, nb); h2, e2 = G(kk[2], zb, b_out, nb)
        Za = np.zeros((len(za), len(b_out))); Zb = np.zeros((len(zb), len(a_in)))
        s = 1/k0
        A = np.block([[g0, -g1o, -g1i, Za], [s*d0/beta[0], -s*d1o/beta[1], -s*d1i/beta[1], Za],
                      [Zb, h1o, h1i, -h2], [Zb, s*e1o/beta[1], s*e1i/beta[1], -s*e2/beta[2]]])
        # column scaling
        cs = np.linalg.norm(A, axis=0); A = A/cs
        inc = np.exp(1j*k0*(za.real[:, None]*d.real[None, :]+za.imag[:, None]*d.imag[None, :]))
        dinc = 1j*k0*(na.real[:, None]*d.real[None, :]+na.imag[:, None]*d.imag[None, :])*inc
        B = np.zeros((A.shape[0], len(d)), complex); B[:len(za)] = -inc; B[len(za):2*len(za)] = -s*dinc/beta[0]
        x, _, rank, sv = lstsq(A, B, cond=1e-14, lapack_driver='gelsd', check_finite=False)
        res = np.linalg.norm(A@x-B, axis=0)/np.linalg.norm(B, axis=0)
        x = x/cs[:, None]; c = x[:len(a_in)]
        F = -4j*np.sum(c*np.exp(1j*k0*(a_in.real[:, None]*d.real[None, :]+a_in.imag[:, None]*d.imag[None, :])), axis=0)
        out.append(F); info.append(dict(residual=float(res.max()), rank=int(rank), unknowns=A.shape[1], coef=float(abs(x).max())))
    return (np.column_stack(out), info) if detail else np.column_stack(out)

def series(core, f_ghz, loss=0., order=60):
    """Own Mie series for the concentric ring (radii .10, .045): 4x4 system per mode."""
    from scipy.special import jv, jvp, h2vp
    eps, mu = materials('ring', core, loss); k0 = 2*np.pi*f_ghz*1e9/C0; k = [k0*np.sqrt(complex(e*m)) for e, m in zip(eps, mu)]
    a, b = .10, .045; res = []
    for beta in (eps, mu):
        tot = 0j
        for m in range(-order, order+1):
            H = lambda kk, r: hankel2(m, kk*r); dH = lambda kk, r: kk*h2vp(m, kk*r)
            J = lambda kk, r: jv(m, kk*r); dJ = lambda kk, r: kk*jvp(m, kk*r)
            # unknowns: A (scattered H in air), B, Cc (J, H in shell), D (J in core); incident coefficient 1 * J_m(k0 r)
            Mx = np.array([[H(k[0], a), -J(k[1], a), -H(k[1], a), 0], [dH(k[0], a)/beta[0], -dJ(k[1], a)/beta[1], -dH(k[1], a)/beta[1], 0],
                           [0, J(k[1], b), H(k[1], b), -J(k[2], b)], [0, dJ(k[1], b)/beta[1], dH(k[1], b)/beta[1], -dJ(k[2], b)/beta[2]]], complex)
            rhs = np.array([-J(k[0], a), -dJ(k[0], a)/beta[0], 0, 0], complex)
            sc = np.abs(Mx).max(0); A_ = np.linalg.solve(Mx/sc, rhs)[0]/sc[0]
            # incident exp(i k d.x) = sum i^m J_m(kr) e^{im(th-phi)}; backscatter direction th=phi; far amplitude of H_m^(2): -4i * i^m ... assemble by F=-4i*sum(A_m * i^m * i^m)
            tot += A_*(1j**m)*(1j**m)
        res.append(-4j*tot)
    return np.array(res)

if __name__ == '__main__':
    import sys, json
    fam, f, core = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    F, info = solve(fam, f, core, detail=True); print(json.dumps(info))
