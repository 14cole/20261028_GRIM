"""Own planar-stack solution: Maxwell's equations as a first-order system in mpmath,
integrated over each layer with a matrix exponential. No square roots, no branches."""
import mpmath as mp
mp.mp.dps = 40
C0 = mp.mpf('299792458')
MU0 = 4e-7*mp.pi          # FREDDY uses the pre-2019 value; so do I
EPS0 = 1/(MU0*C0**2)
ETA0 = MU0*C0

def slab(U, L, d):
    """[E(0), H(0)] = M [E(d), H(d)] with dE/dz=-jU H, dH/dz=-jL E, by a Taylor series with squaring"""
    a = mp.matrix([[0, 1j*U*d], [1j*L*d, 0]])
    n = 0
    s = max(abs(a[0, 1]), abs(a[1, 0]), mp.sqrt(abs(a[0,1]*a[1,0])))
    # scale E/H so both entries are alike: use Z=sqrt(|U/L|)
    z = mp.sqrt(abs(U)/abs(L)) if L != 0 and U != 0 else mp.mpf(1)
    a = mp.matrix([[0, 1j*U*d/z], [1j*L*d*z, 0]])
    s = max(abs(a[0, 1]), abs(a[1, 0]))
    while s > 0.5:
        s /= 2; n += 1
    a = a/(mp.mpf(2)**n)
    m = mp.eye(2); t = mp.eye(2)
    for k in range(1, 40):
        t = t*a/k
        m = m + t
    for _ in range(n):
        m = m*m
    return mp.matrix([[m[0, 0], m[0, 1]*z], [m[1, 0]/z, m[1, 1]]])

def stack(f_ghz, theta_deg, layers, pol):
    """layers: ('sheet', Rs) or ('bulk', eps, mu, d_m), first is the outer one.
    Returns dict: zin_pec, zin_air, g_pec, g_air, t, z0"""
    w = 2*mp.pi*mp.mpf(f_ghz)*mp.mpf(10)**9
    k0 = w/C0
    th = mp.radians(mp.mpf(theta_deg))
    kx = k0*mp.sin(th)
    M = mp.eye(2)
    for l in layers:
        if l[0] == 'sheet':
            m = mp.matrix([[1, 0], [1/mp.mpf(l[1]), 1]])
        else:
            eps = EPS0*mp.mpc(l[1]); mu = MU0*mp.mpc(l[2]); d = mp.mpf(l[3])
            if pol == 'te':
                U = w*mu; L = w*eps - kx**2/(w*mu)
            else:
                U = w*mu - kx**2/(w*eps); L = w*eps
            m = slab(U, L, d)
        M = M*m
    z0 = ETA0/mp.cos(th) if pol == 'te' else ETA0*mp.cos(th)
    # PEC: E(end)=0, H=1
    zp = M[0, 1]/M[1, 1]
    # air: E=z0, H=1
    E = M[0, 0]*z0 + M[0, 1]; H = M[1, 0]*z0 + M[1, 1]
    za = E/H
    inc = (E + z0*H)/2
    t = z0/inc
    return dict(zin_pec=zp, zin_air=za, g_pec=(zp-z0)/(zp+z0), g_air=(za-z0)/(za+z0), t=t, z0=z0)
