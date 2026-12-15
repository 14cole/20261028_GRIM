"""Same-polygon comparison: P1 variants against P3 references computed in BOTH formulations; bistatic reciprocity and energy balance.
usage: anaC.py DIR OUT.json [REFDEG=3]
Errors are peak-relative: max|f - ref| / max|ref| per polarization, worst of the two reported."""
import glob, json, os, sys
import numpy as np
d, out = sys.argv[1:3]; refdeg = sys.argv[3] if len(sys.argv) > 3 else '3'
runs = {}
for f in sorted(glob.glob(d+'/*.json')):
    r = json.load(open(f)); tag, variant = os.path.basename(f)[:-5].split('__'); base, deg = tag.rsplit('_p', 1)
    if r['error']: runs.setdefault(base, {})[(deg, variant)] = dict(error=r['error']); continue
    z = np.load(f[:-5]+'.npz'); runs.setdefault(base, {})[(deg, variant)] = dict(r=r, f=z['fields'], pol=z['pol'], inc=z['theta_inc_deg'], scat=z['theta_scat_deg'])
def diff(a, b): return max(float(np.max(abs(a['f'][a['pol'] == p]-b['f'][b['pol'] == p]))/np.max(abs(b['f'][b['pol'] == p]))) for p in ('VV', 'HH'))
def cond(x): return max(v['condition'] for v in x['r']['gate'].values())
rows = []
print('%-18s | %-9s | %-47s | %-47s | used gate(std/abs)' % ('case', 'ref agree', 'P1 error vs P%s ref: std abs/both core outer' % refdeg, 'P1 condition: std both core outer'))
for base, v in runs.items():
    if base.startswith('bi_'): continue
    errs = {k: x['error'][:90] for k, x in v.items() if 'error' in x}
    if errs: print(base, 'ERRORS', errs)
    ra, rb = v.get((refdeg, 'flip_both')), v.get((refdeg, 'standard'))
    if not ra or not rb or 'error' in ra or 'error' in rb: continue
    row = dict(case=base, reference_agreement=diff(rb, ra), ref_condition=dict(standard=cond(rb), flip_both=cond(ra)), error={}, error_vs_standard_ref={}, condition={}, used=None, gate={})
    for name in ('standard', 'absorbing', 'flip_both', 'flip_core', 'flip_outer'):
        x = v.get(('1', name))
        if x and 'error' not in x:
            row['error'][name] = diff(x, ra); row['error_vs_standard_ref'][name] = diff(x, rb); row['condition'][name] = cond(x); row['gate'][name] = x['r']['gate_passed']
            if name == 'absorbing': row['used'] = x['r']['used']; row['absorbing_equals'] = 'flip_both' if ('1', 'flip_both') in v and x['r']['sha'] == v[('1', 'flip_both')]['r']['sha'] else 'standard' if x['r']['sha'] == v[('1', 'standard')]['r']['sha'] else 'neither'
    rows.append(row); e = row['error']; c = row['condition']; g = lambda dct, k: dct.get(k, dct.get('absorbing', float('nan')) if k == 'flip_both' else float('nan'))
    print('%-18s | %9.1e | %11.1e %11.1e %11.1e %11.1e | %11.1e %11.1e %11.1e %11.1e | %s %s %s' % (base, row['reference_agreement'], g(e, 'standard'), g(e, 'flip_both'), g(e, 'flip_core'), g(e, 'flip_outer'),
          g(c, 'standard'), g(c, 'flip_both'), g(c, 'flip_core'), g(c, 'flip_outer'), row['used'], row.get('absorbing_equals'), row['gate'].get('standard')))
bi = []
print('\nbistatic: case variant | reciprocity error | scattered/extinction per incidence (1 = lossless balance, <1 = absorption) | difference from flip_both')
for base, v in runs.items():
    if not base.startswith('bi_'): continue
    for (deg, name), x in sorted(v.items()):
        if 'error' in x: print(base, name, x['error'][:100]); continue
        res = dict(case=base, variant=name, reciprocity={}, ratio={})
        for p in ('VV', 'HH'):
            m = x['pol'] == p; inc = np.round(x['inc'][m]).astype(int) % 360; sc = np.round(x['scat'][m]).astype(int) % 360; f = x['f'][m]; table = {(i, s): val for i, s, val in zip(inc, sc, f)}
            worst = 0.
            for (i, s), val in table.items():
                other = table.get((s, i))  # look-angle convention: transmitter and receiver exchange places
                if other is not None: worst = max(worst, abs(val-other))
            res['reciprocity'][p] = float(worst/np.max(abs(f))); ratios = []
            for i in sorted(set(inc)):
                a = np.array([table[(i, s)] for s in sorted(set(sc))])/(-4j); fwd = table[(i, (i+180) % 360)]/(-4j); ratios.append(float(np.mean(abs(a)**2)/(-fwd.real)))
            res['ratio'][p] = [min(ratios), max(ratios)]
        ref = v.get((deg, 'flip_both')); res['difference_from_flip_both'] = diff(x, ref) if ref and 'error' not in ref else None; res['condition'] = cond(x); bi.append(res)
        print('%-22s %-10s | %.1e %.1e | VV %.6f..%.6f HH %.6f..%.6f | %s | cond %.1e' % (base, name, res['reciprocity']['VV'], res['reciprocity']['HH'], *res['ratio']['VV'], *res['ratio']['HH'], '%.1e' % res['difference_from_flip_both'] if res['difference_from_flip_both'] is not None else '-', res['condition']))
json.dump(dict(same_polygon=rows, bistatic=bi), open(out, 'w'), indent=1)
