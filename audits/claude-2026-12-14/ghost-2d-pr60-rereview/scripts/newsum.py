"""New warped geometries: main vs old head vs new head (projection off / on). usage: newsum.py DIR"""
import sys, json, glob, os, numpy as np
d = sys.argv[1]; tags = sorted({os.path.basename(f)[:-len('_noff.json')] for f in glob.glob(d + '/*_noff.json')})
keys = ('coefficients_total', 'queries', 'operator_bytes', 'inverse_bytes', 'far_max_rank', 'inverse_max_rank', 'factorizations', 'lists', 'dense_lists', 'direct_svd_lists', 'refinements', 'gmres', 'operators', 'fallback')
print('case | unknowns | backend | bit-identical (main,old,new off,new on) | same counts | field vs dense HH/VV | physical | equilibrated | cond | F9 reported max / exceed | F9 recomputed (all rows) max / exceed | F9 ratio min..max')
rows = []
for t in tags:
    r = {}; f = {}
    for c in ('main', 'old', 'noff', 'non'):
        try: r[c] = json.load(open(f'{d}/{t}_{c}.json')); f[c] = np.load(f'{d}/{t}_{c}.npz')['fields']
        except Exception: pass
    n = r['noff']; have = [c for c in ('main', 'old', 'non') if c in f]
    if n.get('error'): print(t, 'ERROR', n['error'][:200]); continue
    bit = all(np.array_equal(f['noff'], f[c]) for c in have); meta = [k for k in keys if any(r[c].get(k) != n.get(k) for c in have)]
    f9 = [c['operator']['f9'] for c in n.get('checks', []) if 'operator' in c and 'f9' in c['operator']]
    fe = n['field_error']; row = dict(case=t, unknowns=n['dofs'], backend=n['backend'], compared=have, bit_identical=bit, differing_metadata=meta, field_error=fe, physical=n.get('max_codex_physical'), equilibrated=n.get('max_codex_equilibrated'),
               condition=n.get('dense_condition'), f9=f9, operators=n.get('operators'), fallback=n.get('fallback'), rejections=n.get('rejections'), integrity=n.get('integrity'), errors={c: r[c].get('error') for c in r})
    rows.append(row)
    print(f"{t:14s} {n['dofs']:6d} {str(n['operators']):22s} {str(bit):5s}({len(have)+1}) {','.join(meta) or '-':12s} {fe.get('HH', 0):.2e}/{fe.get('VV', 0):.2e} {row['physical'] or 0:.2e} {row['equilibrated'] or 0:.2e} {row['condition'] or 0:.1e} "
          + ' ; '.join(f"{x['reported_max']:.2e}/{x['reported_exceedances']} vs {x['all_row_max']:.2e}/{x['all_row_exceedances']} r={x['ratio_reported_over_recomputed'][0]:.3f}..{x['ratio_reported_over_recomputed'][2]:.3f}" for x in f9) + (' ERR ' + str(row['errors']) if any(row['errors'].values()) else ''))
json.dump(rows, open(os.path.join(d, '..', os.path.basename(d) + '_table.json'), 'w'), default=str)
