"""Re-review tables.  usage: rtab.py OUTDIR [prefixes...]"""
import json, glob, os, sys
import numpy as np
O = sys.argv[1]; pre = sys.argv[2:] or ['E_', 'FT_', 'H1_', 'M_', 'L_', 'AR_', 'AD_', 'AS_', 'pc_', 'D_', 'c54_n5']
def fd(a, b):
    try: A = np.load(a)['fields']; B = np.load(b)['fields']; return '%.1e' % float(np.max(abs(A-B))/np.max(abs(B)))
    except Exception: return 'n/a'
def e(v): return '-' if v is None else '%.1e' % v
refs = {'L_': 'L_ref_sep', 'AR_': 'AR_ref_sep', 'AS_': 'AS_cbase_dense'}
for pf in pre:
    for p in sorted(glob.glob(O + '/' + pf + '*.json')):
        d = json.load(open(p)); b = os.path.basename(p)[:-5]; fe = d.get('field_error') or {}
        line = '%-26s n=%-5s be=%-14s ops=%-22s pair=%-18s' % (b, d.get('dofs'), d.get('backend'), d.get('operators'), d.get('sheet_pair'))
        if d.get('checks'): line += ' equil=%s phys=%s field=%s' % ([e(c.get('codex_equilibrated')) for c in d['checks']], e(d.get('max_codex_physical')), {k: e(v) for k, v in fe.items()})
        if d.get('sheet_before'): line += ' before=%s checked=%s corr=%s' % ([e(v) for v in d['sheet_before']], [e(v) for v in d.get('sheet_checked') or []], d.get('sheet_corrected_columns'))
        if pf in refs and os.path.exists(p[:-5] + '.npz') and 'sweep' not in b: line += ' vs_ref=' + fd(p[:-5] + '.npz', O + '/' + refs[pf] + '.npz')
        if d.get('peak_mib'): line += ' peak=%.0f' % d['peak_mib']
        if d.get('forecast_peak_mib'): line += ' fcst=%.0f' % d['forecast_peak_mib']
        if d.get('spooled_bytes'): line += ' spool=%.0f near=%.0f far=%.0f MiB' % (d['spooled_bytes']/2**20, d.get('streamed_near_bytes', 0)/2**20, d.get('streamed_far_bytes', 0)/2**20)
        if d.get('spoolfault'): line += ' fault=' + json.dumps(d['spoolfault'])
        if d.get('paircheck'): line += ' paircheck=' + json.dumps({k: (float('%.2g' % v) if isinstance(v, float) else v) for k, v in d['paircheck'].items()})
        if any(d.get('fallback') or []): line += ' fallback=' + str([f and f[:50] for f in d['fallback']])
        if d.get('error'): line += ' ERROR=' + d['error'][:200]
        print(line)
        for w in sorted(set(d.get('warnings') or [])):
            if 'meminfo' not in w: print('      W:', w[:190])
for tag in ('thr4', 'b16', 'sweep'):
    print(tag, 'memory-vs-separate', fd(O + '/L_%s_memory.npz' % tag, O + '/L_%s_separate.npz' % tag), 'disk-vs-memory', fd(O + '/L_%s_disk.npz' % tag, O + '/L_%s_memory.npz' % tag))
