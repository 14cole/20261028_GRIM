"""Regression table: main vs PR 60 (projection off) vs PR 60 (projection on). usage: reg60.py REGDIR [csv]"""
import sys, json, glob, os
import numpy as np
d = sys.argv[1]; tags = sorted({os.path.basename(f)[:-len('_main.json')] for f in glob.glob(d + '/*_main.json')})
keys = ('coefficients_total', 'queries', 'operator_bytes', 'inverse_bytes', 'far_max_rank', 'inverse_max_rank', 'residual', 'condition', 'factorizations', 'lists', 'dense_lists', 'direct_svd_lists', 'refinements', 'gmres', 'max_backward_error')
rows = []; ident = same_meta = 0; worst = dict(field=0, phys=0, eq=0)
for t in tags:
    r = {}
    for c in ('main', 'off', 'on'):
        try: r[c] = json.load(open(f'{d}/{t}_{c}.json'))
        except Exception: r[c] = None
    if not all(r.values()): rows.append((t, 'incomplete')); continue
    errs = {c: r[c].get('error') for c in r}
    if any(errs.values()): rows.append((t, 'ERROR', errs)); continue
    f = {c: np.load(f'{d}/{t}_{c}.npz')['fields'] for c in r}
    bit = bool(np.array_equal(f['main'], f['off']) and np.array_equal(f['off'], f['on']))
    diff = max(float(np.max(abs(f['main']-f[c]))/np.max(abs(f['main']))) for c in ('off', 'on'))
    meta = [k for k in keys if not (r['main'].get(k) == r['off'].get(k) == r['on'].get(k))]
    # the validation seed is drawn from the system: sampled row errors of the second sample may differ between runs
    on = r['on']; fe = max(on['field_error'].values())
    rows.append((t, on['dofs'], bit, diff, meta, fe, on.get('max_codex_physical'), on.get('max_codex_equilibrated'), on.get('dense_condition'), [x for x in (on.get('fallback') or []) if x], on.get('operators'), on.get('rejections'), r['main']['seconds'], r['off']['seconds'], len(on.get('checks') or []) and sum(1 for _ in on['checks']), on.get('warnings')))
    ident += bit; same_meta += not meta
    worst['field'] = max(worst['field'], fe); worst['phys'] = max(worst['phys'], on.get('max_codex_physical') or 0); worst['eq'] = max(worst['eq'], on.get('max_codex_equilibrated') or 0)
print(f'cases {len(tags)}  complete {sum(1 for r in rows if len(r) > 3)}  fields bit-identical in all three {ident}  identical counts/storage/ranks {same_meta}  worst {worst}')
print('case | unknowns | bit-identical | max rel diff | differing metadata | field vs dense | physical | equilibrated | cond | fallback | rejections')
for r in rows:
    if len(r) <= 3: print(r); continue
    t, n, bit, diff, meta, fe, ph, eq, cond, fb, ops, rej = r[:12]
    print(f'{t:20s} {n:6d} {str(bit):5s} {diff:.1e} {",".join(meta) or "-":30s} {fe:.2e} {ph:.2e} {eq:.2e} {cond if cond is None else format(cond, ".1e")} {fb or ""} {rej or ""} {ops if set(ops or []) != {"hmatrix"} else ""}')
json.dump(rows, open(os.path.join(d, '..', 'reg60_table.json'), 'w'), default=str)
