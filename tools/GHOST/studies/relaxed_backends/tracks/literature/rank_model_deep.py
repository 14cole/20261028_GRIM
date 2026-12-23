"""Storage model for off-diagonal ranks of a multi-region 2D operator on the airfoil cross-section.

NOT the production discretization: pointwise (Nystrom-like) kernel samples on the real
interfaces, one combined density S+g*D per dielectric side and per PEC node, trace and flux
equations. Only separated ranks are used; self entries are zero. Prints, for a spatial
bisection tree, the numerical rank of each box against EVERYTHING outside it (weak
admissibility, the HBS/recursive skeletonization rank) and modelled storage.

  python rank_model.py GHZ TARGET_UNKNOWNS OUT.json
"""
import json, sys, time
import numpy as np, scipy.linalg as la
from scipy.special import hankel2e
GEO = '/home/user/20261028_GRIM/tools/GHOST/ghost_backend/airfoil.geo'
ghz, target, out = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
LMIN = int(sys.argv[5]); PICK = int(sys.argv[4])  # sampled boxes per level; levels 1-2 are skipped
EPS = (1e-5, 1e-6, 1e-7, 1e-8, 1e-10, 1e-12)
k0 = 2*np.pi*ghz*1e9/299792458.0

segs, diel, mode, prop = [], {}, None, None
for line in open(GEO):
    w = line.split()
    if not w: continue
    if w[0] == 'segment:': mode = 'seg'; continue
    if w[0] in ('ibcs:', 'dielectrics:', 'title:'): mode = w[0]; continue
    if w[0] == 'properties:': prop = [int(v) for v in w[1:]]; continue
    if mode == 'seg': segs.append((prop, [float(v)*.0254 for v in w]))
    elif mode == 'dielectrics:':
        diel[int(w[0])] = (complex(float(w[1]), float(w[2])), complex(float(w[3]), float(w[4])))
length = sum(np.hypot(c[2]-c[0], c[3]-c[1])*(1 if p[0] in (2, 4) else 2) for p, c in segs)
h0 = length/target
# regions: 0 = air, 1.. = dielectric flag; every unknown is (node, region)
P, N, H, R, NODE, KIND = [], [], [], [], [], []
node = 0
for p, c in segs:
    a, b = np.array(c[:2]), np.array(c[2:]); L = np.hypot(*(b-a)); m = max(1, int(round(L/h0)))
    t = (np.arange(m)+.5)/m; pts = a+(b-a)*t[:, None]; n = np.array([-(b-a)[1], (b-a)[0]])/L
    regions = {2: (0,), 3: (0, p[3]), 4: (p[3],), 5: (p[3], p[4])}[p[0]]
    for q in pts:
        for r in regions:
            P.append(q); N.append(n); H.append(L/m); R.append(r); NODE.append(node); KIND.append(p[0])
        node += 1
P, N, H, R, NODE, KIND = map(np.array, (P, N, H, R, NODE, KIND)); n = len(P)
wave = {0: k0}; mu = {0: 1.0}
for f, (e, m) in diel.items():
    q = np.sqrt(e*m); wave[f] = k0*(q if q.imag <= 0 else -q); mu[f] = m
# rows: first unknown of a node -> trace equation; second -> flux equation
first = np.r_[True, NODE[1:] != NODE[:-1]]

def block(I, J):
    """Rows I (equations) by columns J (densities)."""
    A = np.zeros((len(I), len(J)), complex)
    for r, k in wave.items():
        cj = np.flatnonzero(R[J] == r)
        touch = np.isin(NODE[I], NODE[R == r]); ri = np.flatnonzero(touch)
        if not len(cj) or not len(ri): continue
        i, j = I[ri], J[cj]
        d = P[i][:, None]-P[j][None]; rr = np.hypot(d[..., 0], d[..., 1]); same = NODE[i][:, None] == NODE[j][None]
        rr[same] = 1.; z = k*rr
        ex = np.exp(-1j*z); g0 = hankel2e(0, z)*ex; g1 = hankel2e(1, z)*ex
        cn = (d*N[j][None]).sum(-1)/rr; co = (d*N[i][:, None]).sum(-1)/rr; nn = N[i]@N[j].T
        G = -.25j*g0; Gp = .25j*k*g1                      # dG/dr
        Gpp = -k*k*G-Gp/rr
        S, D, Kp = G, -Gp*cn, Gp*co
        W = -(Gpp*co*cn+Gp/rr*(nn-co*cn))
        gam = 1/(1j*k)
        tr = (S+gam*D)*abs(k); fl = (Kp+gam*W)/mu[r]
        V = np.where(first[i][:, None], tr, fl)*H[j][None]
        V[same] = 0
        A[np.ix_(ri, cj)] += V
    return A

rng = np.random.default_rng(0)
def ranks(M):
    """Ranks from singular values, absolute threshold relative to the operator norm (~1)."""
    s = la.svdvals(M, check_finite=False)
    return [int((s > e).sum()) for e in EPS]+[int((s > e*s[0]).sum()) for e in EPS]+[float(s[0])]

# spatial bisection by node clusters
order = np.arange(n)
def split(I):
    x = P[I]; ax = int(np.ptp(x[:, 1]) > np.ptp(x[:, 0])); o = np.argsort(x[:, ax], kind='stable'); I = I[o]
    c = len(I)//2
    while c < len(I) and NODE[I[c]] == NODE[I[c-1]]: c += 1
    return I[:c], I[c:]
levels = [[order]]
while max(map(len, levels[-1])) > 160: levels.append([q for I in levels[-1] for q in split(I)])
t0 = time.time(); rows = []
# scale: a rough operator norm is O(1) by construction (jump terms 1/2)
for l, boxes in enumerate(levels):
    if l < LMIN: continue
    pick = [boxes[int(v*len(boxes))] for v in np.linspace(.15, .85, PICK)]
    col, row, dia = [], [], []
    for I in pick:
        mask = np.ones(n, bool); mask[I] = False; J = np.flatnonzero(mask)
        p = min(len(I), 420)
        C = np.zeros((p, len(I)), complex); Q = np.zeros((len(I), p), complex)
        for a in range(0, len(J), 400):
            K = J[a:a+400]
            Om = (rng.standard_normal((p, len(K)))+1j*rng.standard_normal((p, len(K))))/np.sqrt(2*p)
            C += Om@block(K, I); Q += block(I, K)@Om.T
        col.append(ranks(C)); row.append(ranks(Q)); dia.append(float(np.hypot(*np.ptp(P[I], axis=0))))
    rows.append(dict(level=l, boxes=len(boxes), size=float(np.mean([len(b) for b in boxes])), k0D=k0*float(np.mean(dia)),
        col_mean=np.mean(col, 0).tolist(), row_mean=np.mean(row, 0).tolist(), col_max=np.max(col, 0).tolist(), row_max=np.max(row, 0).tolist()))
    print('abs|rel|norm', rows[-1]['level'], rows[-1]['boxes'], round(rows[-1]['size']), 'k0D %.1f' % rows[-1]['k0D'],
          'col', np.round(rows[-1]['col_mean'], 1), 'row', np.round(rows[-1]['row_mean'], 1), flush=True)
rep = dict(ghz=ghz, unknowns=n, eps=EPS, seconds=time.time()-t0, levels=rows, wavenumbers={str(a): [complex(b).real, complex(b).imag] for a, b in wave.items()})
json.dump(rep, open(out, 'w'), indent=1); print('n', n, 'seconds', rep['seconds'])
