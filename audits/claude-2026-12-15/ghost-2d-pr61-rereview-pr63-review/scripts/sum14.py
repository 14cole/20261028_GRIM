"""Summarize the 63-case coverage runs of this review. usage: sum14.py OUTDIR OLD_OUTDIR(previous review, old PR #61) > table.md
Every variant is one fresh process. 'vs dense' is max |difference| / max |reference| over all 144 values against same-mesh dense LU with every flag off."""
import json, os, sys, glob
import numpy as np
out, old = sys.argv[1:3]
cases = sorted({os.path.basename(p).split('__')[0] for p in glob.glob(out + '/*__dense_off.json')})
V = ['main', 'off', 'on', 'seloff', 'dense_on', 'p63', 'p63_dense', 'comb_off', 'comb_both']
def J(c, v, d=out):
    p = f'{d}/{c}__{v}.json'
    try: return json.load(open(p))
    except Exception: return None
def F(c, v, d=out):
    p = f'{d}/{c}__{v}.npz'; return np.load(p)['fields'] if os.path.exists(p) else None
def rel(a, b): return None if a is None or b is None or a.shape != b.shape else float(np.max(abs(a-b))/np.max(abs(b)))
def same(a, b): return None if a is None or b is None else bool(np.array_equal(a, b))
fmt = lambda x: '' if x is None else (f'{x:.1e}' if isinstance(x, float) else str(x))
rows = []
cols = ['case', 'unknowns', 'main vs dense', 'p61 off == main', 'p61 empty selection == off', 'p61 on vs dense', 'old p61 on vs dense', 'p61 on new vs old', 'dense on vs dense off',
        'p63 == main', 'p63 dense == dense', 'p63 vs dense', 'combined off == main', 'combined both vs dense', 'combined both vs p61 on', 'peak MiB main/p63/on/both', 'notes']
print('| ' + ' | '.join(cols) + ' |'); print('|' + '---|'*len(cols))
for c in cases:
    ref = F(c, 'dense_off'); j = {v: J(c, v) for v in V + ['dense_off']}; f = {v: F(c, v) for v in V}; oldon = F(c, 'on', old)
    g = lambda v, k: (j[v] or {}).get(k)
    notes = '; '.join(f"{v}: {(j[v]['error'] or '')[:60]}" for v in j if j[v] and j[v].get('error'))
    missing = [v for v in j if j[v] is None]
    if missing: notes += ' missing: ' + ','.join(missing)
    fb = {v: g(v, 'backend') for v in ('main', 'p63', 'on', 'comb_both')}
    if len(set(fb.values())) > 1: notes += ' backends ' + str(fb)
    r = dict(case=c, dofs=g('dense_off', 'dofs'), e_main=rel(f['main'], ref), off_main=same(f['off'], f['main']), seloff_off=same(f['seloff'], f['off']), e_on=rel(f['on'], ref), e_oldon=rel(oldon, ref),
             on_new_old=rel(f['on'], oldon), on_new_old_same=same(f['on'], oldon), dense_on=rel(f['dense_on'], ref), p63_main=same(f['p63'], f['main']), p63d=same(f['p63_dense'], ref), e_p63=rel(f['p63'], ref),
             comb_main=same(f['comb_off'], f['main']), e_both=rel(f['comb_both'], ref), both_on=rel(f['comb_both'], f['on']),
             peak='/'.join(f"{(g(v, 'peak_mib') or 0):.0f}" for v in ('main', 'p63', 'on', 'comb_both')), sec={v: g(v, 'seconds') for v in V}, backend=fb, flux=(j['on'] or {}).get('flux'), notes=notes)
    rows.append(r)
    print('| ' + ' | '.join(fmt(x) for x in (c, r['dofs'], r['e_main'], r['off_main'], r['seloff_off'], r['e_on'], r['e_oldon'], r['on_new_old'], r['dense_on'], r['p63_main'], r['p63d'], r['e_p63'],
                                              r['comb_main'], r['e_both'], r['both_on'], r['peak'], notes)) + ' |')
json.dump(rows, open(out + '/summary_rows.json', 'w'), indent=0)
n = len(rows); cnt = lambda k: f"{sum(r[k] is True for r in rows)}/{sum(r[k] is not None for r in rows)}"
print(f"\ncases {n}; p61 off == main bitwise {cnt('off_main')}; p61 enabled with empty selection == off bitwise {cnt('seloff_off')}; p63 == main bitwise {cnt('p63_main')}; "
      f"p63 dense == dense reference bitwise {cnt('p63d')}; combined (flags off) == main bitwise {cnt('comb_main')}; updated p61 on == old p61 on bitwise {cnt('on_new_old_same')}")
mx = lambda k: max((r[k], r['case']) for r in rows if r[k] is not None)
for k in ('e_main', 'e_on', 'e_oldon', 'on_new_old', 'e_p63', 'e_both', 'both_on', 'dense_on'): print(k, 'max', fmt(mx(k)[0]), mx(k)[1])
print('on worse than main by >2x and above 1e-10:', [(r['case'], fmt(r['e_main']), fmt(r['e_on'])) for r in rows if r['e_on'] and r['e_main'] and r['e_on'] > 2*r['e_main'] and r['e_on'] > 1e-10])
print('combined both worse than main by >2x and above 1e-10:', [(r['case'], fmt(r['e_main']), fmt(r['e_both'])) for r in rows if r['e_both'] and r['e_main'] and r['e_both'] > 2*r['e_main'] and r['e_both'] > 1e-10])
print('above 1e-10 on main:', [(r['case'], fmt(r['e_main'])) for r in rows if r['e_main'] and r['e_main'] > 1e-10])
print('above 1e-10 with flag on:', [(r['case'], fmt(r['e_on'])) for r in rows if r['e_on'] and r['e_on'] > 1e-10])
