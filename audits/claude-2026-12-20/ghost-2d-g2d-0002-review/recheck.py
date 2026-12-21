"""Reviewer's recomputation for G2D-0002 (reads evidence only). usage: recheck.py HOSTED.json RUNS.csv PROCESSES.csv"""
import json, csv, sys, statistics as st, collections as C
d = json.load(open(sys.argv[1])); nrec = 0; changed = faster = 0; comps = 0; worst = 0.; below = 0; inc = 0
for c in d:
    runs = c['runs']; nrec += len(runs); b = [r for r in runs if r['method'] == 'baseline']; k = [r for r in runs if r['method'] == 'candidate']; assert len(b) == len(k) == 3
    tb, tk = st.median(r['seconds'] for r in b), st.median(r['seconds'] for r in k); modes = ({r['mode'] for r in b}, {r['mode'] for r in k})
    pc = [100*(y['seconds']/x['seconds'] - 1) for x in b for y in k if x['pair'] == y['pair']]; assert len(pc) == 3
    if modes[0] != modes[1]: changed += 3; faster += sum(v < 0 for v in pc)
    nf = len(c['frequencies']); assert c['columns'] == nf*361*2; comps += 3*nf*361*2; worst = max(worst, max(r['error'] for r in k)); below += sum(r['below'] for r in runs); inc += sum(r['incomplete'] for r in runs)
    P = lambda a, key: max(r[key] for r in a)
    print(c['case'], c['frequencies'], 'cap', {r['cap_gib'] for r in runs}, modes, 'wall %.2f -> %.2f (%.2f%%)' % (tb, tk, 100*(tk/tb - 1)), 'pairs', ['%.2f' % v for v in pc], 'median pair %.2f' % st.median(pc),
          'rss %.0f -> %.0f' % (P(b, 'rss_mib'), P(k, 'rss_mib')), 'private %.0f -> %.0f (%.2f%%, +%.2f MiB)' % (P(b, 'private_mib'), P(k, 'private_mib'), 100*(P(k, 'private_mib')/P(b, 'private_mib') - 1), P(k, 'private_mib') - P(b, 'private_mib')),
          'field base %.3e cand %.3e' % (P(b, 'error'), P(k, 'error')), 'db %.3g phase %.3g' % (P(k, 'db'), P(k, 'phase')), 'units', [u[0] for u in c['reference']['units']], {u[2] for r in runs for u in r['units']})
print('records', nrec, 'changed pairs', changed, 'faster', faster, 'candidate comparisons', comps, 'worst %.3e' % worst, 'below -80 dB', below, 'incomplete', inc)
r = list(csv.DictReader(open(sys.argv[2]))); print('run rows', len(r))
timed = [x for x in r if x['solver_s'] not in ('', None)]
air = [x for x in r if 'foil' in x['case'].lower() or 'air' in x['case'].lower()]
print('cases', C.Counter(x['case'] for x in r).most_common(12)); print('phases', sorted(C.Counter(x['phase'] for x in r).items()))
print('airfoil rows', len(air), 'backends', C.Counter(x['backend'] for x in air), 'processes', len({x['process'] for x in air}), 'freqs', sorted({float(x['freq']) for x in air}), 'threads', C.Counter(x['threads'] for x in air), 'dofs', min(int(x['dofs']) for x in air), max(int(x['dofs']) for x in air), 'snapshots', {x['snapshot'] for x in air})
print('backend by profile', sorted(C.Counter((x['profile'], x['backend']) for x in r).items()))
print('factorization', C.Counter(json.loads(x['actual_settings'])['factorization'] if x['actual_settings'] else 'none' for x in r), 'ram caps', C.Counter(str(json.loads(x['actual_settings'])['ram_budget_gib']) if x['actual_settings'] else 'none' for x in r), 'processes', len({x['process'] for x in r}))
if len(sys.argv) > 3:
    p = list(csv.DictReader(open(sys.argv[3]))); print('process rows', len(p), list(p[0])[:14])
