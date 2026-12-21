"""Independent randomized comparison of far-block kernels (research only).
fuzz.py TREE LIBDIR SEED TRIALS NAME...   reference is the shipped libghost_far.so in TREE; NAME.so are candidates in LIBDIR; count.so (if present) reports activation."""
import sys, ctypes as ct, json, os
tree, libdir, seed, trials = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); names = sys.argv[5:]
sys.path.insert(0, tree)
import numpy as np
from ghost_backend.twod.assembly.kernels import KernelTable
def table(k):
    for upper in (32., 8., 2., .5):
        try: return KernelTable(k, upper)
        except Exception: pass
    raise SystemExit('no table for %r' % k)
from ghost_backend.twod import operators as op
from ghost_backend.twod.basis import values
ref = ct.CDLL(tree+'/ghost_backend/twod/assembly/native/libghost_far.so'); libs = {n: ct.CDLL(f'{libdir}/{n}.so') for n in names}
cnt = ct.CDLL(f'{libdir}/count.so') if os.path.exists(f'{libdir}/count.so') else None
if cnt: cnt.count_at.restype = ct.c_uint64
P = ct.c_void_p
sig = [ct.c_int64, ct.c_int64, ct.c_int, ct.c_int] + [P]*7 + [ct.c_int]*4 + [ct.c_double]*2 + [ct.c_int, P, ct.c_int, P, P, P, P]
for l in [ref, cnt, *libs.values()]:
    if l: l.ghost_far_block.argtypes = sig; l.ghost_far_block.restype = ct.c_int
rng = np.random.default_rng(seed)
KS = [2.0, 35.0, 3.5-.1j, 60-9j, 180-4j, 20-8j, 0.4]
tabs = {}
def tab(k):
    if k not in tabs: t = table(k); tabs[k] = (np.array(t.bounds, float), np.ascontiguousarray(t.normalized_power))
    return tabs[k]
def call(lib, a, pre):
    mb, nb, q, pts_o, pts_s, w, phi, no, ns, mask, normal, mir, k, bounds, coeff = a
    out = [x.copy() for x in pre]
    st = lib.ghost_far_block(mb, nb, q, 2, pts_o.ctypes.data, pts_s.ctypes.data, w.ctypes.data, phi.ctypes.data, no.ctypes.data, ns.ctypes.data, mask.ctypes.data,
                             normal, 1, 1, mir, k.real, k.imag, len(bounds)-1, bounds.ctypes.data, coeff.shape[1]-1, coeff.ctypes.data, *[x.ctypes.data for x in out])
    nan = sum(int(np.isnan(x).sum()) for x in out)
    return st, b''.join(np.where(np.isnan(x), 0., x).tobytes()+np.isnan(x).tobytes() for x in out), nan
