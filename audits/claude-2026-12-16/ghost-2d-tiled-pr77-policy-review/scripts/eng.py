"""Engineering metrics (dB / phase through -80 dB) for audit runs that stored both compressed and dense fields. usage: eng.py DIR..."""
import json, glob, os, sys
import numpy as np
def metrics(test, ref):
    peak = np.max(abs(ref), axis=0); level = 20*np.log10(np.maximum(abs(ref), 1e-300)/peak); err = abs(test-ref); m = level >= -80
    db = abs(20*np.log10(np.maximum(abs(test), 1e-300)/np.maximum(abs(ref), 1e-300)))[m]; ph = abs(np.degrees(np.angle(test*np.conj(ref))))[m]
    return float(np.max(err/peak)), float(db.max()), float(ph.max()), float(level.min())
rows = []
for d_ in sys.argv[1:]:
    for f in sorted(glob.glob(d_+'/*.json')):
        d = json.load(open(f))
        if d.get('error') or 'reference_values' not in d: continue
        c = lambda v: (np.asarray(v)[:, 0]+1j*np.asarray(v)[:, 1]).reshape(-1, 2)
        e, db, ph, null = metrics(c(d['field_values']), c(d['reference_values']))
        rows.append((os.path.basename(f)[:-5], d['dofs'], d['equilibrated'], d['columns_over_1e12'], e, db, ph, null))
        print('%-26s dofs %5s equil %.1e over %3d | field %.1e strict %-5s | dB %.1e phase %.1e deg eng %-5s | null %.0f dB' % (rows[-1][:5]+(e <= 1e-10, db, ph, db <= 1e-5 and ph <= 1e-5, null)))
n = len(rows); print('runs', n, 'strict field pass', sum(r[4] <= 1e-10 for r in rows), 'all-row residual pass', sum(r[3] == 0 for r in rows), 'engineering pass', sum(r[5] <= 1e-5 and r[6] <= 1e-5 for r in rows), 'columns', 722*n)
