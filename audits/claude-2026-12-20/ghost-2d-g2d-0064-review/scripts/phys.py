"""Physical check against references that share no code with the solver. phys.py OUTDIR
skew400, lobes250: method of fundamental solutions (mfs.py). ring400: cylindrical-wave series. Error = max |F - ref| / max |ref| per channel."""
import sys, os, numpy as np, mfs
O = sys.argv[1]
def ref(case):
    fn = O+'/ref-'+case+'.npy'
    if not os.path.exists(fn):
        if case == 'ring400': F = np.broadcast_to(mfs.series(400., 1.0), (361, 2)).copy(); info = None
        else: F, info = mfs.solve(*dict(skew400=('skew', .9, 400.), lobes250=('lobes', 1.1, 250.))[case], N=(400, 500), tau=(6, 6), detail=True)
        np.save(fn, F); print(case, 'reference fit', info)
    return np.load(fn)
for case, files in (('skew400', ['skew400-stock.0-direct', 'skew400-new.0-capture', 'skew400fine-new.0-time']), ('lobes250', ['lobes250-stock.0-direct', 'lobes250-new.0-capture', 'lobes250fine-new.0-time']),
                    ('ring400', ['ring400-stock.0-direct', 'ring400-new.0-capture'])):
    R = ref(case)
    for f in files:
        p = '%s/f-%s.npy' % (O, f)
        if os.path.exists(p): F = np.load(p); e = np.abs(F-R).max(axis=0)/np.abs(R).max(axis=0); print(case, f, 'VV %.3e HH %.3e' % tuple(e))
