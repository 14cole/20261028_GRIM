"""Summarize captures, full-row audits and timing pairs. an56.py OUTDIR"""
import sys, json, collections, statistics as st
import numpy as np
O = sys.argv[1]
cap = {(d['case'], d['arm']): d for d in map(json.loads, open(O+'/capture.jsonl'))}
print('case n backend eligible/unchanged | field radial-vs-base | field vs dense: base radial | physical base radial | equilibrated base radial | columns | eq misses base radial | p misses')
for d in map(json.loads, open(O+'/direct.jsonl')):
    c = d['case']; ref = np.load('%s/f-%s-base-direct.npy' % (O, c))
    f = {a: np.load('%s/f-%s-%s-capture.npy' % (O, c, a)) for a in ('base', 'radial')}
    peak = np.abs(ref).max(axis=0)
    rel = lambda x, y: float((np.abs(x-y)/peak).max())
    b = d['batches']; cols = sum(x['shape'][1] for x in b)
    agg = lambda a, i, fn: fn(x[a][i] for x in b)
    r = cap[(c, 'radial')]['radial']
    print(c, cap[(c, 'base')]['n'], cap[(c, 'base')]['backend'], '%d/%d' % (r['eligible'], r['unchanged']), '| %.2e | %.2e %.2e | %.2e %.2e | %.2e %.2e | %d | %d %d | %d %d' % (
        rel(f['radial'], f['base']), rel(f['base'], ref), rel(f['radial'], ref), agg('base', 0, max), agg('radial', 0, max),
        agg('base', 1, max), agg('radial', 1, max), cols, agg('base', 3, sum), agg('radial', 3, sum), agg('base', 2, sum), agg('radial', 2, sum)),
        'over1e-10 %d %d' % tuple(int((np.abs(f[a]-ref)/peak > 1e-10).sum()) for a in ('base', 'radial')),
        'same ranks', cap[(c, 'base')]['ranks'] == cap[(c, 'radial')]['ranks'], 'same coeffs', cap[(c, 'base')]['coefficients'] == cap[(c, 'radial')]['coefficients'])
try:
    rows = list(map(json.loads, open(O+'/time.jsonl')))
except FileNotFoundError:
    rows = []
g = collections.defaultdict(dict)
for d in rows: g[(d['case'], d['rep'])][d['arm']] = d
by = collections.defaultdict(list)
for (c, r), p in sorted(g.items()):
    if len(p) == 2: by[c].append(p)
print('\ncase n backend pairs | wall% each | median wall% process% assembly% factor% peak% | base s -> radial s')
tot = [0., 0.]
for c, ps in by.items():
    key = 'hmatrix_assembly' if ps[0]['base']['backend'] == 'cpu_hmatrix' else 'operators'
    pc = lambda fn: [100*(fn(p['radial'])/fn(p['base'])-1) for p in ps]
    w = pc(lambda d: d['wall'])
    fac = pc(lambda d: d['stages'].get('factorization', float('nan')))
    tot[0] += sum(p['base']['wall'] for p in ps); tot[1] += sum(p['radial']['wall'] for p in ps)
    print(c, ps[0]['base']['n'], ps[0]['base']['backend'], len(ps), '|', ' '.join('%.1f' % x for x in w), '| %.2f %.2f %.2f %.2f %.2f | %.2f -> %.2f' % (
        st.median(w), st.median(pc(lambda d: d['process'])), st.median(pc(lambda d: d['stages'][key])), st.median(fac), st.median(pc(lambda d: d['peak'])),
        st.median(p['base']['wall'] for p in ps), st.median(p['radial']['wall'] for p in ps)),
        'digests stable', len({p['base']['digest'] for p in ps}) == 1 and len({p['radial']['digest'] for p in ps}) == 1)
if rows: print('sum of paired solver seconds %.1f -> %.1f (%.2f%%)' % (tot[0], tot[1], 100*(tot[1]/tot[0]-1)))
