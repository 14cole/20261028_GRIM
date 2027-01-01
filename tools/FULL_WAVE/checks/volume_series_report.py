"""Rescore a series against analytic controls and compare numerical work."""
from argparse import ArgumentParser
import csv
import json

import numpy as np

from .krylov_report import ROOT,read,field
from .prism_sweeps import pack
from .volume_series import CASES,GRID,COMPARE,samples,reference,K,DARK
from .volume_start import STARTS
from .tensor_cases import directions,CHANNELS


REFERENCE = ROOT/'volume_series_reference.jsonl'
BASE = 'before'


def make():
    with REFERENCE.open('w',encoding='utf-8') as out:
        for name in CASES:
            x = np.stack([reference(name,x,f) for x,f in zip(*samples(name))],axis=1)
            print(json.dumps(dict(name=name,values=pack(x)),allow_nan=False),file=out)


def rows(label):
    out = read(ROOT/f'v_series_{label}.jsonl')
    assert [r['name'] for r in out]==list(CASES)
    assert all(r['label']==label and r['threads']==1 and r['system']=='linux' for r in out)
    return out


def grids(row):
    for info in row['details']:
        if 'coarser' in info:
            yield info['coarser']
        yield info


def error(x,y):
    # Each scale belongs to a single frequency. Pool all channels.
    peak = abs(y).max(axis=(0,2),keepdims=True)
    main = abs(y)>=peak*.01
    finite = abs(y)>peak*1.e-12
    weak = finite & ~main
    floor = 1.e-15*peak
    db = 20*np.log10(np.maximum(abs(x),floor)/np.maximum(abs(y),floor))
    err = abs(db)
    return dict(db=db,main=main,weak=weak,zeros=~finite,
                pct=100.*np.mean(err[main]<=1.),band=float(err[main].max()),
                dark=float(err[weak].max(initial=0.)),off=int((err[main]>3.).sum()),
                missed=int((err[weak]>3.).sum()),
                peak=float((abs(x-y)/peak).max()),leak=abs(x[~finite]).max(initial=0.))


