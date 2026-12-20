"""Per-arm comparison against the dense audit of the same case.
usage: cmp4.py OUTDIR [KIT_RAW_DIR] > table ; writes OUTDIR/../cmp_<basename>.json
Limits kept as published: physical and equilibrated error 1e-12 per column, complex field error 1e-10 of the dense channel peak."""
import json, glob, os, sys, numpy as np
o = sys.argv[1]; kit = sys.argv[2] if len(sys.argv) > 2 else None
rows = []
def cols(checks, name):
    b = checks; ph = np.concatenate([np.array(c['physical']) for c in b]); eq = np.concatenate([np.array(c['equilibrated']) for c in b])
    rw = np.concatenate([np.array(c['rowwise']) for c in b]) if b[0].get('rowwise') else None
    return ph, eq, rw
for luf in sorted(glob.glob(f'{o}/*-lu.json')):
    case = os.path.basename(luf)[:-8]; lu = json.load(open(luf)); F = np.load(luf[:-5]+'.npy'); na = F.shape[0]; peak = np.abs(F).max(axis=0)
    luTM = None
    for tag, checks in lu.get('checks', {}).items():
        if tag == 'dense': 
            ph, eq, rw = cols(checks, tag); rows.append(dict(case=case, arm='dense LU', columns=len(ph), max_physical=float(ph.max()), max_equilibrated=float(eq.max()), dofs=lu['dofs'], cond=lu['cond'], null_db=float(20*np.log10((np.abs(F)/peak).min())))); continue
        jf = f'{o}/{tag}.json'
        if not os.path.exists(jf): continue
        j = json.load(open(jf)); G = np.load(jf[:-5]+'.npy'); ph, eq, rw = cols(checks, tag)
        assert len(ph) == 2*na, (tag, len(ph), na)
        ph, eq = ph.reshape(2, na).T, eq.reshape(2, na).T                                   # [angle, channel]; first all TE (VV) then all TM (HH)
        fe = np.abs(G-F)/peak; nm = (ph > 1e-12) | (eq > 1e-12); fm = fe > 1e-10
        rel = np.abs(F)/peak; ok = rel >= 1e-4                                                 # samples within 80 dB of the channel peak
        db = np.abs(20*np.log10(np.abs(G[ok])/np.abs(F[ok]))); phs = np.abs(np.angle(G[ok]/F[ok], deg=True))
        ops = j.get('operators') or [{}]
        r = dict(case=case, arm=tag[len(case)+1:], tree=j['tree'], dofs=j['dofs'], columns=int(nm.size), residual_miss=int(nm.sum()), phys_miss=int((ph > 1e-12).sum()), eq_miss=int((eq > 1e-12).sum()), field_miss=int(fm.sum()), any_miss=int((nm | fm).sum()),
                 max_physical=float(ph.max()), max_equilibrated=float(eq.max()), max_rowwise=None if rw is None else float(rw.max()), max_field=float(fe.max()), max_field_by_channel=fe.max(axis=0).tolist(), field_miss_by_channel=fm.sum(axis=0).tolist(),
                 max_db=float(db.max()), max_phase_deg=float(phs.max()), below_80db=int((~ok).sum()), null_db=float(20*np.log10(rel.min())), deep_abs=float((np.abs(G-F)/peak)[~ok].max()) if (~ok).any() else None,
                 gate=j['gate'], cond=j['cond'], seconds=j['seconds'], rss_mib=j['rss_mib'], retained=sum(q.get('retained_bytes', 0) for q in ops), coefficients=ops[0].get('geometry_coefficients'), dense_lists=sum(q.get('dense_interaction_lists') or 0 for q in ops),
                 max_rank=max(q.get('max_rank') or 0 for q in ops), digest=j['digest'], backend=j['backend'], miss_columns=[[int(a), int(c)] for a, c in zip(*np.nonzero(nm | fm))][:800])
        if kit:
            for cand in (tag, tag.replace('hN', 'n'), tag.replace('hN', 'fill')):
                kf = f'{kit}/{cand}.json'
                if os.path.exists(kf):
                    k = json.load(open(kf))
                    if k.get('snapshot') == j['snapshot'] and k.get('angles') == j['angles']: r['kit_tag'] = cand; r['kit_digest_equal'] = k['digest'] == j['digest']; break
        rows.append(r)
json.dump(rows, open(os.path.join(os.path.dirname(o.rstrip('/')), 'cmp_'+os.path.basename(o.rstrip('/'))+'.json'), 'w'), indent=0)
print('case arm dofs cols | resid_miss field_miss any | max_phys max_eq max_field | max_dB max_phase null_dB | s rss MiB retained MiB coef rank denseLists | kit digest')
for r in rows:
    if r['arm'] == 'dense LU': print(f"{r['case']:9s} dense    {r['dofs']:6d} {r['columns']:5d} | reference residual {r['max_physical']:.1e} {r['max_equilibrated']:.1e} | cond {r['cond']:.1e} deepest {r['null_db']:.1f} dB"); continue
    print(f"{r['case']:9s} {r['arm']:8s} {r['dofs']:6d} {r['columns']:5d} | {r['residual_miss']:5d} {r['field_miss']:5d} {r['any_miss']:5d} | {r['max_physical']:.2e} {r['max_equilibrated']:.2e} {r['max_field']:.2e} | {r['max_db']:.1e} {r['max_phase_deg']:.1e} {r['null_db']:.0f} | {r['seconds']:.1f} {r['rss_mib']:.0f} {r['retained']/2**20:.1f} {r['coefficients']} {r['max_rank']} {r['dense_lists']} | {r.get('kit_tag','-')} {r.get('kit_digest_equal','')}")
