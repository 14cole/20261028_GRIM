"""Summary of the recovery runs: time, what was replayed, what survived, and whether fields equal the clean sweep."""
import json, glob, os, sys, numpy as np
a, z = sys.argv[1:3]
def amp(t):
    p = f'{z}/{t}.npz'
    if not os.path.exists(p): return None
    d = np.load(p, allow_pickle=True); return d[[k for k in d.files if d[k].ndim == 3][0]] if any(d[k].ndim == 3 for k in d.files) else None
for path in ('fresh', 'direct'):
    ref = amp(f'rec_{path}_clean')
    for f in sorted(glob.glob(f'{a}/rec_{path}_*.json')):
        t = os.path.basename(f)[:-5]; d = json.load(open(f)); x = amp(t); diff = None
        if x is not None and ref is not None and x.shape == ref.shape:
            diff = [float(np.max(abs(x[i]-ref[i]))/np.max(abs(ref[i]))) for i in range(len(ref))]
        be = [v.get('backend') for v in (d.get('per_frequency') or {}).values()] or [m.get('backend') for m in d.get('merged') or []]
        print(t, 'sec=%.1f' % d['seconds'], 'err=%s' % (str(d['error'])[:90] if d['error'] else None), 'calls=', [(c[0] if len(c[0]) > 1 else c[0][0], round(c[1], 1)) for c in d.get('solver_calls') or []], 'inj=', d.get('injected'), 'completed=', d.get('completed_frequencies'), 'backends=', sorted(set(map(str, be))), 'diff_vs_clean=', None if diff is None else ['%.1e' % v for v in diff], 'peak=%.0f' % d['peak_mib'])
