"""Independent test of the streamed regular-pair routine. usage: kern59.py TREE KERNEL_DIR OUT
Random separated straight-panel pairs. Compared with (1) the stock batched routine and (2) a 30-digit Hankel evaluation
at the same 16 by 16 nodes (written here, no shared code). Also guard, fallback and misuse behaviour."""
import sys, json
tree, kdir, out = sys.argv[1:]
sys.path.insert(0, tree); sys.path.insert(0, kdir)
import numpy as np, mpmath as mp
from ghost_backend.twod import operators as op
import panels
mp.mp.dps = 30
class E: node_ids = (0, 1)
t, w = map(np.asarray, op._get_quadrature(16))
rng = np.random.default_rng(5901)
def geometry(n, scale, sep):
    """n pairs; observation panel at origin region, source panel a distance sep*scale away (centre to centre), random directions."""
    a0 = rng.uniform(-1, 1, (n, 2))*scale; da = rng.normal(size=(n, 2)); da *= (scale*rng.uniform(.05, 1., n)/np.hypot(*da.T))[:, None]
    u = rng.normal(size=(n, 2)); u /= np.hypot(*u.T)[:, None]
    c = a0+.5*da+u*scale*np.asarray(sep)[:, None]
    db = rng.normal(size=(n, 2)); db *= (scale*rng.uniform(.05, 1., n)/np.hypot(*db.T))[:, None]
    b0 = c-.5*db
    p0 = np.concatenate([a0, b0]); seg = np.concatenate([da, db]); L = np.hypot(*seg.T)
    nor = np.stack([seg[:, 1], -seg[:, 0]], 1)/L[:, None]
    return (p0, p0+seg, seg, L, nor), np.arange(n), np.arange(n, 2*n)
def exact(k, geo, a, b, obs, i):
    p0, p1, seg, L, nor = geo; k = mp.mpc(k.real, k.imag); S = [[mp.mpc(0)]*2 for _ in range(2)]; K = [[mp.mpc(0)]*2 for _ in range(2)]
    nx, ny = (nor[a[i]] if obs else nor[b[i]])
    for ti, wi in zip(t, w):
        xp = mp.mpf(p0[a[i], 0])+mp.mpf(ti)*mp.mpf(seg[a[i], 0]); yp = mp.mpf(p0[a[i], 1])+mp.mpf(ti)*mp.mpf(seg[a[i], 1])
        for tj, wj in zip(t, w):
            dx = xp-(mp.mpf(p0[b[i], 0])+mp.mpf(tj)*mp.mpf(seg[b[i], 0])); dy = yp-(mp.mpf(p0[b[i], 1])+mp.mpf(tj)*mp.mpf(seg[b[i], 1]))
            r = mp.sqrt(dx*dx+dy*dy); g = mp.mpc(0, .25)*mp.hankel2(0, k*r); dg = -mp.mpc(0, .25)*k*mp.hankel2(1, k*r)
            dn = dg*(dx*mp.mpf(nx)+dy*mp.mpf(ny))/r*(1 if obs else -1)
            fo = (1-mp.mpf(ti), mp.mpf(ti)); fs = (1-mp.mpf(tj), mp.mpf(tj))
            for A in range(2):
                for B in range(2):
                    S[A][B] += mp.mpf(wi)*mp.mpf(wj)*fo[A]*fs[B]*g; K[A][B] += mp.mpf(wi)*mp.mpf(wj)*fo[A]*fs[B]*dn
    sc = mp.mpf(L[a[i]])*mp.mpf(L[b[i]])
    return np.array([[complex(S[A][B]*sc) for B in range(2)] for A in range(2)]), np.array([[complex(K[A][B]*sc) for B in range(2)] for A in range(2)])
