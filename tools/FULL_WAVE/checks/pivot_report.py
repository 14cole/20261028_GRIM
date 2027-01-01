"""Rescore changes to pivot accuracy and reuse of terminal products."""
from argparse import ArgumentParser
from pathlib import Path
import csv

import numpy as np

from .moment_report import CASES,ROOT,key,read,grids,score,target
from .pivot_products import MODES
from .repeated import package,field


ARCHIVE = ROOT/'pivot_fields.npz'


def timeline(r):
    stages = list(grids(r))
    trials = [v for g in stages for v in g.get('direction_basis',{}).get('batches',[])]
    p = r['profile']
    shots = p['product']
    counts = p.get('pivots',{})
    count = sum(b['installed'] for b in trials)
    further = sum(b['solves'] for b in trials)
    eligible = sum(b.get('eligible',0) for b in trials)
    extra = counts.get('extra',0)
    saved = counts.get('unchanged',0)
    repeats = counts.get('repeated',0)
    solved = counts.get('calls',0)
    tighter = counts.get('tight',0)
    if 'pivots' not in p:
        data = [g['last_product'] for g in stages if 'last_product' in g]
        extra = max((b['bytes'] for b in data),default=0)
        saved = sum(b['hits'] for b in data)
        repeats = sum(b['checks'] for b in data)
        solved = sum(b['calls'] for b in data)
        tighter = sum(b.get('tight',0) for b in data)
    saves = f'{saved}/{repeats}' if repeats else '–'
    attempts = f'{tighter}/{solved}' if solved else '–'
    worst = max(d['relative_residual'] for d in stages)
    alerts = sum(bool(d['alerts']) for d in r['details'])
    return (f"| {r['name']} | {r['mode']} | {count}/{eligible}/{further} | {attempts} | "
            f"{saves} | {extra/2**20:.3f} | {shots['calls']:,} | {shots['cpu_s']:.3f} | "
            f"{worst:.3g} | {alerts} | {r['wall']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} |")


