"""Large cases audited one polarisation per dense process. usage: cmpbig.py OUTDIR CASE (expects CASE-TE-lu.json, CASE-TM-lu.json)"""
import json, sys, os, numpy as np
o, case = sys.argv[1:3]; rows = []
lu = {p: json.load(open(f'{o}/{case}-{p}-lu.json')) for p in ('TE', 'TM')}
F = {p: np.load(f'{o}/{case}-{p}-lu.npy') for p in ('TE', 'TM')}
shape = {p: F[p].shape for p in F}
def col(p):   # the single-polarisation field array: pick the non-zero channel
    f = F[p]; f = f.reshape(f.shape[0], -1); k = int(np.argmax(np.abs(f).max(axis=0))); return f[:, k], k
ref = {p: col(p) for p in F}
print('dense', case, {p: dict(dofs=lu[p]['dofs'], cond=lu[p]['cond'], s=round(lu[p]['seconds'], 1), rss=round(lu[p]['rss_mib']), phys=max(max(c['physical']) for c in lu[p]['checks']['dense']), eq=max(max(c['equilibrated']) for c in lu[p]['checks']['dense']), shape=shape[p], channel=ref[p][1]) for p in lu})
tags = [t for t in lu['TE']['checks'] if t != 'dense']
for tag in tags:
    j = json.load(open(f'{o}/{tag}.json')); G = np.load(f'{o}/{tag}.npy'); G = G.reshape(G.shape[0], -1); r = dict(case=case, arm=tag, tree=j['tree'], dofs=j['dofs'])
    for p in ('TE', 'TM'):
        ch = lu[p]['checks'][tag]; ph = np.concatenate([c['physical'] for c in ch]); eq = np.concatenate([c['equilibrated'] for c in ch]); rw = np.concatenate([c['rowwise'] for c in ch]) if ch[0].get('rowwise') else np.array([np.nan])
        f, k = ref[p]; g = G[:, 0 if p == 'TE' else 1]; peak = np.abs(f).max(); fe = np.abs(g-f)/peak; rel = np.abs(f)/peak; ok = rel >= 1e-4
        r[p] = dict(columns=len(ph), phys_miss=int((ph > 1e-12).sum()), eq_miss=int((eq > 1e-12).sum()), residual_miss=int(((ph > 1e-12) | (eq > 1e-12)).sum()), field_miss=int((fe > 1e-10).sum()), any_miss=int(((ph > 1e-12) | (eq > 1e-12) | (fe > 1e-10)).sum()) if len(ph) == len(fe) else None,
                    max_physical=float(ph.max()), max_equilibrated=float(eq.max()), max_rowwise=float(np.nanmax(rw)), max_field=float(fe.max()), max_db=float(np.abs(20*np.log10(np.abs(g[ok])/np.abs(f[ok]))).max()), max_phase_deg=float(np.abs(np.angle(g[ok]/f[ok], deg=True)).max()),
                    null_db=float(20*np.log10(rel.min())), below_80db=int((~ok).sum()), deep_field=float(fe[~ok].max()) if (~ok).any() else None,
                    worst_null=dict(db=float(20*np.log10(rel.min())), field=float(fe[np.argmin(rel)]), db_err=float(abs(20*np.log10(abs(g[np.argmin(rel)])/abs(f[np.argmin(rel)])))), phase=float(abs(np.angle(g[np.argmin(rel)]/f[np.argmin(rel)], deg=True)))))
    ops = j.get('operators') or [{}]
    r.update(seconds=j['seconds'], rss_mib=j['rss_mib'], stages=j.get('stages'), retained=sum(q.get('retained_bytes', 0) for q in ops), coefficients=ops[0].get('geometry_coefficients'), dense_lists=[q.get('dense_interaction_lists') for q in ops], max_rank=[q.get('max_rank') for q in ops], digest=j['digest'], gate=j['gate'])
    rows.append(r)
    print(f"{tag:8s} " + ' | '.join(f"{p}: resid {r[p]['residual_miss']}/{r[p]['columns']} field {r[p]['field_miss']} phys {r[p]['max_physical']:.2e} eq {r[p]['max_equilibrated']:.2e} roww {r[p]['max_rowwise']:.1e} field {r[p]['max_field']:.2e} dB {r[p]['max_db']:.1e} ph {r[p]['max_phase_deg']:.1e} null {r[p]['null_db']:.0f}dB" for p in ('TE', 'TM')) + f" | {r['seconds']:.0f}s rss {r['rss_mib']:.0f} ret {r['retained']/2**20:.0f} coef {r['coefficients']} rank {r['max_rank']} dl {r['dense_lists']}")
json.dump(rows, open(f'{o}/../cmp_big_{case}.json', 'w'), indent=0)
