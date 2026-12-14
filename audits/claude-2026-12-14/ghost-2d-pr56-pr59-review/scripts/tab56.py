import json, glob, sys, os
O = sys.argv[1]; tags = sorted({os.path.basename(f)[4:].rsplit('_', 1)[0] for f in glob.glob(O + '/w56_*_*.json')})
print('%-14s %6s | %-41s | %-41s | %s' % ('case', 'dofs', 'main: equil   phys    VV      HH', 'p56:  equil   phys    VV      HH', 'paired rank m/p   coef p/m  bytes p/m  sec m/p'))
for t in tags:
    d = {}
    for T in ('main', 'p56'):
        f = '%s/w56_%s_%s.json' % (O, t, T)
        if os.path.exists(f): d[T] = json.load(open(f))
    if len(d) < 2: continue
    def row(x):
        if x.get('error'): return 'ERR ' + x['error'][:36]
        fe = x.get('field_error') or {}
        return '%8.1e %8.1e %8.1e %8.1e' % (x.get('max_codex_equilibrated') or 0, x.get('max_codex_physical') or 0, fe.get('VV', 0), fe.get('HH', 0))
    m, p = d['main'], d['p56']
    try: extra = '%s %3d/%3d  %5.3f  %5.3f  %5.1f/%5.1f' % (str((p.get('paired_density') or [None])[0])[:1], m['far_max_rank'], p['far_max_rank'], p['coefficients_total']/m['coefficients_total'], p['operator_bytes']/m['operator_bytes'], m['seconds'], p['seconds'])
    except Exception as e: extra = ''
    print('%-14s %6s | %-41s | %-41s | %s' % (t, m.get('dofs'), row(m), row(p), extra))
