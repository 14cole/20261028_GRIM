"""Validate transverse midpoint estimates on smooth surfaces and separate aircraft meshes."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np

from .rocket_report import read
from .chord import BASE,AIRCRAFT


ROOT = Path('results')


def main(air):
    cases = {'chord_analytic':BASE}
    if air:
        cases['chord_air'] = AIRCRAFT
    groups = {}
    for file,tests in cases.items():
        rows = read(ROOT/(file+'.jsonl'))
        labels = [(r['name'],r['level'],r['mode']) for r in rows]
        assert labels==[(*q,m) for q in tests for m in ('tangent','crease')]
        groups[file] = rows
    all_rows = sum(groups.values(),[])
    cpu, = {r['cpu'] for r in all_rows}
    assert all(r['system']=='linux' and r['threads']==1 and r['angle']==30. for r in all_rows)
    lines = ['# How much geometry could be missing between input vertices?','',
       'Keep the drawn mesh fixed. A second solver mesh can better follow the same triangles '
       'while missing the same curvature. This offline check estimates the possible scale of that '
       'effect from the input alone. A straight chord can also be the exact intended shape. '
       'The diagnostic cannot distinguish these possibilities.','',
       'On either side of a 30° or sharper turn, form angle-weighted vertex normals on each '
       'connected smooth fan separately. Project each chord onto the two tangent planes, '
       'giving endpoint derivatives u and v in unit chord time. A cubic Hermite curve moves '
       'its midpoint by (u − v)/8. Keep the transverse part. The tangent trial leaves corners and '
       'rims straight. The crease trial projects the derivatives along the intersection of '
       'both planes at a crease and uses the face tangent at a free edge. Neither changes '
       'any field produced by the user solver.','',
       'Check every edge midpoint against the smooth control or the finer input. '
       'Weight squared distances by a third of each incident face area. The error before and '
       'after moving each point is its distance to the closest point on the control. '
       'A displaced rim can remain on a flat end, giving zero distance both times. '
       'Local RMS is the RMS difference between predicted displacement length and original '
       'distance, including estimates in either direction. Under and worse count midpoints '
       'at which the prediction was too small and the new point was farther from the control, '
       'respectively. Use a 10⁻¹¹ m numerical allowance.','',
       f'Linux on {cpu}, four-core quota. One low-priority worker per case with other jobs '
       'running. Wall and CPU seconds cover indexing and the predictor. Peak process RSS '
       'also includes evaluating the control. These are tests of geometry alone.']
    for k,rows in groups.items():
        if k=='chord_analytic':
            lines += ['','## Analytic controls','',
                    'The can is 0.5 m long and 0.1 m in radius. The number is the number of sides. '
                    'The box has two 0.2 m sides and one 0.5 m side. The sphere and ellipsoid levels '
                    'count uniform subdivisions from an icosahedron. The radius is 0.1 m and '
                    'the ellipsoid scales the three axes by 1, 2 and 0.85. The sphere distances '
                    'are radial. The ellipsoid uses a Lagrange multiplier checked by substitution.']
        else:
            lines += ['','## Aircraft held for evaluation','',
                     'The [UT Austin PRIME inputs](PRIME.md) differ in both vertex positions and '
                     'connectivity. The CC file at small scale is the reference here. Its own row '
                     'compares CC to itself. Preselect the rules on analytic surfaces. '
                     'Hold the rules fixed for every supplied aircraft surface.']
        lines += ['','Distances in micrometers.','',
        '| Shape | Rule | Edges | Wall s | CPU s | MiB | Pred RMS | Old RMS | New RMS | Local RMS | Pred max | Old max | New max | Under | Worse |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for r in rows:
            a,b,d,e = [r[q] for q in ('original','altered','estimate','local')]
            if r['name']=='box':
                assert d['maximum_m']<1.e-14
            if r['name']=='can':
                expected = .1*(1.-np.cos(np.pi/int(r['level'])))
                np.testing.assert_allclose(a['maximum_m'],expected,atol=1.e-14)
            if r['level']=='CC':
                assert a['maximum_m']<1.e-11
            stats = [q['rms_m'] for q in (d,a,b,e)]+[q['maximum_m'] for q in (d,a,b)]
            lines.append(f"| {r['name']} {r['level']} | {r['mode']} | {r['edges']:,} | {r['wall']:.4f} | "
                      f"{r['cpu_s']:.4f} | {r['peak_MiB']:.1f} | "+
                      ' | '.join(f'{1.e6*x:.5g}' for x in stats)+f" | {r['outside']:,} | {r['worse']:,} |")
    lines += ['','## Reproduce','',
              'Raw distances and timings are in '+', '.join(f'[{k}]({k}.jsonl)' for k in groups)+'. '
              'For aircraft get the input files with the commands in [the first study](PRIME.md).','',
              '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
              'python -m unittest checks.test_chord']
    for file,tests in cases.items():
        lines += ['(',"  for args in "+' '.join("'"+n+' '+s+"'" for n,s in tests)+'; do',
                  '    for mode in tangent crease; do',
                  '      nice -n 19 python -m checks.chord $args "$mode" || exit',
                  '    done','  done',') >results/'+file+'.jsonl']
    lines += ['python -m checks.chord_report'+(' --air' if air else ''),'~~~','']
    (ROOT/'CHORD.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--air',action='store_true')
    main(p.parse_args().air)
