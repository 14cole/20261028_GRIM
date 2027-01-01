"""Choose the candidate resolution before opening the extra triaxial cases."""
from argparse import ArgumentParser
import csv
import math

import numpy as np

from .ellipsoid import KA,STUDY,RESERVED,target
from .ellipsoid_depth import cases,selection,DEPTHS
from .ellipsoid_report import legend,fit,write_misses,label,counts
from .electrical_cells import result
from .krylov_report import ROOT,read,field


def measure(r,sink,tag):
    k = r['kind']
    assert r['system']=='linux' and r['threads']==1 and r['ka']==KA and not r['mono']
    y,_ = target(k)
    x,a,b = [field(r,key) for key in ('values','coarse','fine')]
    assert all(t.shape==y.shape==(168,4) and np.isfinite(t).all() for t in (x,a,b))
    d = r['detail']
    assert d['method']=='volume'
    c = d['coarser']
    p,q = max(c['shape']),max(d['shape'])
    assert q==math.ceil(1.6*p) and p==d['volume_resolution']['base_cells']
    z,accepted = fit(a,b,p,q)
    np.testing.assert_allclose(x,z,rtol=0.,atol=1.e-13*abs(b).max())
    assert accepted==('extrapolation_scale' in d)
    score = result(x,y,b,a)
    for key,value in r['score'].items():
        np.testing.assert_allclose(score[key],value,rtol=1.e-9,atol=1.e-10)
    write_misses(sink,k,f'{p}+{q}',tag,score)
    row = (f"| {k} | {tag} | {p}+{q} | {c['mean_thickness_cells']['body']:.3f} | "
           f"{d['dof']} | {r['wall']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | "
           f"{score['pct_1dB']:.2f} | {label(score)} | {counts(score)} | "
           f"{score['flags']} | {score['quiet']}/{score['quiet_weak']} | "
           f"{score['all_complex_peak']:.4g} |")
    return p,row,score


HEADER = [
    '| body | rule | grids | depth | unknowns | wall s | CPU s | MiB | main % in 1 dB | worst dB | over 3 dB | flags | quiet | ΔF |',
    '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']


