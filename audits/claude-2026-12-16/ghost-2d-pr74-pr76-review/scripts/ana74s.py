"""Shape sweep of PR #74: P1/P2 errors of standard, core-face and two-face signs against same-polygon P3 references, by criterion value t.
usage: ana74s.py OUT_S_DIR OUT.json"""
import glob, json, os, sys, numpy as np
d, out = sys.argv[1:3]; J = {}; F = {}
for p in glob.glob(d+'/*.json'):
    t = os.path.basename(p)[:-5]; J[t] = json.load(open(p))
    if os.path.exists(p[:-5]+'.npz'): F[t] = np.load(p[:-5]+'.npz')['fields']
print('runs', len(J), 'errors', [(t, J[t]['error'][:80]) for t in J if J[t].get('error')][:5]); rows = []
def rel(a, b): return float(np.max(abs(F[a]-F[b]))/np.max(abs(F[b]))) if a in F and b in F else float('nan')
print('%-8s %5s %-6s| P1 error vs P3 two-face ref: %9s %9s %9s | ratio core/std | cond std / core / both | refs agree | gating ok | P2 std core both' % ('shape', 't', 'used', 'standard', 'core-face', 'two-face'))
for sh in ('ecc', 'ell5', 'ell10', 'kite', 'thin', 'thinell', 'rect', 'star'):
    for t in ('0.30', '0.70', '0.95', '1.05', '1.50', '3.00'):
        b = '%s_t%s_' % (sh, t); ref = b+'p3__flip_both'
        if b+'p1__core' not in J: continue
        used = J[b+'p1__core']['used']; gating = J[b+'p1__core']['sha'] == J[b+('p1__flip_core' if float(t) >= 1 else 'p1__standard')]['sha'] and used == (float(t) >= 1)
        row = dict(shape=sh, t=float(t), used=used, gating_ok=gating, std=rel(b+'p1__standard', ref), core=rel(b+'p1__flip_core', ref), both=rel(b+'p1__flip_both', ref), refs=rel(b+'p3__standard', ref),
                   cond={v: J[b+'p1__'+v]['condition_max'] for v in ('standard', 'flip_core', 'flip_both')}, cond_p3={v: J[b+'p3__'+v]['condition_max'] for v in ('standard', 'flip_both')},
                   gate={v: J[b+'p1__'+v]['gate_passed'] for v in ('standard', 'flip_core', 'flip_both')}, dofs=J[b+'p1__standard']['dofs'], mat=J[b+'p1__standard']['kw']['mat'])
        p2 = ''
        if b+'p2__standard' in J:
            row['p2'] = dict(std=rel(b+'p2__standard', ref), core=rel(b+'p2__core', ref), both=rel(b+'p2__flip_both', ref), cond={v: J[b+'p2__'+v]['condition_max'] for v in ('standard', 'core', 'flip_both')})
            p2 = '%.1e %.1e %.1e' % (row['p2']['std'], row['p2']['core'], row['p2']['both'])
        rows.append(row)
        print('%-8s %5s %-6s|                             %9.2e %9.2e %9.2e |   %5.2f        | %.1e / %.1e / %.1e | %.1e | %s | %s' % (sh, t, used, row['std'], row['core'], row['both'], row['core']/row['std'], row['cond']['standard'], row['cond']['flip_core'], row['cond']['flip_both'], row['refs'], gating, p2))
el = [r for r in rows if r['t'] >= 1]; inel = [r for r in rows if r['t'] < 1]
S = dict(eligible_worst_ratio=max((r['core']/r['std'], r['shape'], r['t']) for r in el), eligible_best_ratio=min((r['core']/r['std'], r['shape'], r['t']) for r in el),
         ineligible_worst_ratio=max((r['core']/r['std'], r['shape'], r['t']) for r in inel), ineligible_best_ratio=min((r['core']/r['std'], r['shape'], r['t']) for r in inel),
         gating_all_ok=all(r['gating_ok'] for r in rows), max_cond=max(max(r['cond'].values()) for r in rows))
print(S); json.dump(dict(rows=rows, summary=S), open(out, 'w'), indent=1)
