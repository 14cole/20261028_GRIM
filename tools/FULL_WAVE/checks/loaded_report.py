"""Compare the external surface-impedance solver with the two-current model."""
from argparse import ArgumentParser
from pathlib import Path
import json
import csv
import numpy as np

from .rocket_report import read
from .rocket_suite import detail
from .matched_report import comparable


ROOT = Path('results')
CSV = ROOT/'loaded_fields.csv'


def key(row):
    return Path(row['save']).stem.split('-')[1]


def archive(data):
    with CSV.open('w',encoding='ascii',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['run','azimuth']+[p+'_'+s+'_m' for p in ['VV','HH','cross1','cross2'] for s in ['re','im']])
        for name,row in data.items():
            a = np.ascontiguousarray(np.load(row['save']))
            assert a.shape==(360,3 if row['case']=='baseline' else 4)
            assert np.isfinite(a).all() and a.dtype==np.dtype(complex)
            for i,x in enumerate(a.view(float)):
                writer.writerow([name,i,*x,*['']*(8-len(x))])


def scores(data,control):
    runs = {}
    with CSV.open(encoding='ascii') as f:
        reader = csv.reader(f)
        next(reader)
        for label,i,*x in reader:
            dest = runs.setdefault(label,[])
            assert len(dest)==int(i)
            dest.append([float(v) for v in x if v])
    runs = {k:np.asarray(a).view(complex) for k,a in runs.items()}
    assert set(runs)==set(data)
    for name,z in runs.items():
        assert z.shape==(360,3 if data[name]['case']=='baseline' else 4) and np.isfinite(z).all()
    out = {}
    with (ROOT/'loaded_misses.csv').open('w',encoding='ascii',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['run','control','azimuth','channel','signed_dB','control_dB_below_peak','weak','abs_error_m'])
        for ref in dict.fromkeys((control,'fine')):
            t = runs[ref]
            y = t[:,:2]
            peak = abs(y).max()
            for name,z in runs.items():
                assert len(z)==360
                x = z[:,:2]
                s = out[name,ref] = detail(x,y)
                s['leak_m'] = float(abs(z[:,2:]).max())
                if ref=='fine' and name!='fine':
                    for k in ('above_floor','worst_dB','weak_worst_dB','relative_complex_peak'):
                        np.testing.assert_allclose(s[k],data[name][k],rtol=1.e-10,atol=1.e-12)
                below = -20*np.log10(np.maximum(abs(y)/peak,1.e-15))
                delta = 20*np.log10(np.maximum(abs(x),peak*1.e-15)/np.maximum(abs(y),peak*1.e-15))
                for i,j in np.argwhere(abs(delta)>1):
                    writer.writerow([name,ref,i,['VV','HH'][j],delta[i,j],below[i,j],int(below[i,j]>40),
                                     abs(x[i,j]-y[i,j])])
    return out


