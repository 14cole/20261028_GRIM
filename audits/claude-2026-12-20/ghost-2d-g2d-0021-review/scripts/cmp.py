"""Compare captured matrices and fields of two arms.  usage: cmp.py DIR ARM_A ARM_B case [case ...]"""
import sys, json, glob, numpy as np
d, a, b, *cases_ = sys.argv[1:]
for c in cases_:
    ja, jb = (json.load(open('%s/%s-%s.json' % (d, c, t))) for t in (a, b)); worst = 0.0; diff = 0; total = 0; absz = 0.0
    for i in range(len(ja['matrices'])):
        A, B = (np.load('%s/%s-%s.A%d.npy' % (d, c, t, i)) for t in (a, b)); total += A.size; ne = A != B; diff += int(ne.sum())
        if ne.any():
            sc = np.abs(A).max(); worst = max(worst, float(np.abs(A - B).max()/sc)); small = np.abs(A) < 1e-12*sc; absz = max(absz, float(np.abs(A - B)[small].max()) if small.any() else 0.0)
    fa, fb = (np.load('%s/%s-%s.fields.npy' % (d, c, t)) for t in (a, b)); fe = float((np.abs(fa - fb)/np.abs(fa).max(axis=0)).max())
    print('%-18s n %5d cond %9.0f | entries %9d differing %7d worst/max|A| %.1e near-zero abs %.1e | field diff %.1e identical %s | native calls %s -> %s' % (c, ja['n'], ja['cond'], total, diff, worst, absz, fe, ja['fields'] == jb['fields'], ja['native'], jb['native']))
