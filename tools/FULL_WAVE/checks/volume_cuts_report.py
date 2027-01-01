"""Repeated training rays in full angular sweeps. Retain the complete complex arrays."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from .volume_cuts import ANGLE,CASES,NF,control,ranges,C0,R
from .volume_series_report import read,ROOT,CHANNELS,error


ARCHIVE = ROOT/'volume_cuts.npz'


def tag(r):
    return f"{r['name']}_{r['mode']}"


def samples(x,truth,cold,r,sink):
    name = r['name']
    a = error(x,truth)
    b = error(x,cold)
    delta = abs(x-cold)/abs(cold).max(axis=(0,2),keepdims=True)
    db = abs(b['db'])
    # Zero-reference samples go into a separate absolute leakage column.
    # Use the analytic floor even for changes against a cold calculation.
    main = db[a['main']].max()
    weak = db[a['weak']].max(initial=0.)
    az,el,ka = ranges(name)
    for i,j,k in np.argwhere(~a['zeros'] & ((abs(a['db'])>1.)|(db>.05))):
        sink.writerow([name,r['mode'],ka[j]*C0/(2.e9*np.pi*R),az[i],el[0],CHANNELS[k],
                       int(a['main'][i,j,k]),abs(x[i,j,k]),abs(truth[i,j,k]),abs(cold[i,j,k]),
                       abs(x[i,j,k]-truth[i,j,k]),a['db'][i,j,k],b['db'][i,j,k]])
    def weak_or_dash(number):
        return f'{number:.5g}' if a['weak'].any() else '–'
    return (f"| {name} | {r['mode']} | {int(a['main'].sum()):,} | {int(a['weak'].sum()):,} | "
            f"{a['pct']:.2f} | {a['band']:.5g}/{weak_or_dash(a['dark'])} | {a['off']}/{a['missed']} | "
            f"{a['leak']:.3g} | {a['peak']:.4g} | {main:.5g}/{weak_or_dash(weak)} | {delta.max():.4g} |")


def measurement(r,base,truth,x):
    info = r['details']
    assert len(info)==NF and r['system']=='linux' and r['threads']==1
    assert r['cpu']==base['cpu']
    allsize = len(x)*NF
    values = [d['angular'] for d in info]
    for ka,d in zip(ranges(r['name'])[2],info):
        assert abs(d['ghz']-ka*C0/(2.e9*np.pi*R))<2.e-15
    sizes = sorted(set(d['samples_per_cut'] for d in values))
    calls = r['profile']['product']['calls']
    ratio = calls/base['profile']['product']['calls']
    total = sum(d['evaluated_looks'] for d in values)
    independent = sum(d.get('independent_looks',d['angular']['evaluated_looks']) for d in info)
    fallback = sum(d['fallback'] for d in values)
    guesses = [d.get('volume_prediction',{}) for d in info]
    predictions = sum(g.get('predicted',0) for g in guesses)
    retries = sum(g.get('cold_retries',0) for g in guesses)
    if r['mode']=='cold':
        assert predictions==0
    else:
        assert predictions>0
    worst = max(d['relative_residual'] for d in info)
    hold = max(d['relative_peak'] for d in values)
    s = error(x,truth)
    flags = sum(bool(d['alerts']) for d in info)
    return (f"| {r['name']} | {r['mode']} | {allsize:,} | {','.join(map(str,sizes))} | "
            f"{total:,} | {independent:,} | {predictions:,}/{retries} | {calls:,} | {ratio:.3f} | "
            f"{r['wall']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {worst:.3g} | "
            f"{hold:.3g} | {fallback} | {s['off']}/{s['missed']} | {flags} |")


def run(collect,release):
    modes = ['cold','trial']+(['release'] if release else [])
    sets = {m:read(ROOT/f'v_cuts_{m}.jsonl') for m in modes}
    assert all([r['name'] for r in rows]==list(CASES) for rows in sets.values())
    host = sets['cold'][0]
    if collect:
        values = {tag(r):np.load(Path('scratch')/r['file'],allow_pickle=False)
                  for group in sets.values() for r in group}
        np.savez_compressed(ARCHIVE,**values)
    text = [
        '# New frequency, repeated monostatic direction','',
        f"Run {NF} direct frequencies per body. Retain all four transmit and receive "
        'channels at each requested azimuth. The [angular sampler](VOLUME_ORBITS.md) '
        'chooses a periodic grid and additional direct checks at each frequency. '
        'The [predictor](VOLUME_SERIES.md) supplies an initial polarization to '
        'GMRES only for a matching source direction, polarization and volume grid. '
        'It uses no data from other angles. The operator and residual are evaluated '
        'at the physical frequency in every case.','',
        'Cold starts at zero. Trial budgets one history per polarization for each '
        'training and check direction, including those which may become redundant '
        'by symmetry. Reset the histories on a sample count change. Additional '
        'fallbacks can use the remaining capacity. Keep the ordinary cap on '
        'extrapolation gain and the cold retry. A predicted column must satisfy '
        'the same true residual criterion.','',
        '## Physical controls','',
        'The sphere has εᵣ = 2.5 − 0.1j, μᵣ = 1. Mapped has a full, spatially '
        'varying εᵣ and μᵣ given by the [linear transformation](TENSORS.md) of '
        'the uniform virtual sphere, εᵣ = 2.25 − 0.08j and μᵣ = 1.18 − 0.035j. '
        'Compute the analytic Mie fields for both. Tilted is the [triaxial '
        'ellipsoid](ELLIPSOIDS.md) with different axes for shape, permittivity '
        'and permeability. For its very small k₀a use the analytic static-limit '
        'dipoles and the actual origin phase. Include faceting error of a '
        'three-times-subdivided icosahedral input. The coarse fixed grids '
        'are stress tests. There is no extrapolation in cell width.','',
        '| body | azimuths | elevation, degrees | grid | first k₀a | last k₀a |',
        '|---|---:|---:|---:|---:|---:|']
    for name,(n,el,h,start,end) in ANGLE.items():
        text.append(f'| {name} | {n:,} | {el:g} | {h} | {start:g} | {end:g} |')
    text += [
        '','## Entire runs','',
        f"Linux x64, {host['cpu']}, four-core quota, one worker with single-threaded BLAS. "
        f"NumPy {host['numpy']}, SciPy {host['scipy']}. One fresh, low-priority "
        'process per row sharing the machine with other jobs. Time the complete '
        'solve, excluding file I/O and the physical control. Count requested, '
        'evaluated and independent directions before multiplying by the number '
        'of polarizations. Give the distinct angular training counts. Predictions '
        'and retries count individual columns. The ratio is the product count '
        'divided by the cold count. Report maximum residual, largest angular '
        'holdout difference relative to peak before any fallback, number of cuts '
        'reverting to full evaluation, errors over 3 dB against the physical '
        'control and number of frequencies with alerts.','',
        '| body | method | requested | training | evaluated | independent | predicted/retry | '
        'products | ratio | wall s | CPU s | MiB | residual | holdout | fallback | >3 dB | alerts |',
        '|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    detail = []
    identical = []
    with np.load(ARCHIVE,allow_pickle=False) as data, \
            (ROOT/'volume_cuts.csv').open('w',encoding='utf-8',newline='') as f:
        sink = csv.writer(f,lineterminator='\n')
        sink.writerow(['case','mode','GHz','azimuth','elevation','channel','main','field_m',
                       'reference_m','cold_m','error_m','signed_dB','change_dB'])
        for i,name in enumerate(CASES):
            y = control(name)
            assert y.shape==(ANGLE[name][0],NF,4)
            cold = sets['cold'][i]
            z = data[tag(cold)]
            for mode,records in sets.items():
                row = records[i]
                assert row['mode']==mode
                x = data[tag(row)]
                assert x.shape==y.shape and np.isfinite(x).all()
                if mode=='release' and np.array_equal(x,data[tag(sets['trial'][i])]):
                    identical.append(name)
                text.append(measurement(row,cold,y,x))
                detail.append(samples(x,y,z,row,sink))
    text += [
        '','## All complex samples','',
        'Use a separate reference peak for each frequency. Main includes returns '
        'down to −40 dB. Track weaker finite samples separately. Leak gives the '
        'maximum absolute field in meters on reference zeros (at most 1e−12 of '
        'peak). Omit those zeros from dB comparisons. ΔF gives the maximum '
        'complex change normalized by peak. The last two comparisons use cold '
        'as the control, keeping the physical masks. See the [fields](volume_cuts.npz) '
        'and [samples](volume_cuts.csv) over 1 dB from the analytic control '
        'or 0.05 dB from the cold result.','',
        '| body | method | main | weak | main % in 1 dB | worst dB main/weak | >3 dB | '
        'leak m | ΔF | change dB main/weak | ΔF vs cold |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*detail,
    ]
    if release:
        text += ['','Release is the predictor installed at `bbf9f6a`, before the '
                 '[geometry changes](TIES.md). The full complex arrays were exactly '
                 'equal to the pilot for '+(', '.join(identical) or 'none of these cases')+'. '
                 'Strong agreement here checks the implementation. The forced small '
                 'grid on the tilted case still fails the physical test even though '
                 'the iterative and angular residuals are small.','']
    text += [
        '','## Repeat from the tool directory','',
        'Omit `--collect` to rescore the stored fields.','',
        '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'mkdir -p scratch/cut_control','git archive b0e92a1 -- fullwave | tar -xf - -C scratch/cut_control',
        'export PYTHONPATH="$PWD/scratch/cut_control:$PWD"']
    for mode in modes:
        if mode=='release':
            text += ['mkdir -p scratch/cut_release',
                     'git archive bbf9f6a -- fullwave | tar -xf - -C scratch/cut_release',
                     'export PYTHONPATH="$PWD/scratch/cut_release:$PWD"']
        text += [f"for c in {' '.join(CASES)}; do",
                 f'  nice -n 18 python -P -m checks.volume_cuts "$c" {mode} || exit',
                 f'done >results/v_cuts_{mode}.jsonl']
    text += ['unset PYTHONPATH','python -m checks.volume_cuts_report --collect'+
             (' --release' if release else ''),'```','']
    (ROOT/'VOLUME_CUTS.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    p.add_argument('--release',action='store_true')
    run(**vars(p.parse_args()))