rel = lambda x, y: float(np.abs(x-y).max()/max(np.abs(y).max(), 1e-300))
rows = []; worst = dict(stock_S=0., stock_K=0., new_S=0., new_K=0., oldexact_S=0., oldexact_K=0., entry_K=0.)
KS = [1+0j, 1-.02j, 1-.5j, 1-3j, .3-1e-9j, 2.5-.0001j, 1e-3+0j]
accepted = total = 0
for k in KS:
    for scale_kr in (.02, .2, .6):        # panel size in units of 1/|k|
        scale = scale_kr/abs(k); n = 60
        sep = rng.uniform(1.2, min(4., 1.6/scale_kr), n) if 1.6/scale_kr > 1.3 else rng.uniform(1.2, 1.4, n)
        geo, a, b = geometry(n, scale, sep)
        for obs in (True, False):
            sS, sK = panels.stock([E()], a, b, k, obs, 16, True, True, geo)
            before = panels.calls['accepted']
            cS, cK = panels.adapter([E()], a, b, k, obs, 16, True, True, geo)
            took = panels.calls['accepted'] > before; total += 1; accepted += took
            # one-at-a-time so each pair is judged alone (a batch falls back as a whole)
            for i in range(n):
                one = panels.calc(complex(k), obs, True, True, (t, w, geo[0][a[i:i+1]], geo[2][a[i:i+1]], geo[0][b[i:i+1]], geo[2][b[i:i+1]], geo[4][(a if obs else b)[i:i+1]], geo[3][a[i:i+1]]*geo[3][b[i:i+1]]))
                if one is None: continue
                worst['stock_S'] = max(worst['stock_S'], rel(one[0][0], sS[i])); worst['stock_K'] = max(worst['stock_K'], rel(one[1][0], sK[i]))
                if i < 6:
                    eS, eK = exact(complex(k), geo, a, b, obs, i)
                    worst['new_S'] = max(worst['new_S'], rel(one[0][0], eS)); worst['new_K'] = max(worst['new_K'], rel(one[1][0], eK))
                    worst['oldexact_S'] = max(worst['oldexact_S'], rel(sS[i], eS)); worst['oldexact_K'] = max(worst['oldexact_K'], rel(sK[i], eK))
                    big = np.abs(eK) > 1e-3*np.abs(eK).max()
                    worst['entry_K'] = max(worst['entry_K'], float((np.abs(one[1][0]-eK)[big]/np.abs(eK)[big]).max()))
            rows.append(dict(k=str(k), scale_kr=scale_kr, obs=obs, batch_accepted=bool(took), same_as_stock_when_fallback=bool(took or (np.array_equal(cS, sS) and np.array_equal(cK, sK)))))
# layer masks
geo, a, b = geometry(40, .2, rng.uniform(1.2, 3., 40)); k = 1-.1j; masks = []
for sg, dg in ((True, False), (False, True)):
    full = panels.adapter([E()], a, b, k, True, 16, True, True, geo); part = panels.adapter([E()], a, b, k, True, 16, sg, dg, geo)
    masks.append([bool(np.array_equal(part[0], full[0])) if sg else float(np.abs(part[0]).max()), bool(np.array_equal(part[1], full[1])) if dg else float(np.abs(part[1]).max())])
# guards: each must give the stock result bit for bit
guards = {}
def same(tag, k, geo, a, b, order=16):
    s0 = panels.stock([E()], a, b, k, True, order, True, True, geo); c0 = panels.adapter([E()], a, b, k, True, order, True, True, geo)
    guards[tag] = bool(np.array_equal(s0[0], c0[0], equal_nan=True) and np.array_equal(s0[1], c0[1], equal_nan=True))
geo, a, b = geometry(30, .2, rng.uniform(1.2, 3., 30))
c0 = dict(panels.calls)
same('one pair beyond range in batch', 1+0j, (lambda g: g)(geo), a, b)   # baseline accepted
far = [x.copy() for x in geo]; far[0][a[7]] += 50.; far[1][a[7]] += 50.
same('pair 7 moved out of range', 1+0j, tuple(far), a, b)
same('Im k positive', 1+.1j, geo, a, b); same('order 8', 1+0j, geo, a, b, 8)
touch = [x.copy() for x in geo]; touch[0][b[3]] = touch[0][a[3]]; touch[2][b[3]] = touch[2][a[3]]; touch[1][b[3]] = touch[1][a[3]]
same('coincident panels', 1+0j, tuple(touch), a, b)
bad = [x.copy() for x in geo]; bad[0][a[2], 0] = np.nan
same('nan coordinate', 1+0j, tuple(bad), a, b)
after = dict(panels.calls)
# x at the boundary: two points exactly at |k| r = 2 (x = 1) and just above
edge = {}
for name, d in (('x=1', 2.), ('x just above 1', 2.*(1+3e-16)), ('x=0.999', 2*np.sqrt(.999))):
    p0 = np.array([[0., 0.], [d, 0.]]); seg = np.array([[0., 1e-9], [0., 1e-9]]); L = np.hypot(*seg.T); nor = np.array([[1., 0.], [1., 0.]])
    r = panels.calc(1+0j, True, True, True, (t, w, p0[:1], seg[:1], p0[1:], seg[1:], nor[:1], L[:1]*L[1:]))
    edge[name] = None if r is None else rel(r[0][0], panels.stock([E()], [0], [1], 1+0j, True, 16, True, True, (p0, p0+seg, seg, L, nor))[0][0])
doc = dict(pairs_checked_against_stock=len(KS)*3*2*60, exact_pairs=len(KS)*3*2*6, worst=worst, batches=[accepted, total], rows=rows, masks=masks, guards=guards, calls_before=c0, calls_after=after, edge=edge)
json.dump(doc, open(out, 'w'), indent=1); print(json.dumps({k: v for k, v in doc.items() if k != 'rows'}, indent=1))
print([(r['k'], r['scale_kr'], r['batch_accepted']) for r in rows if r['obs']])
