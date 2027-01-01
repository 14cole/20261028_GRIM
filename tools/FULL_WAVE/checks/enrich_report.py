"""Compare fixed-support enrichment with exact or independent meridian data."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path

import numpy as np

from fullwave.refinement import MAIN,WEAK,compare_samples
from .enrich_cases import measures
from .rocket_report import read


ROOT = Path('results')
KEYS = ('original','coarse','local','coupled','diagonal','full')
MODES = KEYS[2:]


def label(r):
    high = '-H' if r['high'] else ''
    return f"{r['name']}-{r['ghz']:g}-{r['size']}-{r['style']}{high}"


def review(r,values,writer):
    target = values['target']
    coarse = values['coarse'][:,:2]
    exact = compare_samples(coarse,target,reference=True)
    valid = abs(target)>1.e-12*exact.peak
    main = valid & exact.main
    weak = valid & ~main
    missed = valid & (abs(exact.db)>3)
    differences = {}
    alerts = {}
    for k in KEYS:
        a = values[k]
        assert a.shape==(len(target),4) and np.isfinite(a).all()
        for key,v in measures(a,target).items():
            np.testing.assert_allclose(v,r['scores'][k][key],rtol=1.e-10,atol=1.e-12)
        differences[k] = compare_samples(a[:,:2],target,reference=True).db
    summary = {}
    for k in MODES:
        move = compare_samples(values[k][:,:2],coarse)
        hit = (move.main & (move.relative>MAIN)) | (
               ~move.main & (move.relative>WEAK) & (move.stronger>=1.e-4*move.peak))
        alerts[k] = hit
        better = abs(differences[k])<abs(exact.db)
        newly_bad = (abs(differences[k])>3) & ~missed & valid
        a = summary[k] = {}
        for name,mask in [('main',main),('weak',weak)]:
            fail = missed & mask
            a[name] = {name:int(np.count_nonzero(m)) for name,m in dict(
                samples=mask,flag=hit&mask,fail=fail,found=hit&fail,
                improved=better&fail,new=newly_bad&mask,remain=(abs(differences[k])>3)&fail).items()}
    worst = np.maximum.reduce([abs(d) for d in differences.values()])
    for i,j in np.argwhere(valid & (worst>3.)):
        writer.writerow([label(r),values['az'][i],values['el'][i],['VV','HH'][j],
                         -20.*np.log10(abs(target[i,j])/exact.peak),int(weak[i,j]),
                         *[differences[k][i,j] for k in KEYS],*[int(alerts[k][i,j]) for k in MODES]])
    return dict(label=label(r),summary=summary)


def store(rows):
    with (ROOT/'enrichment_misses.csv').open('w',encoding='ascii',newline='') as f, (
            ROOT/'enrichment_flags.jsonl').open('w',encoding='ascii') as log:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['case','azimuth','elevation','channel','control_depth_dB','weak',
                    *[k+'_minus_control_dB' for k in KEYS],*[k+'_alert' for k in MODES]])
        for r in rows:
            with np.load(r['path'],allow_pickle=False) as values:
                x = review(r,dict(values),w)
                print(json.dumps(x,allow_nan=False),file=log)


def table(lines,records):
    lines += ['','## Missed samples and potential warnings','',
        'Test each enrichment as a local warning for errors in the restricted solution. '
        'The independent control alone determines the score. A miss exceeds 3 dB on '
        'the restricted solution. The warning uses only the two current spaces. '
        'Use the same relative complex thresholds as [refinement](../fullwave/refinement.py). '
        'When either amplitude reaches 1% of the enriched peak, flag a phasor change '
        'above 1 − 10^(−1/20) relative to the larger magnitude. For weaker values reaching '
        '0.01% of peak use 1 − 10^(−3/20). Ignore the two cross channels. Repeat '
        'samples across grids are counted separately. This exercise evaluates a '
        'possible estimator. The public solver has no such enrichment option.','',
        'Found counts misses which the indicator flags. Remaining counts original '
        'misses still over 3 dB after applying the correction. New counts other '
        'samples pushed over 3 dB. See [individual misses](enrichment_misses.csv), '
        'including changes relative to the control at the same angle for all methods.','',
        '| Split | Band | Trial | Samples | Misses | Flags | Found | Missed flags | Remaining | New |',
        '|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|']
    flags = read(ROOT/'enrichment_flags.jsonl')
    assert [r['label'] for r in flags]==[label(r) for r in records]
    for style in ('red','star'):
        for band in ('main','weak'):
            for k in MODES:
                data = [g['summary'][k][band] for r,g in zip(records,flags) if r['style']==style]
                if not data:
                    continue
                v = {name:sum(row[name] for row in data) for name in data[0]}
                lines.append(f"| {style} | {band} | {k} | {v['samples']:,} | {v['fail']} | {v['flag']} | "
                             f"{v['found']} | {v['fail']-v['found']} | {v['remain']} | {v['new']} |")


def write(files,collect):
    data = [r for path in files for r in read(path)]
    rows = [r for r in data if r['case']=='enrichment']
    assert len({label(r) for r in rows})==len(rows)
    if collect:
        store(rows)
    first = rows[0]
    lines = ['# Enrich the current on fixed faces','',
        f"Linux x64, {first['cpu']}, four-core quota, {first['threads']} BLAS and native workers. "
        'A fresh process per row with all the variants of a single mesh in one run. '
        'Lower-priority volume and boundary tests shared the host. '
        'Time through solving the enriched system includes remeshing, the original '
        'face solve, all assemblies, local trials, exact Schur elimination, field evaluation '
        'and the equation checks. Exclude loading the modules and rescoring. Peak MiB is '
        'process RSS. This deliberately small, dense test spends extra time to isolate the '
        'element space. All timings and errors are for the same runs.','',
        'The closed bodies use the [supplied GHOST and sphere controls](FAMILY.md) '
        'with the general unstructured remesher, 0.225 wavelength bulk target, grading '
        '0.78, no fin grading, symmetry or alignment and a magnetic share of 0.03. '
        'PEC and sheet are open disks with zero or 85 + 15j Ω impedance, using the '
        'conforming geometry and GHOST data from [the nonmatching sheet tests](DG.md). '
        'Case names give target, GHz, minimum current request or radial interval count '
        'and split. H selects higher quadrature on both old and child panels.','',
        'Use the [nested functions](../METHOD.md#nested-currents-on-fixed-triangles). '
        'Star divides a triangle in three at the centroid. Red divides by four using '
        'edge midpoints, adding edge differences too. Original uses the parent quadrature. '
        'Coarse restricts the enriched matrix to exactly those currents. The three '
        'inexact Schur inverses use local face and edge blocks of D, coupled D, or the '
        'block diagonal of the exact Schur matrix. Full eliminates the entire Schur '
        'matrix. ΔQ is the largest change between Original and Coarse divided by the '
        'Original peak. Residual is the largest relative column error for the full '
        'equation. Dual is the difference between the corrected reaction and the '
        'direct evaluation of the enriched currents, divided by peak.','',
        '| Case | Coarse size | Full size | Wall s | MiB | ΔQ | Residual | Dual |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        assert r['threads']==r['workers']==first['threads'] and r['cpu']==first['cpu']
        lines.append(f"| {label(r)} | {r['dof']:,} | {r['enriched']:,} | {r['wall_s']:.3f} | "
                     f"{r['peak_MiB']:.1f} | {r['quadrature']:.3g} | {r['residual']:.3g} | {r['reaction']:.3g} |")
    lines += ['','## Largest differences from independent controls','',
        'Worst absolute difference in dB through / below 40 dB down from the joint '
        'peak of VV and HH. At control nulls below 10⁻¹² of peak, give the largest '
        'leakage over all methods in meters. A dash indicates an empty class.','',
        '| Case | Through | Weak | Original | Coarse | Local | Coupled | Diagonal | Full | Nulls | Leak m |',
        '|:---|---:|---:|:---|:---|:---|:---|:---|:---|---:|---:|']
    for r in rows:
        s = r['scores']
        count = s['full']['above_floor']
        weak = s['full']['looks']-count
        def format_pair(a):
            weak_error = f"{a['weak_worst_dB']:.3f}" if weak else '–'
            return f"{a['worst_dB']:.3f} / {weak_error}"
        pairs = ' | '.join(format_pair(s[k]) for k in KEYS)
        zero = s['full']['zeros']
        worst = f"{max(a['zero_m'] for a in s.values()):.3g}" if zero else '–'
        lines.append(f"| {label(r)} | {count} | {weak} | {pairs} | {zero} | {worst} |")
    table(lines,rows)
    for r in data:
        if r['case']=='refused':
            lines += ['',f"{label(r)} refused after {r['seconds']:.2f} s at "
                      f"{r['peak_MiB']:.1f} MiB. {r['reason']}."]
    lines += ['','## Reproduce','',
             'In tools/FULL_WAVE first generate the supplied fixtures as in FAMILY '
             'and the two open disk references as in DG. To rebuild only the report '
             'from the checked results, run the last line without `--collect`.','',
             '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4']
    for path in files:
        lines.append('(')
        for r in read(path):
            high = ' --high' if r['high'] else ''
            lines.append(f"  python -m checks.enrich_cases {r['name']} {r['ghz']:g} {r['size']} "
                         f"{r['style']}{high} || exit")
        lines.append(') >'+path)
    lines += ['python -m checks.enrich_report --collect '+' '.join(files),'~~~','']
    (ROOT/'ENRICHMENT.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
