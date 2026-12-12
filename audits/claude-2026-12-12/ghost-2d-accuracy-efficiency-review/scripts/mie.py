"""Independent 2D cylinder series (e^{+jwt}); echo width per unit length / lambda-free (meters)."""
import numpy as np
from scipy.special import jv, jvp, yv, yvp, hankel2, h2vp
def coeffs(kind, k0, a, n, eps=1, mu=1, b=None, zs=None):
    x0 = k0*(b if b else a)
    J, Jp, H, Hp = jv(n, x0), jvp(n, x0), hankel2(n, x0), h2vp(n, x0)
    out = {}
    if kind == 'pec':
        return {'TM': -J/H, 'TE': -Jp/Hp}
    if kind == 'ibc':
        c = zs/(1j*376.730313668); d = 376.730313668/(1j*zs)
        return {'TM': -(J - c*Jp)/(H - c*Hp), 'TE': -(J - d*Jp)/(H - d*Hp)}
    k1 = k0*np.sqrt(eps*mu + 0j)
    if k1.imag > 0: k1 = -k1
    for pol, q in (('TM', mu), ('TE', eps)):
        if kind == 'diel':
            F, Fp = jv(n, k1*a), jvp(n, k1*a)
        else:  # coated PEC core radius a, outer radius b
            if pol == 'TM':
                F = jv(n, k1*b)*yv(n, k1*a) - yv(n, k1*b)*jv(n, k1*a)
                Fp = jvp(n, k1*b)*yv(n, k1*a) - yvp(n, k1*b)*jv(n, k1*a)
            else:
                F = jv(n, k1*b)*yvp(n, k1*a) - yv(n, k1*b)*jvp(n, k1*a)
                Fp = jvp(n, k1*b)*yvp(n, k1*a) - yvp(n, k1*b)*jvp(n, k1*a)
        out[pol] = -((k1/q)*Fp*J - k0*F*Jp)/((k1/q)*Fp*H - k0*F*Hp)
    return out
def far(kind, freq_ghz, a, phi_deg, **kw):
    """Sum a_n e^{jn phi}; phi = scattering angle minus incidence direction of travel. Backscatter: phi=180."""
    k0 = 2*np.pi*freq_ghz*1e9/299792458.
    nmax = int(np.ceil(k0*(kw.get('b') or a)*abs(np.sqrt(kw.get('eps', 1)*kw.get('mu', 1) + 0j)) + 40))
    n = np.arange(-nmax, nmax+1)
    c = coeffs(kind, k0, a, n, **kw)
    phi = np.radians(np.atleast_1d(phi_deg))[:, None]
    return {p: (np.nan_to_num(v)[None, :]*np.exp(1j*n[None, :]*phi)).sum(1) for p, v in c.items()}, k0
def width(kind, freq_ghz, a, phi_deg, **kw):
    f, k0 = far(kind, freq_ghz, a, phi_deg, **kw)
    return {p: 4/k0*abs(v)**2 for p, v in f.items()}, f
