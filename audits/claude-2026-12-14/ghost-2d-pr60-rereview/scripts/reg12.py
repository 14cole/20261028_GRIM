"""Regression table for the re-review: main and old head (fields saved in the first review) vs new head, projection off (audit) and on.
usage: reg12.py NEWREGDIR OLDREGDIR"""
import sys, json, glob, os, numpy as np
d, d0 = sys.argv[1:3]; tags = sorted({os.path.basename(f)[:-len('_off.json')] for f in glob.glob(d + '/*_off.json')})
keys = ('coefficients_total', 'queries', 'inverse_bytes', 'far_max_rank', 'inverse_max_rank', 'factorizations', 'lists', 'dense_lists', 'direct_svd_lists', 'refinements', 'gmres', 'operators', 'fallback', 'near_bytes', 'far_bytes')
rows = []; n_bit = n_meta = 0; worst = dict(field=0., phys=0., eq=0.); f9bad = 0; f9n = 0; exc = []
for t in tags:
    try:
        off = json.load(open(f'{d}/{t}_off.json')); on = json.load(open(f'{d}/{t}_on.json'))
    except Exception: rows.append(dict(case=t, status='incomplete')); continue
    if off.get('error') or on.get('error'): rows.append(dict(case=t, status='ERROR', off=off.get('error'), on=on.get('error'))); continue
    f = dict(off=np.load(f'{d}/{t}_off.npz')['fields'], on=np.load(f'{d}/{t}_on.npz')['fields'])
    old = {}
    for c in ('main', 'off', 'on'):
        p = f'{d0}/{t}_{c}.npz'
        if os.path.exists(p): old[c] = np.load(p)['fields']
    bit = bool(np.array_equal(f['off'], f['on']) and all(np.array_equal(f['off'], v) for v in old.values()))
    om = json.load(open(f'{d0}/{t}_on.json')) if os.path.exists(f'{d0}/{t}_on.json') else {}
    meta = [k for k in keys if off.get(k) != on.get(k) or (om and om.get(k) != on.get(k))]
    f9 = [c['operator']['f9'] for c in off.get('checks', []) if 'operator' in c and 'f9' in c['operator']]
    fe = max(off['field_error'].values()); row = dict(case=t, status='ok', unknowns=off['dofs'], bit_identical=bit, compared_with=sorted(old), differing_metadata=meta, field_error=fe, physical=off.get('max_codex_physical'),
        equilibrated=off.get('max_codex_equilibrated'), condition=off.get('dense_condition'), operators=off.get('operators'), fallback=[x for x in (off.get('fallback') or []) if x], rejections=off.get('rejections'), integrity=off.get('integrity'),
        old_equilibrated=om.get('max_codex_equilibrated'), old_physical=om.get('max_codex_physical'), old_field_error=max(om['field_error'].values()) if om.get('field_error') else None,
        f9=[dict(reported_max=x['reported_max'], reported_exceed=x['reported_exceedances'], rows=x['rows'], recomputed_max=x['recomputed_max_at_sampled_rows'], recomputed_exceed=x['recomputed_exceedances_at_sampled_rows'], max_abs_difference=x['max_abs_difference'], all_row_max=x['all_row_max'], all_row_exceed=x['all_row_exceedances'], all_rows=x['all_rows']) for x in f9])
    rows.append(row); n_bit += bit; n_meta += not meta
    worst['field'] = max(worst['field'], fe); worst['phys'] = max(worst['phys'], row['physical'] or 0); worst['eq'] = max(worst['eq'], row['equilibrated'] or 0)
    for x in f9:
        f9n += 1; f9bad += (x['reported_exceedances'] != x['recomputed_exceedances_at_sampled_rows']) or x['max_abs_difference'] > 1e-12
    if (row['equilibrated'] or 0) > 1e-12 or fe > 1e-10: exc.append(row)
ok = [r for r in rows if r['status'] == 'ok']
print(f'cases {len(tags)}  complete {len(ok)}  bit-identical (new off = new on = old head = main) {n_bit}  identical counts {n_meta}  worst {worst}  F9 operators {f9n} mismatching {f9bad}')
for r in rows:
    if r['status'] != 'ok': print(r)
print('differing metadata:', {r['case']: r['differing_metadata'] for r in ok if r['differing_metadata']})
print('not bit-identical:', [r['case'] for r in ok if not r['bit_identical']])
print('exceptions (equilibrated > 1e-12 or field > 1e-10):')
for r in exc: print(f"  {r['case']:18s} n={r['unknowns']:6d} field {r['field_error']:.2e} (old {r['old_field_error'] or 0:.2e}) phys {r['physical']:.2e} eq {r['equilibrated']:.3e} (old {r['old_equilibrated'] or 0:.3e}) cond {r['condition'] or 0:.1e} F9 " + ' ; '.join(f"{x['reported_max']:.1e}:{x['reported_exceed']}/{x['rows']} all {x['all_row_max']:.1e}:{x['all_row_exceed']}/{x['all_rows']}" for x in r['f9']))
print('integrity / rejections:', {r['case']: (r['integrity'], r['rejections'][:2]) for r in ok if r['integrity'] or r['rejections']})
json.dump(rows, open(os.path.join(d, '..', 'reg12_table.json'), 'w'), default=str)
