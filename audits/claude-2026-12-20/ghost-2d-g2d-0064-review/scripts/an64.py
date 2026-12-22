"""Summarize the G2D-0064 audit. an64.py OUTDIR"""
import sys, json, os, collections, statistics as st
import numpy as np
O = sys.argv[1]
load = lambda f: [json.loads(l) for l in open(O+'/'+f) if l.startswith('{')] if os.path.exists(O+'/'+f) else []
def audits(capfile, dirfile, title):
    cap = {(d['case'], d['arm'], d['rep']): d for d in load(capfile)}
    print('\n'+title); print('case n cond | arm.rep: backend | field vs dense, over 1e-10 | physical, equilibrated (all rows) | row misses p,e | max rank | retained MiB | corrected columns | weights max, rows raised, rows at cap | fills | error')
    tot = collections.defaultdict(lambda: [0, 0, 0, 0, 0., 0., 0.])
    for d in load(dirfile):
        c = d['case']; ref = np.load('%s/f-%s-stock.0-direct.npy' % (O, c)); peak = np.abs(ref).max(axis=0); b = d['batches']
        for (cc, a, r), x in sorted(cap.items(), key=lambda kv: (kv[0][2], kv[0][1])):
            if cc != c: continue
            key = '%s.%d' % (a, r)
            if x.get('error'): print(c, key, 'ERROR', x['error'][:120]); continue
            f = np.load('%s/f-%s-%s-capture.npy' % (O, c, key)); e = np.abs(f-ref)/peak; cols = [y[key] for y in b if key in y]
            ncol = sum(y['shape'][1] for y in b if key in y)
            if ncol != 722: print(c, key, 'AUDIT COLUMNS', ncol); continue
            t = x['trace']; w = t['weights']
            p, q, mp, mq = max(y[0] for y in cols), max(y[1] for y in cols), sum(y[2] for y in cols), sum(y[3] for y in cols); fm = int((e > 1e-10).sum())
            print(c, x['n'], '%.1e' % x['cond'], '|', key, x['backend'], '| %.2e %d | %.2e %.2e | %d %d |' % (e.max(), fm, p, q, mp, mq), x['ranks'], [round(v/2**20, 1) if v else None for v in x['retained']],
                  [ev.get('transmission_corrected_columns') for ev in x['events']], [[round(v[1], 1), v[2], v[3]] for v in w], t['fills'], t['fired'][:1])
            T = tot[a]; T[0] += 1; T[1] += mp; T[2] += mq; T[3] += fm; T[4] = max(T[4], p); T[5] = max(T[5], q); T[6] = max(T[6], e.max())
    print('TOTALS arm: solves, physical misses, equilibrated misses, field misses, worst physical, equilibrated, field')
    for a, T in sorted(tot.items()): print(' ', a, T[0], T[1], T[2], T[3], '%.2e %.2e %.2e' % tuple(T[4:]))
    return cap
cap = audits('capture.jsonl', 'direct.jsonl', 'AUDITS (forced compression, reference stock dense LU on the same mesh, every row, 722 columns)')
print('\nBUILD IDENTITIES (field digests, rep 0)')
for c in sorted({k[0] for k in cap}):
    g = {a: cap[(c, a, 0)].get('digest', 'none')[:10] for a in ('stock', 'old', 'new', 'acc', 'ram', 'chk') if (c, a, 0) in cap}
    print(c, g, 'ram==old', g.get('ram') == g.get('old'), 'acc==new', g.get('acc') == g.get('new') if 'acc' in g else None, 'chk==new', g.get('chk') == g.get('new') if 'chk' in g else None, 'new==old', g.get('new') == g.get('old'))
audits('capture2.jsonl', 'direct2.jsonl', 'PERTURBED-SOLUTION CORRECTION (every solution multiplied by 1 + 1e-6 noise before the correction step)')
audits('capture3.jsonl', 'direct3.jsonl', 'FOLLOW-UPS: memory-pressure fallback (newM) and four threads (new4)')
audits('capture4.jsonl', 'direct4.jsonl', 'PROJECTION CHECK REQUESTED (newP)')
audits('big.jsonl', 'big-direct.jsonl', 'LARGE HIGH-CONTRAST')
audits('bigcap.jsonl', 'bigcap-direct.jsonl', 'LARGE HIGH-CONTRAST, WEIGHT CAP RAISED OR REMOVED')
audits('cap.jsonl', 'cap-direct.jsonl', 'WEIGHT CAP SENSITIVITY')
print('\nINJECTIONS')
for d in load('inject.jsonl'):
    print(d['arm'], 'auto=%s' % d['auto'], d['inject'], '| error:', d['error'], '| cause:', d['cause'], '| second:', d['second'], '| backend', d.get('backend'), 'passed', d.get('passed'), 'digest', (d.get('digest') or '')[:10], 'fills', d['trace']['fills'], 'refine', d['trace']['refine'], d['trace']['fired'][:2], d['warnings'][:2], [ev.get('transmission_corrected_columns') for ev in d.get('events') or []])
print('\nTHREADS')
for d in load('threads.jsonl'): print(d['case'], d['threads'], d.get('digest', '')[:10], d.get('passed'))
rows = load('time.jsonl'); g = collections.defaultdict(dict)
for d in rows: g[(d['case'], d['rep'])][d['arm']] = d
by = collections.defaultdict(list)
for k, p in sorted(g.items()): by[k[0]].append(p)
print('\nTIMING (one quiet lane) case n | new vs old wall% each | cpu% | peak RSS% | retained% | new vs stock wall% | old s, new s | peaks MiB old new stock')
for c, ps in by.items():
    if any(d.get('error') for p in ps for d in p.values()): print(c, 'refused:', ps[0]['new']['error'][:90]); continue
    pc = lambda x, y, fn: [100*(fn(p[y])/fn(p[x])-1) for p in ps if x in p and y in p]
    ret = lambda d: sum(v or 0 for v in d['retained'])
    print(c, ps[0]['new']['n'], '|', ' '.join('%+.1f' % v for v in pc('old', 'new', lambda d: d['wall'])), '| %+.1f | %+.2f | %+.2f |' % (st.median(pc('old', 'new', lambda d: d['cpu'])), st.median(pc('old', 'new', lambda d: d['peak'])), st.median(pc('old', 'new', ret))),
          ' '.join('%+.1f' % v for v in pc('stock', 'new', lambda d: d['wall'])), '| %.1f %.1f |' % (st.median(p['old']['wall'] for p in ps), st.median(p['new']['wall'] for p in ps)),
          [round(st.median(p[a]['peak'] for p in ps if a in p)) for a in ('old', 'new', 'stock') if any(a in p for p in ps)], 'digests', [len({p[a]['digest'] for p in ps if a in p}) for a in ('old', 'new')])
