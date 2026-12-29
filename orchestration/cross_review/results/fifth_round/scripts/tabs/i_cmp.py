import sys, pickle, numpy as np
a, b, kind = pickle.load(open(sys.argv[1], 'rb')), pickle.load(open(sys.argv[2], 'rb')), sys.argv[3]
def err(u, v):
    if len(u) != len(v): return 9.
    m = 0.
    for p, q in zip(u, v):
        ok = np.isfinite(p) & np.isfinite(q)
        if not ok.any(): return 8.
        m = max(m, float(np.abs(p-q)[ok].max()/max(q[ok].max(), 1e-30)))
    return m
rows = []
for n in sorted(set(a) & set(b)):
    x, y = a[n], b[n]; i = y['info']
    if ('err' in x) != ('err' in y): rows.append((7., 7., n, i, x.get('err'), y.get('err'))); continue
    if 'err' in x: continue
    if kind == 'exact': rows.append((err(y['img'], x['img']), 0, n, i, x['lim'], y['lim']))
    elif 'ref' in y: rows.append((err(y['img'], y['ref']), err(x['img'], y['ref']), n, i, y['rlim'], y['lim']))
if kind == 'exact':
    d = np.array([r[0] for r in rows]); print('cases', len(rows), 'different by more than 1e-6:', (d > 1e-6).sum(), '>1%:', (d > .01).sum())
    for r in sorted(rows, key=lambda r: -r[0])[:int(sys.argv[4])]: 
        if r[0] > 1e-6: print('%.4f of the peak' % r[0], r[2], {k: (round(v, 5) if isinstance(v, float) else v) for k, v in r[3].items()}, np.round(np.array([q for q in r[4] if q]).ravel(), 3)[:4] if r[4] else '', np.round(np.array([q for q in r[5] if q]).ravel(), 3)[:4] if r[5] else '')
else:
    d = np.array([r[:2] for r in rows]); print('cases', len(rows), 'error against exact positions, new: median %.4f 90%% %.4f max %.3f; old: median %.4f 90%% %.4f max %.3f' % (*np.quantile(d[:, 0], [.5, .9, 1]), *np.quantile(d[:, 1], [.5, .9, 1])))
    print('new worse than old by >0.01:', (d[:, 0] > d[:, 1] + .01).sum(), ' new >0.05:', (d[:, 0] > .05).sum(), ' old >0.05:', (d[:, 1] > .05).sum())
    for r in sorted(rows, key=lambda r: -(r[0]-r[1]))[:int(sys.argv[4])]: print('new %.3f old %.3f' % r[:2], r[2], {k: (round(v, 5) if isinstance(v, float) else v) for k, v in r[3].items()})
    print('largest new:')
    for r in sorted(rows, key=lambda r: -r[0])[:int(sys.argv[4])]: print('new %.3f old %.3f' % r[:2], r[2], {k: (round(v, 5) if isinstance(v, float) else v) for k, v in r[3].items()})
