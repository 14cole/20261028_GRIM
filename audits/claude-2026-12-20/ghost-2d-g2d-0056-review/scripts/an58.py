"""Summarize the G2D-0056 review runs. an58.py OUTDIR"""
import sys, json, collections, os, statistics as st
import numpy as np
O = sys.argv[1]
load = lambda f: [json.loads(l) for l in open(O+'/'+f)] if os.path.exists(O+'/'+f) else []
cap = {(d['case'], d['arm']): d for d in load('capture.jsonl')}
print('ACCURACY (all rows, same-mesh dense LU): case n arm | field vs dense | physical | equilibrated | misses phys/eq/field of columns | same fields as arm without light | same weights as stock')
for d in load('direct.jsonl'):
    c = d['case']; ref = np.load('%s/f-%s-base-direct.npy' % (O, c)); peak = np.abs(ref).max(axis=1, keepdims=True); b = d['batches']; cols = sum(x['shape'][1] for x in b)
    for (cc, arm), k in cap.items():
        if cc != c: continue
        f = np.load('%s/f-%s-%s-capture.npy' % (O, c, arm)); twin = cap.get((c, arm.replace('+light', '') if arm != 'light' else 'base'))
        print(c, k['n'], arm, '| %.2e | %.2e | %.2e | %d/%d/%d of %d |' % (float((np.abs(f-ref)/peak).max()), max(x[arm][0] for x in b), max(x[arm][1] for x in b),
              sum(x[arm][2] for x in b), sum(x[arm][3] for x in b), int((np.abs(f-ref)/peak > 1e-10).sum()), cols),
              (k['digest'] == twin['digest']) if 'light' in arm and twin else '-', '|', (k['weights'] == cap[(c, 'base')]['weights']) if k['weights'] else '-')
print('\nINACTIVE PATHS: case backend arm | fields equal stock | weights equal stock | events')
rows = load('inactive.jsonl'); base = {d['case']: d for d in rows if d['arm'] == 'base'}
for d in rows:
    if d['arm'] != 'base': print(d['case'], d['backend'], d['arm'], '|', d['digest'] == base[d['case']]['digest'], '|', d['weights'] == base[d['case']]['weights'], '|', {k: v for k, v in d['events'].items() if v})
print('\nCANCELLATION: arm, cancelled in check n | first attempt | second attempt in the same process | fields equal clean capture | live caches')
for i, d in enumerate(load('cancel.jsonl')):
    print(d['arm'], i//2+1, '|', d['error'], '|', d['second'], '|', d.get('digest') == cap[(d['case'], d['arm'])]['digest'], '|', d['live_caches'])
print('\nTHREADS (4): case arm | fields equal 1-thread capture')
for d in load('threads.jsonl'): print(d['case'], d['arm'], '|', d.get('digest') == cap[(d['case'], d['arm'])]['digest'], d['error'])
print('\nLARGE MATCHED SETS: case n arm runs | wall s each | median wall | peak RSS MiB each | median peak | vs stock wall, peak | digests stable')
g = collections.defaultdict(list)
for d in load('time.jsonl'): g[(d['case'], d['arm'])].append(d)
for (c, a), v in sorted(g.items()):
    b = g[(c, 'base')]; w = st.median(x['wall'] for x in v); p = st.median(x['peak'] for x in v)
    print(c, v[0]['n'], a, len(v), '|', ' '.join('%.1f' % x['wall'] for x in v), '| %.1f |' % w, ' '.join('%.0f' % x['peak'] for x in v), '| %.0f | %+.1f%% %+.1f%% |' % (
        p, 100*(w/st.median(x['wall'] for x in b)-1), 100*(p/st.median(x['peak'] for x in b)-1)), len({x['digest'] for x in v}) == 1)
print('\nLIGHT AGAINST ITS TWIN, same rotated set: case twin | peak change MiB each | wall change % each | fields identical')
for c in sorted({k[0] for k in g}):
    for twin in ('base', 'dual', 'together'):
        a = 'light' if twin == 'base' else twin+'+light'; x = {d['rep']: d for d in g[(c, twin)]}; y = {d['rep']: d for d in g[(c, a)]}
        r = sorted(set(x) & set(y))
        if r: print(c, twin, '|', ' '.join('%+.0f' % (y[i]['peak']-x[i]['peak']) for i in r), '|', ' '.join('%+.1f' % (100*(y[i]['wall']/x[i]['wall']-1)) for i in r), '|', all(y[i]['digest'] == x[i]['digest'] for i in r))
