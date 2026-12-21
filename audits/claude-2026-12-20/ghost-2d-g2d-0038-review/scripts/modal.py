"""Modal test of the regional representation u = (S + gamma D) phi on a disk of radius a filled with wavenumber k.
Interior mode m is produced with factor H_m(z) + gamma k H_m'(z), z = k a (exp(+iwt), H^(2), D normal outward).
gamma = -i/k is the present orientation rule seen from the bounded region; gamma = +i/k is the reversed sign."""
import numpy as np
from scipy.special import hankel2, h2vp
from scipy.optimize import fsolve
def fac(m, z, sgn): return hankel2(m, z)+sgn*1j*h2vp(m, z)
print('relative modal factor |H -/+ iH\'| / |H| at real z (minimum over m <= z)')
for z in (2., 5., 17., 30., 60., 120.):
    ms = np.arange(0, int(z)+1)
    a = abs(fac(ms, z, -1))/abs(hankel2(ms, z)); b = abs(fac(ms, z, +1))/abs(hankel2(ms, z))
    ma = np.arange(0, int(3*z)+10); aa = abs(fac(ma, z, -1))/abs(hankel2(ma, z)); bb = abs(fac(ma, z, +1))/abs(hankel2(ma, z))
    print(' z=%6.1f present sign: min %.3e (m=%d) max(all m) %.2f | reversed: min %.3f max %.2f' % (z, a.min(), ms[a.argmin()], aa.max(), b.min(), bb.max()))
# exact zeros in the passive half plane Im z <= 0, Re z > 0
roots = {-1: [], 1: []}
rng = np.random.default_rng(0)
for sgn in (-1, 1):
    for m in range(0, 41):
        for _ in range(300):
            z0 = complex(rng.uniform(.05, 60), -rng.uniform(0, 40))
            g = lambda v: [fac(m, complex(v[0], v[1]), sgn).real, fac(m, complex(v[0], v[1]), sgn).imag]
            v, info, ok, msg = fsolve(g, [z0.real, z0.imag], full_output=True, xtol=1e-13)
            z = complex(v[0], v[1])
            if ok == 1 and z.real > 1e-3 and z.imag <= 1e-9 and abs(fac(m, z, sgn)) < 1e-9*(abs(hankel2(m, z))+1e-300) and np.isfinite(abs(hankel2(m, z))):
                if not any(mm == m and abs(z-zz) < 1e-6 for mm, zz in roots[sgn]): roots[sgn].append((m, z))
    print('sign %+d: zeros with Re z>0, Im z<=0 found: %d' % (sgn, len(roots[sgn])))
    for m, z in sorted(roots[sgn], key=lambda q: (q[0], -q[1].imag))[:40]: print('   m=%d z=%.9f%+.9fi  eps_rel(z^2 scaled)=arg %.4f rad' % (m, z.real, z.imag, np.angle(z*z)))
