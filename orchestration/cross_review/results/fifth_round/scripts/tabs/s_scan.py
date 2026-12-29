"""Which even sweeps stay uncorrected, by step/unit? Largest error of the used positions in units (0.5 = as stored)."""
import numpy as np
from GRIM_Backend.isar.support import without_rounding
out = {}
for n in (61, 201, 1001):
    bad = []
    for r in np.round(np.arange(1.02, 8.5, .02), 2):
        worst = 0
        for s in (0., .13, .37, .61):
            t = s + r*np.arange(n); p = np.round(t)
            if np.any(np.diff(p) <= 0) or np.ptp(np.diff(p)) == 0: continue
            w, u = without_rounding(p); e = w - t; worst = max(worst, abs(e - e.mean()).max())
        if worst > .35: bad.append(r)
    runs = []; 
    for r in bad:
        if runs and r - runs[-1][1] < .021: runs[-1][1] = r
        else: runs.append([r, r])
    print(n, 'looks: uncorrected step/unit', ' '.join('%.2f-%.2f' % tuple(x) for x in runs), '| share of 1.02..8.5: %.0f%%' % (100*len(bad)/len(np.arange(1.02, 8.5, .02))))
