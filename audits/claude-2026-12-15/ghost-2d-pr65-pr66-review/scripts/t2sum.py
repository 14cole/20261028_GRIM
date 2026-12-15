"""Summary of the alternating fresh-process runs (bq.py): main against a candidate tree. usage: t2sum.py DIR OUT.json [candidate=p66]"""
import glob, json, os, sys, statistics as st
d, out = sys.argv[1:3]; cand = sys.argv[3] if len(sys.argv) > 3 else 'p66'
runs = {}
for f in sorted(glob.glob(d+'/*.json')):
    tag, rest = os.path.basename(f)[:-5].split('__'); tree, i = rest.rsplit('_', 1); runs.setdefault(tag, {}).setdefault(tree, []).append(json.load(open(f)))
rows = []
print('%-16s %6s %2s | %-23s %-23s %7s | %-17s %-17s %6s | fields ranks bytes | acct checks main->cand, accounted peak MiB' % ('case', 'dofs', 'n', 'peak MiB main', 'peak MiB '+cand, 'change', 'seconds main', 'seconds '+cand, 'change'))
for tag, t in runs.items():
    a, b = t.get('main', []), t.get(cand, [])
    if not a or not b: continue
    if any(r.get('error') for r in a+b): print(tag, 'ERROR', [r.get('error') for r in a+b]); rows.append(dict(case=tag, error=[r.get('error') for r in a+b])); continue
    pa, pb = [r['peak_mib'] for r in a], [r['peak_mib'] for r in b]; sa, sb = [r['seconds'] for r in a], [r['seconds'] for r in b]; ca, cb = [r['cpu_seconds'] for r in a], [r['cpu_seconds'] for r in b]
    same = len({r['field_sha'] for r in a+b}) == 1; ranks = all(r['inverse_rank'] == a[0]['inverse_rank'] for r in a+b); nb = all(r['inverse_bytes'] == a[0]['inverse_bytes'] and r['operator_bytes'] == a[0]['operator_bytes'] for r in a+b)
    def acct(r, key): return [((c or {}).get(key)) for c in (r.get('construction') or [])]
    row = dict(case=tag, dofs=a[0]['dofs'], n=len(a), peak_main=pa, peak_cand=pb, peak_change_pct=100*(st.mean(pb)/st.mean(pa)-1), seconds_main=sa, seconds_cand=sb, seconds_change_pct=100*(st.mean(sb)/st.mean(sa)-1),
               cpu_change_pct=100*(st.mean(cb)/st.mean(ca)-1), fields_identical=same, ranks_identical=ranks, bytes_identical=nb, inverse_rank=a[0]['inverse_rank'], inverse_bytes=a[0]['inverse_bytes'], operator_bytes=a[0]['operator_bytes'],
               range_blocks=a[0]['range_blocks'], checks=[acct(a[0], 'checks'), acct(b[0], 'checks')], accounted_peak_mib=[[x and x/2**20 for x in acct(r, 'peak_accounted_build_bytes')] for r in (a[0], b[0])],
               largest_increment_mib=[[x and x/2**20 for x in acct(r, 'largest_increment_bytes')] for r in (a[0], b[0])], separated=min(pa) > max(pb) or min(pb) > max(pa), residual=a[0].get('residual'))
    rows.append(row)
    f = lambda v: '/'.join('%.1f' % x for x in v)
    print('%-16s %6d %2d | %-23s %-23s %+6.1f%% | %-17s %-17s %+5.1f%% | %s %s %s | %s %s' % (tag, row['dofs'], row['n'], f(pa), f(pb), row['peak_change_pct'], f(sa), f(sb), row['seconds_change_pct'], same, ranks, nb, row['checks'],
          [[x and round(x, 1) for x in y] for y in row['accounted_peak_mib']]))
json.dump(rows, open(out, 'w'), indent=1)
