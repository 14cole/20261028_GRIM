import sys, json, statistics as st, numpy as np
from collections import defaultdict
o = sys.argv[1]; sys.path.insert(0, sys.argv[2]); import mfs
rows = [json.loads(l) for l in open(o+'/time.jsonl')]; by = defaultdict(dict)
for r in rows: by[(r['case'], r['repeat'])][r['arm']] = r
cases = list(dict.fromkeys(r['case'] for r in rows))
print('pairs', len(by), 'all passed', all(r['passed'] for r in rows), 'backends', {r['backend'] for r in rows}, 'one digest per case', all(len({r['digest'] for r in rows if r['case'] == c}) == 1 for c in cases))
print('%-8s %5s | solver s base->trial | solver %% median [min,max] | assembly %% | whole process %% | peak MiB %% | assembly share' % ('case', 'n'))
med = {}
for c in cases:
    P = [by[(c, k)] for k in range(5)]; f = lambda g: [100*(g(p['trial'])/g(p['base'])-1) for p in P]
    w = f(lambda r: r['wall']); a = f(lambda r: r['stages']['operators']); l = f(lambda r: r['launch']); m = f(lambda r: r['peak'])
    med[c] = (st.median(w), st.median(a), st.median(l), st.median(m))
    print('%-8s %5d | %6.2f -> %6.2f | %+6.2f [%+6.2f,%+6.2f] | %+6.2f | %+6.2f | %+5.2f | %.2f' % (c, P[0]['base']['n'], st.median(p['base']['wall'] for p in P), st.median(p['trial']['wall'] for p in P),
          st.median(w), min(w), max(w), st.median(a), st.median(l), st.median(m), st.median(p['base']['stages']['operators']/p['base']['wall'] for p in P)))
allw = [100*(p['trial']['wall']/p['base']['wall']-1) for p in by.values()]
print('median over my 10 case medians: solver %+.2f%%, assembly %+.2f%%, whole process %+.2f%%, peak %+.2f%%' % tuple(st.median(v[i] for v in med.values()) for i in range(4)))
print('first three rounds only (the cloud rule), median of case medians: solver %+.2f%%' % st.median(st.median(100*(by[(c, k)]['trial']['wall']/by[(c, k)]['base']['wall']-1) for k in range(3)) for c in cases))
print('wins %d/%d ; worst pair %+.2f%% ; smallest case median %+.2f%% (%s)' % (sum(v < 0 for v in allw), len(allw), max(allw), max(v[0] for v in med.values()), max(med, key=lambda c: med[c][0])))
tb = sum(r['wall'] for r in rows if r['arm'] == 'base'); tt = sum(r['wall'] for r in rows if r['arm'] == 'trial'); lb = sum(r['launch'] for r in rows if r['arm'] == 'base'); lt = sum(r['launch'] for r in rows if r['arm'] == 'trial')
print('totals: solver %.1f -> %.1f s (%+.2f%%); whole process incl. start-up %.1f -> %.1f s (%+.2f%%)' % (tb, tt, 100*(tt/tb-1), lb, lt, 100*(lt/lb-1)))
# numerics
rel = lambda x, y: abs(x-y).max(0)/abs(y).max(0)
print('\nsame-mesh and physical controls')
aud = [json.loads(l) for l in open(o+'/audit.jsonl')]
for c in cases:
    B, T, R = (np.load(o+'/u-%s-%s.npy' % (c, a)) for a in ('base', 'trial', 'ref')); e = abs(T-R)/abs(R).max(0)
    line = '%-8s trial==base bitwise %s ; trial vs direct dense VV %.2e HH %.2e, columns over 1e-10: %d' % (c, np.array_equal(B, T), e.max(0)[0], e.max(0)[1], int((e > 1e-10).sum()))
    if c == 'ring':
        old = mfs.materials; mfs.materials = lambda *a: ([1., 3.4-.08j, 17.], [1., 1., 1.]); s = np.broadcast_to(mfs.series(0, .87), T.shape); mfs.materials = old
        line += ' ; physical (my series) VV %.2e HH %.2e' % tuple(rel(T, s))
    if c in ('skew', 'skewbig'):
        old = mfs.materials; mfs.materials = lambda *a: ([1., 3.07-.063j, 9-.2j], [1., 1., 1.]); F, info = mfs.solve('skew', 1.1, N=(300, 300), tau=(5, 5), detail=True); mfs.materials = old
        line += ' ; physical (my reference, residual %.0e) VV %.2e HH %.2e' % (max(i['residual'] for i in info), *rel(T, F))
    if c == 'circle':
        from scipy.special import jv, jvp, hankel2, h2vp
        k = 2*np.pi*3.0e9/mfs.C0; a = .06; m = np.arange(-40, 41)
        d = -4j*np.sum(-jv(m, k*a)/hankel2(m, k*a)*(-1.)**m); n_ = -4j*np.sum(-jvp(m, k*a)/h2vp(m, k*a)*(-1.)**m)
        best = min((max(abs(T[:, i]-v).max()/abs(v) for i in (0,)), max(abs(T[:, 1]-u).max()/abs(u) for i in (0,)), nm) for v, u, nm in ((d, n_, 'VV=Dirichlet'), (n_, d, 'VV=Neumann')))
        line += ' ; physical (PEC series, %s) VV %.2e HH %.2e' % (best[2], best[0], best[1])
    print(line)
