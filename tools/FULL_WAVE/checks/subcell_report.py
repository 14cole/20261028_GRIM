"""Recover exact misses when a material fits between every sample on both grids."""
from argparse import ArgumentParser
from pathlib import Path
import csv

import numpy as np

from fullwave.refinement import compare_samples
from .rocket_report import read
from .subcell import MEDIA,AZ,EL


def score(r,y,writer):
    label = f"{r['name']} {r['source']} {r['method']} {r['cells']}"
    if r['case']=='refused':
        return f"| {label} | {r['seconds']:.3f} | {r['peak_MiB']:.1f} | refused | – | – | – | – | – | – | – |"
    x = np.array(r['field']).view(complex)
    assert x.shape==y.shape==(len(AZ)*len(EL),4)
    s = compare_samples(x[:,:2],y[:,:2],reference=True)
    assert s.main.all()
    for (i,j),d in np.ndenumerate(s.db):
        a,b = divmod(i,len(EL))
        writer.writerow([label,AZ[a],EL[b],('VV','HH')[j],
                         d if abs(x[i,j]) else '-inf',abs(x[i,j]),abs(y[i,j]),abs(s.delta[i,j])])
    db = abs(s.db)
    d = r['details']
    worst = f'{db.max():.4f}' if abs(x[:,:2]).min() else '∞'
    return (f"| {label} | {r['elapsed']:.3f} | {r['peak_MiB']:.1f} | {len(d['alerts'])} | "
            f"{d['relative_residual']:.3g} | {abs(x[:,:2]).max():.5g} | {(db<=1.).sum()} | "
            f"{(db>3.).sum()} | {worst} | {abs(s.delta).max()/s.peak:.5g} | "
            f"{abs(x[:,2:]-y[:,2:]).max()/s.peak:.3g} |")


def command(r):
    parts = ['nice -n 19 python -m checks.subcell',r['name'],r['method'],str(r['cells'])]
    if r['options'].get('verify'):
        parts.append('--verify')
    if r['source'] not in ('axis','sharp'):
        parts += ['--source',r['source']]
    return ' '.join(parts)+' || exit'


def report(public=False):
    root = Path('results')
    pilot = read(root/'slab_pilot.jsonl')
    assert len(pilot)==15
    more = read(root/'slab_public.jsonl') if public else []
    rows = pilot+more
    cpu, = {r['cpu'] for r in rows}
    assert all(r['system']=='linux' and r['threads']==1 for r in rows)
    refs = {r['name']:np.array(r['field']).view(complex) for r in pilot
            if r['method']=='surface' and r['cells']==2400}
    assert set(refs)==set(MEDIA)
    lines = ['# A spatial profile between all sampled cell centers','',
        f'Linux x64, {cpu}, one low-priority worker within a shared four-core quota. '
        'Fresh processes. Time the complete solve. MiB is peak process memory including input. '
        'The volume is a cube centered at the origin with side 100 mm. At 0.6 GHz all '
        'but the middle 5 mm along z has the properties of air. Specify a piecewise '
        'linear profile with 10 nm transitions on its two faces. Use the middle values below.','',
        '| Case | εᵣ | μᵣ |','|:---|---:|---:|']
    lines += [f'| {name} | {a:g} | {b:g} |' for name,(a,b) in MEDIA.items()]
    lines += ['','The volume uses 6 then 10 cells per side. Both center sets miss the band. '
        '**Center** is the earlier implementation. **Mean** and **laminate** use the '
        'known occupied fraction of each cell, ignoring the ramps. Mean takes an arithmetic '
        'average. Laminate uses the harmonic mean for the normal component and arithmetic '
        'mean for tangential components. All volume trials disable extrapolation.','',
        '**Surface** solves an explicit 100 × 100 × 5 mm block with sharp jumps by '
        'coupled electric and magnetic surface equations. Use the higher quadrature case '
        'with minimum 2,400 as the control, and check it at minimum 800. This is a '
        'different equation on a slightly different physical profile. Its error is unknown. '
        'The number on a volume row is the starting grid count. Alerts refer to the '
        'returned fine grid. [Pilot](slab_pilot.jsonl).','']
    if public:
        lines += ['**Public** uses the actual tabulated profile and both ramps. Axis, NPZ '
                  'and function inputs describe the same medium at `c00134f`. The function path '
                  'now includes [adaptive probes](MOVED.md). [Records](slab_public.jsonl).','']
    lines += ['Each comparison has 32 co-polar samples, all through the −40 dB floor. '
        'Complex and cross are the largest absolute differences from the control divided '
        'by its co-polar peak. At an exact computed zero against a nonzero control, the '
        'absolute dB difference is infinite. [Every co-polar sample](slab_errors.csv).','',
        '| Case | s | MiB | Alerts | Residual | Peak m | ≤1 dB | >3 dB | Worst dB | Complex | Cross |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (root/'slab_errors.csv').open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['run','azimuth','elevation','channel','signed_dB','computed_m','control_m','error_m'])
        for name in MEDIA:
            lines += [score(r,refs[name],w) for r in rows if r['name']==name]
    lines += ['']+[f"* {r['name']} {r['source']} — {r['reason']}" for r in rows if 'reason' in r]
    lines += ['','## Repeat in tools/FULL_WAVE','',
        'Run the pilot on the revision `b4f9ec2`. '
        'Use `c00134f` for the public comparison and the current revision for scoring.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1','(',
        *[command(r) for r in pilot],') >results/slab_pilot.jsonl']
    if more:
        lines += ['(',*[command(r) for r in more],') >results/slab_public.jsonl']
    lines += ['python -m checks.subcell_report'+(' --public' if public else ''),'~~~','']
    (root/'SUBCELL.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--public',action='store_true')
    report(**vars(p.parse_args()))
