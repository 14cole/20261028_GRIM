"""Coverage summary: per case, complex fields of main / PR #66 / combined (flags off and on) compared bitwise and against dense LU of main.
usage: covsum.py COV_DIR OUT.json"""
import glob, hashlib, json, os, sys
import numpy as np
d, out = sys.argv[1:3]; cases = sorted({os.path.basename(f).split('__')[0] for f in glob.glob(d+'/*__dense.json')})
def load(case, tag):
    j, z = '%s/%s__%s.json' % (d, case, tag), '%s/%s__%s.npz' % (d, case, tag)
    if not os.path.exists(j): return None
    r = json.load(open(j))
    if r.get('error') or not os.path.exists(z): return dict(error=r.get('error') or 'no fields', meta=r)
    with np.load(z) as f: arrays = {k: f[k] for k in f.files}
    return dict(error=None, meta=r, arrays=arrays, sha=hashlib.sha256(b''.join(arrays[k].tobytes() for k in sorted(arrays))).hexdigest())
def rel(a, b):
    worst = 0.
    for k in a:
        if a[k].dtype.kind in 'fc' and k in b and a[k].shape == b[k].shape: worst = max(worst, float(np.max(np.abs(a[k]-b[k]))/max(np.max(np.abs(b[k])), 1e-300)))
    return worst
rows = []; TAGS = ('main', 'p66', 'comb', 'main_both', 'comb_both')
for c in cases:
    ref = load(c, 'dense'); r = {t: load(c, t) for t in TAGS}; row = dict(case=c, dofs=ref['meta'].get('dofs') if ref else None, missing=[t for t in TAGS if r[t] is None], errors={t: r[t]['error'] for t in TAGS if r[t] and r[t]['error']})
    ok = {t: v for t, v in r.items() if v and not v['error']}
    if 'main' in ok:
        row.update(backend=ok['main']['meta'].get('backend'), operators=ok['main']['meta'].get('operators'), inverse_rank=ok['main']['meta'].get('inverse_rank'), max_rank=ok['main']['meta'].get('max_rank'))
        for t in ('p66', 'comb'):
            if t in ok: row[t+'_bitwise'] = ok[t]['sha'] == ok['main']['sha']; row[t+'_max_rel_diff'] = rel(ok[t]['arrays'], ok['main']['arrays'])
        if ref and not ref['error']: row['main_vs_dense'] = rel(ok['main']['arrays'], ref['arrays'])
        for k in ('retained_bytes', 'coefficients', 'inverse_rank', 'max_rank', 'factorizations', 'fallback', 'operators'):
            row['same_'+k] = all(ok[t]['meta'].get(k) == ok['main']['meta'].get(k) for t in ('p66', 'comb') if t in ok)
    if 'main_both' in ok and 'comb_both' in ok:
        row['both_bitwise'] = ok['comb_both']['sha'] == ok['main_both']['sha']
        if ref and not ref['error']: row['both_vs_dense'] = rel(ok['comb_both']['arrays'], ref['arrays'])
    for t in ('main', 'p66', 'comb', 'main_both', 'comb_both'):
        if t in ok: row['peak_'+t] = ok[t]['meta'].get('peak_mib'); row['seconds_'+t] = ok[t]['meta'].get('seconds')
    rows.append(row)
json.dump(rows, open(out, 'w'), indent=1)
n = len(rows); full = [r for r in rows if not r['missing'] and not r['errors']]
print('cases', n, 'complete', len(full), '| p66 bitwise', sum(bool(r.get('p66_bitwise')) for r in rows), '| comb bitwise', sum(bool(r.get('comb_bitwise')) for r in rows), '| flags-on comb==main bitwise', sum(bool(r.get('both_bitwise')) for r in rows))
print('compressed backends:', sorted({str(r.get('backend')) for r in rows}))
print('worst main vs dense: %.2e | worst flags-on vs dense: %.2e' % (max((r.get('main_vs_dense', 0) for r in rows)), max((r.get('both_vs_dense', 0) for r in rows))))
for r in rows:
    flag = [k for k in ('p66_bitwise', 'comb_bitwise', 'both_bitwise') if r.get(k) is False] + [k for k in r if k.startswith('same_') and r[k] is False]
    if flag or r['missing'] or r['errors']: print('  ', r['case'], flag, r['missing'], {k: str(v)[:90] for k, v in r['errors'].items()}, r.get('p66_max_rel_diff'), r.get('comb_max_rel_diff'))
