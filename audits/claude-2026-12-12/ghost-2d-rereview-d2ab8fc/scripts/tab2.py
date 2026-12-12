import sys, re, json, statistics as st, collections
rows = collections.defaultdict(list)
for f in sys.argv[1:]:
    for line in open(f):
        if not line.startswith('T_'): continue
        p = line.split(); m = re.match(r'T_(.+?)_(main|c0|old|new)_(dense|compressed)(_t4)?', p[0]); case, br, meth, t4 = m.groups()
        s = json.loads(line.split(' stages ')[1].split(' ERR ')[0])
        rows[(case + (t4 or ''), p[1], meth)].append((br, float(p[3]), float(p[5]), s.get('operators', 0), s.get('hmatrix_assembly', 0), s.get('factorization', 0)))
print('| case | unknowns | method | revision | runs | total s median (min-max) | peak MiB | kernel s | build s | factor s |'); print('|---|---|---|---|---|---|---|---|---|---|')
for (case, n, meth), v in sorted(rows.items(), key=lambda kv: (int(kv[0][1]), kv[0])):
    for br in ('main', 'c0', 'old', 'new'):
        w = [x for x in v if x[0] == br]
        if not w: continue
        t = [x[1] for x in w]
        print('|', case, '|', n, '|', meth, '|', {'main': 'main 6a1e8a5', 'c0': '0c06a4a', 'old': '1431a4d', 'new': 'head d2ab8fc'}[br], '|', len(w), '|', '%.0f (%.0f-%.0f)' % (st.median(t), min(t), max(t)), '|',
              '%.0f' % st.median([x[2] for x in w]), '|', '%.0f' % st.median([x[3] for x in w]), '|', '%.0f' % st.median([x[4] for x in w]), '|', '%.0f' % st.median([x[5] for x in w]), '|')
