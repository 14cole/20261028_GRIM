"""Summarize captures, all-row audits, controls and timing quartets. an59.py OUTDIR"""
import sys, json, os, collections, statistics as st
import numpy as np
O = sys.argv[1]; ARMS = ('base', 'radial', 'stream', 'joint')
load = lambda f: [json.loads(l) for l in open(O+'/'+f) if l.startswith('{')] if os.path.exists(O+'/'+f) else []
cap = {(d['case'], d['arm'], d['rep']): d for d in load('capture.jsonl')}
print('AUDITS (forced compression; reference = stock dense LU, direct angles, same mesh; all rows, all 722 columns)')
print('case n cond | regular pairs accepted/range/unsupported | endpoint eligible/unchanged | per arm.rep: field-vs-dense  over1e-10  physical  equilibrated  misses(p,e) | field change vs stock same seed | ranks equal')
for d in load('direct.jsonl'):
    c = d['case']; ref = np.load('%s/f-%s-base.0-direct.npy' % (O, c)); peak = np.abs(ref).max(axis=0); b = d['batches']
    reps = sorted({k[2] for k in cap if k[0] == c})
    for r in reps:
        base = cap[(c, 'base', r)]; out = []
        fb = np.load('%s/f-%s-base.%d-capture.npy' % (O, c, r))
        for a in ARMS:
            key = '%s.%d' % (a, r); f = np.load('%s/f-%s-%s-capture.npy' % (O, c, key)); e = np.abs(f-ref)/peak
            cols = [x[key] for x in b if key in x]
            assert sum(x['shape'][1] for x in b if key in x) == 722, (c, key)
            out.append('%s %.2e %d %.2e %.2e (%d,%d) d=%.1e' % (key, e.max(), int((e > 1e-10).sum()), max(x[0] for x in cols), max(x[1] for x in cols), sum(x[2] for x in cols), sum(x[3] for x in cols), (np.abs(f-fb)/peak).max()))
        j = cap[(c, 'joint', r)]; s = cap[(c, 'stream', r)]
        print(c, base['n'], '%.1e' % base['cond'], '|', s['regular'], '|', j['radial'], '|', ' ; '.join(out), '| ranks', [cap[(c, a, r)]['ranks'] == base['ranks'] for a in ARMS[1:]])
print('\nCONTROLS')
for d in load('control.jsonl'):
    print(d['case'], d['arm'], 'threads', d['threads'], 'nolib', d['nolib'], d['backend'], 'passed', d['passed'], d['regular'], d['digest'][:12], '%.1fs' % d['wall'])
for f in ('time-forced.jsonl', 'time-auto.jsonl', 'time-large.jsonl', 'time-fallback.jsonl', 'quiet-forced.jsonl', 'quiet-auto.jsonl'):
    rows = load(f)
    if not rows: continue
    g = collections.defaultdict(dict)
    for d in rows: g[(d['case'], d['rep'])][d['arm']] = d
    by = collections.defaultdict(list)
    for (c, r), p in sorted(g.items()):
        if len(p) == 4: by[c].append(p)
    print('\nTIMING', f, '(percent change in wall, each quartet; then medians)')
    print('case n backend quartets | base->radial | base->stream | radial->joint | base->joint | assembly% base->joint, radial->joint | peak% base->joint | base s | digests stable per arm')
    med = collections.defaultdict(list)
    for c, ps in by.items():
        key = 'hmatrix_assembly' if ps[0]['base']['backend'] == 'cpu_hmatrix' else 'operators'
        pc = lambda x, y, fn=lambda d: d['wall']: [100*(fn(p[y])/fn(p[x])-1) for p in ps]
        pairs = [('base', 'radial'), ('base', 'stream'), ('radial', 'joint'), ('base', 'joint')]
        txt = []
        for x, y in pairs:
            w = pc(x, y); med[(x, y)].append(st.median(w)); txt.append('%.1f [%s]' % (st.median(w), ' '.join('%.1f' % v for v in w)))
        asm = lambda d: d['stages'][key]
        print(c, ps[0]['base']['n'], ps[0]['base']['backend'], len(ps), '|', ' | '.join(txt), '| %.1f %.1f | %.2f | %.1f |' % (
            st.median(pc('base', 'joint', asm)), st.median(pc('radial', 'joint', asm)), st.median(pc('base', 'joint', lambda d: d['peak'])), st.median(p['base']['wall'] for p in ps)),
            [len({p[a]['digest'] for p in ps}) for a in ARMS], 'all passed', all(p[a]['passed'] for p in ps for a in ARMS),
            'range fallbacks', ps[0]['joint']['regular'],
            'cpu-seconds%% base->stream %.1f radial->joint %.1f base->joint %.1f' % tuple(st.median(pc(x, y, lambda d: d['cpu'])) for x, y in (('base', 'stream'), ('radial', 'joint'), ('base', 'joint'))) if 'cpu' in ps[0]['base'] else '')
        if 'cpu' in ps[0]['base']:
            for x, y in (('base', 'stream'), ('radial', 'joint'), ('base', 'joint')): med[('cpu', x, y)].append(st.median(pc(x, y, lambda d: d['cpu'])))
            med[('saved cpu s radial->joint',)].append(st.median(p['radial']['cpu']-p['joint']['cpu'] for p in ps)); med[('saved cpu s base->stream',)].append(st.median(p['base']['cpu']-p['stream']['cpu'] for p in ps))
    print('median over cases:', {'->'.join(k): round(st.median(v), 2) for k, v in med.items()}, 'faster quartets radial->joint: %d/%d' % (
        sum(p['joint']['wall'] < p['radial']['wall'] for ps in by.values() for p in ps), sum(len(ps) for ps in by.values())),
        'base->stream: %d/%d' % (sum(p['stream']['wall'] < p['base']['wall'] for ps in by.values() for p in ps), sum(len(ps) for ps in by.values())))
