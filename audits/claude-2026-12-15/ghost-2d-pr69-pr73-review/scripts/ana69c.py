"""PR #69 controls: P1 variants against same-polygon higher-order references computed in three formulations.
usage: ana69c.py DIR OUT.json [REFDEG]"""
import glob, json, os, sys, numpy as np
d, out = sys.argv[1:3]; refdeg = sys.argv[3] if len(sys.argv) > 3 else '3'; D = {}
for f in sorted(glob.glob(d+'/*.json')):
    r = json.load(open(f)); tag, v = os.path.basename(f)[:-5].split('__'); case, p = tag.rsplit('_p', 1)
    D[case, p, v] = (r, None if r['error'] else np.load(f[:-5]+'.npz')['fields'])
rows = {}
rel = lambda a, b: float(np.max(abs(a-b))/np.max(abs(b)))
print('%-18s %-5s | %-26s | %-37s | %-35s | flags' % ('case', 'used', 'refs: std-flip   core-flip', 'P1 error: std core flipcore flipboth', 'P1 max cond: std core flipboth'))
for case in sorted({k[0] for k in D}):
    g = lambda p, v: D.get((case, p, v), (None, None))
    ref = g(refdeg, 'flip_both')[1]
    if ref is None: print(case, 'no reference', (g(refdeg, 'flip_both')[0] or {}).get('error', '')[:60]); continue
    row = dict(ref_std_vs_flip=None if g(refdeg, 'standard')[1] is None else rel(g(refdeg, 'standard')[1], ref), ref_core_vs_flip=None if g(refdeg, 'core')[1] is None else rel(g(refdeg, 'core')[1], ref), err={}, cond={}, gate={}, used=None, flags=[])
    for v in ('standard', 'core', 'flip_core', 'flip_both', 'absorbing'):
        r, f = g('1', v)
        if f is None: continue
        row['err'][v] = rel(f, ref); row['cond'][v] = max(x['condition'] for x in r['gate'].values()); row['gate'][v] = r['gate_passed']
        if v == 'core': row['used'] = r['used']
    r1 = {v: g('1', v)[0] for v in ('standard', 'core', 'flip_core')}
    if all(r1.values()) and not any(r['error'] for r in r1.values()):
        if row['used'] and r1['core']['sha'] != r1['flip_core']['sha']: row['flags'].append('core != patched core-face flip')
        if not row['used'] and r1['core']['sha'] != r1['standard']['sha']: row['flags'].append('unused core != standard')
        if row['err']['core'] > 1.5*row['err']['standard']: row['flags'].append('core worse than standard x%.1f' % (row['err']['core']/row['err']['standard']))
    rows[case] = row; f = lambda x: '   --   ' if x is None else '%8.1e' % x
    print('%-18s %-5s | %s %s | %s %s %s %s | %s %s %s | %s' % (case, row['used'], f(row['ref_std_vs_flip']), f(row['ref_core_vs_flip']), *(f(row['err'].get(v)) for v in ('standard', 'core', 'flip_core', 'flip_both')),
          *(f(row['cond'].get(v)) for v in ('standard', 'core', 'flip_both')), '; '.join(row['flags'])))
json.dump(rows, open(out, 'w'), indent=1)
