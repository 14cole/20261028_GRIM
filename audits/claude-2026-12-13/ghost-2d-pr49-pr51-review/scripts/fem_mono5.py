"""Monostatic FEM references with Aitken extrapolation in the grading depth L for TE (singular junctions)."""
import sys, numpy as np, time, gc, pickle, os
from fem import Scene
out = sys.argv[1]; only = sys.argv[2:]
res = pickle.load(open(out, 'rb')) if os.path.exists(out) else {}
ANG = [7., 46., 84., 171., 217.]
B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j); Z = 120-35j
def mat(b, eps, mu): return b[:4] + (eps, mu)
cases = {
 'T55': dict(bodies=[mat(B0, 5.5+0j, 1+0j), mat(B1, 2+0j, 1+0j)], sheets=[(-.045, .055, Z)], h=.005, h_body=.002),
 'KY5': dict(bodies=[mat(B0, 40+0j, 1+0j), mat(B1, 2+0j, 1+0j)], sheets=[(-.04499, .055, Z)], h=.005, h_body=.0014),
 'M40': dict(bodies=[mat(B0, 2+0j, 40+0j), mat(B1, 2+0j, 1+0j)], sheets=[(-.045, .055, Z)], h=.005, h_body=.0014, tm_only=True),
}
LS = (12, 16, 20, 24, 28)   # L=36 loses accuracy to round-off (elements 7e-14 m at |x|=0.05 m)
for name, c in cases.items():
    if only and name not in only: continue
    for te in ((False,) if c.get('tm_only') else (True, False)):
        for L in (LS if te else (14,)):
            key = (name, te, L, 'Lc14')
            if key in res: continue
            t = time.time(); s = Scene(1e9, te=te, h=c['h'], h_body=c.get('h_body'), L=L, Lc=14, bodies=c['bodies'], sheets=c['sheets'], ys=0.)
            res[key] = s.amplitudes(ANG); print(name, 'TE' if te else 'TM', 'L', L, s.ntot, '%.0fs' % (time.time()-t), flush=True)
            del s; gc.collect(); pickle.dump(res, open(out, 'wb'))
    if c.get('tm_only'):
        res[name, False, 'inf'] = res[name, False, 14, 'Lc14']; pickle.dump(res, open(out, 'wb')); continue
    a = {L: res[name, True, L, 'Lc14'] for L in LS}
    def aitken(x, y, z): return z - (z-y)**2/((z-y)-(y-x))
    e1 = aitken(a[12], a[20], a[28]); e2 = aitken(a[20], a[24], a[28]); e3 = aitken(a[12], a[16], a[20])
    res[name, True, 'inf'] = e1; res[name, False, 'inf'] = res[name, False, 14, 'Lc14']; pickle.dump(res, open(out, 'wb'))
    pk = np.max(abs(e1))
    print('%s TE: successive L differences %s ; Aitken(12,20,28) vs Aitken(20,24,28): %.1e, vs Aitken(12,16,20): %.1e ; L28 vs extrapolated: %.1e' % (name,
          ' '.join('%.1e' % (np.max(abs(a[LS[i+1]]-a[LS[i]]))/pk) for i in range(4)), np.max(abs(e1-e2))/pk, np.max(abs(e1-e3))/pk, np.max(abs(a[28]-e1))/pk), flush=True)
