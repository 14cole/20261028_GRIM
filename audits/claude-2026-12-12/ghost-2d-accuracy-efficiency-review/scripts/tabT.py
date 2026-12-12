"""Aggregate batchT.log: median and min-max per (case, method, branch)."""
import sys, re, json, statistics as st, collections
rows = collections.defaultdict(list)
for line in open(sys.argv[1]):
    if not line.startswith('T_'): continue
    p = line.split()
    tag = p[0]; m = re.match(r'T_(.+?)_(main|dev)_(dense|compressed)(_t4)?', tag)
    case, br, meth, t4 = m.groups()
    stages = json.loads(line.split(' stages ')[1].split(' ERR ')[0])
    d = dict(dofs=p[1], sec=float(p[3]), rss=float(p[5]), res=p[9], gate=p[12], op=float(p[14]), inv=float(p[16]), st=stages, err=line.split(' ERR ')[1].strip())
    rows[(case + (t4 or ''), meth, br)].append(d)
keys = sorted({(k[0], k[1]) for k in rows})
print('| case | unknowns | method | n | main s (min-max) | branch s (min-max) | speedup | main peak MiB | branch peak MiB | main op/inv MiB | branch op/inv MiB |')
print('|---|---|---|---|---|---|---|---|---|---|---|')
def f(v): return '%.1f (%.1f-%.1f)' % (st.median(v), min(v), max(v))
for case, meth in keys:
    a = rows.get((case, meth, 'main'), []); b = rows.get((case, meth, 'dev'), [])
    x = a or b
    sa = [r['sec'] for r in a]; sb = [r['sec'] for r in b]
    print('|', case, '|', x[0]['dofs'], '|', meth, '|', '%d/%d' % (len(a), len(b)), '|', f(sa) if a else '-', '|', f(sb) if b else '-', '|',
          '%.2fx' % (st.median(sa)/st.median(sb)) if a and b else '-', '|', '%.0f' % st.median([r['rss'] for r in a]) if a else '-', '|',
          '%.0f' % st.median([r['rss'] for r in b]) if b else '-', '|', '%.0f/%.0f' % (a[0]['op'], a[0]['inv']) if a else '-', '|', '%.0f/%.0f' % (b[0]['op'], b[0]['inv']) if b else '-', '|')
print()
print('| case | method | branch | stage medians (s) | gate | err |'); print('|---|---|---|---|---|---|')
for (case, meth, br), v in sorted(rows.items()):
    ks = sorted({k for r in v for k in r['st']})
    print('|', case, '|', meth, '|', br, '|', ', '.join('%s %.2f' % (k, st.median([r['st'].get(k, 0) for r in v])) for k in ks), '|', {r['gate'] for r in v}, '|', {r['err'] for r in v}, '|')
