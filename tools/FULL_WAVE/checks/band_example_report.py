"""Verify the CLI example on all requested channels and retain the exceptions."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json

import numpy as np

from fullwave.review import read as grid
from fullwave.refinement import compare_samples
from .rocket_report import read
from .spectrum import errors


ROOT = Path('results')
MEASURED = ROOT/'band_example.jsonl'
SUMMARY = ROOT/'band_checks.jsonl'
MISSES = ROOT/'band_misses.csv'
PAIRS = [('joint','direct'),('direct','standard'),('direct','fine'),('joint','fine'),('standard','fine')]


def evaluate(runs):
    fields = {key:grid(r['path']) for key,r in runs.items() if key!='plan'}
    with SUMMARY.open('w',encoding='ascii') as out, MISSES.open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['test','control','GHz','azimuth','elevation','channel','weak',
                    'signed_difference_dB','absolute_difference_m','test_real_m','test_imag_m',
                    'control_real_m','control_imag_m'])
        for a,b in PAIRS:
            test,ref = fields[a],fields[b]
            assert test.conventions==ref.conventions
            az,el,freq,p = ref.axes
            for x,y in zip(test.axes[:2]+test.axes[3:],(az,el,p)):
                np.testing.assert_array_equal(x,y)
            indices = [list(test.axes[2]).index(hz) for hz in freq]
            v,u = test.field[:,:,indices,:],ref.field
            result = errors(v,u,freq,az,el)
            record = dict(test=a,control=b,**result)
            for n,hz in enumerate(freq):
                x,y = v[:,:,n],u[:,:,n]
                score = compare_samples(x,y,reference=True)
                for i,j,k in np.argwhere((abs(score.db)>1.) & (abs(y)>=score.peak*1.e-12)):
                    pos = i,j,k
                    w.writerow([a,b,hz,az[i],el[j],p[k],int(not score.main[pos]),score.db[pos],
                                abs(score.delta[pos]),x[pos].real,x[pos].imag,y[pos].real,y[pos].imag])
            out.write(json.dumps(record,allow_nan=False)+'\n')


def write(collect):
    data = read(MEASURED)
    runs = {r['mode']:r for r in data}
    assert list(runs)==['plan','direct','joint','standard','fine'] and len(data)==5
    if collect:
        evaluate(runs)
    results = read(SUMMARY)
    assert [(r['test'],r['control']) for r in results]==PAIRS
    p,d,j = (runs[k] for k in ('plan','direct','joint'))
    for k,r in zip(('joint','standard','fine'),results):
        for key in ('samples','zero','main','weak','above_3dB','weak_over_3dB',
                    'peak_relative','worst_dB','weak_worst_dB'):
            np.testing.assert_allclose(r[key],runs[k][key],atol=1.e-10)
    assert d['shape']==j['shape']==[360,1,65,4] and p['count']==d['direct']==65
    assert len({(r['cpu'],r['system'],r['threads']) for r in data})==1
    assert d['system']=='linux' and d['threads']==4
    assert d['dof']==j['dof']==p['dof']
    with MISSES.open(encoding='ascii') as fp:
        misses = list(csv.DictReader(fp))
    lines = ['# From a job file to GRIM','',
        'Read the [example](../examples/band.json) as shipped. The plate carries '
        'a resistive sheet interpolated from [a table](../examples/resistance.csv). '
        'Run the public command entry in a fresh interpreter for each case. Read '
        'every completed file through GRIM’s `RcsGrid.load` and through the '
        'standalone reader. Check the complete complex field, conventions, '
        'axis order and linear radar cross section.','',
        f"Linux x64 on {d['cpu']}, four-core quota, four native and BLAS workers. "
        'Time covers CLI entry through committing the output, excluding imports and '
        'the two reader checks. MiB is process peak resident memory including the '
        'checks. Direct and joint use the survey mesh at the highest frequency. '
        'Direct disables both kinds of interpolation. Joint is the unmodified job. '
        'Standard and fine solve every look directly on their respective band meshes '
        'at nine evenly spaced frequencies including both endpoints.','',
        f"The plan took {p['seconds']:.2f} s at {p['peak_MiB']:.1f} MiB. "
        f"It predicted {p['direct_seconds']:.2f} s before frequency savings and "
        f"{p['peak_bytes']/2**20:.1f} MiB. The joint run took "
        f"{100*j['cli_s']/d['cli_s']:.2f}% of the measured direct time "
        f"({d['cli_s']/j['cli_s']:.2f}× speed ratio).",'',
        '| Job | Currents | Meshes | Solved frequencies | Requested | s | MiB | File bytes | Residual |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in data[1:]:
        counts = ', '.join(f'{n:,}' for n in r['dof'])
        lines.append(f"| {r['mode']} | {counts} | {r['meshes']} | {r['direct']} | {r['shape'][2]} | "
                     f"{r['cli_s']:.3f} | {r['peak_MiB']:.1f} | {r['file_bytes']:,} | {r['residual']:.4g} |")
    lines += ['','## Compare the complex grids','',
        'Each row uses the frequencies of the second grid, both transmitters and '
        'both receivers. Set the floor 40 dB below the joint control peak at each '
        'frequency. Weaker samples exclude control magnitudes below 10⁻¹² times '
        'peak, scored as zeros in meters. ΔF is maximum complex change over peak. '
        'The first pair isolates interpolation error. The other rows measure '
        'sensitivity to discretization. There is no independent truth for this plate. '
        'Read [every change over 1 dB](band_misses.csv) outside numerical zeros.','',
        '| Test | Control | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | Zeros | Leak m | ΔF / peak |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in results:
        sel = [m for m in misses if (m['test'],m['control'])==(r['test'],r['control'])]
        for weak,key in [(0,'above_3dB'),(1,'weak_over_3dB')]:
            assert sum(abs(float(m['signed_difference_dB']))>3 and int(m['weak'])==weak for m in sel)==r[key]
        lines.append(f"| {r['test']} | {r['control']} | {r['main']:,} | {r['pct_1dB']:.3f}% | "
                     f"{r['above_3dB']} | {r['worst_dB']:.5g} | {r['weak']:,} | {r['weak_over_3dB']} | "
                     f"{r['weak_worst_dB']:.5g} | {r['zero']} | {r['leak_m']:.3g} | {r['peak_relative']:.4g} |")
    lines += ['','## Warnings and reproducibility','']
    warning = [f"* {r['mode']} — {a}" for r in data[1:] for a in r['alerts']]
    lines += (warning or ['No solver alerts.'])
    lines += ['','Repeat in tools/FULL_WAVE in the GRIM checkout. To regenerate the tables '
        'alone omit `--collect` in the last command. Use `python -m fullwave examples/band.json` '
        'outside the test harness to create just the joint result.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'for mode in plan direct joint standard fine; do',
        '  python -m checks.band_example "$mode" || exit','done >results/band_example.jsonl',
        'python -m checks.band_example_report --collect','~~~','']
    (ROOT/'EXAMPLE.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--collect',action='store_true')
    write(**vars(parser.parse_args()))
