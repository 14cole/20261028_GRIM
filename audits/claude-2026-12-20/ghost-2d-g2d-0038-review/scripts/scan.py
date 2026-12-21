"""Frequency scan with my MFS reference: far fields and smallest singular value of the MFS system (VV)."""
import sys, numpy as np, json
sys.path.insert(0, sys.argv[1]); import mfs
out = sys.argv[2]; lo, hi, n = float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]); tag = sys.argv[6]
fs = np.linspace(lo, hi, n); F = []
for f in fs:
    x, info = mfs.solve('skew', f/1000, 400., N=(300, 400), tau=(4, 4), detail=True); F.append(x)
    print(f, info[0]['residual'], info[1]['residual'], flush=True)
np.save(out+'/scan-%s.npy' % tag, np.array(F)); np.save(out+'/scan-%s-f.npy' % tag, fs)
