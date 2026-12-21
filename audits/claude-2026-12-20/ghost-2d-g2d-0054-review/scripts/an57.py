"""Summarize captures, all-row audits, probes, faults and timing pairs. an57.py OUTDIR"""
import sys, json, collections, os, statistics as st
import numpy as np
O = sys.argv[1]
load = lambda f: [json.loads(l) for l in open(O+'/'+f)] if os.path.exists(O+'/'+f) else []
cap = {(d['case'], d['arm']): d for d in load('capture.jsonl')}
print('ACCURACY: case n backend arm | shared blocks | field vs stock | field vs dense | physical | equilibrated | misses phys/eq/field of columns | ranks equal | passed')
for d in load('direct.jsonl'):
    c = d['case']; ref = np.load('%s/f-%s-base-direct.npy' % (O, c)); peak = np.abs(ref).max(axis=1, keepdims=True)
    base = np.load('%s/f-%s-base-capture.npy' % (O, c)); b = d['batches']; cols = sum(x['shape'][1] for x in b)
    for arm in ('base', 'joint', 'dual', 'together'):
        if (c, arm) not in cap: continue
        f = np.load('%s/f-%s-%s-capture.npy' % (O, c, arm)); k = cap[(c, arm)]; ev = k['events'] or {}
        print(c, k['n'], k['backend'], arm, '| %s | %.2e | %.2e | %.2e | %.2e | %d/%d/%d of %d |' % (
            ev.get('chunks', '-'), float((np.abs(f-base)/peak).max()), float((np.abs(f-ref)/peak).max()), max(x[arm][0] for x in b), max(x[arm][1] for x in b),
            sum(x[arm][2] for x in b), sum(x[arm][3] for x in b), int((np.abs(f-ref)/peak > 1e-10).sum()), cols), k['ranks'] == cap[(c, 'base')]['ranks'], k['passed'],
            'identical to stock' if k['digest'] == cap[(c, 'base')]['digest'] else '')
print('\nBLOCK PROBE: case arm blocks entries | largest TE and TM block difference / block peak')
for d in load('probe.jsonl'): p = d['probe']; print(d['case'], d['arm'], p['blocks'], p['entries'], '| %.1e %.1e' % (p['te'], p['tm']))
print('\nTHREADS: 4-thread runs against the 1-thread capture')
for d in load('threads.jsonl'):
    print(d['case'], d['arm'], 'threads', d['threads'], 'digest equal to 1-thread capture:', d.get('digest') == cap[(d['case'], d['arm'])]['digest'], 'error', d['error'], 'events', (d['events'] or {}).get('chunks'), 'live caches', d['live_caches'])
print('\nFAULTS: case arm fault fired | error | live caches | digest equals stock/dual capture')
for d in load('fault.jsonl'):
    print(d['case'], d['arm'], d['fault'], d['fired'], '|', d['error'], '|', d['live_caches'], '|', d.get('digest') == cap[(d['case'], 'base')]['digest'], d.get('digest') == cap[(d['case'], 'dual')]['digest'], d.get('passed'), (d['events'] or {}))
g = collections.defaultdict(dict)
for d in load('time.jsonl'): g[(d['case'], d['rep'])][d['arm']] = d
print('\nTIMING: case n arm pairs | wall% each | median wall% assembly% | peak RSS MiB stock -> arm (change) | stock s -> arm s')
by = collections.defaultdict(list)
for (c, r), p in sorted(g.items()):
    for a in p:
        if a != 'base' and 'base' in p: by[(c, a)].append((p['base'], p[a]))
for (c, a), ps in by.items():
    asm = lambda d: next(d['stages'][k] for k in ('hmatrix_assembly', 'compressed_assembly', 'operators') if k in d['stages'])
    w = [100*(y['wall']/x['wall']-1) for x, y in ps]
    print(c, ps[0][0]['n'], a, len(ps), '|', ' '.join('%.1f' % v for v in w), '| %.2f %.2f | %.0f -> %.0f (%+.1f%%) | %.2f -> %.2f' % (
        st.median(w), st.median(100*(asm(y)/asm(x)-1) for x, y in ps), st.median(x['peak'] for x, y in ps), st.median(y['peak'] for x, y in ps),
        st.median(100*(y['peak']/x['peak']-1) for x, y in ps), st.median(x['wall'] for x, y in ps), st.median(y['wall'] for x, y in ps)),
        'coeff', [sum(v for v in (y['coefficients'] or []) if v)/max(1, sum(v for v in (x['coefficients'] or []) if v)) for x, y in ps][:1])
print('\nTIGHT ALLOWANCE')
for d in load('tight.jsonl'): print(d['case'], d['arm'], 'allowance GiB', d['cap'], d.get('backend'), 'peak RSS MiB %.0f' % d['peak'], 'wall %.1f' % d['wall'], d['events'], d['error'], d.get('passed'))
