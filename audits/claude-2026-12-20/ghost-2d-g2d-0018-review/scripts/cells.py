"""Reviewer's table for audited cells: field error against the reviewer's dense run, misses, worst angle, magnitude/phase, residual audit, cost.  usage: cells.py AUDIT_DIR RAW_DIR"""
import sys, json, glob, os, numpy as np
ad, raw = sys.argv[1:3]; d = np.load(os.path.join(ad, 'dense.npy')); pk = np.abs(d).max(axis=0); meta = json.load(open(os.path.join(ad, 'dense.json')))
print('case', meta['case'], 'dofs', meta['dofs'], 'cond est', round(meta['cond']), 'gate', meta['gate'], 'min level dB VV %.1f HH %.1f' % tuple(20*np.log10(np.abs(d).min(axis=0)/pk)))
for p in sorted(glob.glob(os.path.join(raw, '*.json'))):
    t = os.path.basename(p)[:-5]; r = json.load(open(p)); x = np.load(p[:-5] + '.npy'); e = np.abs(x - d)/pk; a = meta['audit'].get(t); st = r['stages']
    db = np.abs(20*np.log10(np.abs(x)/np.abs(d))).max(); ph = np.abs(np.degrees(np.angle(x/d))).max()
    print('%-8s VV %.2e HH %.2e miss %d/%d at %d/%d dB %.1e deg %.1e | req %.3fM rank %d irank %d MiB %.0f rss %.0f cpu %.0fs wall %.0fs asm %.0f fac %.0f | phys %.1e eq %.1e over %d' % (t, *e.max(axis=0), *(e > 1e-10).sum(axis=0), *e.argmax(axis=0), db, ph,
          r['requests']/2e6, max(o.get('max_rank', 0) for o in r['operators']), r['irank'], sum(o.get('storage_bytes', o.get('retained_bytes', 0)) for o in r['operators'])/2**20, r['rss'], r['cpu'], r['seconds'],
          sum(v for k, v in st.items() if 'assembl' in k), sum(v for k, v in st.items() if 'factor' in k), max(b[0] for b in a) if a else float('nan'), max(b[1] for b in a) if a else float('nan'), sum(b[2] for b in a) if a else -1))
