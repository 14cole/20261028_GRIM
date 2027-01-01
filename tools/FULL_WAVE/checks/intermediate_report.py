"""Test predeclared changes on both legacy and current finned references."""
from argparse import ArgumentParser
import csv

import numpy as np

from .audit import RESULTS as ROOT, audit, compare, csv_fields, records, require
from .intermediate import CASES,GHZ


def collect(rows):
    with (ROOT/'intermediate_fields.csv').open('w',newline='',encoding='ascii') as stream:
        w = csv.writer(stream,lineterminator='\n')
        w.writerow(['group','tag','azimuth']+[f'{p}_{q}_m' for p in ('VV','HH','VH','HV')
                                             for q in ('real','imag')])
        for r in rows:
            raw = np.load(r['save'],allow_pickle=False)
            require(raw.shape==(360,4) and raw.dtype==complex and np.isfinite(raw).all(),
                    'Incomplete complex result')
            for i,x in enumerate(raw):
                w.writerow([r['group'],r['tag'],i,*np.ascontiguousarray(x).view(float)])


def report(pack):
    rows = records('intermediate_runs')
    require([(r['group'],r['tag'],r['options']['spacing'],r['options']['grading']) for r in rows]
            ==CASES,'Single-grid trial settings changed')
    if pack:
        collect(rows)
    scores = audit()
    fields = csv_fields('intermediate_fields',2)
    controls = {'metal':{'original':csv_fields('matched_fields',2)[str(GHZ),'reference'],
                         'tight':csv_fields('current_fields')[f'tight-{GHZ:g}']},
                'skin':{k:csv_fields('loaded_fields')[k] for k in ('fine','highRim')}}
    cpu, = {r['cpu'] for r in rows}
    intro = [
        '# Do intermediate meshes match the independent implementations?','',
        'The first [four-core comparison](ACCEPTANCE.md) did not find a setting '
        'that met all six scores against both mesh controls for revised at '
        '1.5 GHz. The tighter verify grid of the metal target still had a '
        'larger weak maximum against one control. Define the added trials '
        'in [intermediate.py](../checks/intermediate.py) before running them. '
        'Do not change the public defaults. These are development targets, '
        'already used during method selection. Both reference fields come '
        'from mesh solves, with no known independent bound on either one.','',
        f'Linux x64, {cpu}, four-core quota, four native and four BLAS workers. '
        f'One process per {GHZ:g} GHz run. Use the 100 inch model, 360 monostatic '
        'azimuths and both co-polar channels. The two cross fields vanish by '
        'reflection. Give their largest absolute leakage. Skin uses the '
        '100 + 15j Ω opaque model. Use standard quadrature and local fin '
        'refinement. Step is in air wavelengths and grade is dimensionless. '
        'For metal test the graded rim, the previously tried loaded splitRim '
        'settings, and a single grid using the nominal finer verification '
        'spacing and grading. For skin test splitRim with highRim grading, '
        'then the same short step as the metal trial.','',
        'Elapsed seconds include meshing, solving and evaluating the fields. '
        'Report process CPU seconds, peak RSS in MiB and the preflight time and '
        'peak memory estimates. See [raw profiles](intermediate_runs.jsonl).','',
        '| model | mesh | step | grade | currents | plan s | GB | wall s | CPU s | MiB | residual | alerts |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    details,notes,matches = [],[],[]
    with (ROOT/'intermediate_errors.csv').open('w',encoding='ascii',newline='') as log:
        w = csv.writer(log,lineterminator='\n')
        w.writerow(['group','mesh','control','azimuth','polarization','weak','difference_dB','difference_m'])
        for r in rows:
            a,b,d,opt = r['group'],r['tag'],r['details'],r['options']
            intro.append(f"| {a} | {b} | {opt['spacing']} | {opt['grading']} | {d['dof']:,} | "
                         f"{d['estimated_seconds']:.1f} | {d['estimated_bytes']/1e9:.3f} | "
                         f"{r['seconds']:.2f} | {r['process_s']:.2f} | {r['peak_MiB']:.1f} | "
                         f"{d['relative_residual']:.3g} | {len(d['alerts'])} |")
            for warning in d['alerts']:
                notes.append(f'* {a} {b}. {warning}')
            x = fields[a,b][:,:2]
            for ref,y in controls[a].items():
                z = scores[a,str(GHZ),b,ref]
                details.append(f"| {a} | {b} | {ref} | {z['above_floor']} | {z['pct_1dB']:.3f}% | "
                               f"{z['over_3dB']} | {z['worst_dB']:.5g} | {z['looks']-z['above_floor']} | "
                               f"{z['weak_over_3dB']} | {z['weak_worst_dB']:.5g} | "
                               f"{z['relative_complex_peak']:.6g} | {z['cross_m']:.4g} |")
                y = y[:,:2]
                peak = abs(y).max()
                db = 20*np.log10(np.maximum(abs(x),peak*1.e-15)/np.maximum(abs(y),peak*1.e-15))
                for (i,j),v in np.ndenumerate(db):
                    w.writerow([a,b,ref,i,('VV','HH')[j],int(abs(y[i,j])<.01*peak),v,abs(x[i,j]-y[i,j])])
            for impl in ('first','revised','sharp'):
                other = [scores[a,str(GHZ),impl,n] for n in controls[a]]
                test = [scores[a,str(GHZ),b,n] for n in controls[a]]
                good = [compare(q,g) for q,g in zip(test,other,strict=True)]
                f = other[0]
                ratio = (f"{f['seconds']/r['seconds']:.2f}× | {f['peak_MiB']/r['peak_MiB']:.2f}×"
                         if all(good) else '– | –')
                meets = ' | '.join('yes' if v else 'no' for v in good)
                matches.append(f"| {a} | {b} | {impl} | {f['seconds']:.2f} | "
                               f"{f['peak_MiB']:.1f} | {meets} | {ratio} |")
    lines = intro+['','## Errors','',
        'Use each control’s own joint peak. Count through −40 dB and then '
        'weaker directions. ΔF is maximum absolute complex co-polar difference '
        'over peak. [All fields](intermediate_fields.csv) and '
        '[all differences](intermediate_errors.csv) are retained.','',
        '| model | mesh | control | main | ≤1 dB | >3 | max dB | weak | >3 | max weak dB | ΔF | cross m |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*details,'',
        '## Simultaneous comparison','',
        'First and second refer to original and tight for metal, fine and '
        'highRim for skin. Require the fraction within 1 dB, both counts '
        'and maxima of the 3 dB test, and ΔF to match or improve for each '
        'control. Show external time and memory divided by this setting’s '
        'cost only on a joint match. External pins and full measurement '
        'commands are in [the acceptance report](ACCEPTANCE.md). Host load '
        'varied between runs.','',
        '| model | mesh | external | external s | MiB | first | second | time | RAM |',
        '|---|---|---|---:|---:|---|---|---:|---:|',*matches]
    if notes:
        lines += ['','## Warnings','',*notes]
    lines += ['','## Repeat from the tool folder','','~~~bash',
              'python -m checks.intermediate >results/intermediate_runs.jsonl',
              'python -m checks.intermediate_report --collect','python -m checks.audit --write',
              '~~~','']
    (ROOT/'INTERMEDIATE.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    report(p.parse_args().collect)
