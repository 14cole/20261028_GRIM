"""Timed sweeps: draft #79 against base, with the benchmark's own field metrics per polarisation. usage: tan.py OUTDIR [detail]
Tags are CASE.GRANT.TREE.N (or CASE.ref for the fixed dense LU reference: one thread, direct right-hand sides, 6 GiB)."""
import json, glob, os, sys, statistics, numpy as np
o = sys.argv[1]; detail = len(sys.argv) > 2
J = {os.path.basename(f)[:-5]: json.load(open(f)) for f in sorted(glob.glob(o + '/*.json'))}
def metrics(tag, ref):
    X = np.load('%s/%s.npy' % (o, tag)); E = np.load('%s/%s.npy' % (o, ref)); out = []
    if X.shape != E.shape: return None
    peak = np.abs(E).max(axis=1, keepdims=True); err = np.abs(X - E)/peak; vis = np.abs(E) >= 1e-4*peak
    ratio = np.where(vis, X/np.where(E == 0, 1, E), 1)
    for p in (0, 1):
        out.append(dict(error=float(err[..., p].max()), db=float(np.abs(20*np.log10(np.abs(ratio[..., p]))).max()), deg=float(np.abs(np.angle(ratio[..., p], deg=True)).max()),
                        below=float(np.where(vis, 0, err)[..., p].max()), hidden=int((~vis[..., p]).sum()), worst_f=int(err[..., p].max(axis=1).argmax())))
    return out
groups = {}
for t, j in J.items():
    parts = t.split('.')
    if parts[-1] == 'ref' or len(parts) < 4: continue
    groups.setdefault((parts[0], parts[1]), {}).setdefault(parts[2], []).append(t)
print('%-10s %-8s | %-22s %-22s | wall s base -> draft (change) | RSS MiB base -> draft | USS | worst field error VV/HH base ; draft | dB, deg draft | backends' % ('case', 'grant', 'base plan', 'draft plan'))
for (c, g), d in sorted(groups.items()):
    ref = c.split('+')[0] + '.ref'; row = {}
    for tree, tags in d.items():
        js = [J[t] for t in tags if J[t]['outcome'] == 'result']
        if not js: row[tree] = None; print(c, g, tree, 'no result', [J[t].get('exception') for t in tags]); continue
        m = [metrics(t, ref) for t in tags if J[t]['outcome'] == 'result'] if os.path.exists('%s/%s.npy' % (o, ref)) else []
        m = [x for x in m if x]
        pl = js[0]['plan']; plan = 'sequential' if js[0]['mode'] == 'sequential' else 'pool w%s act%s' % (pl.get('workers'), pl.get('maximum_active_workers'))
        row[tree] = dict(plan=plan, wall=statistics.median(j['seconds'] for j in js), walls=[round(j['seconds'], 1) for j in js], rss=max(j['rss_mib'] for j in js), uss=max(j['uss_mib'] for j in js),
                         err=[max(x[p]['error'] for x in m) for p in (0, 1)] if m else [float('nan')]*2, db=max(x[p]['db'] for x in m for p in (0, 1)) if m else float('nan'), deg=max(x[p]['deg'] for x in m for p in (0, 1)) if m else float('nan'),
                         below=max(x[p]['below'] for x in m for p in (0, 1)) if m else float('nan'), back=''.join(sorted({u['backend'] for j in js for u in j['units'].values()})), gate=all(j['gate'] for j in js), grid=all(j['grid_ok'] for j in js),
                         reserved=pl.get('peak_reserved_gib'), deferred=pl.get('units_deferred_for_memory'), threads=sorted({str(u['threads']) for j in js for u in j['units'].values()}), m=m)
    b, p = row.get('base'), row.get('p79') or row.get('both')
    if not b or not p: continue
    print('%-10s %-8s | %-22s %-22s | %6.1f -> %6.1f (%+5.1f%%) %s %s | %5.0f -> %5.0f | %5.0f -> %5.0f | %.1e/%.1e ; %.1e/%.1e | %.1e %.1e below %.1e | %s %s gate %s' % (c, g, b['plan'], p['plan'], b['wall'], p['wall'], 100*(p['wall']/b['wall'] - 1), b['walls'], p['walls'],
          b['rss'], p['rss'], b['uss'], p['uss'], b['err'][0], b['err'][1], p['err'][0], p['err'][1], p['db'], p['deg'], p['below'], b['back'], p['back'], b['gate'] and p['gate'] and b['grid'] and p['grid']))
    if detail: print('     threads base %s draft %s reserved %s deferred %s' % (b['threads'], p['threads'], b['reserved'], b['deferred']))
