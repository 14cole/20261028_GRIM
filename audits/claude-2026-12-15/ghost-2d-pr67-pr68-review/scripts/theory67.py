"""Modal analysis of the combined potential (S + gamma D) of a bounded coating on concentric circles, gamma = sigma/(i k)... written as -i sigma/k.
Convention e^{+i w t}, outgoing H^(2), passive Im k <= 0. Density e^{i n t} on a circle of radius rho, unit normal = outward radial:
  seen from outside (r > rho):  (S + gamma D) -> c * [J_n(k rho) - i sigma J_n'(k rho)] H_n(k r)      =: A_n(sigma) H_n(k r)     (core face of the coating)
  seen from inside  (r < rho):  (S + gamma D) -> c * [H_n(k rho) - i sigma H_n'(k rho)] J_n(k r)      =: B_n(sigma) J_n(k r)     (outer face of the coating)
Scale-free strength of each face = field it produces on itself divided by the size of its two ingredients:
  core:  |A_n H_n(z)| / ((|J_n|+|J_n'|) |H_n|),   outer: |B_n J_n(z)| / ((|H_n|+|H_n'|) |J_n|)
Part 1 prints the weakest mode for both signs at the review's parameters. Part 2 looks for exact zeros of A_n and B_n with passive k
(true non-uniqueness = fictitious resonance of the representation) on a grid of complex z = k rho, refined by Newton iteration.
usage: theory67.py OUT.json"""
import json, sys
import numpy as np
from scipy.special import jv, jvp, hankel2, h2vp
def core(n, z, sigma): return (jv(n, z)-1j*sigma*jvp(n, z))/(abs(jv(n, z))+abs(jvp(n, z)))
def outer(n, z, sigma): return (hankel2(n, z)-1j*sigma*h2vp(n, z))/(abs(hankel2(n, z))+abs(h2vp(n, z)))
rep = dict(strength=[], zeros={})
k0 = 2*np.pi*1e9/299792458.
for name, eps, mu, a, b, f in [('lossless4', 4, 1, .098, .14, 1), ('weak0.1', 4-.1j, 1, .098, .14, 1), ('threshold', 4-1.31j, 1, .098, .14, 1), ('egg material', 9-1.5j, 2.5-1.2j, .098, .14, 1),
                               ('egg material 3 GHz', 9-1.5j, 2.5-1.2j, .098, .14, 3), ('strong20', 20-20j, 1, .098, .14, 1), ('egg-size core', 9-1.5j, 2.5-1.2j, .5, .57, 1), ('thick', 9-1.5j, 2.5-1.2j, .03, .14, 1)]:
    k = k0*f*np.sqrt(eps*mu+0j); k = -k if k.imag > 0 else k; n = np.arange(0, int(abs(k)*b)+12)
    row = dict(case=name, k=[k.real, k.imag], ka=[(k*a).real, (k*a).imag], attenuation_per_wavelength=-2*np.pi*k.imag/k.real, attenuation_across_core_diameter=-2*k.imag*a)
    for sigma in (1, -1):
        with np.errstate(all='ignore'):
            c = np.abs(core(n, k*a, sigma)); o = np.abs(outer(n, k*b, sigma))
        low = n <= abs(k)*a   # propagating modes
        row['core_sigma%+d' % sigma] = float(np.nanmin(c[low])) if low.any() else None; row['outer_sigma%+d' % sigma] = float(np.nanmin(o[n <= abs(k)*b]))
    rep['strength'].append(row); print({k_: (round(v, 4) if isinstance(v, float) and v > 1e-3 else v) for k_, v in row.items()})
# zeros in the passive quadrant
re = np.linspace(.05, 40, 800); im = np.linspace(-20, 0, 401); Z = re[None, :]+1j*im[:, None]
def newton(fn, n, sigma, z):
    for _ in range(60):
        h = 1e-6*(1+abs(z)); f0 = fn(n, z, sigma); d = (fn(n, z+h, sigma)-fn(n, z-h, sigma))/(2*h)
        if d == 0 or not np.isfinite(f0): return None
        step = f0/d; z = z-step
        if abs(step) < 1e-13*(1+abs(z)): break
    return z if abs(fn(n, z, sigma)) < 1e-9 else None
raw = dict(core=lambda n, z, s: jv(n, z)-1j*s*jvp(n, z), outer=lambda n, z, s: hankel2(n, z)-1j*s*h2vp(n, z))
for face, fn in (('core', core), ('outer', outer)):
    for sigma in (1, -1):
        found = []
        for n in range(0, 31):
            with np.errstate(all='ignore'): g = np.abs(fn(n, Z, sigma))
            g[~np.isfinite(g)] = 1
            i, j = np.where((g < .12) & (g <= np.roll(g, 1, 0)) & (g <= np.roll(g, -1, 0)) & (g <= np.roll(g, 1, 1)) & (g <= np.roll(g, -1, 1)))
            for a_, b_ in zip(i, j):
                z = newton(raw[face], n, sigma, Z[a_, b_])
                if z is not None and z.real > 0 and -20.5 < z.imag <= 1e-9 and not any(m == n and abs(z-w) < 1e-6 for m, w in found): found.append((n, z))
        key = '%s_sigma%+d' % (face, sigma); rep['zeros'][key] = [dict(n=n, re=z.real, im=z.imag, attenuation_per_wavelength=-2*np.pi*z.imag/z.real) for n, z in found]
        print(key, 'exact zeros with passive k in 0<Re<40, -20<Im<=0, n<=30:', len(found), [(n, complex(round(z.real, 3), round(z.imag, 3))) for n, z in found[:8]])
        # typical size: median over the passive strip with strong loss
        with np.errstate(all='ignore'): g = np.abs(fn(0, Z, sigma))
        print('   median strength at Im z = -1, -3, -6:', [float(np.nanmedian(g[np.argmin(abs(im-v))])) for v in (-1, -3, -6)])
json.dump(rep, open(sys.argv[1], 'w'), indent=1)
