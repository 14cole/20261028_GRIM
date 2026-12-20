"""Compare kit cell fields with the reviewer's dense reference from unmodified main and list the dense residual audit.  usage: cmp.py OUTDIR DENSE_PREFIX"""
import numpy as np, glob, os, json, sys
out, ref = sys.argv[1:3]
d = np.stack([np.load('%s_%s.npy' % (ref, c)) for c in ('VV', 'HH')], axis=1); pk = np.abs(d).max(axis=0); lu = {}
for p in glob.glob(os.path.join(out, 'raw', '*-lu*.json')):
    r = json.load(open(p)); own = np.load(p[:-5] + '.npy'); print('kit dense vs my dense: %.2e' % (np.abs(own - d)/pk).max(), 'cond', r['cond'], 'gate', r['gate'])
    for z, blocks in r['checks'].items():
        ph = np.concatenate([np.array(b[0]) for b in blocks]); eq = np.concatenate([np.array(b[1]) for b in blocks]); lu[z] = (ph.max(), eq.max(), int(((ph > 1e-12) | (eq > 1e-12)).sum()), max(a['op_e'] for a in r['analysis'][z][2:]))
for p in sorted(q for q in glob.glob(os.path.join(out, 'raw', '*-[a-z][0-9]*.npy')) if '-lu' not in q):
    t = os.path.basename(p)[:-4]; x = np.load(p); e = np.abs(x - d)/pk; r = json.load(open(p[:-4] + '.json')); a = lu.get(t, (float('nan'),)*4)
    print(t, 'VV %.2e HH %.2e' % tuple(e.max(axis=0)), 'miss %d/%d' % tuple((e > 1e-10).sum(axis=0)), 'at', int(e[:, 1].argmax()), 'rank', max(o.get('max_rank', 0) for o in r['operators']), 'req %.2fM' % (r['requests']/2e6),
          'MiB %.0f' % (sum(o.get('storage_bytes', o.get('retained_bytes', 0)) for o in r['operators'])/2**20), 'rss %.0f' % r['rss'], '%.0fs' % r['seconds'], 'gate', r['gate'], 'direct', r.get('direct_blocks'), 'phys %.1e eq %.1e miss %s HHop %.1e' % a)
for f in glob.glob(os.path.join(out, '*.failed')): print('FAILED', os.path.basename(f))