def write(files,collect):
    old, = read(ROOT/'loaded_fine.jsonl')
    fresh = [r for file in files for r in read(file)]
    results = [*fresh,old]
    data = {key(r):r for r in results if r['case'] in ('production','baseline')}
    assert len(data)==sum(r['case'] in ('production','baseline') for r in results)
    control = 'highRim' if 'highRim' in data else 'fine'
    if collect:
        archive(data)
    result = scores(data,control)
    ext = data['external']
    comparators = {name:r for name,r in data.items() if r['case']=='baseline'}
    assert all((r['kind'],r['ohm'],r['eta'])==(ext['kind'],ext['ohm'],ext['eta'])
               for r in comparators.values())
    pins = ', '.join(f"{k} at `{r['rev']}`" for k,r in comparators.items())
    assert all(r['threads']==4 and r['cpu']==ext['cpu'] and r['ghz']==1.5 for r in results)
    lines = ['# Finned body with uniform impedance on both solvers','',
       f"Linux x64 on {ext['cpu']}, four-core quota. Four native and BLAS threads. "
       'One fresh process per case. The historical [fine](COATING.md) control and '
       'several later runs shared the host with other work. The later comparators '
       'overlapped low-priority volume sweeps and development checks. '
       'Use ratios across runs as observations under different loads. '
       'The 100 inch assembly at 1.5 GHz has a uniform '
       '100 + 15j Ω exterior impedance. Comparison versions are '
       f"{pins}. Each expects Z divided by {ext['eta']} Ω at label 1. Check the label "
       'on every panel after remeshing. Apply its own size rule and surface wave factor. '
       'FULL_WAVE receives impedance in ohms. Neither model resolves a dielectric layer.','',
       'Use 360 equatorial monostatic directions with VV and HH. Cross-polarization '
       'vanishes in the exact geometry. The external code supplies one cross channel. '
       'Keep [the full amplitudes](loaded_fields.csv) and [every change above 1 dB]'
       '(loaded_misses.csv). Reference fields are numerical. Both fine controls are '
       'from FULL_WAVE, so common errors could bias the results. A smaller discrepancy '
       'does not prove higher physical accuracy.','',
       '## Budget of the comparison solver','',
       'The planning calls build the actual matrix layout and stop before assembly. '
       'Seconds and peak MiB include preflight only, with no field score. The 11 GiB '
       'guard belongs to the harness on the 16 GiB test host.','',
       '| Version | GHz | Side m | Unknowns | Plan s | MiB | Estimated GiB | Over guard |',
       '|:---|---:|---:|---:|---:|---:|---:|:---|']
    plan = read(ROOT/'loaded_baseline_plan.jsonl')
    for tag in ('revised','sharp'):
        if tag in comparators:
            plan += read(ROOT/f'loaded_{tag}_plan.jsonl')
    for r in plan:
        assert r['cpu']==ext['cpu'] and r['threads']==4
        label, = [k for k,x in comparators.items() if x['rev']==r['rev']]
        lines.append(f"| {label} | {r['ghz']:g} | {r['edge_m']:.5g} | {r['dof']:,} | {r['seconds']:.3f} | "
                     f"{r['peak_MiB']:.1f} | {r['estimated_GiB']:.3f} | {'yes' if r['over_limit'] else 'no'} |")
    for ref in dict.fromkeys((control,'fine')):
        lines.extend(['',f'## Compared with {ref}','',
            'The band reaches −40 dB relative to the joint control peak. Time includes '
            'remeshing, assembly, factorization, all fields and scoring. Report '
            'process CPU time when available. Peak memory '
            'is process RSS. Give the external time divided by FULL_WAVE time only when '
            'all six [matched criteria](MATCHED.md) are at least as accurate. The '
            'control is excluded from the ratio. ΔF / peak includes phase.','',
            '| Label | Method | Currents | Wall s | CPU s | MiB | Speed | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak | Cross m |',
            '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for name,r in data.items():
            d,s = r.get('details',r),result[name,ref]
            speed = '–'
            if name not in (ref,'fine') and name not in comparators:
                speed = ', '.join(f"{k} {x['seconds']/r['seconds']:.2f}×"
                                  for k,x in comparators.items() if comparable(s,result[k,ref])) or '–'
            work = r.get('elapsed_cpu_s',r.get('process_s'))
            cpu = '–' if work is None else f"{work:.2f}"
            lines.append(f"| {name} | {d.get('algorithm','external')} | {d['dof']:,} | {r['seconds']:.2f} | {cpu} "
                   f"| {r['peak_MiB']:.1f} | {speed} | {s['above_floor']} | {s['pct_1dB']:.2f}% | "
                   f"{s['over_3dB']} | {s['worst_dB']:.4g} | {s['looks']-s['above_floor']} | "
                   f"{s['weak_over_3dB']} | {s['weak_worst_dB']:.4g} | {s['relative_complex_peak']:.4g} "
                   f"| {s['leak_m']:.4g} |")
    if {'highRim','rim','splitRim','denseRim'}<=data.keys():
        a,b = (result['splitRim',k] for k in ('highRim','fine'))
        lines += ['','## Sensitivity to the choice of control','',
                  'Rim and denseRim change the factor while keeping the same finely graded rim. '
                  'Their errors agree closely, even below the floor. SplitRim uses shorter bulk edges '
                  'and more grading. Against highRim the largest weak change on splitRim is '
                  f"{a['weak_worst_dB']:.3f} dB. Against fine, which omits explicit rim refinement and uses another "
                  f"bulk target, it is {b['weak_worst_dB']:.3f} dB. A single comparison would give "
                  'a misleading pass or fail for those low returns. Retain both.']
    lines.extend(['','## Checks','',
            'The projection residual on a compressed run is a sample of the linear error. '
            'Interior is the largest sampled continuation of the exterior electric field '
            'inside the solid relative to the incident field.','',
            '| Label | Target m | Rims | Residual | Interior | Alerts |',
            '|:---|---:|---:|---:|---:|:---|'])
    for name,r in data.items():
        if 'details' in r:
            d = r['details']
            lines.append(f"| {name} | {d['target_m']:.4g} | {d.get('fin_refinement',{}).get('lines',0)} | "
                         f"{d['relative_residual']:.3g} | {d['interior']['max_field']:.4g} | "
                         f"{' / '.join(d['alerts']) or '–'} |")
    for r in fresh:
        if r['case']=='refused':
            lines.append(f"* {key(r)} refused after {r['seconds']:.2f} s at {r['peak_MiB']:.1f} MiB. {r['reason']}")
    lines.extend(['','## Reproduce from tools/FULL_WAVE','',
        'Follow [the external setup](../METHOD.md) and prepare the fine fields '
        'following [COATING.md](COATING.md). Omit `--collect` when rescoring the archive.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'for g in 1.5 3 4; do python -m checks.loaded_baseline --ghz "$g" --plan || exit; done >results/loaded_baseline_plan.jsonl'])
    for tag in ('revised','sharp'):
        if tag in comparators:
            lines.append(f'for g in 1.5 3 4; do python -m checks.loaded_baseline --{tag} --ghz "$g" --plan || exit; done >results/loaded_{tag}_plan.jsonl')
    for file in files:
        lines.append('(')
        for r in read(file):
            if 'rev' in r:
                flag = ' --'+key(r) if r['rev']!=ext['rev'] else ''
                lines.append(f'  python -m checks.loaded_baseline --ghz 1.5{flag} || exit')
            else:
                opt = json.dumps(r['options'],separators=(',',':'))
                lines.append(f"  python -m checks.coated_suite loaded {key(r)} --ghz 1.5 --reference fine --options '{opt}' || exit")
        lines.append(') >'+file)
    lines.extend(['python -m checks.loaded_report --collect '+' '.join(files),'~~~',''])
    (ROOT/'LOADED.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='*',default=['results/loaded_compare.jsonl']+
                   [str(ROOT/name) for name in ('loaded_revised.jsonl','loaded_sharp.jsonl')
                    if (ROOT/name).exists()])
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