def record(r,base,y,sink):
    x,z = field(r),field(base)
    assert x.shape==y.shape==z.shape and np.isfinite(x).all()
    assert len(r['details'])==x.shape[1]
    name = r['name']
    if r['label']=='cells':
        np.testing.assert_array_equal(x,z)
        assert r['profile']['fraction']['calls']==1+(name in COMPARE)
        for d in grids(r):
            assert d['volume_reuse']['reused']==(d['ghz']!=r['details'][0]['ghz'])
    if r['label']=='warm':
        assert r['profile']['fraction']['calls']==1+(name in COMPARE)
        for d in grids(r):
            state = d['volume_prediction']
            assert state['predicted']==(0 if d['ghz']==r['details'][0]['ghz'] else state['columns'])
            assert state['maximum_gain']<=32. and not state['cold_retries']
    az,el,_ = directions(name=='mono')
    levels,sizes = samples(name)
    a,b = error(x,y),error(x,z)
    for info,cold in zip(grids(r),grids(base),strict=True):
        assert info['shape']==cold['shape'] and info['dof']==cold['dof']
        assert info['method']=='volume'
    for d,f in zip(r['details'],sizes):
        assert d['ghz']==f
    for i,j,k in np.argwhere((abs(a['db'])>1.)|a['zeros']|(abs(b['db'])>.05)):
        sink.writerow([name,r['label'],sizes[j],az[i//len(el)],el[i%len(el)],CHANNELS[k],
                       int(a['main'][i,j,k]),abs(y[i,j,k]),abs(x[i,j,k]),abs(x[i,j,k]-y[i,j,k]),
                       a['db'][i,j,k] if not a['zeros'][i,j,k] else '',
                       b['db'][i,j,k] if not b['zeros'][i,j,k] else ''])
    p = r['profile']
    n = p['apply']['calls']
    residual = max(i['relative_residual'] for i in grids(r))
    ratio = n/base['profile']['apply']['calls']
    grid = p['_grid']['cpu_s']
    update = p['apply']['cpu_s']
    proj = p.get('project',{}).get('cpu_s',0.)
    count = sum(len(i['alerts']) for i in r['details'])
    return (f"| {name} | {r['label']} | {n:,} | {ratio:.3f} | {r['wall']:.3f} | "
            f"{r['cpu_s']:.3f} | {grid:.3f} | {proj:.3f} | {update:.3f} | {r['peak_MiB']:.1f} | "
            f"{residual:.3g} | {a['pct']:.2f} | {a['band']:.5g}/{a['dark']:.5g} | "
            f"{a['off']}/{a['missed']} | {a['leak']:.3g} | {a['peak']:.4g} | {b['peak']:.4g} | {count} |")


def run(labels):
    reference_rows = rows(BASE)
    sets = [reference_rows]+[rows(label) for label in labels]
    host = reference_rows[0]
    text = [
        '# Repeated work in direct volume frequency sweeps','',
        'Keep the grid rule and every sample. Each solve uses six physical frequencies, '
        'two transmitted polarizations and all four complex channels. Use the '
        '[tensor sphere setup](TENSORS.md) and its independent exterior series. '
        f"Linux x64, {host['cpu']}, four-core quota, one native and BLAS worker, "
        f"NumPy {host['numpy']}, SciPy {host['scipy']}. Each row is a fresh process "
        'at low priority sharing the machine with a larger calculation. Times run from '
        'the call to the returned fields. Peak process RSS includes Python. Compare '
        'counts of convolution products alongside elapsed and CPU seconds. '
        'The second count column divides by the original call count. '
        'Shared-host timings can vary substantially between processes.','',
        '## Bodies','',
        f"Use k₀a = {K.tolist()} with 168 receivers at a fixed transmitter. "
        'The monostatic test uses four directions. The weak bistatic case uses '
        f"k₀a = {DARK.tolist()} and [high-precision coefficients](RADIAL_PRECISION.md). "
        'Use an icosahedral sphere with three subdivisions in that case, four '
        'in all others. The dielectric glass has εᵣ = 2.25. The ferrite has '
        'εᵣ = 1.74 − 0.04j and μᵣ = 1.35 − 0.08j. At f GHz the tabulated '
        'law interpolates εᵣ = 2.2 + 0.28 f − 0.03j and μᵣ = 1.12 − 0.1 f − 0.01j '
        'on [0.1, 0.5]. The mapped and graded cases are the constant and radial '
        'profiles in [the polarization study](PULSE.md) pulled back under the '
        'linear and smooth maps. The weak case has εᵣ = 1.0001 − 0.00001j. '
        'The monostatic case has εᵣ = 1.93. Omitted relative permeabilities are one.','',
        'Use fixed volume counts across the diameter except for automatic selection on '
        'the weak case. The order gives the initial and finer count where the volume '
        'solver extrapolates. The smaller grids deliberately include inaccurate cases.','',
        '| test | diameter cells |','|---|---|']
    for r in reference_rows:
        m = GRID[r['name']]
        d = list(dict.fromkeys(i['shape'][0] for i in grids(r)))
        assert m is None or d[0]==m
        assert len(d)==1+(r['name'] in COMPARE)
        text.append(f"| {r['name']} | {', '.join(map(str,d))} |")
    if any(k in STARTS for k in labels):
        text += [
            '','## Initial current experiments','',
            'Start each column of GMRES from the last solved polarization (carry) or '
            'a Lagrange prediction in frequency using up to three preceding solves '
            '(quadratic). For rotate and quartic, first remove the incident phase '
            'at every active cell, predict with at most three or five preceding '
            'solutions, then apply the new phase. Drop old nodes when the absolute '
            'weights sum above 32. Match the grid, direction and source polarization. '
            'Retain the same residual test. An initial guess adds an operator product '
            'before the first step. Count that product and the independent final check.']
    if 'cells' in labels:
        text += ['','## Reuse the clipped mesh','',
                 'Cells keeps the original starting values. Keep the full polarization '
                 'tensors for uniform, nondispersive properties. For the table, mapped '
                 'and graded cases keep only the geometry and resample the material. '
                 'The clipping kernel ran once on each distinct grid in this experiment. '
                 'The reporter requires every complex value to equal the original one.']
    if 'warm' in labels:
        text += ['','## Installed current prediction','',
                 'Warm combines the clipped-grid cache with up to five earlier solutions, '
                 'per-cell phase removal and the public guards. All columns after the '
                 'first frequency obtained a prediction. The independent linear residual '
                 'test accepted all of them without a cold retry. Peak memory includes '
                 'all retained polarizations. The prototype uses division by the phase, '
                 'the installed solver multiplication by its complex conjugate.']
    text += [
        '','## Whole sweeps','',
        'Grid and product CPU seconds are subsets of the total. Nearest-facet projection '
        'is part of grid time. The maximum residual covers both resolutions. '
        'Separate the samples through −40 dB from each frequency peak and those '
        'below. Give the percentage of the former within 1 dB. The leak column '
        'gives the largest returned amplitude in meters at reference zeros (at most '
        '1e−12 of peak), which are excluded from dB errors. A zero weak maximum '
        'can indicate no finite weak samples. ΔF and Δcold are maximum complex '
        'differences relative to peak against the independent reference and before '
        'respectively. Alerts count all messages on the returned grids. See '
        '[samples](volume_series.csv) for reference zeros, discrepancies over 1 dB '
        'and changes over 0.05 dB from the original fields.','',
        '| case | mode | products | ratio | wall s | CPU s | grid CPU | projection CPU | product CPU | MiB | '
        'residual | main % in 1 dB | worst dB main/weak | >3 dB | leak m | ΔF | Δcold | alerts |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    truth = {r['name']:field(r) for r in read(REFERENCE)}
    with (ROOT/'volume_series.csv').open('w',encoding='utf-8',newline='') as out:
        sink = csv.writer(out,lineterminator='\n')
        sink.writerow(['name','mode','GHz','azimuth','elevation','channel','main','reference_m','field_m',
                       'error_m','signed_dB','change_dB'])
        for group in sets:
            for r,base in zip(group,reference_rows,strict=True):
                assert r['cpu']==host['cpu']
                text.append(record(r,base,truth[r['name']],sink))
    summarize(text,sets)
    repeat(text,labels)
    (ROOT/'VOLUME_SERIES.md').write_text('\n'.join(text),encoding='utf-8')


def summarize(text,sets):
    text += ['','## Totals across the seven sweeps','',
             'Report the highest memory in any process. For predictions the final '
             'column is the largest sum of retained solution bytes in the prototypes. '
             'The public solver instead reports the memory it reserved, including temporary work. '
             'The before and after fields can differ even when both pass the same '
             'linear residual test.','',
             '| mode | products | change, % | grid CPU s | field CPU s | wall s | CPU s | '
             'CPU change, % | peak MiB | saved columns MiB |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for group in sets:
        label = group[0]['label']
        n = sum(r['profile']['apply']['calls'] for r in group)
        grid = sum(r['profile']['_grid']['cpu_s'] for r in group)
        fields = sum(r['profile']['_fields']['cpu_s'] for r in group)
        cpu = sum(r['cpu_s'] for r in group)
        elapsed = sum(r['wall'] for r in group)
        rss = max(r['peak_MiB'] for r in group)
        retained = max((v['retained'] for r in group for d in grids(r)
                        for v in d.get('starting_values',[])),default=0)/2**20
        history = f'{retained:.2f}' if label in STARTS else '–'
        if label==BASE:
            ref,time = n,cpu
        text.append(f'| {label} | {n:,} | {100.*(n/ref-1.):+.2f} | {grid:.3f} | {fields:.3f} | '
                    f'{elapsed:.3f} | {cpu:.3f} | {100.*(cpu/time-1.):+.2f} | {rss:.1f} | {history} |')


def repeat(text,labels):
    text += ['','## Repeat from the tool directory','',
             'To regenerate the independent exterior fields install mpmath 1.3.0 '
             'and add `--make` to the reporting command. The retained fields '
             'can be scored with the usual runtime packages alone.','',
             '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
             'mkdir -p scratch/direct_sweeps',
             'git archive a577fd0 -- fullwave | tar -xf - -C scratch/direct_sweeps',
             'export PYTHONPATH="$PWD/scratch/direct_sweeps:$PWD"']
    for k in [BASE,*(k for k in labels if k in STARTS)]:
        program = 'volume_start' if k in STARTS else 'volume_series'
        priority = 18 if k in STARTS else 17
        text += [f"for c in {' '.join(CASES)}; do",
                 f'  nice -n {priority} python -P -m checks.{program} "$c" {k} || exit',
                 f'done >results/v_series_{k}.jsonl']
    text.append('unset PYTHONPATH')
    if 'cells' in labels:
        text += ['mkdir -p scratch/series_cells',
                 'git archive de96a2f -- fullwave | tar -xf - -C scratch/series_cells',
                 'export PYTHONPATH="$PWD/scratch/series_cells:$PWD"',
                 f"for c in {' '.join(CASES)}; do",
                 '  nice -n 17 python -P -m checks.volume_series "$c" cells || exit',
                 'done >results/v_series_cells.jsonl','unset PYTHONPATH']
    for k in labels:
        if k not in STARTS and k!='cells':
            text += [f"for c in {' '.join(CASES)}; do",
                     f'  nice -n 17 python -m checks.volume_series "$c" {k} || exit',
                     f'done >results/v_series_{k}.jsonl']
    text += [('python -m checks.volume_series_report '+' '.join(labels)).rstrip(),'```','']


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('labels',nargs='*')
    p.add_argument('--make',action='store_true')
    args = p.parse_args()
    if args.make:
        make()
    run(args.labels)
