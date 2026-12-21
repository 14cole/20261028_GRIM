"""Independent check of the radial touching kernel against brute-force integration.

kern.py EXPORT KERNEL_DIR OUT.json

Reference: my own Duffy split, composite Gauss-Legendre in the angular variable
graded toward the near-singular point, u = t**6 with 64 Gauss points radially,
SciPy Hankel functions. No series, no code shared with either implementation.
"""
import sys, json
G, KDIR, OUT = sys.argv[1:4]
sys.path.insert(0, G); sys.path.insert(0, KDIR)
import numpy as np
from scipy.special import hankel2
from ghost_backend.twod import operators as op
import radial

stock = radial.base
cand = radial.batch
GL = np.polynomial.legendre.leggauss


def rule01(n):
    x, w = GL(n)
    return .5*(x+1), .5*w


def angular(c, per=24):
    """Composite rule on [0,1] graded dyadically toward Re(c), down to 1e-12."""
    a = min(max(c.real, 0.), 1.)
    edges = {0., 1., a}
    for side, sign in ((a, -1.), (1-a, 1.)):
        step = side
        while step > 1e-12:
            step *= .5
            edges.add(a+sign*step)
    e = np.array(sorted(edges))
    x, w = rule01(per)
    lo, hi = e[:-1], e[1:]
    keep = hi > lo
    lo, hi = lo[keep], hi[keep]
    return (lo[:, None]+(hi-lo)[:, None]*x).ravel(), ((hi-lo)[:, None]*w).ravel()


T, WT = rule01(64)
U, WU = T**6, WT*6*T**5


def reference(p0, p1, q0, q1, fo, fs, normal, k, obs, nodes=None):
    """2x2 S and K blocks. fo/fs: shared corner is the first endpoint."""
    do = (p1-p0)*(1 if fo else -1)
    ds = (q1-q0)*(1 if fs else -1)
    ho, hs = np.linalg.norm(do), np.linalg.norm(ds)
    pole = complex(do@ds, abs(do[0]*ds[1]-do[1]*ds[0]))
    S = np.zeros((2, 2), complex); K = np.zeros((2, 2), complex)
    for side in (0, 1):
        v, wv = nodes if nodes is not None else angular(pole/(hs*hs if side == 0 else ho*ho))
        s = U[:, None]*(1. if side == 0 else v[None, :])
        t = U[:, None]*(v[None, :] if side == 0 else 1.)
        diff = s[..., None]*do-t[..., None]*ds
        r = np.linalg.norm(diff, axis=-1)
        w = WU[:, None]*U[:, None]*wv[None, :]
        g = .25j*hankel2(0, k*r)
        d = .25j*k*hankel2(1, k*r)*(diff@normal)/r*(-1 if obs else 1)
        no = (1-s, s) if fo else (s, 1-s)
        ns = (1-t, t) if fs else (t, 1-t)
        for i in (0, 1):
            for j in (0, 1):
                S[i, j] += np.sum(w*no[i]*ns[j]*g)
                K[i, j] += np.sum(w*no[i]*ns[j]*d)
    return S*ho*hs, K*ho*hs


def make(rng, n, angle=(20, 180), ratio=(.2, 5), kl=(1e-4, 1.5), loss='mixed', offset=0., scale=None):
    out = []
    for _ in range(n):
        th = np.deg2rad(rng.uniform(*angle))*rng.choice([-1, 1])
        h1 = 10**rng.uniform(-3, 0) if scale is None else scale
        h2 = h1*np.exp(rng.uniform(np.log(ratio[0]), np.log(ratio[1])))
        rot = rng.uniform(0, 2*np.pi)
        e1 = np.array([np.cos(rot), np.sin(rot)])
        e2 = np.array([np.cos(rot+th), np.sin(rot+th)])
        corner = rng.normal(size=2)*offset
        far_o, far_s = corner+h1*e1, corner+h2*e2
        fo, fs = bool(rng.integers(2)), bool(rng.integers(2))
        p0, p1 = (corner, far_o) if fo else (far_o, corner)
        q0, q1 = (corner, far_s) if fs else (far_s, corner)
        obs = bool(rng.integers(2))
        tangent = (p1-p0) if obs else (q1-q0)
        normal = np.array([tangent[1], -tangent[0]])/np.linalg.norm(tangent)*rng.choice([-1, 1])
        mag = np.exp(rng.uniform(np.log(kl[0]), np.log(kl[1])))/(h1+h2)
        mode = loss if loss != 'mixed' else rng.choice(['real', 'light', 'heavy'])
        ph = dict(real=0., light=-rng.uniform(0, .3), heavy=-rng.uniform(.3, 1.5), extreme=-1.5607)[mode]
        k = mag*np.exp(1j*ph)
        if mode == 'real':
            k = complex(k.real, 0.)
        out.append(dict(p0=p0, p1=p1, q0=q0, q1=q1, fo=fo, fs=fs, normal=normal, k=k, obs=obs,
                        ho=np.linalg.norm(p1-p0), hs=np.linalg.norm(q1-q0), angle=float(np.rad2deg(abs(th)))))
    return out


