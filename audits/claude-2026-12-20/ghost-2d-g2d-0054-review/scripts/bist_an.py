"""Reciprocity and passivity from saved bistatic grids. Angles are look directions: backscatter is observation = incidence,
forward is observation = incidence + 180, and reciprocity is F(a, b) = F(b, a). usage: bist_an.py OUTDIR"""
import sys, glob, os
import numpy as np
O = sys.argv[1]; inc = np.arange(0, 360, 15)
for c in ('apart', 'taper'):
    ref = np.load('%s/b-%s-dense.npy' % (O, c)); peak = np.abs(ref).max(axis=(0, 1))
    for arm in ('dense', 'base', 'dual', 'together'):
        F = np.load('%s/b-%s-%s.npy' % (O, c, arm)); sub = F[:, inc]
        recip = float((np.abs(sub-sub.transpose(1, 0, 2))/peak).max())
        power = (np.abs(F)**2).mean(axis=1); fwd = np.array([F[i, (a+180) % 360] for i, a in enumerate(inc)])
        best = None
        for name, v in (('-Im', -fwd.imag), ('Im', fwd.imag), ('-Re', -fwd.real), ('Re', fwd.real)):
            if np.all(v > 0):
                q = power/v; best = (name, float(q.min()/q.max()), float(q.min()), float(q.max()))
        print(c, arm, 'field vs dense %.2e' % float((np.abs(F-ref)/peak).max()), 'reciprocity defect %.2e' % recip, 'scattered power / forward term', best)
