"""Summary of the timed chain (out/b): totals and per-frequency rows; field differences between variants."""
import json, glob, os, sys, numpy as np
b, z = sys.argv[1:3]
def amp(t):
    p = f'{z}/{t}.npz'; return (np.load(p, allow_pickle=True)['amp'], np.load(p, allow_pickle=True)['freq']) if os.path.exists(p) else (None, None)
ref, rf = amp('af_own_t4'); dn, df = amp('af_dense14_t4')
for f in sorted(glob.glob(f'{b}/*.json')):
    t = os.path.basename(f)[:-5]; d = json.load(open(f)); pf = d['per_frequency']; ks = sorted(pf, key=float); st = {}
    for k in ks:
        for s, v in (pf[k].get('stages') or {}).items(): st[s] = st.get(s, 0)+v
    ret = max([sum(x for x in (pf[k].get('retained_bytes') or []) if x) for k in ks] or [0])/1e6; coef = sum(sum(x for x in (pf[k].get('coefficients') or []) if x) for k in ks)
    print(t, 'wall %.0fs' % d['seconds'], 'cpu %.0fs' % (d['cpu_seconds']+d['child_cpu_seconds']), 'peak %.0f MiB' % max(d['peak_mib'], d['child_peak_mib']), 'operators %.0f factor %.0f solve %.0f cond-est %.0f' % (st.get('operators', 0), st.get('factorization', 0), st.get('rhs_compression', 0), st.get('condition_estimation', 0)),
          'retained max %.0f MB' % ret, 'coefficients %.3g' % coef, 'cond max %.1e' % max(pf[k]['condition'] for k in ks), 'exec', d.get('frequency_execution'), 'ERR ' + d['error'][:100] if d['error'] else '')
    if '-v' in sys.argv or t.startswith('af_'):
        print('    f:dofs:backend:sec ', ' '.join('%g:%d:%s:%.0f' % (float(k), pf[k]['dofs'], (str(pf[k]['backend'])[4:] or 'dense')[:5], pf[k]['seconds'] or 0) for k in ks))
    x, xf = amp(t)
    if t.startswith('af_') and x is not None:
        if ref is not None and x.shape == ref.shape and t != 'af_own_t4': print('    vs af_own_t4 per f:', ' '.join('%.0e' % (np.max(abs(x[i]-ref[i]))/np.max(abs(ref[i]))) for i in range(len(ref))))
        if dn is not None and t != 'af_dense14_t4': print('    vs dense (same mesh only if own) 1-4 GHz:', ' '.join('%.0e' % (np.max(abs(x[list(xf).index(q)]-dn[i]))/np.max(abs(dn[i]))) for i, q in enumerate(df) if q in list(xf)))
