"""Aggregate of the variant audits. usage: agg.py DIR"""
import json, glob, os, sys
import numpy as np
rows = {}
for f in sorted(glob.glob(sys.argv[1]+'/*.json')):
    n = os.path.basename(f)[:-5]; case, v = n.rsplit('_', 1); j = json.load(open(f))
    if j.get('error'): print('ERROR', n, j['error'][:100]); continue
    rows.setdefault(case, {})[v] = j
F = lambda j: max(j['field']); B = lambda j: sum(j['retained_bytes'])/2**20
print('cases', len(rows))
for v in 'SWRMCU':
    js = [(c, d[v]) for c, d in rows.items() if v in d]
    bad = [(c, j['columns_over_1e12'], '%.2e' % j['equilibrated']) for c, j in js if j['columns_over_1e12']]
    print('%s: runs %d, columns %d, runs with misses %d, missed columns %d, field>1e-10 in %d runs (%s); misses: %s' % (v, len(js), sum(j['columns'] for _, j in js), len(bad), sum(b[1] for b in bad),
        sum(F(j) > 1e-10 for _, j in js), ' '.join('%s:%.1e' % (c, F(j)) for c, j in js if F(j) > 1e-10), ' '.join('%s:%d' % (b[0], b[1]) for b in bad)))
for a, b in (('W', 'S'), ('R', 'W'), ('M', 'W'), ('C', 'W'), ('U', 'W'), ('C', 'R')):
    pr = [(c, d[a], d[b]) for c, d in rows.items() if a in d and b in d]
    fr = np.array([F(x)/F(y) for _, x, y in pr]); er = np.array([x['equilibrated']/y['equilibrated'] for _, x, y in pr])
    print('%s vs %s (%d pairs): field better(<0.8x) %d, similar %d, worse(>1.25x) %d, geometric mean ratio %.2f, worst %.1fx (%s); residual better %d worse %d gm %.2f; storage ratio mean %.3f max %.2f (%s); time ratio mean %.2f; peak RSS ratio mean %.3f max %.2f' % (a, b, len(pr),
        (fr < .8).sum(), ((fr >= .8) & (fr <= 1.25)).sum(), (fr > 1.25).sum(), np.exp(np.log(fr).mean()), fr.max(), pr[int(fr.argmax())][0], (er < .8).sum(), (er > 1.25).sum(), np.exp(np.log(er).mean()),
        np.mean([B(x)/B(y) for _, x, y in pr]), max(B(x)/B(y) for _, x, y in pr), max(pr, key=lambda t: B(t[1])/B(t[2]))[0], np.mean([x['seconds']/y['seconds'] for _, x, y in pr]), np.mean([x['peak_mib']/y['peak_mib'] for _, x, y in pr]), max(x['peak_mib']/y['peak_mib'] for _, x, y in pr)))
# product-visible signals against audited misses, all runs
tab = {}
for c, d in rows.items():
    for v, j in d.items():
        ex = sum((q.get('sampled_relative_row_exceedances') or 0) for q in j['compressed']); miss = j['columns_over_1e12'] > 0
        tab.setdefault((ex > 0, miss), []).append('%s_%s' % (c, v))
for k in sorted(tab): print('exceedances>0 %s, audited miss %s: %d %s' % (k[0], k[1], len(tab[k]), ' '.join(tab[k]) if len(tab[k]) < 16 else ''))
print('R worse than W in field:', ' '.join('%s:%.1e>%.1e' % (c, F(d['R']), F(d['W'])) for c, d in rows.items() if 'R' in d and 'W' in d and F(d['R']) > 1.25*F(d['W'])))
print('R better than W in field:', ' '.join('%s:%.1e<%.1e' % (c, F(d['R']), F(d['W'])) for c, d in rows.items() if 'R' in d and 'W' in d and F(d['R']) < .8*F(d['W'])))
