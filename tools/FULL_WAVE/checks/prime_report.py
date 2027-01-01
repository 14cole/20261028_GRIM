"""Recheck every direction in the UT Austin PRIME holdouts."""
from __future__ import annotations
from argparse import ArgumentParser
from pathlib import Path
import csv
import json

import numpy as np

from .austin import compare,REV
from .austin_report import controls
from .rocket_report import read

ROOT = Path('results')
FIELDS = ROOT/'prime_fields.csv'
MISSES = ROOT/'prime_misses.csv'
LAB = ROOT/'prime_controls.jsonl'
SCALES = ROOT/'prime_scales.jsonl'


def label(r):
    tag = r['tag'] if r.get('frame')=='published' else 'raw'
    return f"{r['name']}-{r['mesh']}-{tag}-{r['ghz']:g}"


def collect(solved):
    with FIELDS.open('w',newline='',encoding='ascii') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow(['run','az_deg']+[f'{p}_{q}_m' for p in ('VV','HH','VH','HV') for q in ('real','imag')])
        for r in solved:
            data = np.load(r['save'],allow_pickle=False)
            assert data.shape==(361,4)
            for i,row in enumerate(data):
                w.writerow([label(r),i*.5,*np.ascontiguousarray(row).view(float)])
    # Include the equivalent s1 tables for the larger physical models
    # in a separate rescore. Keep the original timed records unchanged.
    from .austin import tables
    with SCALES.open('w',encoding='ascii') as fp:
        for r in solved:
            az,refs = tables(r['name'],r['band'])[r['ghz']]
            for key in sorted(set(refs)-{'ref','meas.m1'}):
                score = compare(reload(label(r))[:,:2],az,refs[key])
                print(json.dumps(dict(run=label(r),source=key,score=score),
                                 allow_nan=False,separators=(',',':')),file=fp)
    with LAB.open('w',encoding='ascii') as fp:
        for name,band in sorted({(r['name'],r['band']) for r in solved}):
            for (freq,kind),d in controls(name,band).items():
                print(json.dumps(dict(name=name,band=band,ghz=freq,source=kind,comparison=d),
                                 allow_nan=False,separators=(',',':')),file=fp)


def reload(label):
    with FIELDS.open(encoding='ascii') as f:
        a = np.array([r[1:] for r in csv.reader(f) if r[0]==label],float)
    np.testing.assert_array_equal(a[:,0],np.arange(361)*.5)
    return np.ascontiguousarray(a[:,1:]).view(complex)


