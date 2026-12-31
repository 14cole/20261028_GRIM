"""Summarize the public fixtures and cross-check the two archived miss lists."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json


def calc(records):
    def count(key):
        return sum(r[key] for r in records)
    n = count('above_floor')
    within = sum(round(r['pct_1dB']*r['above_floor']/100) for r in records)
    return (f"{count('seconds'):.2f} | {max(r['peak_MiB'] for r in records):.1f} | "
            f"{n:,} | {within:,} | {100*within/n:.3f}% | {count('over_3dB')} | "
            f"{max(r['worst_dB'] for r in records):.5g} | {count('looks')-n} | "
            f"{count('weak_over_3dB')} | {max(r['weak_worst_dB'] for r in records):.5g} | "
            f"{max(r['relative_complex_peak'] for r in records):.5g} |")


def records(filename,misses):
    rows = [json.loads(line) for line in Path(filename).read_text().splitlines()]
    with open(misses,encoding='utf8') as file:
        errors = [r for r in csv.DictReader(file) if r['run']==Path(filename).stem]
    assert all(r['case'] in ('baseline','production') for r in rows)
    for r in rows:
        diffs = [d for d in errors if d['shape']==r['name'] and float(d['GHz'])==r['ghz']]
        strong = [d for d in diffs if d['band']=='within_40dB']
        assert len(strong)==r['above_floor']-round(r['pct_1dB']*r['above_floor']/100)
        for weak,k in [(True,'weak_over_3dB'),(False,'over_3dB')]:
            assert sum(abs(float(d['prediction_minus_reference_dB']))>3. for d in diffs
                       if (d['band']=='weak')==weak)==r[k]
        assert r['threads']==4 and r['cpu']==rows[0]['cpu']
    return rows


def write(base,full,base_csv,full_csv,output):
    data = [records(base,base_csv),records(full,full_csv)]
    labels = ['External','FULL_WAVE']
    meta = data[0][0]
    assert meta['cpu']==data[1][0]['cpu']
    lines = ['# Supplied sphere, can, disk and spindle','',
             f"Linux x64 on {meta['cpu']}. Four-core quota, four native and BLAS threads. "
             'Each example ran in a new process. The total uses the sum of wall seconds '
             'for the tests and maximum process peak RSS in MiB. Some of the earlier runs '
             'overlapped development and short tests. Timings are indicative. '
             'The inputs and reference frequencies are fixed. Both solvers use their own '
             f"automatic sizing. The external solver is at `{meta['rev']}`. The comparisons "
             'use the complex amplitudes provided by the fixture generator. It uses '
             'a spherical series for the ball and GHOST for the other three bodies. '
             'The archived baseline and FULL_WAVE runs were recorded at `b8f03b0` '
             'and `f5edf86` respectively. Later versions can change the numbers.','',
             'Score both VV and HH for every look. The band includes magnitudes down to '
             '40 dB below the joint reference peak at each frequency. Count the rest as weak. '
             'The last column is the largest absolute complex field difference divided by '
             'that peak. Read all changes exceeding 1 dB for [FULL_WAVE]('
             f'{Path(full_csv).name}) and the [external solver]({Path(base_csv).name}) '
             f'under the run name `{Path(base).stem}`.','',
             '| Body | Solver | Wall s | MiB | Band | Within 1 dB | Percent | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak |',
             '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for group in ['ball','can','disk','spindle','All']:
        for label,rows in zip(labels,data):
            part = [r for r in rows if r['name']==group or group=='All']
            lines.append(f'| {group} | {label} | '+calc(part))
    lines += ['','## Individual runs','',
              '| Body | GHz | Solver | Currents | Wall s | MiB | Band | Within 1 dB | Percent | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak |',
              '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for a,b in zip(*data,strict=True):
        assert all(a[k]==b[k] for k in ('name','ghz','looks','above_floor'))
        for label,r in zip(labels,(a,b)):
            n = r.get('details',r)['dof']
            lines.append(f"| {r['name']} | {r['ghz']:g} | {label} | {n:,} | "+calc([r]))
    lines.extend(['','## Reproduce','',
        'From tools/FULL_WAVE with the pinned GRIM checkout and '
        '[external test dependency](../METHOD.md#reproducing-the-comparison). '
        'The last command also works with the archived results alone. '
        'Use the two run names to select rows if a CSV contains additional series. '
        'When regenerating the fields, pass the two new CSV paths in the report command.','',
        '~~~bash','mkdir -p scratch/fixtures','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'python orchestration/checks/full_wave/bodies.py ../.. scratch/fixtures odd',
        f'python -m checks.baseline_family >{base}',
        f'python -m checks.family --prefix auto >{full}',
        f'python -m checks.outliers {base} >scratch/family-external.csv',
        f'python -m checks.outliers {full} >scratch/family-auto.csv',
        f'python -m checks.family_report --base {base} --full {full} --base-csv {base_csv} --full-csv {full_csv} --output {output}',
        '~~~',''])
    Path(output).write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--base',default='results/base_round.jsonl')
    p.add_argument('--full',default='results/family_auto.jsonl')
    p.add_argument('--base-csv',default='results/early_outliers.csv')
    p.add_argument('--full-csv',default='results/auto_outliers.csv')
    p.add_argument('--output',default='results/FAMILY.md')
    write(**vars(p.parse_args()))
