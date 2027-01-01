"""Recompute each exact tensor-layer control and expose all field errors."""
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
import csv

import numpy as np

from .rocket_report import read
from .transformed_layer import CASES,CENTER,problem,compare


ROOT = Path('results')


def key(r):
    return (r['name'],r['mode'],r['depth'],r['mono'])


def trial(r):
    mode = f"L{r['mode']}" if r['mode'].isdigit() else r['mode']
    return f"{r['name']}-{mode}-{r['depth']}-"+('M' if r['mono'] else 'B')


def inputs(name,count=None):
    rows = read(ROOT/(name+'.jsonl'))
    assert (count is None or len(rows)==count) and len(rows)==len(set(map(key,rows)))
    return rows


def check(r):
    assert CASES[r['name']]==(r['ghz'],r['thickness'],r['scale'],r['twist'])
    _,_,y = problem(r['name'],r['mono'])
    x = np.array(r['fields']).view(complex)
    assert np.isfinite(x).all() and x.shape==y.shape
    np.testing.assert_allclose(y,np.array(r['control']).view(complex),atol=1.e-13)
    s = compare(x,y,r['mono'])
    for k,v in s.items():
        if k!='misses':
            np.testing.assert_allclose(v,r['scores'][k],rtol=1.e-8,atol=1.e-10)
    return s


