"""Rescore the baseline at multiple edge lengths against frozen controls."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import numpy as np

from .matched_report import restore,comparable,LABEL,ROOT
from .rocket_report import read
from .rocket_suite import detail


def audit(rows,collect,controls,prefix='equal'):
    path = ROOT/(prefix+'_fields.csv')
    if collect:
        with path.open('w',encoding='ascii',newline='') as f:
            w = csv.writer(f,lineterminator='\n')
            w.writerow(['GHz','scale','azimuth','VV_re_m','VV_im_m','HH_re_m','HH_im_m',
                        'cross_re_m','cross_im_m'])
            for row in rows:
                x = np.ascontiguousarray(np.load(row['save']))
                assert x.shape==(360,3) and x.dtype==np.complex128 and np.isfinite(x).all()
                for i,v in enumerate(x.view(float)):
                    w.writerow([row['ghz'],row['factor'],i,*v])
    values = {}
    with path.open(encoding='ascii') as f:
        r = csv.reader(f)
        next(r)
        for g,scale,i,*args in r:
            parts = values.setdefault((float(g),float(scale)),[])
            assert len(parts)==int(i)
            parts.append([float(v) for v in args])
    assert len(rows)==len(values)
    with (ROOT/(prefix+'_misses.csv')).open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['GHz','scale','azimuth','channel','control_dB_below_peak','test_minus_control_dB',
                    'weak','abs_field_error_m'])
        for row in rows:
            g,scale = row['ghz'],row['factor']
            a = np.array(values[g,scale]).view(complex)
            assert a.shape==(360,3) and np.isfinite(a).all()
            x,y = a[:,:2],controls[g,'reference'][:,:2]
            score = detail(x,y)
            for k in ['above_floor','pct_1dB','over_3dB','weak_over_3dB','weak_worst_dB',
                      'worst_dB','relative_complex_peak']:
                np.testing.assert_allclose(row[k],score[k],rtol=1.e-12,atol=1.e-12)
            peak = abs(y).max()
            db = 20.*np.log10(np.maximum(abs(x),1.e-15*peak)/np.maximum(abs(y),1.e-15*peak))
            depth = -20.*np.log10(np.maximum(abs(y)/peak,1.e-15))
            for i,j in np.argwhere(abs(db)>1):
                w.writerow([g,scale,i,('VV','HH')[j],depth[i,j],db[i,j],int(depth[i,j]>40.),abs(x[i,j]-y[i,j])])
            row.update(cross_m=float(abs(a[:,2]).max()),**score)
    return {key:np.array(v).view(complex) for key,v in values.items()}


def pass_band(row):
    return row['pct_1dB']>=99 and not row['over_3dB']


def common_tests(quick):
    return [('Band',pass_band),
            ('All',lambda r:pass_band(r) and not r['weak_over_3dB']),
            ('3 dB only',lambda r:not r['over_3dB'] and not r['weak_over_3dB']),
            ('Fast external',lambda r:comparable(r,quick))]


def fastest(rows,criterion):
    passed = [r for r in rows if criterion(r)]
    return min(passed,key=lambda r:r['seconds']) if passed else None


def identify(r):
    if r is None:
        return '–'
    label = f"×{r['factor']:g}" if r['case']=='baseline' else LABEL[r['method']]
    return f"{label} ({r['seconds']:.2f} s, {r['peak_MiB']:.0f} MiB)"


def write(files,collect):
    data = [r for file in files for r in read(file)]
    gs = sorted(set(r['ghz'] for r in data))
    main = [r for r in read(ROOT/'matched.jsonl') if r['ghz'] in gs and r['case']!='refused']
    first = next(r for r in main if r['case']=='baseline')
    controls = restore()
    rest = [r for r in data if r['case']=='baseline']
    audit(rest,collect,controls)
    for r in main:
        g = r['ghz']
        x = controls[g,r['method']]
        y = controls[g,'reference']
        r.update(cross_m=float(abs(x[:,2:]).max()),**detail(x,y))
    sample = main+rest
    for r in sample:
        assert r['threads']==4 and r['cpu']==first['cpu']
        if r['case']=='baseline':
            assert r['rev']==first['rev']
    lines = ['# Letting the external solver choose shorter or longer edges','',
           f"Linux x64, {first['cpu']}, four-core quota, four native and BLAS threads. "
           'One large solver process at a time. Report generation, low-priority checks '
           'including a small two-worker trial at 3 GHz and brief compiler and '
           'emulator jobs at 4 GHz shared the host. Repeat the [isolated comparison](MATCHED.md) on '
           'the same 100 inch finned body, 360 monostatic azimuths, in-plane. Multiply '
           f"the external edge target at `{first['rev']}` by each listed scale. "
           'Scale 1 uses the defaults from the original comparison. The code of the '
           'comparison solver is unchanged. Both solvers get to choose their own mesh '
           'and use the same fields for scoring. Wall seconds include remeshing through '
           'the last field and error scoring. Exclude imports, original CAD loading, '
           'the separate plan call and saving the arrays. MiB is process peak RSS.','',
           '**These tests measure sensitivity to resolution.** The reference is a finer '
           'FULL_WAVE calculation with the same material and shape assumptions. A bias '
           'common to both FULL_WAVE calculations could favor it. The external code '
           'is a further estimate of the scatter, with no data proving either exact. '
           'See [the round-body series and GHOST comparisons](FAMILY.md) for other '
           'targets with independent controls.','',
           'Compare all VV and HH samples. The band extends down to 40 dB below the '
           'joint control peak at each frequency. Score weaker samples separately. '
           'ΔF / peak includes phase. At the cross-polarization null show the largest '
           'absolute field in meters. [Scaled fields](equal_fields.csv), [all differences '
           'over 1 dB](equal_misses.csv) and [original complex fields](matched_fields.csv) '
           'support rescoring.','',
           '| GHz | Solver | Scale | Currents | Wall s | MiB | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak | Cross m |',
           '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for g in gs:
        for r in sorted((r for r in sample if r['ghz']==g),key=lambda r:(r['case'],-r.get('factor',0.),r['seconds'])):
            label = 'External' if r['case']=='baseline' else LABEL[r['method']]
            scale = f"{r['factor']:g}" if r['case']=='baseline' else '–'
            n = r.get('details',r)['dof']
            lines.append(f"| {g:g} | {label} | {scale} | {n:,} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | "
                         f"{r['above_floor']} | {r['pct_1dB']:.2f}% | {r['over_3dB']} | {r['worst_dB']:.4f} | "
                         f"{r['looks']-r['above_floor']} | {r['weak_over_3dB']} | {r['weak_worst_dB']:.4f} | "
                         f"{r['relative_complex_peak']:.4g} | {r['cross_m']:.3g} |")
    lines.extend(['','## Fastest observed at common thresholds','',
           'Band requires at least 99% within 1 dB and every in-band sample within '
           '3 dB. All additionally requires every weaker sample within 3 dB. '
           'The 3 dB only row requires this limit at every look, with no 1 dB threshold. For '
           'a separate test, take the fastest external setting in the table, then '
           'search for a FULL_WAVE setting that matches or improves on its score on '
           'all six measures in [MATCHED.md](MATCHED.md). This last test compares '
           'performance at the accuracy of that external setting, which can fall '
           'well short of the target. Use only actual measurements. A dash means '
           'there is no qualifying run. Ratios divide external by FULL_WAVE.','',
           '| GHz | Criterion | External | FULL_WAVE | Time ratio | RAM ratio |',
           '|---:|:---|:---|:---|---:|---:|'])
    for g in gs:
        base = [r for r in sample if r['ghz']==g and r['case']=='baseline']
        new = [r for r in sample if r['ghz']==g and r['case']=='production']
        quickest = min(base,key=lambda r:r['seconds'])
        for name,predicate in common_tests(quickest):
            a,b = fastest(base,predicate),fastest(new,predicate)
            ratios = '– | –' if not (a and b) else f"{a['seconds']/b['seconds']:.2f}× | {a['peak_MiB']/b['peak_MiB']:.2f}×"
            lines.append(f"| {g:g} | {name} | {identify(a)} | {identify(b)} | {ratios} |")
    plans = [r for r in data if r['case']=='plan']
    if plans:
        notes = []
        for r in plans:
            for attempt in rest:
                if (r['ghz'],r['factor'])==(attempt['ghz'],attempt['factor']) and r['over_limit']:
                    notes.append(f"At {r['ghz']:g} GHz, scale {r['factor']:g}, the {r['limit_GiB']:g} GiB "
                                 f"allowance was too small. The run above used {attempt['limit_GiB']:g} GiB "
                                 "as the allowance and finished.")
        lines.extend(['','## Planning limits','',
                  'The comparator harness guards the allocation before matrix assembly. '
                  'GiB here means 2³⁰ bytes.',*notes,'',
                  '| GHz | Scale | Currents | Estimated GiB | Limit GiB | Over |',
                  '|---:|---:|---:|---:|---:|:---|'])
        for r in plans:
            lines.append(f"| {r['ghz']:g} | {r['factor']:g} | {r['dof']:,} | {r['estimated_GiB']:.3f} "
                         f"| {r['limit_GiB']:g} | {'yes' if r['over_limit'] else 'no'} |")
    lines.extend(['','## Reproduce from tools/FULL_WAVE','',
           'Use the external source and runtime described in [METHOD.md](../METHOD.md). '
           'Run the [original comparison](MATCHED.md) first or retain its archived '
           'complex fields. Rebuild this report alone by omitting `--collect` in '
           'the last command.','',
           '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4'])
    for file in files:
        lines.append('(')
        for r in read(file):
            plan = ' --plan' if r['case']=='plan' and not r['over_limit'] else ''
            lines.append(f"  python -m checks.equal {r['ghz']:g} {r['factor']:g} --limit {r['limit_GiB']:g}{plan} || exit")
        lines.append(') >'+file)
    lines.extend(['python -m checks.equal_report --collect '+' '.join(files),'~~~',''])
    (ROOT/'EQUAL.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
