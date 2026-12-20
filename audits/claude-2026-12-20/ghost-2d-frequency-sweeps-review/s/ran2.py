"""Second recovery list: callbacks, memory, boundaries (base against draft), dense audits. usage: ran2.py OUTDIR"""
import json, glob, os, sys, numpy as np
o = sys.argv[1]; J = {os.path.basename(f)[:-5]: json.load(open(f)) for f in sorted(glob.glob(o + '/*.json'))}
def F(tag, kind='result'):
    p = '%s/%s.%s.npy' % (o, tag, kind); return np.load(p) if os.path.exists(p) else None
def line(tag):
    j = J[tag]; e = j.get('exception') or {}; s = '%-28s %-6s visits %3d local %s cb %3d' % (tag, j['outcome'], len(j['visits']), j.get('local_calls'), len(j['progress']))
    if e: s += ' %s%s chain=%s msg=%r' % (e['type'], '' if not e.get('has_partial') else (' partial=none' if e['partial_none'] else ' partial=yes'), [c[0] for c in e['chain']], e['message'][:90])
    for k in ('result', 'partial'):
        if k in j:
            m = j[k]['meta']; s += ' | %s %s gate %s units %s local-retry %s' % (k, j[k]['digest'][:8], (m['quality_gate'] or {}).get('passed'), ''.join({'cpu': 'd', 'cpu_hmatrix': 'h', 'cpu_compressed': 'c'}.get(u['backend'], '?') for u in m['units']), (m.get('frequency_execution') or {}).get('retried_frequencies'))
    return s
print('--- callbacks'); [print(line(t)) for t in J if t.startswith('cb')]
print('--- combined tree (65cfab47 + diff of 8c343ea7)'); [print(line(t)) for t in J if t.endswith('-both')]
print('--- memory and whole-request validation'); [print(line(t)) for t in J if t.startswith(('mem-', 'ret-', 'wide', 'range-'))]
print('--- boundaries (identical = bit-identical fields base vs draft)')
for t in sorted(J):
    if t.startswith('bd-') and t.endswith('-p78'):
        b = t[:-3] + 'base'; print(line(t))
        if b not in J: continue
        print(line(b))
        fa, fb = F(t), F(b); print('     identical:', None if fa is None or fb is None else bool(np.array_equal(fa, fb)), ' same visits:', J[t]['visits'] == J[b]['visits'], ' same exception:', (J[t].get('exception') or {}).get('type') == (J[b].get('exception') or {}).get('type'))
print('--- dense audits (all rows; worst over all columns)')
for t in sorted(J):
    if not t.startswith('dn-'): continue
    j = J[t]; agg = {}; missing = set()
    for r in j['solves']:
        for m_ in r.get('missing', []): missing.add((m_, r['f'], r['pol']))
        for lab, c in (r.get('checks') or {}).items():
            ref, what = (lab.split(':') + [''])[:2]; a = agg.setdefault((ref, r['f'], r['pol'], what.split('_')[0]), [0, 0, 0, 0, 0])
            a[0] = max(a[0], c['physical']); a[1] = max(a[1], c['equilibrated']); a[2] = max(a[2], c['rowwise']); a[3] += c['columns']; a[4] += c['miss']
    print(t, 'n', sorted({r['n'] for r in j['solves']}), 'norm check', max(abs(r['norm_inf_product']/r['norm_inf_mine'] - 1) for r in j['solves']), 'missing', sorted(missing)[:6], len(missing))
    byref = {}
    for (ref, f, pol, mode), a in agg.items():
        b = byref.setdefault((ref, mode), [0, 0, 0, 0, 0, set()]); b[0] = max(b[0], a[0]); b[1] = max(b[1], a[1]); b[2] = max(b[2], a[2]); b[3] += a[3]; b[4] += a[4]; b[5].add((f, pol))
    for (ref, mode), b in sorted(byref.items()): print('   %-18s %-10s physical %.2e equilibrated %.2e rowwise %.2e columns %4d over-limit %d blocks %d' % (ref, mode, b[0], b[1], b[2], b[3], b[4], len(b[5])))
    # fields: every target against the dense run, per polarisation, relative to that channel's peak at that frequency
    D = F(t); g = np.array([(a[0], a[1], 0 if a[2] == 'VV' else 1) for a in j['result']['grid']])
    for ref in j['options']['refs'].split(','):
        X = F(ref); 
        if X is None or J[ref]['result']['grid'] != j['result']['grid']: print('   field', ref, 'grid differs'); continue
        w = [0, 0]
        for f in set(g[:, 0]):
            for p in (0, 1):
                k = (g[:, 0] == f) & (g[:, 2] == p); w[p] = max(w[p], np.abs(X[k] - D[k]).max()/np.abs(D[k]).max())
        print('   field %-18s VV %.2e HH %.2e' % (ref, w[0], w[1]))
