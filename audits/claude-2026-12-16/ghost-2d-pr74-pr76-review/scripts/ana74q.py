"""Cost and conditioning table for the egg, compressed solves at P1-P3 (best of the repeats).  usage: ana74q.py Q_DIR X_DIR OUT.json"""
import glob, json, os, sys, numpy as np
d, dx, out = sys.argv[1:4]; J = {}; F = {}
for p in glob.glob(d+'/*.json') + glob.glob(dx+'/*.json'):
    t = os.path.basename(p)[:-5]; J[t] = json.load(open(p))
    if os.path.exists(p[:-5]+'.npz'): F[t] = np.load(p[:-5]+'.npz')['fields']
print('errors', [(t, J[t]['error'][:80]) for t in J if J[t].get('error')]); rows = []
def rel(a, b): return float(np.max(abs(F[a]-F[b]))/np.max(abs(F[b]))) if a in F and b in F else None
for dg in (1, 2, 3):
    for tree, v in (('main', 'standard'), ('p74', 'standard'), ('p74', 'core'), ('main', 'core'), ('p74', 'flip_both')):
        tags = [t for t in ('q_eggmid_p%d_%s_%s_r%d' % (dg, tree, v, r) for r in (1, 2)) if t in J and not J[t].get('error')]
        if not tags: continue
        j = J[tags[0]]; st = [J[t].get('stages') or {} for t in tags]; keys = sorted({k for s in st for k in s})
        row = dict(degree=dg, tree=tree, variant=v, dofs=j['dofs'], used=j['used'], condition=j['condition_max'], gate=j['gate_passed'], seconds=min(J[t]['seconds'] for t in tags), seconds_all=[J[t]['seconds'] for t in tags],
                   peak_mib=min(J[t]['peak_mib'] for t in tags), retained_mib=sum(x or 0 for x in j['retained'])/2**20, max_rank=j['max_rank'], inverse_rank=j['inverse_rank'],
                   stages={k: min(s.get(k, float('inf')) for s in st) for k in keys}, sha=j['sha'][:12], same_sha_repeats=len({J[t]['sha'] for t in tags}) == 1,
                   vs_two_face=rel(tags[0], 'q_eggmid_p%d_p74_flip_both_r1' % dg), vs_p3_two_face=rel(tags[0], 'q_eggmid_p3_p74_flip_both_r1'))
        rows.append(row)
        print('P%d %-4s %-9s dofs %5d used %-5s cond %.3e gate %-5s  %6.1f s %s peak %5.0f MiB store %6.1f MiB rank %3d inv %3d | vs two-face same order %s | vs P3 two-face %s | %s' % (dg, tree, v, row['dofs'], row['used'], row['condition'], row['gate'], row['seconds'],
              ['%.0f' % x for x in row['seconds_all']], row['peak_mib'], row['retained_mib'], row['max_rank'], row['inverse_rank'], row['vs_two_face'] and '%.1e' % row['vs_two_face'], row['vs_p3_two_face'] and '%.1e' % row['vs_p3_two_face'],
              ' '.join('%s %.1f' % (k[:10], x) for k, x in sorted(row['stages'].items(), key=lambda i: -i[1])[:5])))
ident = {}
for dg in (1, 2, 3):
    a, b = 'q_eggmid_p%d_main_standard_r1' % dg, 'q_eggmid_p%d_p74_standard_r1' % dg; c, e = 'q_eggmid_p%d_main_core_r1' % dg, 'q_eggmid_p%d_p74_core_r1' % dg
    if a in J and b in J: ident['standard_p%d' % dg] = J[a]['sha'] == J[b]['sha']
    if c in J and e in J: ident['core_p%d' % dg] = J[c]['sha'] == J[e]['sha']
print('main == p74 bitwise:', ident); extra = []
for t in sorted(J):
    if t.startswith('q_eggmid_p1_p74_') and t.endswith('weighted'):
        j = J[t]; extra.append(dict(tag=t, seconds=j['seconds'], peak=j['peak_mib'], retained_mib=sum(x or 0 for x in j['retained'])/2**20, rank=j['max_rank'])); print(t, '%.1f s peak %.0f store %.1f rank %d' % (j['seconds'], j['peak_mib'], extra[-1]['retained_mib'], j['max_rank']))
combos = {}
for t in sorted(J):
    if t.startswith('x_') and t.endswith('_comb'):
        m = t[:-5]+'_main'
        if m in J: combos[t[2:-5]] = dict(identical=J[t]['sha'] == J[m]['sha'], used=(J[m]['used'], J[t]['used']), gate=(J[m]['gate_passed'], J[t]['gate_passed']), cond=(J[m]['condition_max'], J[t]['condition_max']), error=(J[m].get('error'), J[t].get('error')))
for k_, v_ in combos.items(): print('combo', k_, v_)
json.dump(dict(rows=rows, identical=ident, weighted=extra, combos=combos), open(out, 'w'), indent=1)