def run(public):
    control = read(ROOT/'ellipsoid_control.jsonl')
    trials = read(ROOT/'ellipsoid_depth.jsonl')
    order = cases()
    assert [r['kind'] for r in control]==list(STUDY)
    assert [(r['kind'],r['n']) for r in trials]==order
    rows = read(ROOT/'ellipsoid_public.jsonl') if public else []
    host = control[0]
    assert all(r['cpu']==host['cpu'] for r in control+trials+rows)
    text = [
        '# Resolving the shortest dimension of a volume','',
        'For each [tilted ellipsoid](ELLIPSOIDS.md) define H = 2 × volume / surface '
        'area of the input skin. The mean thickness H is computed from the mesh '
        'before any cell filling. Use at least 16 cells across the widest side '
        'of the bounding box. Round up to obtain at least the indicated number '
        'of cells per H. Repeat with 1.6 times the number of cells along the '
        'widest axis, rounded up. Apply the usual linear extrapolation. '
        'Both direct fields and the final amplitude are retained in each record. '
        'Even for isotropic examples use tensor input and explicitly select '
        '`volume_extrapolate=true` to exercise automatic volume resolution.','',
        f"Linux x64, {host['cpu']}, NumPy {host['numpy']}, SciPy {host['scipy']}. "
        'One worker on a shared four-core quota, one process per row. '
        'Measure both grids, report the actual coarse cells per H and the '
        'finer unknown count. Evaluate all four channels at 168 bistatic '
        'directions. Main and weak pairs split at −40 dB relative to reference '
        'peak. Report maximum complex error relative to peak (ΔF), including '
        'numerical zeros. A quiet miss exceeds 3 dB with no local complex '
        'grid-change flag. See [every miss over 1 dB](depth_misses.csv).','',
        '## Controlled comparison','',
        'Closest uses the original nearest-facet rule with one cell per H '
        'before applying the minimum. Numbers following gradient are the '
        'candidate limits tested with centered differences of the fill '
        'fraction. Evaluate each distinct pair of grids once.','',*HEADER]
    with (ROOT/'depth_misses.csv').open('w',encoding='utf-8',newline='') as stream:
        sink = csv.writer(stream,lineterminator='\n')
        sink.writerow(('body','grid','rule','az_deg','el_deg','channel','weak','signed_dB','error_m'))
        summary = {t:[] for t in ('closest',*DEPTHS)}
        for r in control:
            k = r['kind']
            choice = selection(k)
            p,line,s = measure(r,sink,'closest')
            assert p==choice[1] and r['method']=='solver' and r['n']==0
            text.append(line)
            summary['closest'].append(s)
            for n in dict.fromkeys(choice.values()):
                hit = trials[order.index((k,n))]
                matches = [d for d,value in choice.items() if n==value]
                tag = 'gradient '+','.join(map(str,matches))
                p,line,s = measure(hit,sink,tag)
                assert p==n and hit['method']=='gradient'
                text.append(line)
                for d in matches:
                    summary[d].append(s)
        text += [
            '','## Worst individual returns in the selection set','',
            '| rule | main worst dB | weak worst dB | over 3 dB | quiet |',
            '|---|---:|---:|---:|---:|']
        for tag,values in summary.items():
            assert len(values)==len(STUDY)
            a,b,c,d = [sum(v[key] for v in values) for key in
                       ('over_3dB','weak_over_3dB','quiet','quiet_weak')]
            text.append(f"| {tag} | {max(v['worst_dB'] for v in values):.5g} | "
                        f"{max(v['weak_worst_dB'] for v in values):.5g} | {a}/{b} | {c}/{d} |")
        if public:
            check_public(rows,sink,text,order,trials)
    text += [
        '','## Repeat from the tool directory','',
        'Use `scratch/base` from the [interface experiment](INTERFACE.md) '
        'to freeze the old grid choice. The area experiment is unnecessary.','',
        '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        '(','  export PYTHONPATH="$PWD/scratch/base:$PWD"',
        '  for k in '+' '.join(STUDY)+'; do',
        '    nice -n 19 python -P -m checks.ellipsoid "$k" 0 || exit',
        '  done >results/ellipsoid_control.jsonl',
        f'  for i in {{0..{len(order)-1}}}; do',
        '    nice -n 19 python -P -m checks.ellipsoid_depth "$i" || exit',
        '  done >results/ellipsoid_depth.jsonl',')']
    if public:
        text += [
            'for k in '+' '.join(STUDY|RESERVED)+'; do',
            '  nice -n 19 python -m checks.ellipsoid "$k" 0 || exit',
            'done >results/ellipsoid_public.jsonl']
    text += ['python -m checks.ellipsoid_depth_report'+(' --public' if public else ''),'```','']
    (ROOT/'CELL_DEPTH.md').write_text('\n'.join(text),encoding='utf-8')


def check_public(rows,sink,text,order,trials):
    assert [r['kind'] for r in rows]==list(STUDY|RESERVED)
    text += [
        '','## Installed rule and additional cases','',
        'Choose at least four cells per H at standard quality. In the controlled '
        'set it is the least expensive tested depth that meets both the main '
        'and weak 3 dB limits on all six bodies. Use the centered fraction '
        'gradient only with a single material against air, a known bound '
        'on internal index and internal electrical size at most 0.5. Here '
        'each run uses the installed automatic grid. The final three triaxial '
        'bodies were set aside before testing this selection.','',*legend(RESERVED),
        '',*HEADER]
    err = 0.
    for r in rows:
        name = r['kind']
        p,line,s = measure(r,sink,'public')
        d = r['detail']['volume_resolution']
        assert d['automatic'] and d['depth_target']==4 and d['interface_normal']=='fraction_gradient'
        assert r['method']=='solver' and r['n']==0 and p==selection(name)[4]
        text.append(line)
        if name in STUDY:
            other = trials[order.index((name,p))]
            for key in ('values','fine','coarse'):
                y = field(other,key)
                err = max(err,float(abs(field(r,key)-y).max()/abs(y).max()))
    assert err<1.e-8
    text += ['',f'The maximum discrepancy from the matched pilot at the chosen '
             f'depth was {err:.4g} relative to peak. This checks implementation '
             'agreement, including the two underlying fields. The independent '
             'test is the comparison with the static solution in the table.']


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--public',action='store_true')
    run(**vars(p.parse_args()))
