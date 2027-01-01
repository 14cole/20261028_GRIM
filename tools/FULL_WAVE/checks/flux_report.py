"""Recheck direct and extrapolated tensor scattering after integrating cell geometry."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from .rocket_report import read
from .tensor_cases import compare,target


ROOT = Path('results')


def key(row):
    return tuple(row[k] for k in ('name','mapping','ka','mono','method'))


def commands(rows):
    used = {}
    for name,kind,ka,mono,method in map(key,rows):
        used.setdefault((name,kind,ka,mono),[]).append(method)
    for (name,kind,ka,mono),options in used.items():
        arg = ' --mono' if mono else ''
        yield (f'  nice -n 19 python -m checks.tensor_cases {name} {kind} --ka {ka:g} '
               f'--subdivision 4 --tag flux --retain --methods {" ".join(options)}{arg} || exit')


def run(recompute):
    rows = read(ROOT/'flux_fields.jsonl')
    original = read(ROOT/'tensor_trial.jsonl')+read(ROOT/'tensor_hold.jsonl')
    assert list(map(key,rows))==list(map(key,original))
    assert all(r['threads']==r['options']['threads']==1 and r['system']=='linux' for r in rows)
    cpu, = {r['cpu'] for r in rows}
    assert all(r['tag']=='flux' and r['subdivision']==4 for r in rows)
    cache = {}
    doc = ['# Spatially varying magnetic and dielectric spheres with clipped cell geometry','',
        'Repeat the [transformed tensor tests](TENSORS.md) with the '
        '[directly integrated fractions](CELL_FLUX.md). Compare with the same radial series. '
        'The fabric and input surface are unchanged. The transformations leave the exact '
        'exterior field invariant while varying both full tensors. The face coordinates '
        'approximate the exact sphere. Include the resulting shape error. The old runs '
        'used transverse samples and their own historical solver revisions. These '
        'end-to-end comparisons include every difference between those revisions.','',
        f'Linux x64, {cpu}, four-core quota. One low-priority worker with concurrent jobs. '
        'Wall and CPU seconds cover the entire public solve. MiB is peak process RSS, including '
        'the control and any smaller grids in the same process. Volume is the largest relative '
        'discrepancy with signed triangle volume on either grid. Residual is the reported '
        'maximum relative algebraic residual for the returned grid before any extrapolation. '
        'B is bistatic and M monostatic.','',
        '| Profile | Map | ka | Mode | Grid | DOF | Wall s | CPU s | MiB | Volume | Residual | Alerts |',
        '|:---|:---|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|']
    scores,stopped = [],[]
    with (ROOT/'flux_misses.csv').open('w',encoding='ascii',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['profile','map','ka','mode','grid','az_deg','el_deg','channel',
                         'weak','signed_dB','absolute_m'])
        for old,new in zip(original,rows):
            name,kind,ka,mono,method = key(new)
            mode = 'M' if mono else 'B'
            label = f'| {name} | {kind} | {ka:g} | {mode} | {method} |'
            if new['case']=='refused':
                stopped.append(f"* {name} {kind} {ka:g} {mode} {method} after "
                               f"{new['seconds']:.3f} s at {new['peak_MiB']:.1f} MiB. {new['reason']}")
                continue
            x,y = [np.array(new[tag]).view(complex) for tag in ('test','truth')]
            assert x.shape==y.shape==((4 if mono else 168),4)
            trial = compare(x,y,mono)
            for k,v in trial.items():
                if k!='misses':
                    np.testing.assert_allclose(v,new[k],rtol=1.e-10,atol=1.e-12)
            label_ref = (name,new['ghz'],mono)
            if label_ref not in cache:
                cache[label_ref] = target(*label_ref,degree=22,tolerance=1.e-12) if recompute else y
            np.testing.assert_allclose(y,cache[label_ref],atol=1.e-12,rtol=1.e-11)
            d = new['details']
            details = [d]+([d['coarser']] if 'coarser' in d else [])
            delta = max(v['relative_error'] for g in details for v in g['cell_fractions'].values())
            doc.append(label+f" {d['dof']:,} | {new['wall_s']:.3f} | {new['cpu_s']:.3f} | "
                       f"{new['peak_MiB']:.1f} | {delta:.4g} | {d['relative_residual']:.3g} | {len(d['alerts'])} |")
            if 'peak_m' in trial:
                main = trial['above_floor']
                weak = trial['looks']-main
                err = (f"{main} | {trial['pct_1dB']:.3f}% | {trial['over_3dB']} | "
                       f"{trial['worst_dB']:.5g} | {weak} | {trial['weak_over_3dB']} | "
                       f"{trial['weak_worst_dB']:.5g} | {trial['all_complex_peak']:.5g}")
                for miss in trial['misses']:
                    writer.writerow([name,kind,ka,mode,method,miss['az'],miss['el'],miss['channel'],
                                     int(miss['weak']),miss['dB'],miss['delta_m']])
                olderr = (f"{old['worst_dB']:.5g} / {old['weak_worst_dB']:.5g}"
                          if 'worst_dB' in old else 'refused')
            else:
                err = '— | — | — | — | — | — | — | —'
                olderr = f"{old['max_leakage_m']:.5g} m" if 'max_leakage_m' in old else 'refused'
            scores.append(label+f" {err} | {trial['zeros']} | {trial['max_leakage_m']:.5g} | {olderr} |")
    doc.extend(['','Each run shares one reference peak across every channel and angle. '
        'Through covers the top 40 dB. Weak covers all other reference magnitudes above '
        '1e−12 of peak. At the remaining zeros report absolute leakage in meters. The '
        'historical column gives maximum dB errors through and below the cutoff, or '
        'peak leakage for zero scattering. [Every new error over 1 dB](flux_misses.csv) '
        'and [all complex fields](flux_fields.jsonl) are retained.','',
        '| Profile | Map | ka | Mode | Grid | Through | ≤1 | >3 | Worst dB | Weak | >3 | Weak dB | '
        'Max ΔF / peak | Zeros | Leak m | Historical |',
        '|:---|:---|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|',*scores])
    if stopped:
        doc.extend(['','## Refusals','',*stopped])
    doc.extend(['','## Repeat','',
        'Rescore with the last command alone. The optional recomputation checks every '
        'saved control against a fresh solution of the separated radial equations.','',
        '~~~sh','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        '(',*commands(rows),') >results/flux_fields.jsonl',
        'python -m checks.flux_report --recompute','~~~',''])
    (ROOT/'FLUX_FIELDS.md').write_text('\n'.join(doc),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--recompute',action='store_true')
    run(**vars(p.parse_args()))
