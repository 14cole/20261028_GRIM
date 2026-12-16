# Policy metrics for every audited run: usage engc.py OUT.json DIR [DIR ...]
# test = compressed delivery, reference = dense LU of the same discretisation (both from the audit JSON).
import json, sys, glob, os
import numpy as np
out = sys.argv[1]; LIM = np.sin(np.deg2rad(1e-5)); rows = []
for d in sys.argv[2:]:
    for f in sorted(glob.glob(os.path.join(d, '*.json'))):
        j = json.load(open(f))
        if j.get('error') or 'reference_values' not in j: continue
        t = np.array(j['field_values'])@[1, 1j]; r = np.array(j['reference_values'])@[1, 1j]; t = t.reshape(-1, 2); r = r.reshape(-1, 2)
        w = dict(tag=os.path.basename(f)[:-5], dir=os.path.basename(d), points=int(t.size), equilibrated=j.get('equilibrated'), over=j.get('columns_over_1e12'), condition=j.get('condition'))
        field = cplx = db = ph = below = 0.; mindb = 0.
        for c in range(2):
            peak = abs(r[:, c]).max(); e = abs(t[:, c]-r[:, c]); field = max(field, e.max()/peak)
            cplx = max(cplx, (e/np.maximum(abs(r[:, c]), 1e-4*peak)).max())
            up = abs(r[:, c]) >= 1e-4*peak; mindb = min(mindb, 20*np.log10(abs(r[:, c]).min()/peak))
            if up.any():
                db = max(db, abs(20*np.log10(abs(t[up, c])/abs(r[up, c]))).max()); ph = max(ph, np.degrees(abs(np.angle(t[up, c]/r[up, c]))).max())
            if (~up).any(): below = max(below, (e[~up]/peak).max())
        w.update(field=field, complex=cplx, db=db, phase_deg=ph, below_floor_abs=below, min_db=mindb, strict=bool(field <= 1e-10), numerical=bool((j.get('over') or j.get('columns_over_1e12') or 0) == 0),
                 complex_pass=bool(cplx <= LIM), db_pass=bool(db <= 1e-5), phase_pass=bool(ph <= 1e-5)); rows.append(w)
json.dump(rows, open(out, 'w'), indent=1)
for w in rows: print('%-28s eq %.2e over %4s cond %.1e | field %.1e %s | complex %.2e %s (x%.0f margin) | dB %.1e phase %.1e | min %.0f dB' % (w['tag'], w['equilibrated'] or 0, w['over'], w['condition'] or 0, w['field'], 'ok' if w['strict'] else 'FAIL', w['complex'], 'ok' if w['complex_pass'] else 'FAIL', LIM/max(w['complex'], 1e-300), w['db'], w['phase_deg'], w['min_db']))