def write(files,store,check):
    records = [r for file in files for r in read(file)]
    host, = {(r['cpu'],r['threads'],r['system']) for r in records if r['case']=='PRIME'}
    assert all(r['cpu']==host[0] and r['system']==host[2] for r in records)
    assert all(r['revision']==REV for r in records)
    runs = [r for r in records if r['case']=='PRIME']
    assert len(runs)==len({label(r) for r in runs})
    if store:
        collect(runs)
    for scale in read(SCALES):
        for r in runs:
            if label(r)==scale['run']:
                r['scores'][scale['source']] = scale['score']
    title = ('[Austin PRIME aircraft](https://github.com/UTAustinCEMGroup/AustinCEMBenchmarks/tree/'
             +REV+'/Austin-RCS-Benchmarks/Problem%20IV-PRIME%20Aircrafts)')
    out = ['# Aircraft holdouts','',
        'Use the '+title+' as supplied. IVA is closed-duct metal. IVB has the same exterior filled '
        'with resin. IVC has curved open ducts in metal. Read all AA or AB triangles in INP format '
        'from the archive. Scale meters by 9.1875 / 592.763 for the closed duct and 9.0116 / 581.3927 '
        'for the open duct, as specified for sizes s1 and s7 in the problem descriptions. The solver '
        'constructs its own frequency mesh. The '
        '[University license](../checks/AUSTIN_LICENSE.txt) applies to the benchmark data. '
        'For resin at 2.58, 5.12, 7 and 10.25 GHz use εr = 2.96 − 0.0963j, 2.91 − 0.086j, '
        '2.90 − 0.0822j and 2.88 − 0.0785j respectively, with μr = 1. No angular, level or material fit.','',
        f'Linux x64, {host[0]}, {host[1]} threads on a four-core quota. Each case runs in a fresh process. '
        'Time starts after loading the comparison data, includes reading and remeshing the aircraft and '
        'ends after scoring. MiB is peak process RSS. Plans include the mesh and cost forecast only. '
        'Labels end with frequency in GHz. The raw controls overlapped short data checks. '
        'The first fine run overlapped lower-priority one-thread numerical tests and '
        'a one-thread mesh plan. '
        'The band preflights used one BLAS thread, with no dense operator, on the same host. '
        'The higher frequency sweeps shared brief intervals with low-priority one-thread '
        'geometry checks, including a bevel plan during the last IVB run. '
        'Raw and standard calculations used the historical NumPy priority order. The fine and band '
        'calculations use stable edge priorities. This can add a mesh change beyond the '
        'change in spacing. The band trials extend to higher frequencies on AA only with '
        'default solver settings. Their reference data were held out of solver development.','',
        '## Azimuth convention','',
        'The first trial (raw) incorrectly assumed that the INP axes matched the diagrams. '
        'Retain those six grids so the large apparent errors are visible. On page one of '
        'each problem description the nose points in positive x, with z up. The supplied '
        'INP meshes have their narrow nose at minimum x. In the standard runs rotate the '
        'input 180° around z before solving. Keep the mesh origin. The table gives the '
        'maximum |y| in the first and last 3% of the original x range. Compare the new '
        'co-polar fields with the raw fields at 180° minus the look angle. The mirror '
        'plane at y = 0 reverses the sign of the cross channels. The error column '
        'takes the maximum complex difference on all four channels divided by peak.','',
        '| Corrected run | −x end m | +x end m | Reindexed ΔF / peak |',
        '|:---|---:|---:|---:|']
    for r in runs:
        if r.get('frame')!='published' or r['tag']!='standard':
            continue
        x = reload(label(r))
        orig = reload(label(dict(r,frame='raw')))[::-1]*[1.,1.,-1.,-1.]
        d = abs(x-orig).max()/abs(x).max()
        u,v = r['raw_end_half_spans']
        out.append(f"| {label(r)} | {u:.6g} | {v:.6g} | {d:.4g} |")
    out += ['',
        '## Planning and run cost','',
        '| Case | Run | Input faces | Currents | Estimate s | Estimate GB | s | MiB | Residual | Alerts or refusal |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|:---|']
    for r in records:
        q = r.get('details',{})
        notes = r.get('reason',' / '.join(q.get('alerts',[])))
        size = q.get('dof',0)
        ram = q.get('estimated_bytes',0)/1.e9
        res = str(format(q['relative_residual'],'.4g')) if 'relative_residual' in q else '–'
        out.append(f"| {label(r)} | {r['case']} | {r['n_input']:,} | {size or '–'} | "
                   f"{q.get('estimated_seconds',0):.2f} | {ram:.2f} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | "
                   f"{res} | {notes or '–'} |")
    if runs:
        out += ['','## Errors against each independent source','',
            'The UT Austin reference calculation (ref) and measurements (meas.m1 through meas.m3) '
            'supply magnitudes of VV and HH. Use the equivalent s1 values as tabulated by the authors. '
            'The additional measurements on larger physical models are rescored from the saved '
            'complex fields in [a separate record](prime_scales.jsonl). The IVC high band uses '
            '10.24 GHz and meas.m3. Count each half-degree sample from 0° through 180° at '
            'zero elevation. The floor is 40 dB below the joint peak of the named source. UT ref '
            'rows compare the published calculation directly with measurement. Weak samples have '
            'separate counts and maxima. Keep [all exceptions above 3 dB](prime_misses.csv) and '
            '[all four computed complex amplitudes](prime_fields.csv), even where there is no control.','',
            '| Case | Source | Through floor | Within 1 dB | >3 dB | Worst dB | Az, channel | Weak | Weak >3 | Weak worst dB |',
            '|:---|:---|---:|---:|---:|---:|:---|---:|---:|---:|']
        with MISSES.open('w',newline='',encoding='ascii') as fp:
            writer = csv.writer(fp,lineterminator='\n')
            writer.writerow(['run','source','az_deg','channel','test_minus_control_dB','below_minus40'])
            def summary(key,kind,s):
                out.append(f"| {key} | {kind} | {s['above_floor']} | {s['pct_1dB']:.2f}% | {s['over_3dB']} | "
                           f"{s['worst_dB']:.3f} | {s['worst_az']:g}° {s['channel']} | {s['looks']-s['above_floor']} | "
                           f"{s['weak_over_3dB']} | {s['weak_worst_dB']:.3f} |")
                for az,ch,error,weak in s['over_3dB_samples']:
                    writer.writerow([key,kind,az,ch,error,int(weak)])
            for r in runs:
                y = reload(label(r))
                if store or check:
                    from .austin import tables
                    az,db = tables(r['name'],r['band'])[r['ghz']]
                    assert set(db)==set(r['scores'])
                for kind,s in sorted(r['scores'].items(),reverse=True):
                    if store or check:
                        z = compare(y[:,:2],az,db[kind])
                        for k,v in s.items():
                            if isinstance(v,float):
                                np.testing.assert_allclose(z[k],v,rtol=1.e-9,atol=1.e-10)
                            else:
                                assert v==z[k],k
                    summary(label(r),kind,s)
            for row in read(LAB):
                if store or check:
                    expected = controls(row['name'],row['band'])[row['ghz'],row['source']]
                    for k,v in row['comparison'].items():
                        if isinstance(v,float):
                            np.testing.assert_allclose(expected[k],v,rtol=1.e-9,atol=1.e-10)
                        else:
                            assert v==expected[k],k
                summary(f"UT ref {row['name']} {row['ghz']:g}",row['source'],row['comparison'])
    extra = [r for r in runs if r['tag']=='band' and 'ref' in r['scores']]
    if extra:
        out += ['','## Higher frequency warnings','',
                'Count default band runs on the AA input. Use only the published computation '
                'here. A miss is any co-polar sample above 3 dB error in the indicated set. '
                'A warning is any alert in the solver record, even if unrelated to the missed '
                'sample. This is a small validation set. A quiet run can be inaccurate.','',
                '| Alert | Cases | Through-floor miss | Weak miss | Below 99% within 1 dB | Worst through floor dB |',
                '|:---|---:|---:|---:|---:|---:|']
        for flagged in (True,False):
            rows = [r['scores']['ref'] for r in extra if bool(r['details']['alerts'])==flagged]
            if rows:
                out.append(f"| {'Yes' if flagged else 'No'} | {len(rows)} | {sum(r['over_3dB']>0 for r in rows)} | "
                           f"{sum(r['weak_over_3dB']>0 for r in rows)} | {sum(r['pct_1dB']<99. for r in rows)} | "
                           f"{max(r['worst_dB'] for r in rows):.4f} |")
    out += ['','## Reproduce','',
        'Use Bash in tools/FULL_WAVE. Only the downloaded archives are needed to check the stored fields '
        'using `--check`. The command without that option or `--collect` regenerates the tables from committed '
        'data alone. Mesh and measurement files stay in ignored scratch storage.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'python -m checks.austin_download --aircraft --descriptions']
    for f in files:
        out.append('(')
        if 'sweepplan' in f:
            out.append('  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1')
        for r in read(f):
            plan = ' --plan' if r['case']=='plan' or 'plan' in Path(f).stem else ''
            if r.get('frame')=='published':
                plan += ' --published'
            if not r.get('stable_order',False):
                plan += ' --historical'
            opts = json.dumps(r['options'],separators=(',',':'))
            out.append(f"  python -m checks.prime {r['name']} --mesh {r['mesh']} --band {r['band']} "
                       f"--tag {r['tag']} --options '{opts}'{plan} || exit")
        out.append(') >'+f)
    cmd = 'python -m checks.prime_report '+' '.join(files)
    out += [cmd+' --collect',cmd,'~~~','']
    (ROOT/'PRIME.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    p.add_argument('--collect',action='store_true',dest='store')
    p.add_argument('--check',action='store_true')
    write(**vars(p.parse_args()))
