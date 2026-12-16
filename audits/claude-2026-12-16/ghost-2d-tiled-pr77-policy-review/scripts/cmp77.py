"""Compare legacy / compact / PR-head runs of the same case. usage: cmp77.py OUTDIR"""
import json, glob, os, sys, hashlib
import numpy as np
runs = {os.path.basename(f)[:-5]: json.load(open(f)) for f in sorted(glob.glob(sys.argv[1]+'/*.json'))}
def key(d):
    c = d.get('compressed') or [{}]; f = d.get('factors') or [{}]
    return dict(fields=hashlib.sha256(np.asarray(d['field_values']).tobytes()).hexdigest()[:12], rank=d.get('max_rank'), retained=d.get('retained_bytes'),
                coeff=[{k: v for k, v in x.items() if any(s in k for s in ('coefficient', 'entries', 'far_blocks', 'near_blocks', 'skeleton'))} for x in c])
groups = {}
for n in runs:
    for suffix in ('_legacy', '_compact', '_p77'):
        if n.endswith(suffix): groups.setdefault(n[:-len(suffix)], {})[suffix[1:]] = n
    for opt in ('proj', 'flux', 'wtd', 'tight'):
        if n.endswith('_p77_'+opt): groups.setdefault(n[:-len('_p77_'+opt)]+' +'+opt, {}).update(p77=n, legacy=n[:-len('_p77_'+opt)]+'_legacy_'+opt)
        if n.endswith('_sup77_'+opt): groups.setdefault(n[:-len('_sup77_'+opt)]+' +'+opt, {})['sup77'] = n
    if n.endswith('_p77_off'): groups.setdefault(n[:-8]+' flag0', {}).update(p77off=n, legacy=n[:-8]+'_legacy')
for g, m in sorted(groups.items()):
    ref = runs.get(m.get('legacy'))
    if ref is None or ref.get('error'): print(g, 'no legacy', (ref or {}).get('error')); continue
    for label, n in m.items():
        d = runs.get(n)
        if d is None: continue
        if d.get('error'): print('%-22s %-8s ERROR %s' % (g, label, d['error'][:120])); continue
        k, kr = key(d), key(ref); fd = np.max(abs(np.asarray(d['field_values'])-np.asarray(ref['field_values'])))
        print('%-22s %-8s dofs %s fields_identical %s (max abs diff %.1e) rank %s same_rank %s same_retained %s same_counts %s | eq %s over %s field %s | peak %.0f MiB t %.1f s' % (g, label, d.get('dofs'), k['fields'] == kr['fields'], fd,
              k['rank'], k['rank'] == kr['rank'], k['retained'] == kr['retained'], k['coeff'] == kr['coeff'], ('%.2e' % d['equilibrated']) if 'equilibrated' in d else '-', d.get('columns_over_1e12'),
              ['%.1e' % v for v in d.get('field', [])], d.get('peak_mib') or 0, d.get('seconds') or 0))
