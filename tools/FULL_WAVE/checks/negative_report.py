"""Rescore passive sign changes. Include all weak and main misses and every refusal."""
from pathlib import Path
import csv

import numpy as np

from .metrics import score
from .negative import MEDIA
from .rocket_report import read


def entries(tag,rows,writer):
    lines = [
        '| Case | Mode | DOF | s | MiB | Residual | Power | Alerts | Peak m | Main | ≤1 dB | >3 | Worst dB | Weak | >3 | Worst weak dB | Complex | Cross m |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    refused = []
    for r in rows:
        name,kind = r['name'],r['kind']
        if r['case']=='refused':
            refused.append(f"* {name} {kind} — {r['reason']}. The refusal took "
                           f"{r['seconds']:.3f} s and {r['peak_MiB']:.1f} MiB. No field exists.")
            continue
        d = r['details']
        x = np.array(r['fields']).view(complex)
        truth = np.array(r['reference']).view(complex)
        n = 2 if r['tx'] is None else 4
        ref = np.broadcast_to(truth,(len(x),n))
        assert x.shape==(192,4)
        s = score(x[:,:n],ref)
        peak = abs(ref).max()
        assert abs(s['worst_dB']-r['metrics']['worst_dB'])<1.e-9
        err = 20.*np.log10(np.maximum(abs(x[:,:n]),peak*1.e-15)/np.maximum(abs(ref),peak*1.e-15))
        for row,pol in zip(*np.nonzero(abs(err)>1.)):
            ia,ie = divmod(row,len(r['el']))
            writer.writerow([tag,name,kind,r['az'][ia],r['el'][ie],['VV','HH','VH','HV'][pol],
                             'main' if abs(ref[row,pol])>=peak*.01 else 'weak',err[row,pol],
                             abs(x[row,pol]),abs(ref[row,pol])])
        cross = f"{abs(x[:,2:]).max():.3g}" if n==2 else '–'
        lines.append(f"| {name} | {kind} | {d['dof']:,} | {r['elapsed']:.3f} | {r['peak_MiB']:.1f} | "
                     f"{d['relative_residual']:.2g} | {d['power_check']['relative_violation']:.2g} | "
                     f"{len(d['alerts'])} | {peak:.4g} | {s['above_floor']} | {s['pct_1dB']:.2f}% | "
                     f"{s['over_3dB']} | {s['worst_dB']:.4g} | {s['looks']-s['above_floor']} | "
                     f"{s['weak_over_3dB']} | {s['weak_worst_dB']:.4g} | "
                     f"{s['relative_complex_peak']:.4g} | {cross} |")
    return lines+['']+refused+['']


def write():
    root = Path('results')
    pilot,public = [read(root/('negative_'+key+'.jsonl')) for key in ('pilot','public')]
    refined = read(root/'negative_resolution.jsonl')
    assert len(pilot)==10 and len(public)==16 and len(refined)==3
    rows = pilot+public+refined
    cpu, = {r['cpu'] for r in rows}
    assert all(r['threads']==1 and r['system']=='linux' for r in rows)
    lines = ['# Passive materials with a nonpositive real coefficient','',
        f'Linux x64 on {cpu}, four-core quota, one lower-priority thread '
        'alongside a larger job, with fresh processes. Time covers the complete solve '
        'and power check. Peak process MiB includes the reference calculation.','',
        'Use the 100 mm radius sphere at 0.73 GHz. **Solid** uses a regular interior '
        'and outgoing exterior spherical expansion. **Layer** uses an 80 mm PEC core '
        'and 20 mm of the same material, compared with the exact shell series. Use '
        '48 azimuths and 4 elevations. Both compare all 384 co-polar amplitudes and '
        'report peak absolute leakage in the exact cross nulls. **Bi** uses the solid '
        'with transmitter (33°, −17°), comparing all 768 amplitudes to an independent '
        'vector multipole projection. The radius and layers refer to the ideal geometry. '
        'Each input starts with a level-three triangular core.','',
        f"The largest control change for the solid with a separate multipole projection "
        f"on three looks was {max(r['control_m'] for r in public if r['kind']=='solid'):.3g} m. "
        f"The largest bistatic control change from order 10 to 13 was "
        f"{max(r['control_m'] for r in public if r['kind']=='bi'):.3g} m.",'',
        '| Case | εᵣ | μᵣ |','|:---|---:|---:|']
    for key,(e,u) in MEDIA.items():
        lines.append(f'| {key} | {e:g} | {u:g} |')
    lines += ['','Use a joint peak for the −40 dB floor. Power is the relative violation '
              'of passivity for the sampled incident direction. Complex is the maximum '
              'absolute complex field error divided by peak reference amplitude. '
              '[All magnitude errors above 1 dB](negative_misses.csv) include weak samples.','',
              '## Exploratory settings','',
              'Use the survey edge target and minimum 600. In this trial omit the '
              'interface-wave guard and accept the finite losses directly. The small '
              'mesh triggers the coarse-resolution warning.','']
    with (root/'negative_misses.csv').open('w',encoding='ascii',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['test','name','kind','azimuth','elevation','channel','set','signed_dB','computed_m','control_m'])
        lines += entries('pilot',pilot,writer)
        lines += ['## Public API','',
                  'Use standard resolution for solid and survey for bi and layer, all with '
                  'the regular minimum. Check the local planar dispersion relation. Refuse '
                  'an excessive tangential index. The sign change itself always generates '
                  'an alert. The nearly matched case receives an extra warning.','']
        lines += entries('public',public,writer)
        lines += ['## Finer settings','',
                  'In row order, repeat the electric layer at standard and fine resolution, '
                  'then the almost matched solid at fine resolution. Check absolute error '
                  'and phase. The mesh change improves the layer. The matched solid still '
                  'has large relative error even at the finest setting. A small algebraic '
                  'residual or power defect does not bound this error.','']
        lines += entries('refined',refined,writer)
    lines += ['## Repeat in tools/FULL_WAVE','',
              'Raw diagnostics and complex fields for the [pilot](negative_pilot.jsonl) and '
              'the [public path](negative_public.jsonl), plus [finer meshes](negative_resolution.jsonl). '
              'These single-thread jobs shared the machine, sometimes with each other, and '
              'with the large beveled coating and subsequent validation queue.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
              'names="electric magnetic double conductor foil close slow zero cancel near"',
              '(','for name in $names; do',' nice -n 19 python -m checks.negative "$name" solid || exit',
              'done',') >results/negative_pilot.jsonl','(','for name in $names; do',
              ' nice -n 19 python -m checks.negative "$name" solid --public --quality standard --minimum 2600 || exit',
              'done','for name in electric double cancel; do',' for kind in bi layer; do',
              '  nice -n 19 python -m checks.negative "$name" "$kind" --public --quality survey --minimum 1000 || exit',
              ' done','done',') >results/negative_public.jsonl','(',
              'nice -n 19 python -m checks.negative electric layer --public --quality standard --minimum 2600 || exit',
              'nice -n 19 python -m checks.negative electric layer --public --quality fine --minimum 4800 || exit',
              'nice -n 19 python -m checks.negative cancel solid --public --quality fine --minimum 4800 || exit',
              ') >results/negative_resolution.jsonl',
              'python -m checks.negative_report','python -m unittest checks.test_negative checks.test_material_bands','~~~','']
    (root/'NEGATIVE.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
