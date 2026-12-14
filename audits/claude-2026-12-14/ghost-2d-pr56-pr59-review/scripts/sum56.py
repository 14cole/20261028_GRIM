import json, glob, os, sys, numpy as np
O = sys.argv[1]; rows = []
for f in sorted(glob.glob(O + '/w56_*_main.json')):
    t = os.path.basename(f)[4:-10]; g = f.replace('_main.json', '_p56.json')
    if not os.path.exists(g): continue
    m, p = json.load(open(f)), json.load(open(g))
    if m.get('error') or p.get('error'): continue
    rows.append((t, m, p))
paired = [(t, m, p) for t, m, p in rows if (p.get('paired_density') or [None])[0]]
plain = [(t, m, p) for t, m, p in rows if not (p.get('paired_density') or [None])[0]]
fe = lambda x: max(x['field_error'].values())
print('geometries', len(rows), 'paired', len(paired), 'not paired', len(plain), 'columns audited', 144*len(rows))
print('not paired, identical audit figures:', all(m['field_error'] == p['field_error'] and m['max_codex_equilibrated'] == p['max_codex_equilibrated'] for t, m, p in plain), [t for t, m, p in plain])
for name, key in (('field', fe), ('equilibrated', lambda x: x['max_codex_equilibrated']), ('physical', lambda x: x['max_codex_physical'])):
    a = np.array([key(m) for t, m, p in paired]); b = np.array([key(p) for t, m, p in paired])
    print('%-12s main: worst %.2e median %.2e | p56: worst %.2e median %.2e | improved %d worse %d | worst main case %s, worst p56 case %s' % (name, a.max(), np.median(a), b.max(), np.median(b), (b < a).sum(), (b > a).sum(), paired[int(a.argmax())][0], paired[int(b.argmax())][0]))
for lim, key, lab in ((1e-10, fe, 'field > 1e-10'), (1e-12, lambda x: x['max_codex_physical'], 'physical > 1e-12'), (1e-12, lambda x: x['max_codex_equilibrated'], 'equilibrated > 1e-12')):
    print(lab, '| main:', [(t, '%.1e' % key(m)) for t, m, p in paired if key(m) > lim], '| p56:', [(t, '%.1e' % key(p)) for t, m, p in paired if key(p) > lim])
print('field worse on p56 by >1.5x:', [(t, '%.1e -> %.1e' % (fe(m), fe(p))) for t, m, p in paired if fe(p) > 1.5*fe(m)])
r = lambda k: np.array([p[k]/m[k] for t, m, p in paired])
for k in ('coefficients_total', 'operator_bytes', 'far_max_rank', 'inverse_bytes', 'seconds', 'peak_mib'):
    v = r(k); print('%-18s p56/main: median %.3f min %.3f max %.3f (%s)' % (k, np.median(v), v.min(), v.max(), paired[int(v.argmax())][0]))
