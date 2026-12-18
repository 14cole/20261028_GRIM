"""Mesh-strategy comparison. For every geometry: per strategy (own / top / band2 / fixed / fine) and method,
unknowns, backend, time, stage sums, storage, condition; field difference to the finest dense run (physical reference)
and compressed-vs-dense on the identical mesh.  usage: mmsum.py OUT_DIR NPZ_DIR [prefix=mm_] > table"""
import json, glob, os, sys, numpy as np
a, z = sys.argv[1:3]; pre = sys.argv[3] if len(sys.argv) > 3 else 'mm_'
def amp(t):
    p = f'{z}/{t}.npz'
    return np.load(p, allow_pickle=True)['amp'] if os.path.exists(p) else None
def rel(x, r):
    if x is None or r is None or x.shape != r.shape: return None
    return [float(np.max(abs(x[i]-r[i]))/np.max(abs(r[i]))) for i in range(len(r))]
runs = {}
for f in sorted(glob.glob(f'{a}/{pre}*.json')):
    t = os.path.basename(f)[:-5]; parts = t[len(pre):].rsplit('_', 2); runs.setdefault(parts[0], {})[(parts[1], parts[2])] = (t, json.load(open(f)))
out = {}
for g, rs in runs.items():
    ref = amp(rs[('fine', 'dense')][0]) if ('fine', 'dense') in rs else None
    print(f'\n== {g}  freqs={next(iter(rs.values()))[1]["freqs"]}  (ppw={next(iter(rs.values()))[1]["kw"].get("ppw")})')
    for (st, me), (t, d) in sorted(rs.items()):
        if d.get('error'): print(f'  {st:6s} {me:10s} ERROR {str(d["error"])[:150]}'); continue
        pf = d['per_frequency']; ks = sorted(pf, key=float); x = amp(t)
        stg = {}
        for k in ks:
            for s, v in (pf[k].get('stages') or {}).items(): stg[s] = stg.get(s, 0.)+v
        same = rel(x, amp(rs[(st, 'dense')][0])) if me != 'dense' and (st, 'dense') in rs else None
        row = dict(strategy=st, method=me, seconds=d['seconds'], peak_mib=max(d['peak_mib'], d.get('child_peak_mib') or 0), dofs=[pf[k]['dofs'] for k in ks], backend=[str(pf[k]['backend']).replace('cpu_', '') for k in ks],
                   cond=[pf[k].get('condition') for k in ks], seconds_f=[pf[k].get('seconds') for k in ks], vs_fine=rel(x, ref), vs_same_mesh_dense=same,
                   retained=[pf[k].get('retained_bytes') for k in ks], coefficients=[pf[k].get('coefficients') for k in ks], rank=[pf[k].get('max_rank') for k in ks], stages={s: round(v, 2) for s, v in sorted(stg.items(), key=lambda kv: -kv[1])[:6]})
        out.setdefault(g, []).append(row)
        e = lambda v: None if v is None else ' '.join('%.1e' % q for q in v)
        print(f'  {st:6s} {me:10s} {d["seconds"]:7.1f}s peak={row["peak_mib"]:.0f}MiB dofs={row["dofs"]} be={sorted(set(row["backend"]))} cond={e([c for c in row["cond"] if c is not None]) }')
        print(f'         vs_fine=[{e(row["vs_fine"])}] vs_same_dense=[{e(same)}] stages={row["stages"]}')
json.dump(out, open(f'{a}/../{pre}summary.json', 'w'), indent=1, default=str)
