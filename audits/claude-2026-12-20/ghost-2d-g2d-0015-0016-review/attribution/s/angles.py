"""Reviewer's retrospective angle-subsampling test on failing runs: fraction of starting offsets at which K equally spaced HH angles (of 360) include at least one miss.  usage: angles.py dense.npy run.npy ..."""
import sys, numpy as np
for i in range(1, len(sys.argv), 2):
    d = np.load(sys.argv[i]); x = np.load(sys.argv[i + 1]); e = (np.abs(x - d)/np.abs(d).max(axis=0))[:360, 1]; miss = e > 1e-10
    runs = np.flatnonzero(np.diff(np.r_[miss[-1], miss].astype(int)) == 1); arcs = []
    for s in runs:
        L = 0
        while miss[(s + L) % 360]: L += 1
        arcs.append((int(s), L))
    out = []
    for K in (4, 6, 8, 12, 18, 24, 36):
        step = 360//K; out.append('%d: %d/%d' % (K, sum(miss[o::step].any() for o in range(step)), step))
    print(sys.argv[i + 1].split('/')[-1], 'misses', int(miss.sum()), 'arcs (start, length)', arcs, '| detected offsets by K ->', ', '.join(out))
