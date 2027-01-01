"""Estimate volume iteration counts from electrical size before allocating the grid."""
from argparse import ArgumentParser
from pathlib import Path
import math

import numpy as np
from scipy.fft import next_fast_len

from .krylov_profile import PROBES
from .rocket_report import read
from .tensor_cases import compare
from .electrical_report import values


ROOT = Path('results')


def row(r):
    assert r['system']=='linux' and r['threads']==1 and r['case'] in ('resolution','contrast')
    if r['case']=='resolution':
        ka,eps,mu = r['ka'],complex(*r['eps']),complex(*r['mu'])
    else:
        _,ka,eps,mu,_ = PROBES[r['name']]
    phase = max(0.,ka*(abs(eps*mu)**.5-1.))
    d = r['details'] if r['case']=='resolution' else r['detail']
    y = values(r,'truth')
    x = values(r,'field' if r['case']=='resolution' else 'values')
    stats = compare(x,y,False)
    for key in ('worst_dB','weak_worst_dB','all_complex_peak'):
        np.testing.assert_allclose(stats[key],r['score'][key],atol=1.e-12)
    step = 0.
    fixed = 0.
    original = 0.
    counts = []
    for g in [d['coarser'],d]:
        n = math.prod(next_fast_len(2*s-1) for s in g['shape'])
        per = 2*(.00065+n*math.log2(n)*1.45e-8)*(1.85 if mu!=1 else 1.)
        base = 1.+g['power_plan']['samples']*math.prod(g['shape'])*1.2e-7
        step += per
        fixed += base
        counts.append(g['max_iterations'])
        budget = g.get('volume_iteration',{}).get('estimated_steps',20)
        np.testing.assert_allclose(g['estimated_seconds'],base+budget*per,rtol=1.e-8)
        original += g['estimated_seconds']+(20-budget)*per
    np.testing.assert_allclose(original,fixed+20*step,rtol=1.e-8)
    return dict(name=r['name'],n=d['shape'][0],phase=phase,step=step,fixed=fixed,old=original,
                counts=counts,cpu=r['cpu_s'],wall=r['wall'],rss=r['peak_MiB'],
                req=str(r.get('ppw','compact')),worst=stats['worst_dB'],weak=stats['weak_worst_dB'])


def fit(samples):
    x = np.array([[1.,s['phase']**2] for s in samples])
    y = np.array([s['counts'][1] for s in samples])
    return np.linalg.lstsq(x,y,rcond=None)[0]


def summarize(group,model,key):
    old = np.array([s[key] for s in group])
    new = np.array([s[model] for s in group])
    ratio = new/old
    factor = np.maximum(ratio,1/ratio)
    return (f'{np.median(factor):.3g} | {max(factor):.3g} | '
            f'{ratio.min():.3g}–{ratio.max():.3g} | {sum(factor>2)}/{len(group)}')


def write(contrast,release):
    sources = ['electrical_cells','electrical_finer','electrical_release']
    training = read(ROOT/f'{sources[0]}.jsonl')+read(ROOT/f'{sources[1]}.jsonl')
    repeated = read(ROOT/f'{sources[2]}.jsonl')
    assert len(training)==25 and len(repeated)==10
    groups = [('Calibration',training),('Automatic, same media',repeated[:5]),
              ('Automatic, other media',repeated[5:])]
    if contrast:
        high, = read(ROOT/'contrast_volume.jsonl')
        assert high['name']=='contrast' and high['method']=='compact'
        groups.append(('High contrast, COCR',[high]))
    trials = [row(r) for r in training]
    a,b = fit(trials)
    ia,ib = round(a),round(b)
    assert (ia,ib)==(2,8)
    meta = training[0]
    text = ['# Volume time forecast','',
            f"Linux x64, {meta['cpu']}. The [electrical resolution study](ELECTRICAL.md) "
            'used one native worker and one BLAS worker on a shared four-core quota. '
            'Use process CPU time as a proxy for wall time with a dedicated core. '
            'A competing load can make actual wall time much longer. Peak RSS includes '
            'the interpreter and the sphere control. Each problem solves two incident '
            'polarizations on each of two grids, checks radiated power and returns '
            'all four channels at 168 directions.','',
            'Estimate the excess center-to-edge optical phase η = π D (n − 1)/λ₀, '
            'with D the longest side of the box and n the predicted material index '
            'magnitude, floored at one. For these spheres η = k₀a (n − 1). Compute '
            'least squares against the larger of the two fine-grid iteration counts. '
            'Give each of the original 25 jobs the same weight. They use five constant '
            'media. With the intercept and quadratic coefficient rounded separately, '
            'retain the previous allowance of 20 steps as a lower limit and use the '
            'maximum of 300 steps in a single attempt as an upper limit.','',
            f'Fit {a:.5g} + {b:.5g} η². Round and take ceil({ia} + {ib} η²) before clipping. '
            'The per-product FFT timing, geometry allowance and power estimates are '
            'unchanged. This empirical estimate describes the primary attempt. '
            'Retries, sharp resonances, hidden material contrast, an elongated model '
            'or an interface occupying only a small part of the box can change it '
            'substantially. Unknown properties are omitted at planning time.','',
            '## Error of the forecast','',
            'Factor is the larger of estimate/measurement and measurement/estimate. '
            'Ratios below one are optimistic. Compare both the historical and revised '
            'estimates with process CPU time and actual elapsed time.','',
            '| Group | Estimate | Time | Median factor | Worst factor | Ratio range | Factor over two |',
            '|:---|:---|:---|---:|---:|---:|---:|']
    table = []
    for name,items in groups:
        assert all(r['cpu']==meta['cpu'] for r in items)
        group = list(map(row,items))
        for s in group:
            n = max(20,min(300,math.ceil(ia+ib*s['phase']**2)))
            if release:
                from fullwave.recurrence import predicted_steps
                assert predicted_steps(s['phase']/math.pi,2.)==n
            s['new'] = s['fixed']+n*s['step']
            table.append(f"| {s['name']} | {s['req']} | {s['n']} | {s['phase']:.3f} | "
                         f"{s['counts'][0]}/{s['counts'][1]} | {n} | {s['old']:.2f} | {s['new']:.2f} | "
                         f"{s['cpu']:.2f} | {s['wall']:.2f} | {s['rss']:.1f} | {s['worst']:.5g} | {s['weak']:.5g} |")
        for mode in ['old','new']:
            for metric in ['cpu','wall']:
                text.append(f'| {name} | {mode} | {metric} | {summarize(group,mode,metric)} |')
    text += ['','## Individual runs','',
             'Grid is the diameter count in the finer grid. Show maxima of inner '
             'iterations on the coarse and fine grids, then the predicted steps '
             'per column. Times in seconds, both grids together. Field errors are '
             'the largest dB departures from smooth-sphere truth through −40 dB '
             'and at weaker finite samples, with zero when there are none.','',
             '| Name | Request | Grid | η | Steps | Predicted | Old s | New s | CPU s | Wall s | MiB | Worst dB | Weak dB |',
             '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*table,
             '','## Repeat from tools/FULL_WAVE','',
             'Use the archived single-worker timings. New timings vary with host '
             'load and library versions. The calibration uses iteration counts, '
             'which can also change with the discretization and linear algebra.','',
             '~~~bash','python -m checks.iteration_budget'+(' --contrast' if contrast else '')+
             (' --release' if release else ''),'~~~','']
    (ROOT/'VOLUME_TIME.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--contrast',action='store_true')
    p.add_argument('--release',action='store_true')
    write(**vars(p.parse_args()))
