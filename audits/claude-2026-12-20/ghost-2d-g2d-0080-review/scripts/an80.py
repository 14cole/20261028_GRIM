"""Tabulate G2D-0080 runs. an80.py OUTDIR RUNS.jsonl DIRECT.jsonl
One line per FMM run: what was injected, whether anything objected, and the measured truth against stock dense on every row."""
import sys, json, os
import numpy as np
O, runs, direct = sys.argv[1:]
rows = [json.loads(l) for l in open(O+'/'+runs) if l.startswith('{')]
dd = {}
for l in open(O+'/'+direct):
    if l.startswith('{'): d = json.loads(l); dd[d['case']] = d
print('case arm | fault stage mag row seed | outcome | field VV HH vs dense (peak-normalized) | screen 1e-6, former 1e-10 | all-row physical, equilibrated, columns over 1e-12 of total | reported sampled, FMM-row | passes gmres | wall')
tally = {}
for d in rows:
    c, a = d['case'], d['arm']; ref = dd.get(c); fired = d['trace']['fired']; f0 = fired[0] if fired else {}
    head = '%s %s | %s %s %g %s %d |' % (c, a, d['inject'] or 'none', d['stage'] if d['inject'] else '-', d['mag'], d['where'] if d['inject'] in ('near', 'nearsmall', 'farrow', 'farcol') else '-', d['seed'])
    if f0.get('skipped'): print(head, 'NOT APPLIED:', f0['skipped']); continue
    if d['error']:
        print(head, 'STOPPED', d['error'][:110].replace('\n', ' '), '| second:', d.get('second')); tally.setdefault(d['inject'] or 'none', []).append('stopped'); continue
    fn = '%s/f-%s-%s.npy' % (O, c, a)
    if ref is None or ref.get('error') or not os.path.exists('%s/f-%s-dense.npy' % (O, c)): print(head, 'delivered, backend', d['backend'], 'gate', d['passed'], '| NO DENSE REFERENCE'); continue
    R = np.load('%s/f-%s-dense.npy' % (O, c)); F = np.load(fn)
    if F.shape != R.shape: F = F[:1]
    fin = np.isfinite(F).all(); e = np.abs(F-R).max(axis=1)/np.abs(R).max(axis=1) if fin else np.full((1, 2), np.inf)
    aud = [b.get(a) for b in ref['batches']]; ok = all(isinstance(v, list) for v in aud)
    p = max(v[0] for v in aud) if ok else float('nan'); q = max(v[1] for v in aud) if ok else float('nan')
    miss = sum(max(v[2], v[3]) for v in aud) if ok else -1; total = sum(b['shape'][1] for b in ref['batches'])
    ev = d['events']; worst = float(e.max())
    verdict = 'clean' if worst <= 1e-10 else 'within screen' if worst <= 1e-6 else 'SILENT WRONG' if d['passed'] else 'gate failed'
    print(head, 'delivered gate=%s %s | %.2e %.2e | %s | %.2e %.2e %d/%d | %.1e %.1e | %s %s | %.1fs' % (
        d['passed'], verdict, e[0, 0], e[0, 1], verdict, p, q, miss, total, max(v['max_sampled_backward_error'] for v in ev), max(v['max_backward_error'] for v in ev),
        [v['passes'] for v in ev], [v['gmres_columns'] for v in ev], d['wall']), d['warnings'][:1], d.get('second') or '')
    tally.setdefault(d['inject'] or 'none', []).append(verdict)
print('\nTALLY by fault:')
for k, v in tally.items(): print(' ', k, {x: v.count(x) for x in sorted(set(v))})
