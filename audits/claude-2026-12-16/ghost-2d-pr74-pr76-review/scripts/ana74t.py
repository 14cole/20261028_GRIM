"""Threshold continuity, scaling/units invariance and two-core results of PR #74.  usage: ana74t.py OUT_T_DIR OUT.json"""
import glob, json, os, sys, numpy as np
d, out = sys.argv[1:3]; J = {}; F = {}
for p in glob.glob(d+'/*.json'):
    t = os.path.basename(p)[:-5]; J[t] = json.load(open(p))
    if os.path.exists(p[:-5]+'.npz'): F[t] = np.load(p[:-5]+'.npz')['fields']
err = [t for t in J if J[t].get('error')]; print('runs', len(J), 'errors', err[:5]); rep = dict(continuity=[], scaling=[], two=[])
def rel(a, b): return float(np.max(abs(F[a]-F[b]))/np.max(abs(F[b])))
print('-- continuity: t = f / 1 GHz; jump = |core mode - standard| ; P2 flip_core at the same frequency is the reference for the discretisation error')
for sh in ('ecc', 'ell5'):
    for fr in ('0.9900', '0.9990', '0.9999', '1.0001', '1.0010', '1.0100'):
        row = dict(shape=sh, f=fr)
        for dg in (1, 2):
            b = 'cont_%s_f%s_p%d__' % (sh, fr, dg); row['used_p%d' % dg] = J[b+'core']['used']; row['core_eq_standard_p%d' % dg] = J[b+'core']['sha'] == J[b+'standard']['sha']
            row['core_eq_flip_p%d' % dg] = J[b+'core']['sha'] == J[b+'flip_core']['sha']; row['flip_vs_standard_p%d' % dg] = rel(b+'flip_core', b+'standard')
            row['cond_std_p%d' % dg] = J[b+'standard']['condition_max']; row['cond_flip_p%d' % dg] = J[b+'flip_core']['condition_max']
        r2 = 'cont_%s_f%s_p2__flip_core' % (sh, fr); row['p1_std_err'] = rel('cont_%s_f%s_p1__standard' % (sh, fr), r2); row['p1_flip_err'] = rel('cont_%s_f%s_p1__flip_core' % (sh, fr), r2)
        rep['continuity'].append(row)
        print('%-5s f=%s used %s/%s  core==std %s/%s core==flip %s/%s  P1: |flip-std| %.2e  err std %.2e flip %.2e   P2 |flip-std| %.2e  cond std/flip P1 %.2e/%.2e' % (
            sh, fr, row['used_p1'], row['used_p2'], row['core_eq_standard_p1'], row['core_eq_standard_p2'], row['core_eq_flip_p1'], row['core_eq_flip_p2'], row['flip_vs_standard_p1'], row['p1_std_err'], row['p1_flip_err'], row['flip_vs_standard_p2'], row['cond_std_p1'], row['cond_flip_p1']))
print('-- scaling and units (fields compared with the 1 m / 1 GHz run after removing the sqrt(scale) amplitude factor)')
for sh in ('ecc', 'ell5'):
    for t in ('0.999', '1.001'):
        base = 'scale_%s_t%s_s1_meters__core' % (sh, t)
        for tag in sorted(x for x in J if x.startswith('scale_%s_t%s_' % (sh, t)) and x.endswith('__core')):
            sc = float(J[tag]['kw'].get('scale', 1))*(0.0254 if J[tag]['kw'].get('units') == 'inches' else 1.); a = F[tag]; a = a*(np.vdot(a, F[base])/np.vdot(a, a)); row_amp = abs(np.vdot(F[tag], F[base])/np.vdot(F[tag], F[tag]))
            row = dict(tag=tag, used=J[tag]['used'], eq_standard=J[tag]['sha'] == J[tag.replace('__core', '__standard')]['sha'], rel_to_base=float(np.max(abs(a-F[base]))/np.max(abs(F[base]))), cond=J[tag]['condition_max'])
            rep['scaling'].append(row); print('  %-44s used %-5s core==standard %-5s  scaled field vs base %.1e  cond %.3e' % (tag, row['used'], row['eq_standard'], row['rel_to_base'], row['cond']))
print('-- two PEC cores in one coating (big core sits on the n = 0 resonance)')
for name in ('none', 'tiny', 'small', 'medium'):
    b = 'two_%s__' % name; ref = b+'flip_both'; row = dict(case=name, perims=J[b+'core']['perims'])
    for v in ('standard', 'core', 'flip_core', 'flip_both'): row[v] = dict(cond=J[b+v]['condition_max'], gate=J[b+v]['gate_passed'], used=J[b+v]['used'], vs_flip_both=rel(b+v, ref))
    row['core_eq_standard'] = J[b+'core']['sha'] == J[b+'standard']['sha']; row['core_eq_flip_core'] = J[b+'core']['sha'] == J[b+'flip_core']['sha']; rep['two'].append(row)
    k_im = 1.8189/0.098; print('  %-6s second-core criterion %.2f | ' % (name, k_im*row['perims'].get('core1', float('nan'))/(2*np.pi)) + ' | '.join('%s cond %.1e gate %s diff %.1e' % (v, row[v]['cond'], row[v]['gate'], row[v]['vs_flip_both']) for v in ('standard', 'core', 'flip_core')) + ' | core==std %s core==flip %s' % (row['core_eq_standard'], row['core_eq_flip_core']))
json.dump(rep, open(out, 'w'), indent=1)
