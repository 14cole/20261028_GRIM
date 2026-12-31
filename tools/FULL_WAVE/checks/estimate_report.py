"""Calibrate the effect of matrix size on current in-memory PEC timelines."""
from argparse import ArgumentParser
from math import exp,log
from pathlib import Path
from statistics import mean,median

from fullwave.forecast import effective_size,pec_scale,axial_size
from .rocket_report import read


def fit(rows):
    x = [log(v['size']/6000.) for v in rows]
    y = [log(v['actual']/v['old']) for v in rows]
    center,mid = mean(x),mean(y)
    slope = sum((u-center)*(v-mid) for u,v in zip(x,y))/sum((u-center)**2 for u in x)
    return exp(mid-center*slope),slope


def record(path):
    source = Path(path).stem
    for r in read(path):
        d = r.get('details',{})
        algo = d.get('algorithm')
        if algo not in ('dense','axial'):
            continue
        assert r['threads']==4 and d['estimated_disk_bytes']==0
        assert r['options'].get('quality','standard')=='standard'
        size = effective_size(d['sizes'])
        estimate = d['estimated_seconds']
        base = estimate/d.get('in_core_time_scale',1.)
        scale = pec_scale(algo,d['sizes'])
        if source=='keel':
            assert abs(scale-d.get('in_core_time_scale',1.))<1.e-12
        kind = {'keel':'new','wedge':'reserved'}.get(r['name'],'fit')
        yield dict(original=r,source=source,kind=kind,size=size,old=base,
                   actual=r.get('wall_s',r['seconds'])-d['mesh_seconds'],pred=base*scale,
                   cpu=r['cpu'],algo=algo,label=r.get('method',r['name']))


def write(files):
    rows = [v for f in files for v in record(f)]
    out = ['# How long a metal sweep takes after meshing','',
        f"Linux x64, {rows[0]['cpu']}. Four-core quota, four native and BLAS threads. "
        'Each solver ran in a fresh process, without concurrent solves. Compare wall '
        'time after meshing and before writing to disk. MiB gives process peak RSS. '
        'The estimate keeps the [original work model](FORECAST.md), with a factor '
        'for standard in-memory monostatic PEC on long objects. It scales the time '
        'for the surface operations, excluding optional checks and mesh preparation. '
        'No storage limits or tolerances change.','',
        'The fit uses the isolated [matched comparison](MATCHED.md) and the rocket '
        'and asymmetric wedge from the [crossover](CROSSOVER.md). The mirrored wedge '
        'is reserved from fitting. Its timing discrepancies motivated this work. '
        'The keel is a new tapered body with one mirror plane, timed after the fit. '
        'See [the coordinates](../checks/crossover.py). Use 360 directions for each '
        'run. The time check uses the same input and result as the error measurement.','',
        'Let s be the sum of cubed distinct sector sizes divided by the sum of their '
        'squares. Fit log(actual/base) by ordinary least squares in log(s/6000). '
        'Use exp(intercept) and slope as c and p. Round both to two decimals. '
        'Clamp c (s/6000)ᵖ to [0.45, 1]. This limits extrapolation to other sizes. '
        'On a fresh timing set the least-squares coefficients can change. The tables '
        'use the published function in [forecast.py](../fullwave/forecast.py).','',
        '| Solver | Jobs | Fitted c | Fitted p |',
        '|:---|---:|---:|---:|']
    for alg in ('dense','axial'):
        selected = [v for v in rows if v['kind']=='fit' and v['algo']==alg]
        a,b = fit(selected)
        out.append(f'| {alg} | {len(selected)} | {a:.6f} | {b:.6f} |')
    out.extend(['','## Prediction error','',
        'Absolute percentage error is measured relative to actual elapsed time. '
        'Use as a planning aid, especially when the available cores, SIMD width, '
        'BLAS, other CPU load or geometry differ.','',
        '| Group | Runs | Median base | Median new | Maximum base | Maximum new |',
        '|:---|---:|---:|---:|---:|---:|'])
    for key in ('fit','reserved','new','all'):
        group = [v for v in rows if key=='all' or v['kind']==key]
        if group:
            a,b = [[abs(v[k]/v['actual']-1.) for v in group] for k in ('old','pred')]
            out.append(f"| {key} | {len(group)} | {median(a):.1%} | {median(b):.1%} | "
                       f"{max(a):.1%} | {max(b):.1%} |")
    out.extend(['','For the matched data compare VV and HH to the finer control. For other '
        'bodies compare all nonzero channels to the dense solve on the identical current '
        'basis. The latter comparison tests the factorization and reconstruction. A '
        'zero error in a control row has no physical significance. Weak is below −40 dB '
        'of the control peak.','',
        '| Group | Source | Label | GHz | Algorithm | Effective size | Base s | New s | Actual s | New / actual | MiB | Worst dB | Weak worst dB | Residual |',
        '|:---|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for v in rows:
        assert v['cpu']==rows[0]['cpu']
        r = v['original']
        out.append(f"| {v['kind']} | {v['source']} | {v['label']} | {r['ghz']:g} | {v['algo']} | "
                   f"{v['size']:,.0f} | {v['old']:.2f} | {v['pred']:.2f} | {v['actual']:.2f} | "
                   f"{v['pred']/v['actual']:.3f} | {r['peak_MiB']:.1f} | {r['worst_dB']:.4g} | "
                   f"{r['weak_worst_dB']:.4g} | {r['details']['relative_residual']:.3g} |")
    fresh = [v for v in rows if v['source']=='keel']
    if fresh:
        out.extend(['','## New single-mirror keel','',
            'Each pair uses the same input cut at elevation 13°. The ratio divides dense time '
            'by axial time, including mesh generation. The rule uses geometry and matrix sizes. '
            'It does not select the smaller prediction in the table.','',
            '| GHz | Size | Sectors | Rule | Faster | Time ratio | ΔF / peak | Alerts |',
            '|---:|---:|---:|:---|:---|---:|---:|:---|'])
        for v in fresh:
            if v['algo']!='axial':
                continue
            r = v['original']
            d = r['details']
            comp = next(a['original'] for a in fresh if a['algo']=='dense' and a['original']['ghz']==r['ghz'])
            assert comp['details']['sizes']==d['sizes']
            ratio = comp['wall_s']/r['wall_s']
            chosen = 'axial' if axial_size(d['sizes'],r['options']['leaf_size']) else 'dense'
            flags = comp['details']['alerts']+d['alerts']
            out.append(f"| {r['ghz']:g} | {d['dof']:,} | {d['sectors']} | {chosen} | "
                       f"{'axial' if ratio>1. else 'dense'} | {ratio:.3f}× | {r['relative_complex_peak']:.4g} | "
                       f"{' / '.join(flags) or '–'} |")
    out.extend(['','## Reproduce from tools/FULL_WAVE','',
        'Use the two linked experiments for the first input files. For a replay without '
        'additional sweeps run the last line.','',
        '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4'])
    if fresh:
        out.append('(')
        for v in fresh:
            r = v['original']
            out.append(f"  python -m checks.crossover keel {r['ghz']:g} {v['algo']} --rims || exit")
        out.append(') >results/keel.jsonl')
    out.extend(['python -m checks.estimate_report '+' '.join(files),'~~~',''])
    Path('results/ESTIMATES.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='*',default=['results/matched.jsonl','results/crossover.jsonl','results/keel.jsonl'])
    write(**vars(p.parse_args()))
