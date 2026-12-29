"""My own S-parameters of a slab in a TEM line or TE10 guide, e^{+jwt}."""
import numpy as np
C = 299792458.
def slab(f, eps, mu, d, fc=0.):
    k0 = 2*np.pi*f*1e9/C; kc = 2*np.pi*fc*1e9/C
    kz0 = np.sqrt(k0**2-kc**2+0j); kz = np.sqrt(eps*mu*k0**2-kc**2+0j); kz = np.where(kz.imag > 0, -kz, kz)
    kz = np.where((kz.imag == 0) & ((kz*np.conj(mu)).real < 0), -kz, kz)
    y0, y = kz0/1., kz/mu       # admittances (TE), common factor dropped
    p = kz*d; c = np.cos(p); js = 1j*np.sinc(p/np.pi)*d    # js = j sin(p)/kz
    # [E1; H1] = [[c, js*mu], [js*kz^2/mu, c]] [E2; H2]
    a, b, cc = c, js*mu, js*kz**2/mu
    den = a + b*y0 + cc/y0 + a
    return (b*y0 - cc/y0)/den, 2/den
def debye(f, einf, de, fr, sig=0.): return einf + de/(1+1j*f/fr) - 1j*sig/f
def lorentz(f, a, f0, g): return 1 + a*f0**2/(f0**2-f**2+1j*g*f)
def true_branch(f, eps, mu, d, fc=0.):
    k0 = 2*np.pi*f*1e9/C; kc = 2*np.pi*fc*1e9/C
    kz = np.sqrt(eps*mu*k0**2-kc**2+0j); kz = np.where(kz.imag > 0, -kz, kz); return kz*d
