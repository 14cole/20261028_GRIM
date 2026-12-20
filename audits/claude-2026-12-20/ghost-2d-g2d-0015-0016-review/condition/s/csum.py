"""Summarise cond.py output: per width, fixed-stream underestimates, worst ratio, missed crossings (fixed stream and over all streams), and a retrospective recheck policy.  usage: csum.py file.jsonl..."""
import sys, json
rows = []
for p in sys.argv[1:]:
    for l in open(p):
        r = json.loads(l)
        for i, s in enumerate(r['systems']): rows.append((r['case'], i, s))
print('systems', len(rows), 'cases', len({r[0] for r in rows}), 'max inverse defect %.1e' % max(s['inverse_defect'] for _, _, s in rows), 'product estimate equals my width-2 stream 0 within', '%.1e' % max(abs(s['product']/s['est']['2'][0] - 1) for _, _, s in rows))
print('true crossings (exact > 1e6):', sum(s['exact'] > 1e6 for _, _, s in rows))
for t in ('2', '4', '8', '16'):
    f = [(s['est'][t][0]/s['exact'], c, i) for c, i, s in rows]; under = [x for x in f if x[0] < 1 - 1e-8]
    miss0 = [(c, i) for c, i, s in rows if s['exact'] > 1e6 and s['est'][t][0] <= 1e6]
    allm = [(c, i, sum(v <= 1e6 for v in s['est'][t]), len(s['est'][t])) for c, i, s in rows if s['exact'] > 1e6 and any(v <= 1e6 for v in s['est'][t])]
    anyu = sum(any(v < s['exact']*(1 - 1e-8) for v in s['est'][t]) for _, _, s in rows); worst = min((min(s['est'][t])/s['exact'], c, i) for c, i, s in rows)
    over = sum(any(v > s['exact']*(1 + 1e-8) for v in s['est'][t]) for _, _, s in rows)
    print('width %2s: fixed stream low on %d/%d systems (worst %.4f %s); any stream low on %d systems (worst %.4f %s sys %d); fixed-stream missed crossings %s; crossings missed on some stream %s; overestimates %d; LU cpu sum %.2fs'
          % (t, len(under), len(rows), min(f)[0], min(f)[1], anyu, *worst, miss0, allm, over, sum(s['lu_cpu'][t] for _, _, s in rows)))
for lo in (900000, 960000, 800000):
    called = [(c, i) for c, i, s in rows if lo <= s['product'] <= 1e6]; missed = [(c, i) for c, i, s in rows if s['exact'] > 1e6 and max(s['product'], s['est']['8'][0] if lo <= s['product'] <= 1e6 else 0) <= 1e6]
    print('recheck with width 8 when product estimate in [%d, 1e6]: second probe on %d systems, crossings still missed %s' % (lo, len(called), missed))
print('systems with product estimate below 900,000 and exact above 1e6:', [(c, i) for c, i, s in rows if s['product'] < 9e5 and s['exact'] > 1e6])
print('lowest fixed-stream ratios, width 2:', sorted((round(s['est']['2'][0]/s['exact'], 4), c, i, int(s['exact'])) for c, i, s in rows)[:8])
