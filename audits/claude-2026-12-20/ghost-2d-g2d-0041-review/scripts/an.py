import sys, json, statistics as st, numpy as np, os
from collections import defaultdict
o = sys.argv[1]; sys.path.insert(0, sys.argv[2]); import mfs
rows = [json.loads(l) for l in open(o+'/time.jsonl')]; by = defaultdict(lambda: defaultdict(dict))
for r in rows: by[r['case']][r['rep']][r['tree']] = r
asm = lambda r: r['stages'].get('hmatrix_assembly', r['stages'].get('operators'))
print('all passed', all(r['passed'] for r in rows), '; one digest per case', all(len({r['digest'] for r in rows if r['case'] == c}) == 1 for c in by), '; same backend within every pair', all(len({r['backend'] for r in p.values()}) == 1 for reps in by.values() for p in reps.values()))
print('%-8s %6s %-11s | solver s base->trial | solver %% [min,max] | whole process %% | assembly %% | factor %% | peak MiB base (%%) | asm share | wins' % ('case', 'n', 'route'))
tb = tt = 0
for c, reps in by.items():
    P = [reps[k] for k in sorted(reps) if len(reps[k]) == 2]; pc = lambda g: [100*(g(p['trial'])/g(p['base'])-1) for p in P]
    s = pc(lambda r: r['wall']); l = pc(lambda r: r['launch']); a = pc(asm); f = pc(lambda r: r['stages'].get('factorization', 1)); k = pc(lambda r: r['peak'])
    tb += sum(p['base']['wall'] for p in P); tt += sum(p['trial']['wall'] for p in P)
    print('%-8s %6d %-11s | %6.1f -> %6.1f | %+6.2f [%+6.2f,%+6.2f] | %+6.2f | %+6.2f | %+6.2f | %5.0f (%+.2f) | %.2f | %d/%d' % (c, P[0]['base']['n'], P[0]['base']['backend'], st.median(p['base']['wall'] for p in P), st.median(p['trial']['wall'] for p in P),
          st.median(s), min(s), max(s), st.median(l), st.median(a), st.median(f), st.median(p['base']['peak'] for p in P), st.median(k), st.median(asm(p['base'])/p['base']['wall'] for p in P), sum(v < 0 for v in s), len(s)))
print('total solver seconds %.1f -> %.1f (%+.2f%%)' % (tb, tt, 100*(tt/tb-1)))
if os.path.exists(o+'/audit.jsonl'):
    print('\naudit against direct dense on the identical mesh')
    for l in open(o+'/audit.jsonl'):
        d = json.loads(l)
        if d['mode'] == 'direct':
            c = d['case']; R = np.load(o+'/big/f-%s-base-direct.npy' % c); B = np.load(o+'/big/f-%s-base-capture.npy' % c); T = np.load(o+'/big/f-%s-trial-capture.npy' % c); e = abs(T-R)/abs(R).max(0)
            bt = d['batches']; pm = max(b['trial'][0] for b in bt); em = max(b['trial'][1] for b in bt); ov = sum(b['trial'][2]+b['trial'][3] for b in bt); same = all(b['trial'] == b['base'] for b in bt)
            line = '%-8s n=%d cond %.0f | trial==base fields bitwise %s, backward errors equal %s | physical %.2e equilibrated %.2e columns over %d | field VV %.2e HH %.2e over 1e-10: %d' % (c, d['n'], d['cond'], np.array_equal(B, T), same, pm, em, ov, e.max(0)[0], e.max(0)[1], int((e > 1e-10).sum()))
            if c.startswith('skew'):
                old = mfs.materials; mfs.materials = lambda *a: ([1., 3.07-.063j, 9-.2j], [1., 1., 1.]); F, info = mfs.solve('skew', d['ghz'], N=(400, 500), tau=(5, 5), detail=True); mfs.materials = old
                line += ' | physical vs my reference (residual %.0e): VV %.2e HH %.2e' % (max(i['residual'] for i in info), *(abs(T-F).max(0)/abs(F).max(0)))
            print(line)
        else: print('   %s %s capture: %s n=%d gate %s calls %s ranks %s' % (d['case'], d['tree'], d['backend'], d['n'], d['passed'], d['calls'], d['ranks']))
