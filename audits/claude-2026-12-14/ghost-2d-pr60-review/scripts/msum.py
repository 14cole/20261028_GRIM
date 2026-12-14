"""Margins of the projection comparison on clean runs. usage: msum.py MDIR"""
import sys, json, glob, os
rows = []
for f in sorted(glob.glob(sys.argv[1] + '/*.json')):
    d = json.load(open(f)); p = d.get('projtrace') or {}; rej = d.get('rejections') or []
    rows.append((os.path.basename(f)[:-5], d.get('dofs'), d.get('error'), [r[:45] for r in rej], p.get('checks'), p.get('max_ratio'), p.get('max_error_over_limit'), p.get('max_round_over_limit'), p.get('error_sqrt_m_over_limit_max'), p.get('max_cancellation'), p.get('zero_rank'), p.get('max_m'), [x for x in (d.get('fallback') or []) if x], d.get('tolerances')))
fmt = lambda v: '   -   ' if v is None else '%.1e' % v
print('run | unknowns | comparisons | max diff/bound | max diff/allowance | max roundoff term/allowance | max diff*sqrt(m)/allowance | zero-rank | rejections')
for r in rows:
    print(f'{r[0]:22s} {str(r[1]):6s} {str(r[4]):5s} {fmt(r[5])} {fmt(r[6])} {fmt(r[7])} {fmt(r[8])} {str(r[10]):4s} {"PROJECTION-REJECT " if any("projection" in x for x in r[3]) else ""}{r[3] if r[3] else ""} {(r[2] or "")[:70]}')
pr = [r for r in rows if any('projection' in x for x in r[3])]
ok = [r for r in rows if r[5] is not None]
print(f'runs {len(rows)}  with projection rejections {len(pr)}  comparisons {sum(r[4] or 0 for r in rows)}  largest diff/bound {max(r[5] for r in ok):.3g}  largest roundoff term/allowance {max(r[7] for r in ok):.3g}  largest diff*sqrt(m)/allowance {max(r[8] for r in ok):.3g}')
json.dump(rows, open(os.path.join(sys.argv[1], '..', 'margins.json'), 'w'), default=str)
