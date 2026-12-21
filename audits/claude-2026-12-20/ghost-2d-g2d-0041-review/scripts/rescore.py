"""Independent recomputation of the G2D-0041 timing tables from the raw main*.gz lines."""
import gzip, json, sys, glob, statistics as st
from collections import defaultdict
ev = sys.argv[1]; rows = []
for f in sorted(glob.glob(ev+'/main*.gz')):
    for l in gzip.open(f): rows.append(json.loads(l))
print('rows', len(rows), 'keys', sorted(k for k in rows[0] if k not in ('factors', 'stages', 'batches', 'angle'))[:30])
by = defaultdict(lambda: defaultdict(dict))
for r in rows:
    if 'error' in r: print('error row', r); continue
    by[r['case']][r.get('rep', r.get('repeat'))][r['arm']] = r
def asm(r): return r['stages'].get('hmatrix_assembly', r['stages'].get('operators'))
print('%-10s %6s %-12s %8s %8s %8s %8s %8s %5s digests' % ('case', 'n', 'backend', 'solver%', 'cold%', 'asm%', 'factor%', 'peak%', 'wins'))
med = {}
for c, reps in by.items():
    P = [p for p in reps.values() if len(p) == 2]; 
    if not P: continue
    pc = lambda g: [100*(g(p['trial'])/g(p['base'])-1) for p in P]
    s = pc(lambda r: r['seconds']); cold = pc(lambda r: r.get('cold', r.get('elapsed', r['seconds']))); a = pc(asm); fz = pc(lambda r: r['stages'].get('factorization', 1)); pk = pc(lambda r: r['peak'])
    med[c] = st.median(s)
    print('%-10s %6d %-12s %+8.2f %+8.2f %+8.2f %+8.2f %+8.2f %d/%d  %d  worst %+.2f  base %.2f trial %.2f' % (c, P[0]['base']['n'], '/'.join(sorted({r['backend'] for p in P for r in p.values()})), st.median(s), st.median(cold), st.median(a), st.median(fz), st.median(pk),
          sum(v < 0 for v in s), len(s), len({r['fields'] for p in P for r in p.values()}), max(s), st.median(p['base']['seconds'] for p in P), st.median(p['trial']['seconds'] for p in P)))
big = [med[c] for c in ('shield15', 'magnet10', 'notch10') if c in med]; small = [med[c] for c in ('notch', 'lip', 'ramp', 'prism', 'backed', 'insert', 'islands', 'loose') if c in med]
print('three large compressed: median %.2f ; eight memory-limited: median %.2f ; leave-one-out %.2f..%.2f' % (st.median(big), st.median(small), min(st.median(small[:i]+small[i+1:]) for i in range(8)), max(st.median(small[:i]+small[i+1:]) for i in range(8))))
