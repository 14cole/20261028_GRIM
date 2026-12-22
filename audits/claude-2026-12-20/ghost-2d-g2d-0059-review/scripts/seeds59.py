"""Fit-seed variation on the two adverse two-body cases. seeds59.py OUTDIR"""
import sys, json, numpy as np
O = sys.argv[1]; rows = [json.loads(l) for l in open(O+'/seed.jsonl') if l.startswith('{')]
aud = {d['case']: d for d in (json.loads(l) for l in open(O+'/seed-direct.jsonl') if l.startswith('{'))}
print('case fit-seed-offset arm | max field error vs dense | over 1e-10 (angle, channel) | change vs stock same seed | physical equilibrated misses | max rank | digest')
for c in ('pebbles', 'gap2'):
    if c not in aud: continue
    ref = np.load('%s/f-%s-base.0-direct.npy' % (O, c)); peak = np.abs(ref).max(axis=0)
    for r in sorted({d['rep'] for d in rows if d['case'] == c}):
        fb = np.load('%s/f-%s-base.%d-capture.npy' % (O, c, r))
        for a in ('base', 'radial', 'stream', 'joint'):
            d = [x for x in rows if (x['case'], x['rep'], x['arm']) == (c, r, a)][0]; key = '%s.%d' % (a, r)
            f = np.load('%s/f-%s-%s-capture.npy' % (O, c, key)); e = np.abs(f-ref)/peak; cols = [x[key] for x in aud[c]['batches'] if key in x]
            print(c, r, a, '| %.5e |' % e.max(), [(int(i), 'HH' if j else 'VV') for i, j in np.argwhere(e > 1e-10)], '| %.2e | %.2e %.2e (%d,%d) |' % (
                (np.abs(f-fb)/peak).max(), max(x[0] for x in cols), max(x[1] for x in cols), sum(x[2] for x in cols), sum(x[3] for x in cols)), d['ranks'], d['digest'][:10])
