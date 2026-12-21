"""Independent recomputation of the G2D-0039 scores from the raw timing lines."""
import gzip, json, sys, statistics as st
from collections import defaultdict
rows = [json.loads(l) for l in gzip.open(sys.argv[1])]
FAM = {'pec': ('notch', 'fin'), 'impedance': ('shield', 'lip'), 'sheet': ('ramp', 'strips'), 'dielectric': ('prism', 'magnet'), 'coating': ('foil', 'backed'),
       'nested': ('offset', 'insert'), 'multiple': ('gap', 'islands'), 'sheet_body': ('bridge', 'loose')}
by = defaultdict(dict)
for r in rows: by[(r['case'], r['repeat'])][r['arm']] = r
print('rows', len(rows), 'pairs', len(by), 'sizes', min(r['n'] for r in rows), max(r['n'] for r in rows), 'backends', {r['backend'] for r in rows}, 'all passed', all(r['passed'] for r in rows))
dig = defaultdict(set)
for r in rows: dig[r['case']].add(r['digest'])
print('cases with a single field digest across all runs:', sum(len(v) == 1 for v in dig.values()), 'of', len(dig))
def pct(key):
    out = defaultdict(list)
    for (c, rep), p in sorted(by.items()):
        f = (lambda r: r['wall']) if key == 'wall' else (lambda r: r['peak']) if key == 'peak' else (lambda r: r['stages'][key])
        out[c].append(100*(f(p['trial'])/f(p['base'])-1))
    return out
for key in ('wall', 'operators', 'peak'):
    pc = pct(key); cm = {c: st.median(v) for c, v in pc.items()}; fm = {f: st.median([cm[c] for c in m]) for f, m in FAM.items()}
    print(key, 'family medians', {f: round(v, 2) for f, v in fm.items()})
    print('   across families %.2f ; no airfoil %.2f ; second members %.2f ; leave-one-family-out %.2f..%.2f' % (st.median(fm.values()),
          st.median([st.median([cm[c] for c in m if c != 'foil']) for m in FAM.values()]), st.median([cm[m[1]] for m in FAM.values()]),
          min(st.median([v for g, v in fm.items() if g != f]) for f in FAM), max(st.median([v for g, v in fm.items() if g != f]) for f in FAM)))
    allp = [(v, c) for c, vs in pc.items() for v in vs]
    print('   case medians %.2f..%.2f ; wins %d/%d ; worst pair %+.2f (%s)' % (min(cm.values()), max(cm.values()), sum(v < 0 for v, _ in allp), len(allp), *max(allp)))
tot = lambda arm, f: sum(f(r) for r in rows if r['arm'] == arm)
print('totals wall %.2f -> %.2f ; assembly %.2f -> %.2f ; factorization %.2f -> %.2f' % (tot('base', lambda r: r['wall']), tot('trial', lambda r: r['wall']),
      tot('base', lambda r: r['stages']['operators']), tot('trial', lambda r: r['stages']['operators']), tot('base', lambda r: r['stages'].get('factorization', 0)), tot('trial', lambda r: r['stages'].get('factorization', 0))))
# noise: spread of the base arm alone per case
sp = [100*(max(v)-min(v))/st.median(v) for v in ([p['base']['wall'] for (c, rep), p in by.items() if c == case] for case in dig)]
print('base-arm spread within a case (max-min over median): median %.1f%% max %.1f%%' % (st.median(sp), max(sp)))
print('stage keys', sorted(rows[0]['stages']))
share = [r['stages']['operators']/r['wall'] for r in rows if r['arm'] == 'base']; print('assembly share of solver time, base arm: median %.2f min %.2f max %.2f' % (st.median(share), min(share), max(share)))
