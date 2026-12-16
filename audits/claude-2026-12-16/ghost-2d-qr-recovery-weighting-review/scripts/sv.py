"""Variant table. usage: sv.py DIR [resample]"""
import json, glob, os, sys
import numpy as np
rows = {}
for f in sorted(glob.glob(sys.argv[1]+'/*.json')):
    n = os.path.basename(f)[:-5]; case, v = n.rsplit('_', 1); rows.setdefault(case, {})[v] = json.load(open(f))
if len(sys.argv) < 3:
    for case, d in rows.items():
        for v in 'SWRMCU':
            j = d.get(v)
            if j is None: continue
            if j.get('error'): print('%-14s %s ERROR %s' % (case, v, j['error'][:120])); continue
            cm = j.get('compressed') or [{}]; ex = [c.get('sampled_relative_row_exceedances') for c in cm]
            wl = j.get('variant_weights') or []
            print('%-14s %s n %5d cond %.1e gate %s | eq %.2e ph %.2e over %3d/%d | op %.1e ret %.1e | field %.1e %.1e | corr %s | rank %s MiB %s | exceed %s relrow %s | wmax %s | t %.0f peak %.0f' % (case, v, j['dofs'], max(j['condition']) if isinstance(j['condition'], list) else (j['condition'] or 0), 'Y' if j['gate'] else 'n',
                j['equilibrated'], j['physical'], j['columns_over_1e12'], j['columns'], max(c.get('equilibrated_of_operator_term', 0) for c in j['checks']), max(c.get('equilibrated_of_retained_system_residual', 0) for c in j['checks']),
                j['field'][0], j['field'][1], [f_.get('retained_corrected_columns') for f_ in j['factors']], j.get('max_rank'), ['%.0f' % (b/2**20) if b else b for b in j.get('retained_bytes') or []], ex,
                ['%.0e' % c.get('max_sampled_relative_row_error', 0) for c in cm], ['%.0f' % max(w[1] for w in wl)] if wl else '-', j['seconds'], j['peak_mib']))
else:
    for case, d in rows.items():
        for v in 'SWRMCU':
            j = d.get(v)
            if j is None or j.get('error'): continue
            for bi, c in enumerate(j['checks']):
                r = c.get('resample')
                if not r: continue
                line = '%-14s %s b%d miss %3d/%d peak %.2e opmetric %.2e' % (case, v, bi, r['misses'], c['columns'], r['peak'], r['operator_metric_peak'])
                for nm in ('tree', 'uniform'):
                    q = r[nm]; line += ' | %s est/true %.2f %.2f %.2f' % (nm, *q['peak_estimate_over_truth'])
                    for t in ('1e-12', '8e-13', '5e-13'):
                        z = q[t]; line += ' [%s trig %d/%d missed %.1f extra %.1f]' % (t, sum(z['would_trigger']), len(z['would_trigger']), np.mean(z['missed']), np.mean(z['extra']))
                print(line)
