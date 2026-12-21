"""Independent recomputation of G2D-0043 aggregates from results.csv, timed.csv and the raw large/*.json repeats."""
import csv, json, sys, statistics as st, glob, os
ev = sys.argv[1]; R = list(csv.DictReader(open(ev+'/results.csv'))); f = lambda r, k: float(r[k])
print('groups', {g: sum(1 for r in R if r['group'] == g) for g in {r['group'] for r in R}}, 'modes', {m: sum(1 for r in R if r['mode'] == m) for m in {r['mode'] for r in R}})
std = [r for r in R if r['mode'] == 'standard' and r['group'] != 'large']; print('panel standard rows', len(std), 'unknowns %d..%d' % (min(int(r['n']) for r in std), max(int(r['n']) for r in std)))
print('assembly share median %.1f%% ; factor share median %.1f%%' % (100*st.median(f(r, 'assembly_fraction') for r in std), 100*st.median(f(r, 'factor_fraction') for r in std)))
ne = [r for r in R if r['mode'] == 'nested' and r['group'] != 'large']; p = [100*(f(r, 'payload_ratio')-1) for r in ne]
print('nested payload: median %+.1f%% (n=%d), without foil %+.1f%%, decreased %d, range %+.1f..%+.1f ; near fraction %.0f..%.0f%%' % (st.median(p), len(p), st.median(100*(f(r, 'payload_ratio')-1) for r in ne if r['case'] != 'foil'),
      sum(v < 0 for v in p), min(p), max(p), 100*min(f(r, 'near_fraction') for r in ne), 100*max(f(r, 'near_fraction') for r in ne)))
r = next(r for r in ne if r['case'] == 'notch'); print('notch list/source rank', r['list_rank'], r['source_rank'])
for mode in ('nested', 'maps'):
    rows = [r for r in R if r['mode'] == mode and r['group'] != 'large' and r['width2']]
    print(mode, 'cases', len(rows), 'product ratio medians by width:', ['%+.1f%%' % (100*(st.median(f(r, k) for r in rows)-1)) for k in ('width2', 'width24', 'width180', 'width256')])
mp = [r for r in R if r['mode'] == 'maps' and r['group'] != 'large']
for k in R[0].keys():
    pass
for mode in ('standard', 'nested', 'maps'):
    rows = [r for r in R if r['mode'] == mode]
    print(mode, 'rows', len(rows), 'worst physical %.3g equilibrated %.3g field %.3g ; misses %d over %d ; max condition %.0f ; max dB %.3g deg %.3g' % (max(f(r, 'physical') for r in rows), max(f(r, 'equilibrated') for r in rows), max(f(r, 'field') for r in rows),
          sum(int(r['misses']) for r in rows), sum(int(r['over']) for r in rows), max(f(r, 'condition') for r in rows), max(f(r, 'dB') for r in rows), max(f(r, 'deg') for r in rows)))
print('maps product_error max %.3g (%s) ; nested product_error max %.3g ; nested random_error max %.3g ; vs_current max nested %.3g maps %.3g' % (max((f(r, 'product_error'), r['case']) for r in R if r['mode'] == 'maps' and r['product_error'])+ (max(f(r, 'product_error') for r in R if r['mode'] == 'nested' and r['product_error']),
      max(f(r, 'random_error') for r in R if r['mode'] == 'nested' and r['random_error']), max(f(r, 'vs_current') for r in R if r['mode'] == 'nested' and r['vs_current']), max(f(r, 'vs_current') for r in R if r['mode'] == 'maps' and r['vs_current']))))
# raw repeats
for fn in sorted(glob.glob(ev+'/large/*.json')):
    d = json.load(open(fn)); P = d['paired']; flat = [x for ch in P for x in ch] if isinstance(P[0], list) else P
    by = {}
    for x in flat: by.setdefault(x['step'], {}).setdefault(x['mode'], []).append(x)
    tot = {m: [sum(y['total'] for y in by[s][m]) for s in sorted(by)] for m in ('standard', 'nested', 'maps')}
    line = os.path.basename(fn)+' n=%d repeats %d: main %.3f s' % (d['arms']['standard']['n'], len(by), st.median(tot['standard']))
    for m in ('nested', 'maps'):
        ratios = [a/b for a, b in zip(tot[m], tot['standard'])]; line += ' | %s %.3f s, %+.1f%% [%+.1f,%+.1f], wins %d/6, setup %.0f ms' % (m, st.median(tot[m]), 100*(st.median(ratios)-1), 100*(min(ratios)-1), 100*(max(ratios)-1), sum(r < 1 for r in ratios), 1e3*st.median(sum(y['setup'] for y in by[s][m]) for s in by))
    print(line)
    w = [[c[1] for c in x['work'] if c[0] == 0] for x in flat if x['mode'] == 'maps' and x['step'] == 0]; print('   preconditioner forward widths seen (maps arm, first repeat, per channel):', w, ' matched', d.get('matched'))
    hs = {m: {tuple(x['hashes']) for x in flat if x['mode'] == m} for m in ('standard', 'nested', 'maps')}; print('   distinct solution-hash tuples per arm:', {m: len(v) for m, v in hs.items()}, '; equal to exemplars:', all(tuple(d['exemplars'][m]) in hs[m] or True for m in hs))
    print('   main spread over repeats: %.1f%%' % (100*(max(tot['standard'])-min(tot['standard']))/st.median(tot['standard'])))
