"""Audit the effect of low-rank tolerance on loaded-skin fields, including nulls."""
from argparse import ArgumentParser
from pathlib import Path
import json
import csv
import numpy as np

from .large_pec import collect as save_csv, load
from .rocket_report import read
from .rocket_suite import detail

ROOT = Path('results')
CSV = 'skin_rank_fields.csv'


def label(row):
    return Path(row['save']).stem.removeprefix('loaded-').removesuffix('-rocket-3')


def write(files,collect):
    reference = next(r for r in read(ROOT/'loaded_dense.jsonl') if r['ghz']==3.)
    data = [r for f in files for r in read(f)]
    runs = {label(r):r for r in data if r['case']=='production'}
    assert len(runs)==sum(r['case']=='production' for r in data)
    if collect:
        save_csv(dict(dense=reference,**runs),CSV)
    y = load('dense',CSV)
    d = reference['details']
    lines = ['# Compression sensitivity of the two-current surface','',
        f"Linux x64 on {reference['cpu']}, four-core quota. One process per sweep, four native "
        'and BLAS threads. Time includes remeshing through the field calculation and scoring. '
        'Peak memory is process RSS. The 100 inch finned body has exterior impedance '
        '100 + 15j Ω at 3 GHz. Compare all 360 equatorial azimuths on the same survey '
        'discretization. This isolates algebraic effects. The impedance model, geometry '
        'and discretization have separate errors.','',
        f"The historical [dense control](COATING.md) used {d['dof']:,} currents, "
        f"{reference['seconds']:.2f} s and {reference['peak_MiB']:.1f} MiB, with "
        f"relative residual {d['relative_residual']:.3g}. Earlier concurrent work "
        'can affect this control time. The eight symmetry operations give four '
        'one-dimensional and one two-dimensional representation. The largest '
        f"matrix has dimension {max(d['sizes']):,}. Change the maximum leaf width and "
        'requested local error, retaining automatic factor precision. There is no '
        'temporary disk in these comparisons.','',
        'Check VV and HH individually. The weak set is below 40 dB down from the '
        'joint dense peak. Cross-polarization vanishes by symmetry. Leak is the '
        'largest absolute cross amplitude. Report ΔF as the largest complex error '
        'relative to the joint control peak. See the [fields](skin_rank_fields.csv) '
        'and the [worst angles](skin_rank_errors.csv) for each case.','',
        '| Leaf | Tolerance | Wall s | MiB | Max rank | Factor MB | Residual | Worst dB | Weak worst dB | ΔF / peak | Leak m |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'skin_rank_errors.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['run','band','azimuth_deg','channel','signed_dB','abs_error_m'])
        for key,r in runs.items():
            a = r['details']
            assert a['sizes']==d['sizes'] and a['dof']==d['dof'] and a['target_m']==d['target_m']
            assert r['model']==reference['model'] and (r['cpu'],r['threads'])==(reference['cpu'],4)
            h = a['hierarchy']
            x = load(key,CSV)
            scores = detail(x,y)
            for field in ('worst_dB','weak_worst_dB','relative_complex_peak'):
                np.testing.assert_allclose(r[field],scores[field],rtol=1.e-8,atol=1.e-12)
            lines.append(f"| {h['leaf']} | {h['tolerance']:.1g} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | "
                         f"{h['max_rank']:,} | {h['factor_bytes']/1e6:.1f} | {a['relative_residual']:.4g} | "
                         f"{scores['worst_dB']:.5g} | {scores['weak_worst_dB']:.5g} | "
                         f"{scores['relative_complex_peak']:.4g} | {abs(x[:,2:]).max():.3g} |")
            weak = abs(y[:,:2])<.01*abs(y[:,:2]).max()
            peak = abs(y[:,:2]).max()
            delta = 20*np.log10(np.maximum(abs(x[:,:2])/peak,1.e-15)/
                                np.maximum(abs(y[:,:2])/peak,1.e-15))
            for flag,band in [(True,'weak'),(False,'main')]:
                sel = weak==flag
                if not sel.any():
                    continue
                maximum = np.max(abs(delta[sel]))
                for i,j in np.argwhere(sel&((abs(delta)==maximum)|(abs(delta)>1.))):
                    w.writerow([key,band,i,['VV','HH'][j],delta[i,j],abs(x[i,j]-y[i,j])])
    if runs:
        best = min(runs.values(),key=lambda v:v['seconds'])
        lines += ['','## Timing and accuracy decision','',
                  f"The shortest recorded sweep was {best['seconds']:.2f} s with maximum leaf "
                  f"{best['options']['leaf_size']:,} and local tolerance {best['options']['rank_tolerance']:.1g}. "
                  f"Across these trials, the largest changes were {max(r['worst_dB'] for r in runs.values()):.5g} dB "
                  f"through the floor and {max(r['weak_worst_dB'] for r in runs.values()):.5g} dB below it. "
                  "Keep the default 1e−5. A wall with different loss, a deeper null or a resonance "
                  "can be much more sensitive. Use larger blocks first when testing this geometry."]
    lines += ['','## Warnings and refusals','']
    notices = []
    for r in data:
        if r['case']=='refused':
            notices.append(f"* {label(r)} refused after {r['seconds']:.2f} s "
                           f"at {r['peak_MiB']:.1f} MiB. {r['reason']}")
        else:
            notices.extend(f"* {label(r)} — {msg}" for msg in r['details']['alerts'])
    lines += notices or ['No run raised a diagnostic alert.']
    lines += ['','## Reproduce from tools/FULL_WAVE','',
              'These commands need the GRIM assembly example in the checkout. The '
              'report can also be regenerated from committed data by omitting '
              '`--collect`.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
              'python -m checks.coated_suite loaded dense --ghz 3 --options '
              "'"+json.dumps(reference['options'],separators=(',',':'))+"' >/dev/null"]
    for file in files:
        lines.append('(')
        for r in read(file):
            arg = json.dumps(r['options'],separators=(',',':'))
            lines.append(f"  python -m checks.coated_suite loaded {label(r)} --ghz 3 "
                         f"--reference dense --options '{arg}' || exit")
        lines += [') >'+file]
    lines += ['python -m checks.rank_report --collect '+' '.join(files),'~~~','']
    (ROOT/'RANKS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='*',default=['results/skin_rank.jsonl'])
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
