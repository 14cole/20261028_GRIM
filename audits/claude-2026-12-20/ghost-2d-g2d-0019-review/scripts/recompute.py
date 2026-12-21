import csv, sys, statistics as st, collections
ev = sys.argv[1]; R = lambda n: list(csv.DictReader(open(f'{ev}/G2D-0019-v001-{n}.csv')))
tot = 0; fails = R('failed'); print('failed attempts', len(fails), sorted((f['t'], f['case'], f['arm'], f['rep'], f['attempt'], f['later_completed']) for f in fails))
lost = sum(float(f['elapsed_s'] or f['approx_log_s']) for f in fails); print('lost process seconds %.2f' % lost)
for t in '41':
    rows = R('timings-' + t); tot += len(rows)
    print(f'\n== {t} thread(s): {len(rows)} delivered rows; attempts>1: {sum(r["attempt"] != "1" for r in rows)}; gate all 1: {all(r["gate"] == "1" for r in rows)}; max cond {max(float(r["cond"]) for r in rows):.2f}')
    print('backends', collections.Counter((r['backend'], float(r['ghz']) >= 4 and r['case'].startswith('air')) for r in rows))
    air = [r for r in rows if r['case'].startswith('air')]; ctl = [r for r in rows if not r['case'].startswith('air') or r['case'] == 'air1']
    sw = collections.defaultdict(dict)
    for r in air: sw[(r['arm'], r['rep'])][r['case']] = r
    full = {k: v for k, v in sw.items() if len(v) == 10}
    print('complete sweeps', sorted(full), '| incomplete', {k: sorted(set('air%d' % i for i in range(1, 11)) - set(v)) for k, v in sw.items() if len(v) < 10})
    S = lambda k, col='solver_s', sub=None: sum(float(r[col]) for c, r in sw[k].items() if sub is None or c in sub)
    first = {k for k, v in full.items() if all(r['attempt'] == '1' for r in v.values())}
    for base in 'AB':
        reps = [r for r in '123' if (base, r) in full and ('C', r) in full]; fr = [r for r in reps if (base, r) in first and ('C', r) in first]
        mb = st.median(S((base, r)) for r in reps); mc = st.median(S(('C', r)) for r in reps)
        line = f'{base}->C pairs {len(reps)}: solver {mb:.3f} -> {mc:.3f} saved {100*(1-mc/mb):.2f}% ; per-pair % {[round(100*(1-S(("C",r))/S((base,r))),2) for r in reps]}'
        if fr: line += f' ; first-attempt pairs {len(fr)}: {st.median(S((base, r)) for r in fr):.3f} -> {st.median(S(("C", r)) for r in fr):.3f}'
        for col in ('assembly_s', 'factor_s', 'condition_s', 'angular_s', 'cpu_s'): line += f' | {col} {st.median(S((base, r), col) for r in reps):.2f}->{st.median(S(("C", r), col) for r in reps):.2f}'
        line += ' | peak %.2f->%.2f commit %.2f->%.2f' % tuple(st.median(max(float(x[c]) for x in sw[(a, r)].values()) for r in reps) for c in ('peak_mib', 'commit_mib') for a in (base, 'C'))
        print(line)
    nine = ['air%d' % i for i in range(1, 11) if i != 8]
    print('nine-frequency subset medians', {a: round(st.median(S((a, r), sub=nine) for r in '123'), 3) for a in 'ABC'})
    cs = collections.defaultdict(float)
    for r in ctl: cs[(r['arm'], r['rep'])] += float(r['solver_s'])
    print('controls median', {a: round(st.median(cs[(a, r)] for r in '123'), 3) for a in 'ABC'})
    by = collections.defaultdict(dict)
    for r in ctl: by[r['case']][(r['arm'], r['rep'])] = float(r['solver_s'])
    for c, v in by.items():
        d = [100*(v[('C', r)]/v[('B', r)]-1) for r in '123']
        print(f'  {c:10s} C vs B per round % {[round(x,2) for x in d]} ratio of medians {100*(st.median(v[("C",r)] for r in "123")/st.median(v[("B",r)] for r in "123")-1):+.2f}')
    fd = collections.defaultdict(set)
    for r in rows: fd[(r['case'], r['arm'])].add(r['field_sha'])
    print('one field digest per case/arm:', all(len(v) == 1 for v in fd.values()), '| B==C digest:', sum(fd[(c, 'B')] == fd[(c, 'C')] for c, a in fd if a == 'C'), 'of', sum(a == 'C' for c, a in fd), '| A==C:', sum(fd[(c, 'A')] == fd[(c, 'C')] for c, a in fd if a == 'C'))
    for g in ('8',):
        print('air8 rows', [(r['arm'], r['rep'], r['attempt'], r['solver_s'][:7], r['process_s'][:7]) for r in air if r['case'] == 'air8'])
print('\ntotal delivered', tot, 'field values', tot*722, 'attempts', tot + len(fails))
