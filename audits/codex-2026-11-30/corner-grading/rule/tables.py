"""Create concise tables from analyze.py output. Errors are fractions of the reference peak."""
import json
from pathlib import Path
from statistics import median
root=Path(__file__).resolve().parent
d=json.loads((root/'summary.json').read_text())
out=['# Measured wedge errors','',
     'Error entries are the worse of TE and TM, over 180 angles, compared to the finest nominally uniform-input P3 mesh with shipping endpoint grading. An input-equal comparison uses the same requested number of pieces on each original edge as the two-layer graded mesh. Actual counts are saved in summary.json.','',
     '| Geometry / GHz / order | Base | Equal-count uniform | L2 q=.25 | L2 q=.45 | L2 q=.65 | L3 q=.45 | Tip-only L2 q=.45 | L4 q=.30 |',
     '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
scenarios=sorted(d,key=lambda k:(float(k.split('_')[1]),int(k[1:].split('_')[0])))
def cell(row,name):
    if name not in row:return '—'
    if row[name]['status']!='pass':return 'timeout/fail'
    return format(max(row[name]['error']),'.3g')
for f in scenarios:
    rows=d[f]['cases']
    for p in [1,2,3]:
        if f'p{p}_plain' not in rows:continue
        cols=[cell(rows,f'p{p}_{method}') for method in ['plain','equal2','grad25','grad45','grad65','grad45l3','tip45','deeper']]
        out.append('| '+f'{f} / P{p} | '+' | '.join(cols)+' |')
out+=['','## Uniform asymptotic rate','','The prediction here is the primal/adjoint product h^(2ν) for a far-field linear functional. The observed rate uses consecutive field differences on truly uniform P3 meshes at 48, 96 and 192 elements/edge. Reference uncertainty is empirical.','',
     '| Nominal angle | Smallest exponent ν | Predicted order 2ν | Measured TE | Measured TM | Uniform extrapolation vs finest stock P3, max | Last stock P3 change, max |', '|---|---:|---:|---:|---:|---:|---:|']
for f in scenarios:
    z=d[f]; c=z['uniform_convergence']
    if not c:continue
    out.append('| '+f+' | '+' | '.join(f'{q:.5g}' for q in [c['local_min_lambda'],c['predicted_symmetric_galerkin_rate'],*c['measured_field_rate'],max(z['reference_disagreements']['raw_extrapolated']),max(z['reference_disagreements']['p3_ref96'])])+' |')
out+=['','## Local predictor experiment','','For each target the two entries are realized unknowns per polarization and observed worst complex-field error.','',
     '| Wedge | P1, 1e−3 | P2, 1e−3 | P3, 1e−3 | P2, 1e−4 | P3, 1e−4 |','|---|---:|---:|---:|---:|---:|']
for f in scenarios:
    rows=d[f]['cases']; cols=[]
    for p,t in [(1,3),(2,3),(3,3),(2,4),(3,4)]:
        v=rows.get(f'p{p}_pred1e-{t}')
        cols.append(f"{v['n']} / {max(v['error']):.3g}" if v and v['status']=='pass' else '—')
    if any(c!='—' for c in cols):out.append('| '+f+' | '+' | '.join(cols)+' |')
out+=['','## Interleaved equal-count timing control','','Three independent processes per route, sharing no same-affinity rule trials. The two inputs use the same number of submitted panels per edge and the same native end grading. Time covers .geo read through .grim field write. Ratios from the large screening grid are not suitable timing benchmarks because jobs in that grid may overlap.','',
      '| Order, 35° at 4.2 GHz | Route | Actual panels | Med. s | Range, s | Med. peak RSS, MiB | Worst fractional field error | Max. cond., TE / TM |','|---|---|---:|---:|---:|---:|---:|---:|']
for p in [1,2,3]:
  for route in ['equal','grad']:
    rows=d['w35_4.2']['cases']
    group=[rows[k] for i in range(1,4) if (k:=f'p{p}_pair{route}{i}') in rows]
    if len(group)!=3:continue
    vals=[q['seconds'] for q in group]
    assert all(q['panels']==group[0]['panels'] and q['error']==group[0]['error'] for q in group)
    row=group[0]
    out.append('| '+f"P{p} | {route} | {row['panels']} | {median(vals):.3f} | {min(vals):.3f}–{max(vals):.3f} | {median(q['rss_mib'] for q in group):.1f} | {max(row['error']):.3g} | {row['conditions']['VV']:.1f} / {row['conditions']['HH']:.1f} |")
(root/'TABLES.md').write_text('\n'.join(out)+'\n')
