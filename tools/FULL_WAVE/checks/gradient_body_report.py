"""Score ordinary and enriched conforming shell solutions on sharp biconical supports."""
from pathlib import Path
import csv

import numpy as np

from .air_prism import SLOPES
from .bevel_report import lookup
from .metrics import score
from .rocket_report import read


ROOT = Path('results')
SHELLS = dict(gradient_pilot=(24,150,'survey'),gradient_sharp=(72,1000,'survey'),
              gradient_fine=(72,4800,'fine'))


def experiment():
    data = {label:read(ROOT/(label+'.jsonl')) for label in [*SHELLS,'air_prism']}
    for label,(sides,n,quality) in SHELLS.items():
        group = data[label]
        assert len(group)==8+(label=='gradient_sharp')
        assert all((r['sides'],r['options']['minimum'],r['options']['quality'])==(sides,n,quality) for r in group)
        for i,j in [(1,2),(2,4)]:
            x = [r for r in group if (r['method'],r['n']) in [('quadratic',i),('linear',j)]]
            if len(x)==2 and all(q['case']=='layer' for q in x):
                a,b = x
                assert a['details']['dof']==b['details']['dof']
    for name in SLOPES:
        rows = [r for r in data['air_prism'] if r['name']==name]
        assert len(rows)==8
        assert len({r['signature'] for r in rows if 'signature' in r})==1
    assert all(q['system']=='linux' and q['threads']==1 and q['ghz']==1.7 for g in data.values() for q in g)
    return data


def field(r):
    y = np.array(r['fields']).view(complex)
    assert y.shape==(181,2 if r['method']=='ghost' else 4) and np.isfinite(y).all()
    return y


def label(r):
    return r['method']+(str(r['n']) if r['n'] else '')


