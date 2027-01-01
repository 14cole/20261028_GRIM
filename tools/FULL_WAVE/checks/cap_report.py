"""Rescore every control from the raw amplitudes, including very weak returns."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from .rocket_report import read
from .prism_sweep_report import scores,command


ROOT = Path('results')


def label(r):
    shape = ('flat'+str(r['sides']) if r['name']=='flat' else f"rocket{r['ghz']:g}")
    mode = f"h{r['free']:g}" if r['free'] else r['quality']
    suffix = '-double' if r['options'].get('precision')=='double' else ''
    return f"{shape}-{mode}-d{r['depth']}p{r['power']}-t{r['threads']}"+suffix


def cmd(r):
    original = f"checks.prism_sweeps {r['name']} {r['quality']} {r['depth']}"
    return command(r).replace(original,original.replace('prism_sweeps','cap_trials')+
                               f" {r['power']} --sides {r['sides']}")


def rescore(rows,w):
    w.writerow(['test','control','az_deg','el_deg','pol','weak','signed_dB','absolute_error_m'])
    for r in rows:
        if r['case']!='cap':
            continue
        key = label(r)
        x = np.array(r['values'],float).view(complex)[:,:2]
        for name,y,v in scores(r):
            yield (f"| {key} | {name} | {v['above_floor']} | {v['pct_1dB']:.2f}% | {v['over_3dB']} | "
                   f"{v['worst_dB']:.4f} | {v['looks']-v['above_floor']} | {v['weak_over_3dB']} | "
                   f"{v['weak_worst_dB']:.4f} | {v['relative_complex_peak']:.4g} |")
            peak = abs(y).max()
            db = 20.*np.log10(np.maximum(abs(x)/peak,1.e-15)/np.maximum(abs(y)/peak,1.e-15))
            for i,j in np.argwhere(abs(db)>1.):
                a,b = divmod(i,len(r['el']))
                w.writerow([key,name,r['az'][a],r['el'][b],('VV','HH')[j],
                            int(abs(y[i,j])<.01*peak),db[i,j],abs(x[i,j]-y[i,j])])


def write(all_cases,double=False):
    counts = dict(cap_smoke=3)
    if all_cases or double:
        counts.update(cap_flat=15,cap_rocket=5,cap_plans=4)
    if double:
        counts['cap_double'] = 4
    groups = {k:read(ROOT/(k+'.jsonl')) for k in counts}
    assert {k:len(a) for k,a in groups.items()}==counts
    rows = sum(groups.values(),[])
    cpu, = {r['cpu'] for r in rows}
    assert len({label(r) for r in rows})==len(rows)
    assert all(r['threads']==r['options']['threads'] and r['system']=='linux' for r in rows)
    lines = ['# Closing a physical layer over a ridge','',
        f'Linux x64 on {cpu}, four-core quota. One process per run. '
        't1 ran at reduced priority with other numerical jobs. '
        't4 uses four native and BLAS workers with brief checks sharing the host. '
        'Time includes meshing, the Maxwell solve and scoring. MiB is peak process RSS. '
        'See [the basis and checks](../METHOD.md#prisms-for-metal-backed-layers).','',
        'Use the [flat bicone and finned rocket](BEVEL.md) at 1.7 and 1.5 GHz respectively '
        'for comparisons. The number after flat counts sides of the input polygon. '
        'The smallest polygons also use minimum 144. G64 is the GHOST meridian calculation. '
        'At each of 181 polar angles test VV and HH against the smooth bicone. '
        'Rocket controls are full interface calculations in the same legacy mesh ordering '
        'on the 360-angle equator. They are mesh comparisons with no absolute truth. '
        'Larger rocket plans use current ordering. An h specifies tangential spacing in '
        'air wavelengths. That can miss waves in the layer. '
        'd is the number of intervals through 2 mm and p the exponent in the first '
        'tangential lift. The changed cells include neighbors sharing the new traces. '+
        ('Double retries the four projected residual failures with double precision, a '
         '3e−6 rank tolerance, unpacked factors and no angle interpolant. '
         'These runs check the numerical result. Thread count and machine load differ.' if double else ''),'',
        '## Complete sweeps','',
        '| Test | Unknowns | Cells | Collapsed | Changed | s | MiB | Residual | Interior max | Cross m |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    warnings = []
    for r in rows:
        key = label(r)
        if r['case']=='refused':
            warnings.append(f"* {key} refused after {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
            continue
        d = r['details']
        warnings.extend(f"* {key}. {a}" for a in d['alerts'])
        if r['case']=='plan':
            continue
        m, = r['prisms']
        lines.append(f"| {key} | {d['dof']:,} | {m['cells']:,} | {m['collapsed']:,} | {m['changed']:,} | "
                     f"{r['seconds']:.2f} | {r['peak_MiB']:.1f} | {d['relative_residual']:.4g} | "
                     f"{d['interior']['max_field']:.4g} | {r['cross_m']:.4g} |")
    lines += ['','## Difference in field','',
        'Split the reference at −40 dB. ΔF is the maximum complex discrepancy divided by '
        'the peak reference magnitude. [Every error above 1 dB](cap_misses.csv).','',
        '| Test | Control | Band | ≤1 dB | >3 | Worst dB | Weak | >3 | Weak dB | ΔF |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'cap_misses.csv').open('w',newline='',encoding='ascii') as f:
        lines += list(rescore(rows,csv.writer(f,lineterminator='\n')))
    lines += ['','## Plans only','',
        'The elapsed time and peak RSS apply to preflight. Other numbers are estimates.','',
        '| Test | Plan s | MiB | Unknowns | Estimate s | RAM GB | Budget GB | Disk GB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        if r['case']=='plan':
            d = r['details']
            lines.append(f"| {label(r)} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | {d['dof']:,} | "
                         f"{d['estimated_seconds']:.1f} | {d['estimated_bytes']/1.e9:.3f} | "
                         f"{d['budget_bytes']/1.e9:.3f} | {d['estimated_disk_bytes']/1.e9:.3f} |")
    lines += ['','## Warnings and refusals','',*warnings,'','## Reproduce','',
              'First regenerate [the beveled reference fields](BEVEL.md) or use their '
              'archived CSV. Raw amplitudes and diagnostics in '+
              ', '.join(f'[{s}]({s}.jsonl)' for s in counts)+'.','',
              '~~~bash','mkdir -p scratch']
    for key,group in groups.items():
        t = group[0]['threads']
        lines += [f'export OPENBLAS_NUM_THREADS={t} OMP_NUM_THREADS={t} MKL_NUM_THREADS={t}','(']
        lines += ['  '+('nice -n 19 ' if t==1 else '')+cmd(r)+' || exit' for r in group]
        lines += [') >results/'+key+'.jsonl']
    lines += ['python -m checks.cap_report'+(' --double' if double else ' --all' if all_cases else ''),'~~~','']
    (ROOT/'CAPS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--all',action='store_true')
    p.add_argument('--double',action='store_true')
    opt = p.parse_args()
    write(opt.all,opt.double)