def render(public,extra,depth_check=False):
    if depth_check and not extra:
        raise ValueError('Select --public --extra with --depth-check')
    if extra and not public:
        raise ValueError('Select --public with --extra')
    by_file = {'tensor_shell':inputs('tensor_shell',24)}
    expect = {(n,m,d,c) for n in CASES for m,d,c in
              [('1',1,False),('2',1,False),('2',2,False),('2',1,True)]}
    assert set(map(key,by_file['tensor_shell']))==expect
    if public:
        by_file.update(tensor_coating=inputs('tensor_coating',2),
                       tensor_plans=inputs('tensor_plans',12))
        assert set(map(key,by_file['tensor_plans']))==set(product(CASES,('survey','standard'),(1,),(False,)))
    if extra:
        by_file['tensor_fitted'] = inputs('tensor_fitted')
    if depth_check:
        by_file['tensor_depth_plan'] = inputs('tensor_depth_plan',12)
        by_file['tensor_depth'] = inputs('tensor_depth',6)
        for kind,names in [('tensor_depth_plan',CASES),('tensor_depth',('long','short','plain'))]:
            assert set(map(key,by_file[kind]))=={(n,m,d,False) for n in names
                                               for m,d in (('standard',2),('fine',1))}
    planned = ('tensor_plans','tensor_depth_plan')
    plans = sum([v for k,v in by_file.items() if k in planned],[])
    rows = sum([v for k,v in by_file.items() if k not in planned],[])
    cpu, = {r['cpu'] for r in rows+plans}
    assert len(set(map(key,rows)))==len(rows)
    assert all(r['threads']==1 and r['system']=='linux' for r in rows+plans)
    lines = ['# Anisotropic coatings with an exact exterior field','',
        'Start with a conducting sphere of radius 100 mm and a scalar layer with '
        'relative ε = 2.72 − 0.08i and μ = 1.15 − 0.02i in virtual space. '
        'The [change of coordinates](../METHOD.md#spatial-tensors-on-the-fitted-layer) '
        'leaves the air unchanged. It maps the *physical* 100 mm core to a virtual '
        'radius b − s d for physical outer radius b and thickness d. '
        'The dimensionless rotation shear is t. The transformed electric and magnetic laws '
        'are evaluated at prism quadrature points in world axes. '
        f'The center is {tuple(CENTER.tolist())} m. Recompute the exact four complex fields '
        'from the [supplied coefficients](../orchestration/reviews/UPD-264/exact.py).','',
        '| Profile | GHz | d mm | s | t | Virtual core mm |',
        '|:---|---:|---:|---:|---:|---:|']
    for n,(g,d,s,t) in CASES.items():
        lines.append(f"| {n} | {g:g} | {1000*d:g} | {s:g} | {t:g} | {100.+1000*d*(1.-s):.5g} |")
    lines += ['','## Two tests of the material matrix','',
        'L1 and L2 fix the angular triangulation at one or two uniform subdivisions of the '
        'icosahedron and preserve enclosed volume by a common radial scale. A sparse LU '
        'eliminates the private edges. Substitute back into the uncondensed equations. '
        'Survey and standard use the public solver on a third subdivision with no volume '
        'adjustment. Construct offsets, remesh and retain private edges in the linear system. '
        'The number before M or B is the number of intervals in depth. M is four monostatic '
        'directions. B is 168 bistatic directions with the transmitter at 23° azimuth and '
        '17° elevation. See [direction arrays](../checks/tensor_cases.py).','',
        f'Linux x64 on {cpu}, one worker at reduced priority sharing a four-core quota with '
        'a larger job. Wall time includes mesh and reference construction. CPU time is '
        'process time without descheduling. MiB is peak process RSS. A dash in sectors '
        'means the direct Schur experiment.','',
        '| Trial | Unknowns | Sectors | Wall s | CPU s | MiB | Residual | Quadrature sites |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|']
    scores,warnings = [],[]
    with (ROOT/'tensor_shell_misses.csv').open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('trial az_deg el_deg pol weak signed_dB absolute_m'.split())
        for r in rows:
            tag = trial(r)
            if r['case']=='refused':
                warnings.append(f"* {tag} refused after {r['seconds']:.2f} s at {r['peak_MiB']:.1f} MiB. {r['reason']}")
                continue
            assert r['case']=='tensor'
            d = r['details']
            p = d.get('prisms',d)
            if 'prisms' in d:
                assert 'tensor_check' in p and 'depth_check' not in p
                assert any('tensor coating' in a for a in d['alerts'])
                warnings.extend(f'* {tag}. {a}' for a in d['alerts'])
            sites = sum(a['sites'] for a in p['tensor_intervals'])
            assert sites==18*p['cells']
            err = d['residual'] if 'residual' in d else d['relative_residual']
            lines.append(f"| {tag} | {d['dof']:,} | {d.get('sectors','–')} | {r['wall']:.2f} | "
                         f"{r['cpu_s']:.2f} | {r['peak_MiB']:.1f} | {err:.4g} | {sites:,} |")
            s = check(r)
            scores.append(f"| {tag} | {s['above_floor']} | {s['pct_1dB']:.3f}% | {s['over_3dB']} | "
                       f"{s['worst_dB']:.5g} | {s['looks']-s['above_floor']} | {s['weak_over_3dB']} | "
                       f"{s['weak_worst_dB']:.5g} | {s['zeros']} | {s['max_leakage_m']:.5g} | "
                       f"{s['all_complex_peak']:.5g} |")
            for v in s['misses']:
                w.writerow([tag,v['az'],v['el'],v['channel'],int(v['weak']),v['dB'],v['delta_m']])
    lines += ['','## Every channel','',
        'Split at −40 dB of peak. For ideal zeros below 10⁻¹² of peak use absolute leakage '
        'in meters. ΔF is the largest absolute complex error divided by the peak series amplitude. '
        '[Every nonzero miss over 1 dB](tensor_shell_misses.csv).','',
        '| Trial | Band | ≤1 dB | >3 | Worst dB | Weak | >3 | Weak dB | Zeros | Leakage m | ΔF |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*scores]
    if plans:
        lines += ['','## Preflight','',
                  'Actual wall seconds and peak RSS for planning. Later columns are estimates.','',
                  '| Trial | Wall s | MiB | Unknowns | Sectors | RAM GB | Solve s |',
                  '|:---|---:|---:|---:|---:|---:|---:|']
        for r in plans:
            tag = trial(r)
            if r['case']=='refused':
                warnings.append(f"* Plan {tag} refused after {r['seconds']:.2f} s "
                                f"at {r['peak_MiB']:.1f} MiB. {r['reason']}")
                continue
            d = r['details']
            lines.append(f"| {tag} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | {d['dof']:,} | "
                         f"{d['sectors']} | {d['estimated_bytes']/1.e9:.3f} | {d['estimated_seconds']:.1f} |")
    if warnings:
        lines += ['','## Warnings and refusals','',*warnings]
    lines += ['','## Reproduce','',
              'Use '+', '.join(f'[{key}]({key}.jsonl)' for key in by_file)+' to repeat the offline comparisons.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
              'python -m unittest checks.test_prism_laws checks.test_prism_inputs']
    for file,group in by_file.items():
        lines.append('(')
        for r in group:
            args = ' --mono' if r['mono'] else ''
            if file in planned:
                args += ' --plan'
            lines.append(f"  nice -n 19 python -m checks.transformed_layer {r['name']} {r['mode']} "
                         f"{r['depth']}{args} || exit")
        lines.append(') >results/'+file+'.jsonl')
    lines += ['python -m checks.transformed_layer_report'+(' --public' if public else '')+
              (' --extra' if extra else '')+(' --depth-check' if depth_check else ''),'~~~','']
    (ROOT/'TENSOR_SHELL.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--public',action='store_true')
    p.add_argument('--extra',action='store_true')
    p.add_argument('--depth-check',action='store_true')
    render(**vars(p.parse_args()))
