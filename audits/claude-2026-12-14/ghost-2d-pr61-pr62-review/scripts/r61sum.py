"""Summarize the PR #61 coverage runs. usage: r61sum.py OUTDIR > table.md"""
import json, os, sys, glob
import numpy as np
out = sys.argv[1]
cases = sorted({os.path.basename(p).split('__')[0] for p in glob.glob(out + '/*__*.json')})
V = ['main', 'off', 'on', 'seloff', 'keep', 'dense_on', 'dense_keep']
def J(c, v):
    p = f'{out}/{c}__{v}.json'; return json.load(open(p)) if os.path.exists(p) else None
def F(c, v):
    p = f'{out}/{c}__{v}.npz'; return np.load(p)['fields'] if os.path.exists(p) else None
def rel(a, b): return None if a is None or b is None or a.shape != b.shape else float(np.max(abs(a-b))/np.max(abs(b)))
fmt = lambda x: '' if x is None else (f'{x:.1e}' if isinstance(x, float) else str(x))
rows = []
print('| case | unknowns | eligible plans | tiles all/mixed/none | k h max | main==off bitwise | off==on bitwise | main vs dense | off vs dense | on vs dense | retile-only vs dense | direct-only vs dense | on vs dense on | dense on vs dense off | dense direct-only vs dense off | max rank off/on | coefficients off/on (M) | seconds off/on | peak MiB off/on | notes |')
print('|' + '---|'*20)
for c in cases:
    ref = F(c, 'dense_off'); j = {v: J(c, v) for v in V + ['dense_off']}; f = {v: F(c, v) for v in V}
    fl = (j['on'] or {}).get('flux') or {}
    e = {v: rel(f[v], ref) for v in V}; e['on_on'] = rel(f['on'], f['dense_on'])
    same = lambda a, b: None if f[a] is None or f[b] is None else bool(np.array_equal(f[a], f[b]))
    g = lambda v, k: (j[v] or {}).get(k)
    coef = lambda v: None if not g(v, 'coefficients') else round(sum(x or 0 for x in g(v, 'coefficients'))/1e6, 2)
    notes = '; '.join(f"{v}: {(j[v]['error'] or '')[:70]}" for v in j if j[v] and j[v].get('error'))
    missing = [v for v in j if j[v] is None]
    if missing: notes += ' missing: ' + ','.join(missing)
    r = dict(case=c, dofs=g('off', 'dofs') or g('dense_off', 'dofs'), plans=f"{fl.get('plans_eligible')}/{fl.get('plans')}" if fl else None,
             tiles=f"{fl.get('tiles_all')}/{fl.get('tiles_mixed')}/{fl.get('tiles_none')}" if fl else None, kh=max([x[3] for x in fl.get('k', [])] or [None]) if fl else None,
             main_off=same('main', 'off'), off_on=same('off', 'on'), **{'e_' + v: e[v] for v in e}, rank=f"{g('off', 'max_rank')}/{g('on', 'max_rank')}", inv=f"{g('off', 'inverse_rank')}/{g('on', 'inverse_rank')}",
             coef=f"{coef('off')}/{coef('on')}", sec=f"{(g('off', 'seconds') or 0):.1f}/{(g('on', 'seconds') or 0):.1f}", peak=f"{(g('off', 'peak_mib') or 0):.0f}/{(g('on', 'peak_mib') or 0):.0f}",
             backend=f"{g('off', 'backend')}/{g('on', 'backend')}", notes=notes)
    rows.append(r)
    print('| ' + ' | '.join(fmt(x) for x in (c, r['dofs'], r['plans'], r['tiles'], r['kh'], r['main_off'], r['off_on'], e['main'], e['off'], e['on'], e['seloff'], e['keep'], e['on_on'], e['dense_on'], e['dense_keep'], r['rank'], r['coef'], r['sec'], r['peak'], notes)) + ' |')
json.dump(rows, open(out + '/summary_rows.json', 'w'), indent=0)
el = [r for r in rows if r['off_on'] is False]; un = [r for r in rows if r['off_on'] is True]
print(f"\ncases: {len(rows)}; flag changes the fields in {len(el)}; flag leaves fields bit-identical in {len(un)}; main==off bitwise in {sum(r['main_off'] is True for r in rows)} of {sum(r['main_off'] is not None for r in rows)}")
w = [r for r in rows if r['e_on'] is not None and r['e_off'] is not None and r['off_on'] is False]
print('flag on worse than off (vs dense off):', [(r['case'], fmt(r['e_off']), fmt(r['e_on']), 'on vs dense on ' + fmt(r['e_on_on'])) for r in w if r['e_on'] > r['e_off']])
print('flag on better than off (vs dense):', [(r['case'], fmt(r['e_off']), fmt(r['e_on'])) for r in w if r['e_on'] < r['e_off']])
