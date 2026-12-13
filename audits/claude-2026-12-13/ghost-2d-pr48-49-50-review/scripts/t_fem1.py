import sys, numpy as np, time, gc, pickle, os
from fem import Scene, BRIDGE
ANG = [7., 46., 84., 171., 217.]
out = sys.argv[1]; res = pickle.load(open(out, 'rb')) if os.path.exists(out) else {}
cfgs = [('h10 L10', dict(h=.01, L=10)), ('h5 L10', dict(h=.005, L=10)), ('h5 L20', dict(h=.005, L=20)), ('h2.5 L10', dict(h=.0025, L=10)), ('h2.5 L16', dict(h=.0025, L=16)),
        ('h2.5 L10 pml2x', dict(h=.0025, L=10, pml=.3, sigma=20.)), ('h2.5 L10 buf2x', dict(h=.0025, L=10, buffer=.1)),
        ('h1.7 L14', dict(h=.0017, L=14))]
for name, kw in cfgs:
    for te in (True, False):
        if (name, te) in res: continue
        t = time.time(); sc = Scene(1e9, te=te, **kw, **BRIDGE); res[name, te] = sc.amplitudes(ANG)
        print(name, 'TE' if te else 'TM', sc.ntot, round(time.time()-t, 1), 's', flush=True)
        del sc; gc.collect(); pickle.dump(res, open(out, 'wb'))
best = 'h1.7 L14'
for name, _ in cfgs:
    print(name, *['%s diff to finest %.2e' % ('TE' if te else 'TM', np.max(abs(res[name, te]-res[best, te]))/np.max(abs(res[best, te]))) for te in (True, False)])
print('TE', repr(res[best, True])); print('TM', repr(res[best, False]))