def run(collect,ship):
    modes = ('transfer',*MODES)+(('ending',) if ship else ())
    rows = [r for name in modes for r in read(ROOT/f'moment_{name}.jsonl')]
    items = {(r['name'],r['mode']):r for r in rows}
    assert len(items)==len(rows)==len(modes)*len(CASES)
    cpu, = {r['cpu'] for r in rows}
    assert all(r['system']=='linux' and r['threads']==1 for r in rows)
    if collect:
        packed = {}
        for r in rows:
            with np.load(Path('scratch')/r['file']) as raw:
                packed.update({key(r,g):raw[g] for g in raw.files})
        package(ARCHIVE,packed)
    detail,work = [],[]
    with np.load(ARCHIVE) as fields,(ROOT/'pivot_misses.csv').open('w',encoding='ascii',newline='') as out:
        sink = csv.writer(out,lineterminator='\n')
        sink.writerow(['test','mode','grid','GHz','azimuth','elevation','channel','main',
                       'value_m','control_m','transfer_m','error_dB','change_dB'])
        for name in CASES:
            truth = target(name)
            for mode in modes:
                r = items[name,mode]
                work.append(timeline(r))
                assert not any(d.get('volume_image_retry') for d in r['details'])
                for s in (('base','fine','result') if name=='auto' else ('result',)):
                    x = field(fields,key(r,s))
                    base = field(fields,key(items[name,'transfer'],s))
                    detail.append(score(r,s,x,truth,base,sink))
                    same = dict(terminal='transfer',joint='tighten',ending='adaptive')
                    if mode in same:
                        y = field(fields,key(items[name,same[mode]],s))
                        np.testing.assert_allclose(x,y,rtol=0,atol=1.e-11*abs(y).max())
    lines = ['# Inspect the last polarization product','',
        'Continue the [volume response experiment](IMAGES.md). The geometries, '
        'analytic references and angles are unchanged. Scalar strings in the field '
        'archive refer to bit-identical arrays in the same file. Test these choices.','',
        '* Transfer is the public direction predictor at e54d1f9. The final '
        'operator application in the iteration and the independent residual '
        'evaluation can both require the same FFT.',
        '* Tighten divides the relative tolerance of each pivot by twice '
        'the larger of one and the maximum column sum of absolute mixing '
        'coefficients. Apply this to frequency-predicted pivots as well.',
        '* Terminal retains one copy of the full input and output of the most '
        'recent physical convolution within a GMRES call. Check for exact '
        'component equality with the final current. Reuse the response '
        'only on a match and discard both copies. Recompute the full residual '
        'with the actual contrast and right side.',
        '* Joint combines tighter pivot solves and terminal reuse. Require '
        'each of the terminal trials to agree with its uncached counterpart '
        'within 1e−11 of peak, including both automatic grids.',
        '* Adaptive reuses the terminal response and tightens future pivot '
        'solves only after needing at least one further GMRES call per '
        'independent direction in a batch on this frequency sweep. The '
        'grid shape, cell width and number of components have to agree.',
        *([f'* Ending uses the public version {ship}. It stores the complete '
           'operator response including the material blocks. Require this '
           'version to match Adaptive within 1e−11 of peak on each grid. '
           'The workspace estimate covers the entire grid including empty '
           'cells and all six components. The pilot reported active storage '
           'only.'] if ship else []),'',
        f'Linux x64, {cpu}, one low-priority CPU worker with single-threaded '
        'BLAS per row. Shared four-core quota, concurrent solver runs. '
        'Fresh process for each row. Proposals are installed direction '
        'predictions, eligible responses and predictions needing another '
        'iteration. Iteration counts are tightened and total GMRES calls '
        'where instrumented. Hits count repeated terminal products over '
        'checks. Extra is the largest pair of stored cell vectors in MiB. '
        'Products and product CPU seconds measure actual FFT convolutions. '
        'Residual gives the worst relative residual. Alerts count frequencies '
        'with a warning. Wall and CPU times cover each solve and peak memory '
        'is process RSS.','',
        '| case | run | proposals | iterations | hits | extra | products | product CPU s | residual | alerts | wall s | CPU s | MiB |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*work,'',
        '## Every channel','',
        'Separate samples through −40 dB relative to the joint peak from '
        'weaker samples. Below 1e−12 of peak give absolute leakage. ΔF is '
        'largest complex error over peak. Changes use transfer at each '
        'resolution. Keep [all fields](pivot_fields.npz) and [every error '
        'above 1 dB or change above 0.05 dB](pivot_misses.csv).','',
        '| case | run | grid | main | weak | main % in 1 dB | worst dB | >3 | leak m | ΔF | change dB | ΔF change |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*detail,'',
        '## Repeat from the tool directory','',
        'Run the [transfer command](IMAGES.md#repeat-from-toolsfull_wave) for '
        'its five outputs first.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    for version,tests in [('e54d1f9',MODES),(ship,('ending',))]:
        if not version:
            continue
        lines += ['mkdir -p scratch/pivot_version',
                  f'git archive {version} -- fullwave | tar -xf - -C scratch/pivot_version',
                  'export PYTHONPATH="$PWD/scratch/pivot_version:$PWD"']
        for mode in tests:
            cmd = 'moment_cuts' if mode=='ending' else 'pivot_products'
            lines += ['for c in coarse turn small outer auto; do',
                      f'  nice -n 19 python -P -m checks.{cmd} "$c" {mode} || exit',
                      f'done >results/moment_{mode}.jsonl']
        lines += ['unset PYTHONPATH']
    lines += ['python -m checks.pivot_report --collect'+(' --ship '+ship if ship else ''),'~~~','']
    (ROOT/'PIVOT_PRODUCTS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    p.add_argument('--ship')
    run(**vars(p.parse_args()))
