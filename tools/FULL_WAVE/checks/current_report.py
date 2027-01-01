"""Rescore the delivered mesh policy on both historical and finer controls."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json

import numpy as np

from .rocket_report import read
from .rocket_suite import detail
from .large_pec import collect as archive,load
from .matched_report import restore,comparable
from .equal_report import audit,common_tests,fastest

ROOT = Path('results')
CSV = 'current_fields.csv'


def label(r):
    return f"{r['tag']}-{r['ghz']:g}"


def compare_to(members,target):
    compared = []
    for row,x in members:
        d = detail(x,target)
        compared.append(dict(row,leak=float(abs(x[:,2:]).max()),**d))
    return compared


def short(r):
    return '–' if r is None else f"{r['tag']} ({r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB)"


def compare_crossings(lines,dominate,scores,g,name):
    external = [a for a in scores if a['case']=='baseline']
    current = [a for a in scores if a['case']=='production' and a['tag']!='tight']
    if not external or not current:
        return
    quick = min(external,key=lambda a:a['seconds'])
    for test,criterion in common_tests(quick):
        a,b = fastest(external,criterion),fastest(current,criterion)
        ratios = '– | –' if not a or not b else f"{a['seconds']/b['seconds']:.2f}× | {a['peak_MiB']/b['peak_MiB']:.2f}×"
        lines.append(f"| {g:g} | {name} | {test} | {short(a)} | {short(b)} | {ratios} |")
    for r in sorted(external,key=lambda a:a['seconds']):
        m = fastest(current,lambda s:comparable(s,r))
        ratios = '– | –' if not m else f"{r['seconds']/m['seconds']:.2f}× | {r['peak_MiB']/m['peak_MiB']:.2f}×"
        dominate.append(f"| {g:g} | {name} | {short(r)} | {r['pct_1dB']:.2f}% | {r['worst_dB']:.4f} | "
                        f"{r['weak_worst_dB']:.4f} | {short(m)} | {ratios} |")


def write(files,collect,external):
    new = [r for file in files for r in read(file)]
    plans = read(ROOT/'current_plans.jsonl')
    cases = [r for r in new if r['case']=='production']
    gs = sorted({r['ghz'] for r in cases})
    if collect:
        archive({label(r):r for r in cases},CSV)
    data = {label(r):load(label(r),CSV) for r in cases}
    assert len(data)==len(cases)
    old = restore()
    base = [r for r in read(ROOT/'matched.jsonl') if r['case']=='baseline']
    extra = [r for path in external for r in read(path) if r['case']=='baseline']
    if extra:
        audit(extra,False,old)
    assert all(r['cpu']==cases[0]['cpu'] and r['threads']==4 for r in base+extra+new)
    lines = ['# Current solver on the 100 inch finned body','',
        f"Linux x64 on {cases[0]['cpu']}, four-core quota, four native and BLAS workers. "
        'Fresh process per sweep. Short lower-priority, single-threaded tests shared the host '
        'during part of the default runs. Wall time covers the solve and scoring, including remeshing, '
        'assembly, factorization and every field on a 360-azimuth cut at zero elevation. '
        'Peak memory is resident MiB. Each solver receives the same GRIM assembly example. '
        'Use the external default from [MATCHED](MATCHED.md) without changing its code. '
        'The [archived amplitudes](current_fields.csv) for the revised solver use a stable '
        'edge priority on equal keys. This can change the mesh from the historical Linux '
        'measurements. [Every change over 1 dB](current_misses.csv) includes weak samples.','',
        '**Absolute physical error is unknown.** The original finer controls are taken from '
        '[MATCHED](MATCHED.md). Tight is a new control with the current mesh generator. '
        'Both are computed by FULL_WAVE and can share bias. Weak and main refer to the '
        'reference VV and HH magnitudes below and through −40 dB relative to the joint peak '
        'at one frequency. ΔF is the largest complex discrepancy divided by that peak. '
        'Cross is the largest absolute cross-polar field at a symmetry null, in meters.','',
        'Default uses the public settings. Lean uses a slightly coarser bulk target with '
        'rim grading. Coarse uses survey sizing. Tight applies higher quadrature, a shorter '
        'edge and explicit fin refinement. See [the full options](../checks/current.py). '
        'Show the external-default time ratio only when the indicated solver is at least '
        'as accurate on all six criteria in MATCHED, including phase-sensitive error. '
        'The last table separately uses the scaled comparison runs where available.','']
    speed,dominate = [],[]
    with (ROOT/'current_misses.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['GHz','control','run','azimuth_deg','channel','change_dB','weak','complex_change_m'])
        for ref_name in ['original','tight']:
            group = [g for g in gs if ref_name=='original' or f'tight-{g:g}' in data]
            if not group:
                continue
            lines += [f'## Against {ref_name}','',
                '| GHz | Run | Method | Currents | s | MiB | Ratio | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF / peak | Cross m |',
                '|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
            for g in group:
                target = old[g,'reference'] if ref_name=='original' else data[f'tight-{g:g}']
                primary = next(r for r in base if r['ghz']==g)
                members = [(dict(primary,tag='External'),old[g,'baseline'])]
                members += [(r,data[label(r)]) for r in cases if r['ghz']==g]
                pair = compare_to(members,target)
                for (_,x),r in zip(members,pair):
                    d = r.get('details',r)
                    if ref_name=='original' and r['case']=='production':
                        raw = next(a for a in cases if label(a)==label(r))
                        for k in ['relative_complex_peak','weak_worst_dB','worst_dB','above_floor']:
                            np.testing.assert_allclose(raw[k],r[k],atol=1.e-11)
                    ratio = '–'
                    if r['tag'] not in (ref_name,'External') and comparable(r,pair[0]):
                        ratio = f"{pair[0]['seconds']/r['seconds']:.2f}×"
                    lines.append(f"| {g:g} | {r['tag']} | {d.get('algorithm','external')} | {d['dof']:,} | "
                        f"{r['seconds']:.2f} | {r['peak_MiB']:.1f} | {ratio} | {r['above_floor']} | "
                        f"{r['pct_1dB']:.2f}% | {r['over_3dB']} | {r['worst_dB']:.4f} | {r['looks']-r['above_floor']} | "
                        f"{r['weak_over_3dB']} | {r['weak_worst_dB']:.4f} | {r['relative_complex_peak']:.4g} | {r['leak']:.4g} |")
                    peak = abs(target[:,:2]).max()
                    delta = 20*np.log10(np.maximum(abs(x[:,:2])/peak,1.e-15)/
                                         np.maximum(abs(target[:,:2])/peak,1.e-15))
                    for i,j in np.argwhere(abs(delta)>1):
                        w.writerow([g,ref_name,r['tag'],i,('VV','HH')[j],delta[i,j],
                                    int(abs(target[i,j])<peak*.01),abs(x[i,j]-target[i,j])])
                if extra:
                    with (ROOT/'equal_fields.csv').open(encoding='ascii') as fp:
                        values = list(csv.reader(fp))[1:]
                    for cand in extra:
                        if cand['ghz']!=g:
                            continue
                        a = np.array([row[3:] for row in values if float(row[0])==g and
                                      float(row[1])==cand['factor']],float).view(complex)
                        assert a.shape==(360,3)
                        pair += compare_to([(dict(cand,tag=f"×{cand['factor']:g}"),a)],target)
                compare_crossings(speed,dominate,pair,g,ref_name)
            lines += ['']
    lines += ['## Resource estimates and diagnostics','',
        'Compare memory estimates in decimal GB with process RSS above. Disk is peak scratch '
        'in decimal GB, including factors where applicable. The projected residual and sampled '
        'interior cancellation are diagnostics. Neither bounds the error at a weak look.','',
        '| GHz | Label | Estimate s | Estimate GB | Scratch GB | Max interior | Residual | Warnings |',
        '|---:|:---|---:|---:|---:|---:|---:|:---|']
    for r in new:
        if r['case']=='refused':
            lines.append(f"| {r['ghz']:g} | {r['tag']} | – | – | – | – | – | Stopped after {r['seconds']:.2f} s, "
                         f"{r['peak_MiB']:.1f} MiB. {r['reason']} |")
        else:
            d = r['details']
            h = d.get('hierarchy') or {}
            disk = h.get('scratch_io',{}).get('peak_bytes',0)
            lines.append(f"| {r['ghz']:g} | {r['tag']} | {d['estimated_seconds']:.1f} | {d['estimated_bytes']/1.e9:.2f} | "
                         f"{disk/1.e9:.3f} | {d['interior']['max_field']:.4g} | {d['relative_residual']:.4g} | "
                         f"{' / '.join(d['alerts']) or '–'} |")
    lines += ['','## Common accuracy criteria','',
        'Band requires all samples through the floor within 3 dB and at least 99% within 1 dB. '
        'All adds a 3 dB limit below the floor. The 3 dB only row requires this limit '
        'at every look with no 1 dB threshold. Fast external requires matching or beating the '
        'six errors for the fastest comparison code run even when its errors are large. Exclude '
        'the tight control from the speed search. Ratios divide external by FULL_WAVE. '
        'A dash means there was no qualifying run.']
    if extra:
        lines += ['','Include the additional external resolution settings in [EQUAL](EQUAL.md) '
                  'when searching for the fastest case on this CPU.']
    lines += ['','| GHz | Control | Test | External | FULL_WAVE | Time ratio | RAM ratio |',
              '|---:|:---|:---|:---|:---|---:|---:|',*speed,
              '','## Match every measured baseline setting','',
              'External without a multiplier uses the original edge target. Scale factors '
              'multiply its target length. Show the co-polar percentage within 1 dB through '
              'the floor and both worst changes in dB for each external setting. For each '
              'one search for the fastest FULL_WAVE run at least as accurate on **all six** '
              'metrics. Even this stronger comparison depends on the chosen control.','',
              '| GHz | Control | External | Within 1 dB | Worst dB | Weak dB | FULL_WAVE | Time ratio | RAM ratio |',
              '|---:|:---|:---|---:|---:|---:|:---|---:|---:|',*dominate,
              '','## Reproduce in tools/FULL_WAVE','',
              'Use the controls from MATCHED and the external trials where applicable. '
              'The plan file includes additional verification estimates. Rebuild from the '
              'committed records alone by omitting `--collect` in the last command.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
              'for tag in default lean tight checked; do python -m checks.current "$tag" --plan || exit; done >results/current_plans.jsonl']
    for path in files:
        lines.append('(')
        for r in read(path):
            opts = json.dumps(r['options'],separators=(',',':'))
            lines.append(f"  python -m checks.current {r['tag']} --ghz {r['ghz']:g} --options '{opts}' || exit")
        lines.append(') >'+path)
    extra_arg = ' --external '+' '.join(external) if external else ''
    lines += ['python -m checks.current_report --collect '+' '.join(files)+extra_arg,'~~~','']
    assert plans
    (ROOT/'CURRENT.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    p.add_argument('--external',nargs='+',default=[])
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
