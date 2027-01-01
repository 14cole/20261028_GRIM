"""Check every transfer of currents and re-evaluate against physical controls."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from .moment_report import ROOT,read,score,grids,key,CASES,target,CHANNELS
from .repeated import package,field

SERIES = ('without','release','allcheck','images')

ARCHIVE = ROOT/'projected_responses.npz'
OUTLIERS = ROOT/'response_misses.csv'


def details(row):
    info = row['profile'].get('transfer')
    if info is None:
        if row['mode'] in ('stride','transfer'):
            records = [s for item in grids(row) for s in item.get('direction_basis',{}).get('batches',[])]
            if records:
                return dict(rays=sum(r['installed'] for r in records),
                            applied=sum(r.get('eligible',0) for r in records),
                            checked=sum(r.get('direct_checks',0) for r in records),
                            ratio=max(r.get('roundoff_ratio',0.) for r in records),
                            extra=max(r.get('image_bytes',0) for r in records))
        return dict(rays=0,applied=0,checked=0,ratio=0.,extra=0)
    assert info['bad']==0 and info['ratio']<=1
    assert info['checked']<=info['rays'] and info['applied']<=info['rays']
    if row['mode']=='allcheck':
        assert info['checked']==info['rays']
    return info


def summarize(row):
    info = details(row)
    profile = row['profile']['product']
    alerts = sum(bool(d['alerts']) for d in row['details'])
    worst = max(d['relative_residual'] for d in grids(row))
    return (f"| {row['name']} | {row['mode']} | {info['rays']:,} | {info['applied']:,} | "
            f"{info['checked']:,} | {info['ratio']:.3g} | {info['extra']/2**20:.2f} | "
            f"{profile['calls']:,} | {profile['cpu_s']:.3f} | {worst:.3g} | {alerts} | "
            f"{row['wall']:.3f} | {row['cpu_s']:.3f} | {row['peak_MiB']:.1f} |")


def repeat(modes,version,production):
    lines = ['','## Repeat from tools/FULL_WAVE','','```bash',
             'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    for trial,rev in [(SERIES,version),(('stride','transfer'),production)]:
        if rev is None:
            continue
        lines += ['mkdir -p scratch/moment_edition',
                  f'git archive {rev} -- fullwave | tar -xf - -C scratch/moment_edition',
                  'export PYTHONPATH="$PWD/scratch/moment_edition:$PWD"']
        for mode in trial:
            if mode not in modes:
                continue
            program = 'image_cuts' if mode in ('allcheck','images') else 'moment_cuts'
            lines += ['for c in coarse turn small outer auto; do',
                      f'  nice -n 19 python -P -m checks.{program} "$c" {mode} || exit',
                      f'done >results/moment_{mode}.jsonl']
        lines += ['unset PYTHONPATH']
    lines += ['python -m checks.image_report --collect --version '+version+
              ('' if production is None else ' --production '+production),'```','']
    return lines


def run(collect,version,production):
    modes = SERIES+(('stride','transfer') if production else ())
    rows = [r for mode in modes for r in read(ROOT/f'moment_{mode}.jsonl')]
    records = {(r['name'],r['mode']):r for r in rows}
    assert len(records)==len(rows)==len(CASES)*len(modes)
    if collect:
        data = {}
        for row in rows:
            with np.load(Path('scratch')/row['file']) as d:
                data.update({key(row,g):d[g] for g in d.files})
        package(ARCHIVE,data)
    work,accuracy = [],[]
    comparisons = identical = 0
    with np.load(ARCHIVE,allow_pickle=False) as stored, \
            OUTLIERS.open('w',encoding='ascii',newline='') as out:
        stream = csv.writer(out,lineterminator='\n')
        stream.writerow(['test','mode','grid','GHz','azimuth','elevation','channel','main',
                         'solution_m','control_m','without_m','error_dB','change_dB'])
        for name in CASES:
            expected = target(name)
            first = records[name,'without']
            base = records[name,'release']
            for mode in modes:
                row = records[name,mode]
                work.append(summarize(row))
                for g in (('base','fine','result') if name=='auto' else ('result',)):
                    a,b,c = (field(stored,key(q,g)) for q in (row,first,base))
                    accuracy.append(score(row,g,a,expected,b,stream))
                    if mode=='transfer':
                        c = field(stored,key(records[name,'stride'],g))
                        assert not any(d.get('volume_image_retry') for d in row['details'])
                    if mode in ('allcheck','images','transfer'):
                        comparisons += 1
                        identical += int(a.tobytes()==c.tobytes())
                        if not np.array_equal(a,c):
                            limit = 1.e-11*float(abs(c).max())
                            np.testing.assert_allclose(a,c,rtol=0,atol=limit)
    cpu = rows[0]['cpu']
    assert all(r['system']=='linux' and r['threads']==1 and r['cpu']==cpu for r in rows)
    lines = [
        '# Reusing a checked volume response','',
        'Continue [the independent-direction experiment](MOMENTS.md) on the same '
        'five physical tests. Without turns off just the direction basis and '
        'keeps the frequency prediction. Release checks each proposed current '
        'with a fresh FFT. These two controls use the same boundary reconstruction '
        'and symmetry rules.','',
        'For each selected direction retain both the solved current uᵢ and '
        'its final, independently evaluated left side A uᵢ. For the same polar '
        'component, combine each array using the direction weights cᵢ. The '
        'residual of the combined current in exact arithmetic is','',
        '```text','r = Σ cᵢ (A uᵢ) − b(actual direction).','```','',
        'Compare to the actual sampled right side, including contrast, '
        'translation and cell averages. Add an allowance for roundoff. The '
        'zero-padding and restriction have norm one and the normalized Fourier '
        'axes are unitary. For q components each multiplier block has norm at '
        'most q times the largest absolute entry in the symbol. The material '
        'blocks have norm at most three times their largest entry. The mean '
        'update C over n active cells contributes at most n ‖C‖F. With padded '
        'point count N, pivot count p and double machine epsilon ε, test','',
        '```text',
        'L = 1 + 3 max|χ| (q max|symbol| + n ‖C‖F)',
        'g = 256 ε (16 + p + log₂ N) L Σ |cᵢ| ‖uᵢ‖₂',
        '(‖r‖₂ + g) / ‖b‖₂ < 0.95 tolerance.',
        '```','',
        'The scale L bounds the operator in exact arithmetic. The multiplier '
        'in g is a tested margin, with no formal roundoff guarantee for every '
        'BLAS and FFT implementation. Allcheck compares **every** proposal '
        'to a fresh product. Images checks the first eligible proposal of '
        'each polarization in each batch and every sixteenth thereafter. '
        'Both pilots also check every proposal outside the threshold. Compare '
        'the largest discrepancy of an explicit and combined image divided by '
        'the corresponding g. The script rejects a ratio above one, a failed '
        'explicit residual among accepted proposals or a peak-normalized '
        'complex change above 1e−11 relative to release.','',
        *(['Stride and transfer use the newer [strided scheduler](RAYS.md). '
           'Stride disables the cached images. Transfer uses the public '
           'defaults, with a separate allowance in the memory plan and '
           'an automatic retry if a check fails. Require agreement between '
           'these two within 1e−11 of peak. In the production variant, '
           'retain the first direct product on a failed guess for GMRES, '
           'so the same seed never needs a duplicate FFT.',''] if production else []),
        f'Linux x64, {cpu}, shared four-core quota with competing jobs. '
        'One low-priority worker and one BLAS thread. Fresh process per row. '
        'Image MiB is the largest additional pivot array. Peak MiB is '
        'process RSS. Product count and its CPU seconds cover FFT convolutions. '
        'Total wall and CPU seconds cover the solve. Give the largest reported '
        'residual and the number of frequencies with alerts.','',
        '| case | run | proposed | eligible | direct | ratio | image MiB | '
        'products | product CPU s | residual | alerts | wall s | CPU s | peak MiB |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
        *work,'','## Accuracy','',
        'For the automatic case include direct coarse and fine grids and the '
        'returned field. Use a separate peak at each frequency across all four '
        'channels. Report absolute dB maxima and counts above 3 dB through '
        '−40 dB and on weaker finite controls. Below 1e−12 of peak show '
        'leakage in meters. ΔF is largest complex error relative to peak. '
        'The change columns compare to without. Keep [the complex fields]'
        '(projected_responses.npz) and [the misses](response_misses.csv) '
        'above 1 dB or with a change over 0.05 dB. A scalar string in the '
        'NPZ points to a bit-identical array in the same file. Across the '
        f'paired tests {identical} of {comparisons} complex grids are byte-identical.','',
        '| case | run | grid | main | weak | main % in 1 dB | worst dB | >3 | '
        'leak m | ΔF | change dB | ΔF change |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
        *accuracy,*repeat(modes,version,production)]
    (ROOT/'IMAGES.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--collect',action='store_true')
    parser.add_argument('--version',required=True)
    parser.add_argument('--production')
    run(**vars(parser.parse_args()))
