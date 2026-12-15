"""Summarize the all-row audits. usage: audsum.py AUD_DIR > table.md"""
import json, glob, os, sys
d = sys.argv[1]; cases = sorted({os.path.basename(p).split('__')[0] for p in glob.glob(d + '/*__main.json')})
V = ('main', 'p63', 'comb_off', 'comb_both'); f = lambda x: '' if x is None else '%.2e' % x
print('| case | unknowns | equilibrated all-row error main / #63 / combined off / combined both | above 1e-12 | physical (main) | field error vs dense VV, HH (main) | fields #63 == main | combined off == main | audit numbers #63 == main | combined both field error VV, HH | notes |'); print('|' + '---|'*11)
rows = []
for c in cases:
    j = {}
    for v in V:
        try: j[v] = json.load(open('%s/%s__%s.json' % (d, c, v)))
        except Exception: j[v] = None
    g = lambda v, k: (j[v] or {}).get(k)
    eq = [g(v, 'equilibrated') for v in V]; fe = lambda v: g(v, 'field_error') or {}
    same = lambda v: None if not g(v, 'field_sha') or not g('main', 'field_sha') else g(v, 'field_sha') == g('main', 'field_sha')
    samechk = None if not g('p63', 'checks') or not g('main', 'checks') else g('p63', 'checks') == g('main', 'checks')
    notes = '; '.join('%s: %s' % (v, (g(v, 'error') or '')[:70]) for v in V if g(v, 'error')) + ''.join(' %s missing' % v for v in V if j[v] is None)
    fb = [x for x in (g('main', 'fallback') or []) if x]
    if fb: notes += ' fallback on main: ' + str(fb)[:80]
    ops = g('main', 'operators')
    r = dict(case=c, dofs=g('main', 'dofs'), eq=eq, above=bool(eq[0] and eq[0] > 1e-12), physical=g('main', 'physical'), fe=fe('main'), p63_same=same('p63'), comb_same=same('comb_off'), checks_same=samechk,
             both=fe('comb_both'), operators=ops, notes=notes)
    rows.append(r)
    print('| %s | %s | %s | %s | %s | %s, %s | %s | %s | %s | %s, %s | %s |' % (c, r['dofs'], ' / '.join(f(x) for x in eq), 'YES' if r['above'] else '', f(r['physical']), f(r['fe'].get('VV')), f(r['fe'].get('HH')),
          r['p63_same'], r['comb_same'], samechk, f(r['both'].get('VV')), f(r['both'].get('HH')), notes))
json.dump(rows, open(d + '/summary_rows.json', 'w'), indent=0)
ok = [r for r in rows if r['eq'][0] is not None]
print('\ncases %d; with result on main %d; fields #63 == main bitwise %d/%d; combined off == main %d/%d; every all-row number #63 == main %d/%d' % (len(rows), len(ok), sum(r['p63_same'] is True for r in rows), sum(r['p63_same'] is not None for r in rows),
      sum(r['comb_same'] is True for r in rows), sum(r['comb_same'] is not None for r in rows), sum(r['checks_same'] is True for r in rows), sum(r['checks_same'] is not None for r in rows)))
print('equilibrated error above 1e-12 on main:', [(r['case'], f(r['eq'][0]), 'p63 ' + f(r['eq'][1])) for r in ok if r['above']])
print('equilibrated error above 1e-12 on #63 only:', [(r['case']) for r in ok if not r['above'] and r['eq'][1] and r['eq'][1] > 1e-12])
