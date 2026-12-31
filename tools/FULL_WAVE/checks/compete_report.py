"""Audit per-look scores against the independent PEC and impedance meridians."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import numpy as np

from .rocket_report import read
from .metrics import score
from .ghost_compare import misses
from .rim_compete import cache,TARGETS,THETA

ROOT = Path('results')


def save(rows):
    saved = set()
    with (ROOT/'compete_fields.csv').open('w',newline='',encoding='ascii') as out:
        w = csv.writer(out,lineterminator='\n')
        labels = [p+'_'+q+'_m' for p in ['VV','HH','cross1','cross2'] for q in ['re','im']]
        w.writerow(['target','method','theta',*labels])
        for row in rows:
            key = row['key']
            for method in ['reference','coarse',row['method']]:
                if (key,method) in saved or (method==row['method'] and row['case']=='refused'):
                    continue
                path = cache(key,'reference' if method=='coarse' else method)
                with np.load(path,allow_pickle=False) as f:
                    data = np.ascontiguousarray(f['coarse'] if method=='coarse' else f['field'])
                    np.testing.assert_array_equal(THETA,f['theta'])
                assert data.dtype==complex and np.isfinite(data).all()
                for angle,values in zip(THETA,data.view(float)):
                    w.writerow([key,method,angle,*values,*['']*(8-len(values))])
                saved.add((key,method))


def restore():
    arrays = {}
    with (ROOT/'compete_fields.csv').open(encoding='ascii',newline='') as f:
        r = csv.reader(f)
        next(r)
        for key,method,theta,*values in r:
            dest = arrays.setdefault((key,method),[])
            assert THETA[len(dest)]==float(theta)
            dest.append([float(x) for x in values if x])
    return {k:np.asarray(v).view(complex) for k,v in arrays.items()}


def check(data):
    arrays = restore()
    controls = {}
    with (ROOT/'compete_misses.csv').open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['target','method','theta','channel','signed_dB','weak','abs_field_error_m'])
        for row in data:
            if row['case']=='refused':
                continue
            name,method = row['key'],row['method']
            a = arrays[name,'coarse' if method=='reference' else method]
            b = arrays[name,'reference']
            assert b.shape==(len(THETA),2) and len(a)==len(b)
            s = score(a[:,:2],b)
            for k in ['worst_dB','weak_worst_dB','pct_1dB','weak_over_3dB','over_3dB','relative_complex_peak']:
                np.testing.assert_allclose(s[k],row[k],rtol=1.e-11,atol=2.e-12)
            if method=='reference':
                controls[name] = row
            for d in misses(a[:,:2],b,THETA):
                w.writerow([name,method,d['theta'],d['channel'],d['signed_dB'],int(d['weak']),d['delta_m']])
    return controls


def in_band(r,all_looks):
    return (r['case']!='refused' and r['pct_1dB']>=99 and r['over_3dB']==0
            and (not all_looks or r['weak_over_3dB']==0))


def fastest(rows,weak):
    eligible = [r for r in rows if in_band(r,weak)]
    return min(eligible,key=lambda r:r['wall_s']) if eligible else None


def write(files,collect):
    rows = [r for path in files for r in read(path)]
    assert len(set((r['key'],r['method']) for r in rows))==len(rows)
    keys = list(dict.fromkeys(r['key'] for r in rows))
    old = [dict(r,key=r['name'],wall_s=r['seconds'],leakage_m=0.)
           for f in ('rims_trial','rims_hold') for r in read(ROOT/(f+'.jsonl'))
           if r['case']=='rim_ref' and r['name'] in keys]
    data = old+rows
    if collect:
        save(data)
    controls = check(data)
    assert set(keys)==set(controls)
    ext = next(r for r in rows if r['method']=='external')
    assert all(r['cpu']==ext['cpu'] and r['threads']==(1 if r['method']=='reference' else 4) for r in data)
    lines = ['# Independent thin-wall comparisons with the external solver','',
          f"Linux x64 on {ext['cpu']}, four-core quota. Use a fresh process with four BLAS "
          'and native threads for each 3-D solve. Wall seconds cover the full mesh and solve. '
          'Loading the code and source shape, scoring and saving are excluded. MiB gives '
          'the peak resident set. GHOST controls use one thread. The earlier PEC controls '
          'shared this host with other tests as recorded in [RIMS.md](RIMS.md).','',
          'The reference is a continuous body of revolution computed by GHOST. Each 3-D '
          f"code gets the same {ext['sides']}-sided geometry, with no special instructions "
          'about axial symmetry. Circular explicitly interprets the rings as samples of '
          'circles. External uses its default edge length and surface impedance normalized '
          f"by free-space impedance at `{ext['rev']}`. Standard is automatic FULL_WAVE. "
          'General uses dense 3-D triangles with no added rim rule. Graded adds inward '
          'rim detection. Fine uses graded dense triangles with finer quadrature, and '
          'cyclic-fine retains the automatic rotational mesh at fine settings.','',
          'VV and HH count separately. The band reaches 40 dB below the common reference '
          'peak per target. The weak set contains all smaller magnitudes. Cross shows the '
          'maximum absolute cross-polar leakage in meters. ΔF / peak includes phase. '
          'Archive [all channels](compete_fields.csv) and [every co-polar error above '
          '1 dB](compete_misses.csv). The reference itself has numerical error, especially '
          'at nulls. Its two resolutions use the same formulation.','',
          '## Meridian stability','',
          'The last columns compare the coarser control against the finer one. '
          'Seconds include both orders. Angles run from 0° to 180° at 1.25° increments. '
          'The geometry comes from [rim_cases.py](../checks/rim_cases.py).','',
          '| Key | Profile | GHz | Impedance Ω | Panels / λ | Wall s | MiB | Worst dB | Weak worst dB | ΔF / peak |',
          '|:---|:---|---:|:---|:---|---:|---:|---:|---:|---:|']
    for key in keys:
        r = controls[key]
        z = r.get('model',{}).get('blocks',{}).get('*',{}).get('impedance')
        ohm = f"{z[0]:g}{z[1]:+g}j" if z else 'PEC'
        lines.append(f"| {key} | {r['name']} | {r['ghz']:g} | {ohm} | {r['panels']//2} to {r['panels']} | "
                     f"{r['wall_s']:.2f} | {r['peak_MiB']:.1f} | {r['worst_dB']:.4g} | "
                     f"{r['weak_worst_dB']:.4g} | {r['relative_complex_peak']:.4g} |")
    lines.extend(['','## Three-dimensional solutions','',
       '| Key | Method | Currents | Wall s | CPU s | MiB | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak | Cross m |',
       '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in rows:
        if r['method']=='reference' or r['case']=='refused':
            continue
        lines.append(f"| {r['key']} | {r['method']} | {r['dof']:,} | {r['wall_s']:.2f} | {r['cpu_s']:.2f} | "
              f"{r['peak_MiB']:.1f} | {r['above_floor']} | {r['pct_1dB']:.2f}% | {r['over_3dB']} | "
              f"{r['worst_dB']:.4g} | {r['looks']-r['above_floor']} | {r['weak_over_3dB']} | "
              f"{r['weak_worst_dB']:.4g} | {r['relative_complex_peak']:.4g} | {r['leakage_m']:.3g} |")
    lines.extend(['','## Matched thresholds','',
        'Band requires at least 99% of samples within 1 dB and no errors above 3 dB through '
        'the floor. All also requires no weak sample above 3 dB. Use the fastest measured '
        'FULL_WAVE method meeting each threshold on the unchanged polygonal input. '
        'Exclude circular. Give external over FULL_WAVE ratios only when both pass.','',
        '| Key | Test | External | FULL_WAVE | Time ratio | Memory ratio |',
        '|:---|:---|:---|:---|---:|---:|'])
    for key in keys:
        group = [r for r in rows if r['key']==key and r['method'] not in ('reference','circular')]
        for weak in (False,True):
            a = fastest([r for r in group if r['method']=='external'],weak)
            b = fastest([r for r in group if r['method']!='external'],weak)
            ratios = '– | –' if not (a and b) else f"{a['wall_s']/b['wall_s']:.2f}× | {a['peak_MiB']/b['peak_MiB']:.2f}×"
            lines.append(f"| {key} | {'All' if weak else 'Band'} | {'pass' if a else '–'} | "
                         f"{b['method'] if b else '–'} | {ratios} |")
    lines.extend(['','## Alerts and refusals',''])
    for r in rows:
        label = f"{r['key']} {r['method']}"
        if r['case']=='refused':
            lines.append(f"* {label} refused after {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
        elif r.get('details',{}).get('alerts'):
            lines.append(f"* {label} — "+'. '.join(r['details']['alerts']))
    lines.extend(['','## Reproduce from tools/FULL_WAVE','',
          'Supply GHOST and the comparison code following [METHOD.md](../METHOD.md). '
          'Generate the PEC controls as in [RIMS.md](RIMS.md). For a report from existing '
          'data omit `--collect` in the last command.','',
          '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4'])
    for file in files:
        lines.append('(')
        for r in read(file):
            env = 'OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 ' if r['method']=='reference' else ''
            lines.append(f"  {env}python -m checks.rim_compete {r['key']} {r['method']} || exit")
        lines.append(') >'+file)
    lines.extend(['python -m checks.compete_report --collect '+' '.join(files),'~~~',''])
    (ROOT/'COMPETE.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
