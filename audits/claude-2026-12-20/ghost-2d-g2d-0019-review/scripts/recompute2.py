import csv, sys, collections, statistics as st
ev = sys.argv[1]; R = lambda n: list(csv.DictReader(open(f'{ev}/G2D-0019-v001-{n}.csv')))
print('== inclusive sweep cost (attempt-cost)')
for r in R('attempt-cost'): print(' ', r['t'], r['rep'], r['arm'], 'attempts', r['attempts'], 'completed', r['completed'], 'all_wall %.3f wasted %.3f complete %s' % (float(r['all_wall']), float(r['wasted_wall']), r['complete']))
ac = {(r['t'], r['rep'], r['arm']): r for r in R('attempt-cost')}
for t in '41':
    for b in 'AB':
        print(f'  t={t} inclusive C minus {b} by rotation:', [(rep, round(float(ac[(t, rep, "C")]["all_wall"]) - float(ac[(t, rep, b)]["all_wall"]), 2), ac[(t, rep, b)]['complete'], ac[(t, rep, 'C')]['complete']) for rep in '123'])
print('== recoveries'); rc = R('recoveries'); c = collections.Counter((r['action'], r['pol']) for r in rc); print(' ', dict(c))
wb = [r for r in rc if r['action'] == 'whole_batch_retry']; print('  whole-batch retries', len(wb), 'flagged columns', sum(int(r['failed_count']) for r in wb), 'by tag', sorted((r['tag'], r['rejected'], r['ranks']) for r in wb)[:40])
print('== residual tables')
for t in '41':
    a = R('all-rows-' + t); 
    for kind in sorted({r['kind'] for r in a}):
        s = [r for r in a if r['kind'] == kind]; f = [float(r['field']) for r in s if r['field']]
        print(f'  t={t} kind={kind}: rows {len(s)} columns {sum(int(r["count"]) for r in s)} phys max {max(float(r["physical"]) for r in s):.5e} equil max {max(float(r["equilibrated"]) for r in s):.5e} field max {max(f) if f else float("nan"):.5e} over {sum(int(r["physical_over"] or 0)+int(r["equilibrated_over"] or 0) for r in s)} miss {sum(int(r["miss"] or 0) for r in s)}')
    top = sorted(a, key=lambda r: -float(r['physical']))[:3]; print('   nearest physical:', [(r['tag'], r['pol'], r['physical'], r['physical_at']) for r in top])
    top = sorted([r for r in a if r['field']], key=lambda r: -float(r['field']))[:3]; print('   largest field:', [(r['tag'], r['pol'], r['field'], r['at']) for r in top])
    print('   tags with high-frequency product-only checks:', sorted({r['tag'] for r in a if r['kind'] != 'lu'}))
print('== direct references'); lu = R('lu'); print('  ', sorted({r['tag'] for r in lu}), 'storage', collections.Counter(r['storage'] for r in lu))
print('== family sensitivity (4 threads, solver)')
for r in R('family-sensitivity'):
    if r['metric'] == 'solver_s': print('  ', r['t'], r['base'], 'exclude', r['exclude'], 'change %.2f' % float(r['change']), 'family wins', r['family_wins'], 'worst', r['worst'], '%.2f' % float(r['worst_pct']))