def write():
    data = experiment()
    cpu, = {r['cpu'] for g in data.values() for r in g}
    control = lookup('point-G64')
    air = data['air_prism']
    refs = {r['name']:r for r in air if r['method']=='ghost' and r['n']==64}
    lines = ['# Through-thickness enrichment on a sharp point','',
        'Run the [slanted layer choices](GRADIENT.md) on a [bicone](BEVEL.md). '
        'The core has radius 96 mm and slope 0.1. Extend two 2 mm layers from the '
        'opposite faces to their intersection. Both faces belong to one coating with '
        'εᵣ = 2.72 − 0.08j and μᵣ = 1.15 − 0.02j. Allow a miter up to 12 times the intended '
        'thickness. Compare with the circular GHOST P64 control for the actual long point. '
        'GHOST P32 to P64 changes are in the bicone report.','',
        'The label after each method counts intervals. Surface uses transmission, linear '
        'uses the ordinary prism space. Gradient, normal and quadratic are diagnostic '
        'alternatives only. Every completed 3-D solve used dense double precision and '
        'all incident directions. The two-interval ordinary wedge costs the same number '
        'of unknowns as the single quadratic wedge. The inputs, original fields, '
        'diagnostics and alerts are retained below. The new tilt check arrived after '
        'these material runs. The long miter already triggered a warning.','',
        f'Linux x64 on {cpu}. Separate processes with one native worker and one BLAS thread '
        'at low priority on a shared four-core quota. Wall and CPU seconds include remeshing '
        'and field solution. MiB is process peak RSS. 1.7 GHz, azimuth 0°, elevations +90° to '
        '−90° in 1° steps. Split VV and HH at 40 dB below their joint control peak. Give the '
        'largest absolute complex discrepancy as a percentage of peak and the maximum spurious '
        'VH or HV relative to the same peak. These cross channels should vanish. '
        'See [every discrepancy over 1 dB](gradient_misses.csv).']
    refused = []
    quiet = []
    def table():
        return ['','| Case | Model | DOF | Wall s | CPU s | MiB | Residual | Main | ≤1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF % | Cross |',
                '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'gradient_misses.csv').open('w',encoding='ascii',newline='') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow('case model elevation_deg channel weak signed_dB abs_error_m'.split())
        def row(title,r,y):
            if r['case']=='refused':
                refused.append(f"* {title} {label(r)}, {r['seconds']:.3f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
                return
            x = field(r)
            s = score(x[:,:2],y)
            if 'scores' in r:
                np.testing.assert_array_equal(y,np.asarray(r['controls']['G64']).view(complex))
                for k,v in s.items():
                    np.testing.assert_allclose(v,r['scores']['G64'][k],atol=1.e-12)
            z = r.get('details')
            if z and not z['alerts'] and (s['over_3dB'] or s['weak_over_3dB']):
                quiet.append(f"* {title} {label(r)}. {s['over_3dB']} in band, "
                             f"{s['weak_over_3dB']} below the floor.")
            dof = f"{z['dof']:,}" if z else '–'
            res = f"{z['relative_residual']:.4g}" if z else '–'
            peak = abs(y).max()
            cross = f"{abs(x[:,2:]).max()/peak:.4g}" if z else '–'
            db = 20.*np.log10(np.maximum(abs(x[:,:2]),1.e-15*peak)/np.maximum(abs(y),1.e-15*peak))
            for i,j in np.argwhere(abs(db)>1.):
                w.writerow([title,label(r),90-i,('VV','HH')[j],int(abs(y[i,j])<.01*peak),
                            db[i,j],abs(x[i,j]-y[i,j])])
            lines.append(f"| {title} | {label(r)} | {dof} | {r['wall']:.3f} | {r['cpu_s']:.3f} | "
                         f"{r['peak_MiB']:.1f} | {res} | {s['above_floor']} | {s['pct_1dB']:.3f}% | "
                         f"{s['over_3dB']} | {s['worst_dB']:.5g} | {s['looks']-s['above_floor']} | "
                         f"{s['weak_over_3dB']} | {s['weak_worst_dB']:.5g} | "
                         f"{s['relative_complex_peak']*100:.5g} | {cross} |")
        lines += ['','## Magnetic dielectric layer','',
                  'Pilot and sharp use survey settings with 24 and 72 input sides, '
                  'respectively. Both hit the wavelength limit. Fine retains the 72-sided '
                  'input and uses fine quality with a 4,800 minimum setting.',*table()]
        for tag in SHELLS:
            for r in data[tag]:
                row(tag.removeprefix('gradient_'),r,control)
        lines += ['','## Air inside the same pair of surfaces','',
                  'Air between the metal and the outermost surface should contribute no '
                  'scattering. To test the field spaces, keep the two meshes produced with '
                  'the original material and change its constitutive data at assembly. '
                  'Check equality of the ordered triangle coordinates by their recorded digest. '
                  'An ordinary job removes the redundant boundary. Bare denotes a separate '
                  'solve with only the input PEC. The cone slopes are 0.1 for point, 0.4 for '
                  'blunt and 1 for wide. Each GHOST run uses only the circular PEC meridian. '
                  'P64 compared with itself gives zero. All use 72 input sides and survey quality '
                  'with a minimum setting of 1,000 for the 3-D solvers.',*table()]
        for r in air:
            row(r['name'],r,field(refs[r['name']]))
    lines += ['','## Decision','',
              'The periodic layer results do not transfer to a sharp miter. On the fine input '
              'a single gradient interval improves the largest error but still misses badly. '
              'Even the surface calculation needs a different treatment at the rim. '
              'The air test excludes dielectric contrast as a necessary cause of failure. '
              'Remaining differences include tangential resolution, exterior integral traces, '
              'singular fields and cell distortion. Keep the additional fields out of the '
              'user-facing solver. Do not rely on small linear residuals to justify a long offset.']
    lines += ['','## Misses over 3 dB on runs without alerts','',*(quiet or ['None.'])]
    if refused:
        lines += ['','## Refusals','',*refused]
    lines += ['','## Reproduce','',
              'Use the saved [pointed control](BEVEL.md). Inputs and outputs include '+
              ', '.join(f'[{k}]({k}.jsonl)' for k in data)+'. The last command needs only the archived files.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    for tag,(sides,n,quality) in SHELLS.items():
        pairs = ' '.join(f'"{r["method"]} {r["n"]}"' for r in data[tag])
        lines += [f'for q in {pairs}; do',
                  f'  nice -n 19 python -m checks.gradient_trial point $q --sides {sides} --minimum {n} --quality {quality} || exit',
                  f'done >results/{tag}.jsonl']
    lines += ['for a in point blunt wide; do',
              '  for q in "ghost 32" "ghost 64" "bare 0" "surface 0" "linear 1" "gradient 1" "quadratic 1" "linear 2"; do',
              '    nice -n 19 python -m checks.air_prism "$a" $q || exit','  done',
              'done >results/air_prism.jsonl','python -m checks.gradient_body_report','~~~','']
    (ROOT/'GRADIENT_BODY.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
