"""My own transfer-matrix solver in 60 digits. Not from GRIM. e^{+jwt}, loss = negative imaginary."""
import mpmath as mp
mp.mp.dps = 60
MU0 = mp.mpf(4)*mp.pi*mp.mpf(10)**-7
EPS0 = mp.mpf('8.854187817e-12')     # FREDDY's constant, so c and eta agree
ETA0 = mp.sqrt(MU0/EPS0); C0 = 1/mp.sqrt(MU0*EPS0)

def layer_matrix(f_ghz, theta_deg, eps, mu, d, pol):
    w = 2*mp.pi*mp.mpf(f_ghz)*mp.mpf(10)**9; k0 = w/C0
    s = mp.sin(mp.radians(mp.mpf(theta_deg)))
    eps = mp.mpc(eps); mu = mp.mpc(mu); d = mp.mpf(d)
    kz2 = k0*k0*(eps*mu - s*s)
    kz = mp.sqrt(kz2); p = kz*d
    sinc = mp.sin(p)/p if p != 0 else mp.mpf(1)
    if pol == 'te': up, lo = w*MU0*mu, kz2/(w*MU0*mu)
    else: lo, up = w*EPS0*eps, kz2/(w*EPS0*eps)
    return mp.cos(p), 1j*up*d*sinc, 1j*lo*d*sinc

def solve(f, theta, stack, pol):
    """stack: list of ('sheet', R) or (eps, mu, d) from the air side to the back. Returns dict."""
    c = mp.cos(mp.radians(mp.mpf(theta)))
    z0 = ETA0/c if pol == 'te' else ETA0*c
    out = {}
    mats = []
    for item in stack:
        if item[0] == 'sheet': mats.append((mp.mpf(1), mp.mpf(0), 1/mp.mpf(item[1])))
        else: mats.append(layer_matrix(f, theta, item[0], item[1], item[2], pol))
    for name, e, h in (('metal', mp.mpc(0), mp.mpc(1)), ('air', mp.mpc(z0), mp.mpc(1))):
        for a, b, cc in reversed(mats):
            e, h = a*e + b*h, cc*e + a*h
        out[name] = (e - z0*h)/(e + z0*h)
        out['z_'+name] = e/h if h != 0 else mp.inf
        if name == 'air': out['t'] = 2*z0/(e + z0*h)
    return out
def db(x): return float(20*mp.log10(abs(x))) if x != 0 else -400.