def panels(n, q, t, centre, length, k):
    ang = rng.uniform(0, 2*np.pi, n); d = np.stack([np.cos(ang), np.sin(ang)], 1)
    L = length if np.isscalar(length) else length[:n]
    pts = centre[:, None]+(np.asarray(L).reshape(-1, 1, 1) if not np.isscalar(L) else L)*0.5*t[None, :, None]*d[:, None]
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    return np.ascontiguousarray(pts), np.ascontiguousarray(nrm)
stats = dict(nan_trials=0, trials=0, mismatches={n: 0 for n in names}, status={}, kinds={}, pairs=0, points=0, attempted=0, accelerated=0, accelerated_points=0, first=[])
for it in range(trials):
    q = int(rng.choice([5, 7, 5, 7, 6, 8])); t, w = op._get_quadrature(q); t = np.asarray(t, float); w = np.ascontiguousarray(w, float); phi = np.ascontiguousarray(values(t, 1), float)
    k = complex(KS[rng.integers(len(KS))]); bounds, coeff = tab(k); bounds = bounds.copy()
    kind = str(rng.choice(['lowlast', 'swap', 'truncate']))
    mb, nb = int(rng.integers(1, 24)), int(rng.integers(1, 24)); ak = abs(k)
    short = 0.15/ak; sep = float(np.exp(rng.uniform(np.log(1e-3/ak), np.log(min(bounds[-1]*.5, 400/ak)))))
    co = rng.normal(0, sep*rng.choice([.01, .3, 3]), (mb, 2)); cs = rng.normal(0, sep*rng.choice([.01, .3, 3]), (nb, 2))+[sep*rng.choice([0, 1, 5]), 0]
    Lo = rng.uniform(.01, .99)*short; Ls = rng.uniform(.01, .99)*short
    if kind == 'mixedlen': Ls = np.where(rng.random(nb) < .2, short*rng.uniform(1.01, 6), Ls)
    if kind == 'long': Lo = short*rng.uniform(1.0001, 30); Ls = short*rng.uniform(.5, 30)
    if kind == 'tiny': Lo = Ls = short*1e-9; cs = co[rng.integers(mb, size=nb)]+rng.normal(0, 1e-11, (nb, 2))*rng.choice([0, 1, 1e3])
    if kind == 'beyond': cs = cs+[bounds[-1]*rng.uniform(.9, 1.3), 0]
    po, no = panels(mb, q, t, co, Lo, k); ps, ns = panels(nb, q, t, cs, Ls, k)
    if kind in ('onbound', 'straddle'):
        i = int(rng.integers(0, len(bounds))); b = bounds[i]
        if kind == 'onbound':
            r = float(rng.choice([np.nextafter(b, 0), b, np.nextafter(b, np.inf)])); po[:] = 0.; ps[:] = [r, 0.]
            if rng.random() < .5: ps[rng.integers(nb), rng.integers(q)] = [float(rng.choice([np.nextafter(b, 0), b, np.nextafter(b, np.inf)])), 0.]
        else:
            co = np.zeros((mb, 2)); cs = np.tile([b, 0.], (nb, 1))+rng.normal(0, min(short, b)*.3, (nb, 2)); po, no = panels(mb, q, t, co, min(Lo, b), k); ps, ns = panels(nb, q, t, cs, min(float(np.max(Ls)), b), k)
    if kind == 'raised': bounds[0] = float(rng.choice([1.1e-12, np.nextafter(1e-12, 1), 1e-12, bounds[1]*.5, sep]))
    if kind == 'lowlast': bounds[-1] = bounds[int(rng.integers(1, len(bounds)-1))]*float(rng.choice([.5, .999, 1.]))
    if kind == 'swap':
        i = int(rng.integers(1, len(bounds)-2)); bounds[i], bounds[i+1] = bounds[i+1], bounds[i]
    if kind == 'truncate':
        cut = int(rng.integers(2, len(bounds))); bounds = bounds[:cut+1].copy(); coeff = np.ascontiguousarray(coeff[:cut])
    if kind == 'scaled': bounds = bounds*float(rng.choice([10., .1, 1.0000001]))
    if kind == 'nan': po[rng.integers(mb), rng.integers(q), rng.integers(2)] = float(rng.choice([np.nan, np.inf, 1e200]))
    mask = np.ascontiguousarray((rng.random((mb, nb)) < rng.choice([0., .1, .5, .9, 1.])).astype('u1'))
    normal, mir = int(rng.integers(2)), int(rng.integers(2))
    pre = [np.ascontiguousarray(rng.standard_normal((4, mb, nb, 2))*rng.choice([0., 1., 1e-20, 1e20])) for _ in range(3)]
    a = (mb, nb, q, po, ps, w, phi, np.ascontiguousarray(no), np.ascontiguousarray(ns), mask, normal, mir, k, np.ascontiguousarray(bounds), coeff)
    r0 = call(ref, a, pre); stats['trials'] += 1; stats['nan_trials'] += r0[2] > 0; stats['status'][str(r0[0])] = stats['status'].get(str(r0[0]), 0)+1
    kk = stats['kinds'].setdefault(kind, dict(n=0, pairs=0, attempted=0, accelerated=0))
    kk['n'] += 1
    if cnt:
        c0 = [cnt.count_at(i) for i in range(5)]; rc = call(cnt, a, pre); c1 = [cnt.count_at(i) for i in range(5)]; d = [y-x for x, y in zip(c0, c1)]
        stats['pairs'] += d[0]; stats['points'] += d[1]; stats['attempted'] += d[2]; stats['accelerated'] += d[3]; stats['accelerated_points'] += d[4]
        kk['pairs'] += d[0]; kk['attempted'] += d[2]; kk['accelerated'] += d[3]
    for n, l in libs.items():
        r = call(l, a, pre)
        if r[:2] != r0[:2]:
            stats['mismatches'][n] += 1
            if len(stats['first']) < 12: stats['first'].append(dict(lib=n, trial=it, kind=kind, q=q, k=str(k), status=[r0[0], r[0]], mb=mb, nb=nb, normal=normal, mirrored=mir, bound0=float(bounds[0])))
print(json.dumps(stats))
