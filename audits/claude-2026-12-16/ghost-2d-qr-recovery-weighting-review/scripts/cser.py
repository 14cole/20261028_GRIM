"""Independent series for a plane wave on two concentric penetrable circular cylinders (time factor exp(+jwt), outgoing Hankel H2),
compared with the monostatic amplitudes in audit JSONs.   usage: cser.py R A FREQ_GHZ SHELL_RE SHELL_IM CORE_RE CORE_IM JSON [JSON ...]
Unknowns per order n: scattered a, shell (b J + c Y), core d.  Conditions at r=A and r=R: the field and (1/q) d(field)/dr continuous,
q = mu for E parallel to the axis and q = eps for H parallel to the axis.  Written from the boundary conditions, not from the kit."""
import sys, json
import numpy as np
from scipy.special import jv, jvp, yv, yvp, hankel2, h2vp
R, A, f = map(float, sys.argv[1:4]); e1 = complex(float(sys.argv[4]), float(sys.argv[5])); e2 = complex(float(sys.argv[6]), float(sys.argv[7]))
k0 = 2*np.pi*f*1e9/299792458.; k1 = k0*np.sqrt(e1); k2 = k0*np.sqrt(e2)
def coefficient(n, q0, q1, q2):
    M = np.array([[-hankel2(n, k0*R), jv(n, k1*R), yv(n, k1*R), 0],
                  [-k0/q0*h2vp(n, k0*R), k1/q1*jvp(n, k1*R), k1/q1*yvp(n, k1*R), 0],
                  [0, jv(n, k1*A), yv(n, k1*A), -jv(n, k2*A)],
                  [0, k1/q1*jvp(n, k1*A), k1/q1*yvp(n, k1*A), -k2/q2*jvp(n, k2*A)]], complex)
    M /= abs(M).max(axis=0)[None, :]; scale = abs(np.array([hankel2(n, k0*R), 1, 1, 1]))   # column scaling only for conditioning
    col = abs(np.array([[-hankel2(n, k0*R), jv(n, k1*R), yv(n, k1*R), 0], [-k0/q0*h2vp(n, k0*R), k1/q1*jvp(n, k1*R), k1/q1*yvp(n, k1*R), 0],
                        [0, jv(n, k1*A), yv(n, k1*A), -jv(n, k2*A)], [0, k1/q1*jvp(n, k1*A), k1/q1*yvp(n, k1*A), -k2/q2*jvp(n, k2*A)]])).max(axis=0)
    y = np.linalg.solve(M, np.array([jv(n, k0*R), k0/q0*jvp(n, k0*R), 0, 0], complex)); return y[0]/col[0]
def backscatter(nmax):
    out = []
    for q in ((1, 1, 1), (1, e1, e2)):          # E parallel (mu), H parallel (eps)
        s = 0
        for n in range(-nmax, nmax+1): s += (-1)**n*coefficient(n, *q)   # incident sum j^-n J_n e^{jn phi}; H2 far field brings j^n; backscatter is phi = pi
        out.append(s)
    return np.array(out)
N = int(abs(k1)*R + 30); s = backscatter(N); s2 = backscatter(N+12)
print('series: orders +-%d, change with 12 more orders %.1e; sums E-par %s H-par %s' % (N, abs(s-s2).max()/abs(s).max(), s[0], s[1]))
for path in sys.argv[8:]:
    j = json.load(open(path))
    for key in ('field_values', 'reference_values'):
        if key not in j: continue
        v = (np.array(j[key])@[1, 1j]).reshape(-1, 2); line = '%-34s %-16s' % (path.split('/')[-1][:-5], key)
        for c in range(2):
            best = None
            for name, t in (('E-par', s[0]), ('H-par', s[1])):
                for cname, cst in (('-4j', -4j), ('4j', 4j), ('4', 4), ('-4', -4)):
                    for conj in (0, 1):
                        ref = np.conj(cst*t) if conj else cst*t; d = abs(v[:, c]-ref).max()/abs(ref)
                        if best is None or d < best[0]: best = (d, name, cname+('*' if conj else ''), abs(abs(v[:, c]).mean()-abs(ref))/abs(ref), abs(v[:, c]-v[:, c].mean()).max()/abs(ref))
            line += ' | col%d ~ %s x %s: max complex diff %.3e, magnitude diff %.3e, spread over angle %.1e' % (c, best[2], best[1], best[0], best[3], best[4])
        print(line)
