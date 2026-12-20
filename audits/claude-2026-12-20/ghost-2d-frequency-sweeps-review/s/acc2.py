"""Compact agreement table: one line per run, worst frequency. usage: acc2.py OUTDIR [OUTDIR ...]"""
import json, glob, os, sys, numpy as np
print('%-9s %-14s %-10s %-22s | n max  cond max | VV err   HH err  | dB      deg     | weakest 5%% | min/peak | RSS MiB | backends' % ('case', 'run', 'dispatch', 'threads'))
for o in sys.argv[1:]:
    J = {os.path.basename(f)[:-5]: json.load(open(f)) for f in sorted(glob.glob(o + '/*.json'))}
    for ref in sorted(t for t in J if t.endswith('.ref') and J[t]['outcome'] == 'result'):
        c = ref[:-4]; E = np.load('%s/%s.npy' % (o, ref)); peak = np.abs(E).max(axis=1, keepdims=True)
        for t in sorted(J):
            j = J[t]
            if not t.startswith(c + '.') or t == ref: continue
            if j['outcome'] != 'result': print('%-9s %-14s %s %s' % (c, t[len(c)+1:], j['outcome'], str(j.get('exception'))[:110])); continue
            X = np.load('%s/%s.npy' % (o, t))
            if X.shape != E.shape: continue
            err = np.abs(X - E)/peak; vis = np.abs(E) >= 1e-4*peak; ratio = np.where(vis, X/E, 1); weak = np.abs(E) <= np.quantile(np.abs(E), .05, axis=1, keepdims=True)
            u = list(j['units'].values()); th = sorted({'%s/%s' % (x['threads']['assembly'], x['threads']['blas']) for x in u})
            print('%-9s %-14s %-10s %-22s | %5d %.1e | %.1e %.1e | %.1e %.1e | %.1e | %.0e | %5.0f | %s' % (c, t[len(c)+1:], j['mode'], ','.join(th), max(x['dofs'] for x in u), max(x['cond'] or 0 for x in u), err[..., 0].max(), err[..., 1].max(),
                  np.abs(20*np.log10(np.abs(ratio))).max(), np.abs(np.angle(ratio, deg=True)).max(), np.where(weak, err, 0).max(), (np.abs(E)/peak).min(), j['rss_mib'], ','.join(sorted({x['backend'] for x in u}))))
