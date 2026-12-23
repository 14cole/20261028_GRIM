"""Numerical rank of the 361-angle plane-wave load on the airfoil's outer interfaces (value and flux)."""
import json, numpy as np
seg, mode, prop = [], None, None
for line in open('/home/user/20261028_GRIM/tools/GHOST/ghost_backend/airfoil.geo'):
    w = line.split()
    if not w: continue
    if w[0] == 'segment:': mode = 'seg'; continue
    if w[0] in ('ibcs:', 'dielectrics:', 'title:'): mode = None; continue
    if w[0] == 'properties:': prop = int(w[1]); continue
    if mode and prop in (2, 3): seg.append([float(v)*.0254 for v in w])
P, N = [], []
for c in seg:
    a, b = np.array(c[:2]), np.array(c[2:]); L = np.hypot(*(b-a)); m = max(1, int(np.ceil(L/6e-4)))
    P.append(a+(b-a)*((np.arange(m)+.5)/m)[:, None]); N.append(np.repeat([[-(b-a)[1]/L, (b-a)[0]/L]], m, 0))
P, N = np.vstack(P), np.vstack(N); th = np.deg2rad(np.arange(361.)); d = np.c_[np.cos(th), np.sin(th)]
D = np.ptp(P[:, 0]); out = []
for g in (1, 3, 5, 10, 14, 20):
    k = 2*np.pi*g*1e9/299792458.; E = np.exp(1j*k*P@d.T); B = np.vstack((E, 1j*(N@d.T)*E))
    s = np.linalg.eigvalsh(B.conj().T@B)[::-1]; s = np.sqrt(np.abs(s)); s /= s[0]
    out.append(dict(ghz=g, kD=k*D, rank={e: int((s > float(e)).sum()) for e in ('1e-4', '1e-5', '1e-6', '1e-7')})); print(out[-1])
json.dump(out, open('rhs_rank.json', 'w'), indent=1)
