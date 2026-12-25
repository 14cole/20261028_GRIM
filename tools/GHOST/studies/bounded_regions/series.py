"""Exact backscatter of concentric layered cylinders.

Layers are [(outer radius in m, eps, mu), ...] from outside to inside, ``core`` is the radius of a metal core or 0.
Bessel functions are scaled, so that strong loss does not cancel digits. ``python series.py`` compares the double
precision with 60-digit arithmetic (about a minute, needs mpmath).
"""
import numpy as np
from scipy.special import h2vp, hankel2, hankel2e, jv, jve, jvp

C0 = .299792458


def _slope(function, n, z):
    return .5*(function(n-1, z)-function(n+1, z)) if n else -function(1, z)


def ratios(layers, core, f, n, hard):
    """Flux over value of order n at the outer contour. ``hard``: field H along the axis (VV)."""
    ratio, inner, k0 = None, core, 2*np.pi*f/C0
    for r, eps, mu in reversed(layers):
        k = k0*np.sqrt(complex(eps))*np.sqrt(complex(mu)); s = k/(eps if hard else mu)
        j, dj = jve(n, k*r), _slope(jve, n, k*r)
        if ratio is None and not inner:
            ratio, inner = s*dj/j, r
            continue
        h, dh, y = hankel2e(n, k*r), _slope(hankel2e, n, k*r), k*inner
        a, da, c, dc = jve(n, y), _slope(jve, n, y), hankel2e(n, y), _slope(hankel2e, n, y)
        p, q = ((dc, da) if hard else (c, a)) if ratio is None else (ratio*c-s*dc, ratio*a-s*da)
        q = q/p*np.exp(-1j*k*(r-inner)-abs(k.imag)*(r-inner)) if np.isfinite(p) and p != 0 else 0.
        q = q if np.isfinite(q) else 0.     # orders far above the size of the core do not see it
        ratio, inner = s*(dj-dh*q)/(j-h*q), r
    return ratio


def orders(layers, f):
    b = 2*np.pi*f/C0*layers[0][0]
    return int(b+12*b**(1/3)+12)


def exact(layers, core, f):
    """Sum of the series for [VV, HH]. GHOST's amplitude is -4j times this."""
    k0 = 2*np.pi*f/C0
    b, out = k0*layers[0][0], []
    with np.errstate(all='ignore'):
        for hard in (True, False):
            total = 0j
            for n in range(orders(layers, f)):
                g = ratios(layers, core, f, n, hard)
                total += (2 if n else 1)*(-1)**n*-(k0*jvp(n, b)-g*jv(n, b))/(k0*h2vp(n, b)-g*hankel2(n, b))
            out.append(total)
    return np.array(out)


def error(field, layers, core, f):
    """[VV, HH]: largest error of the angles, relative to the return, or to that of metal of this size if it is larger."""
    truth = -4j*exact(layers, core, f)
    metal = 2*np.sqrt(2*np.pi*f/C0*layers[0][0]*np.pi)
    return abs(field-truth[:, None]).max(1)/np.maximum(abs(truth), metal)


def _sixty_digits(layers, core, f):
    import mpmath as mp
    with mp.workdps(60):
        k0, out = 2*mp.pi*mp.mpf(f)/mp.mpf(C0), []
        for hard in (1, 0):
            total = mp.mpc(0)
            for n in range(orders(layers, f)):
                ratio, inner = None, mp.mpf(core)
                for r, eps, mu in reversed(layers):
                    k = k0*mp.sqrt(mp.mpc(eps))*mp.sqrt(mp.mpc(mu)); s = k/mp.mpc(eps if hard else mu)
                    j, dj, y, dy = (g(n, k*r, d) for g in (mp.besselj, mp.bessely) for d in (0, 1))
                    if ratio is None and not inner:
                        ratio, inner = s*dj/j, r
                        continue
                    a, da, c, dc = (g(n, k*inner, d) for g in (mp.besselj, mp.bessely) for d in (0, 1))
                    p, q = ((dc, da) if hard else (c, a)) if ratio is None else (ratio*c-s*dc, ratio*a-s*da)
                    ratio, inner = s*(dj*p-dy*q)/(j*p-y*q), r
                b = k0*layers[0][0]
                j, dj = mp.besselj(n, b), mp.besselj(n, b, 1)
                h, dh = mp.hankel2(n, b), dj-1j*mp.bessely(n, b, 1)
                total += (2 if n else 1)*(-1)**n*-(k0*dj-ratio*j)/(k0*dh-ratio*h)
            out.append(complex(total))
    return np.array(out)


if __name__ == '__main__':
    for name, layers, core in (
            ('absorber on metal', [(.03, 11-.5j, 2-1.6j)], .029), ('thin glass ring', [(.03, 4, 1), (.028, 1, 1)], 0),
            ('three layers on metal', [(.03, 4.4-.07j, 1), (.0285, 1.05, 1), (.02, 4.4-.07j, 1)], .01),
            ('two solid layers', [(.03, 2.2, 1), (.024, 4-.1j, 1)], 0)):
        a, b = exact(layers, core, 10.), _sixty_digits(layers, core, 10.)
        print('{}: relative difference {:.1e}'.format(name, max(abs(a-b)/abs(b))), flush=True)