def geo(c):
    return (c['p0'][None].copy(), c['p1'][None].copy(), c['q0'][None].copy(), c['q1'][None].copy(),
            np.array([c['ho']]), np.array([c['hs']]), c['normal'][None].copy())


def call(fn, c, order=20):
    S, K = fn(None, np.array([[c['fo'], c['fs']]]), c['k'], c['obs'], order, True, True, table=None, geometry=geo(c))
    return np.array(S[0]), np.array(K[0])


def err(a, b):
    return float(np.abs(a-b).max()/np.abs(b).max())


def study(name, cases, same_nodes=True):
    v20 = op._get_quadrature(op._touching_order(20))
    v20 = (np.asarray(v20[0], float), np.asarray(v20[1], float))
    rows = []
    for c in cases:
        before = dict(radial.counter)
        cs, ck = call(cand, c)
        used = radial.counter['eligible']-before['eligible']
        ss, sk = call(stock, c)
        rs, rk = reference(c['p0'], c['p1'], c['q0'], c['q1'], c['fo'], c['fs'], c['normal'], c['k'], c['obs'])
        row = dict(eligible=int(used), kl=float(abs(c['k'])*(c['ho']+c['hs'])), angle=c['angle'], ratio=float(c['hs']/c['ho']),
                   cand_S=err(cs, rs), cand_K=err(ck, rk), stock_S=err(ss, rs), stock_K=err(sk, rk),
                   pair_S=err(cs, ss), pair_K=err(ck, sk), identical=bool((cs == ss).all() and (ck == sk).all()))
        if same_nodes:
            es, ek = reference(c['p0'], c['p1'], c['q0'], c['q1'], c['fo'], c['fs'], c['normal'], c['k'], c['obs'], nodes=v20)
            row.update(radial_S=err(cs, es), radial_K=err(ck, ek))
        rows.append(row)
    el = [r for r in rows if r['eligible']]
    keys = [k for k in rows[0] if k.split('_')[0] in ('cand', 'stock', 'pair', 'radial')]
    summary = dict(name=name, n=len(rows), eligible=len(el), identical_when_ineligible=all(r['identical'] for r in rows if not r['eligible']),
                   **{k: max((r[k] for r in el), default=None) for k in keys},
                   worse=sum(max(r['cand_S'], r['cand_K']) > 2*max(r['stock_S'], r['stock_K'])+1e-13 for r in el),
                   over_1e12=dict(cand=sum(max(r['cand_S'], r['cand_K']) > 1e-12 for r in el),
                                  stock=sum(max(r['stock_S'], r['stock_K']) > 1e-12 for r in el)))
    print(json.dumps(summary), flush=True)
    return dict(summary=summary, rows=rows)


def main():
    rng = np.random.default_rng(20261221)
    out = {}
    out['generic'] = study('generic', make(rng, 400))
    out['uneven'] = study('uneven lengths', make(rng, 200, ratio=(.01, 100)))
    out['shallow'] = study('small angles', make(rng, 200, angle=(1, 40), ratio=(.3, 3)))
    out['straight'] = study('nearly straight', make(rng, 100, angle=(179.9, 180)))
    for edge in (.125, .5, 1.5):
        out['edge%g' % edge] = study('series switch %g' % edge, make(rng, 60, kl=(edge*(1-1e-9), edge*(1+1e-9))))
    out['over'] = study('above limit', make(rng, 40, kl=(1.5000001, 6)))
    out['tinyk'] = study('very small argument', make(rng, 60, kl=(1e-12, 1e-6)))
    out['extreme'] = study('almost purely lossy', make(rng, 100, loss='extreme'))
    out['heavy'] = study('heavy loss', make(rng, 100, loss='heavy'))
    out['micro'] = study('micrometre panels', make(rng, 60, scale=1e-6))
    out['large'] = study('kilometre panels', make(rng, 60, scale=1e3))
    out['offset'] = study('far from origin', make(rng, 100, offset=1e4))
    # Excluded arguments must reproduce the stock result bit for bit.
    excluded = []
    for c in make(rng, 30):
        for k in (complex(c['k'].real, abs(c['k'].imag)+1e-3*abs(c['k'])), ):
            d = dict(c, k=k)
            a, b = call(cand, d), call(stock, d)
            excluded.append(bool((a[0] == b[0]).all() and (a[1] == b[1]).all()))
        d = dict(c)
        d['q0'] = d['q0']+1e-15  # corners equal only to rounding
        d['q1'] = d['q1']+1e-15
        before = radial.counter['eligible']
        a, b = call(cand, d), call(stock, d)
        excluded.append(bool((a[0] == b[0]).all() and (a[1] == b[1]).all()) and radial.counter['eligible'] == before)
    out['excluded'] = dict(all_identical=all(excluded), n=len(excluded))
    print(json.dumps(out['excluded']), flush=True)
    json.dump(out, open(OUT, 'w'))


if __name__ == '__main__':
    main()
