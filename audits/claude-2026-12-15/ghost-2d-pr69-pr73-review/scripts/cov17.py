"""Regression coverage summary for PRs #69-#73: exact field comparisons of every tag against pinned main.
usage: cov17.py COV_DIR OUT.json"""
import glob, json, os, sys, numpy as np
d, out = sys.argv[1:3]
cases = sorted({os.path.basename(p).split('__')[0] for p in glob.glob(d+'/*__main.json')})
def L(c, t):
    try: j = json.load(open('%s/%s__%s.json' % (d, c, t)))
    except Exception: return None, None
    try:
        z = np.load('%s/%s__%s.npz' % (d, c, t)); f = np.concatenate([np.asarray(z[k]).ravel() for k in sorted(z.files) if np.asarray(z[k]).dtype.kind == 'c'])
    except Exception: f = None
    return j, f
PAIRS = [('comb', 'main'), ('comb_all', 'main_flags'), ('p69', 'main'), ('p69_core', 'main'), ('p71', 'main'), ('p72', 'main'), ('p73', 'main'), ('p73_compact', 'main')]
summary = {'%s_vs_%s' % p: dict(compared=0, identical=0, max_rel=0., differing=[]) for p in PAIRS}; rows = []; errors = []
for c in cases:
    D = {t: L(c, t) for t in {x for p in PAIRS for x in p}}; row = dict(case=c, dofs=(D['main'][0] or {}).get('dofs'), seconds={}, peak={}, gate={}, compact={}, cond={})
    for t, (j, f) in D.items():
        if j is None: continue
        if j.get('error'): errors.append((c, t, j['error'][:100]))
        row['seconds'][t] = j.get('seconds'); row['peak'][t] = j.get('peak_mib'); row['gate'][t] = j.get('gate'); row['cond'][t] = j.get('condition')
    for a, b in PAIRS:
        fa, fb = D[a][1], D[b][1]
        if fa is None or fb is None: continue
        s = summary['%s_vs_%s' % (a, b)]; s['compared'] += 1
        if fa.shape == fb.shape and np.array_equal(fa, fb): s['identical'] += 1
        else:
            r = float(np.max(abs(fa-fb))/np.max(abs(fb))) if fa.shape == fb.shape else float('nan'); s['max_rel'] = max(s['max_rel'], r); s['differing'].append((c, r))
    rows.append(row)
json.dump(dict(summary=summary, errors=errors, rows=rows), open(out, 'w'), indent=1)
for k, s in summary.items(): print('%-26s compared %2d identical %2d max rel diff %.1e %s' % (k, s['compared'], s['identical'], s['max_rel'], s['differing'][:6]))
print('errors', errors[:8])
