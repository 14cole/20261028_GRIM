"""Check a fixed rim angle criterion on previously quiet and new physical coatings."""
from argparse import ArgumentParser
from collections import Counter
import csv
from pathlib import Path

import numpy as np

from .acute_replay import pilot,name
from .edge_layer import CASES
from .metrics import score
from .rocket_report import read


ROOT = Path('results')
FILES = ('edge_layer','edge_layer_hold')


def field(r):
    x = np.array(r['fields'],dtype='d').view(complex)
    assert x.shape==(181,2 if r['method'].isdigit() else 4)
    assert np.isfinite(x).all()
    return x


def degree(acute):
    return f"{acute['minimum_deg']:.4f}" if acute else '–'


def command(r):
    return f"nice -n 19 python -m checks.edge_layer {r['name']} {r['method']} {r['quality']} --sides {r['sides']}"


def build(hold):
    by_name = {f:read(ROOT/(f+'.jsonl')) for f in FILES[:1+hold]}
    rows = sum(by_name.values(),[])
    assert len(rows)==len(set(name(r) for r in rows))
    angles = read(ROOT/'acute_replay.jsonl')
    paired = list(pilot())
    assert len(angles)==len(paired)==17
    cpu, = {r['cpu'] for r in rows+angles}
    assert all(r['threads']==1 and r['system']=='linux' for r in rows+angles)
    assert Counter(r['name'] for r in rows)==({'medium':13,'acute':5,'sixty':5,'broad':5}
                                              if hold else {'medium':13})
    controls = {r['name']:r for r in rows if r['method']=='64'}
    assert all((r['slope'],r['ghz'],r['thickness_m'])==CASES[r['name']] for r in rows)
    assert len(controls)==1+3*hold
    logged = {r['label']:r for r in angles}
    lines = ['# Material corners below the long miter limit','',
        'The pilot uses a 72-sided metal bicone of radius 96 mm and height twice the radius times '
        'the slope. Each planar face is offset by the specified thickness, with a sharp miter. '
        'The layer has relative ε = 2.72 − 0.08i and μ = 1.15 − 0.02i. Compare with '
        'GHOST on the corresponding smooth meridian, using angular samples from 0° through 180° '
        'at one-degree steps. Score the 362 VV and HH amplitudes together. '
        'Cross is the maximum absolute cross-polarized amplitude in meters.','',
        'The intermediate slope exposed a failure with [air on a fixed grid](GRADIENT_BODY.md). '
        'Fix a warning below 60° based on the bisector geometry before testing three other slopes. '
        'A warning calls for review even if the error on this sample set is small.','',
        '| Shape | Slope | GHz | Layer mm | Miter ratio | Smooth angle ° |',
        '|:---|---:|---:|---:|---:|---:|']
    for key,r in controls.items():
        angle = np.degrees(2.*np.arctan(r['slope']))
        lines.append(f"| {key} | {r['slope']:g} | {r['ghz']:g} | {1000*r['thickness_m']:g} | "
                     f"{r['ratio']:.5f} | {angle:.4f} |")
    lines += ['','## Fields and cost','',
        f'Linux x64 on {cpu}, four-core quota, one worker per solve at low priority on a busy host. '
        'Wall time includes preparation and the field calculation, CPU seconds cover the same steps '
        'without queueing. MiB is peak RSS. The 32 and 64 rows refer to meridian panels per '
        'wavelength. Compare each result to 64. Its own error is unknown. Auto uses the public '
        'transmission solver, triangle forces the general dense mesh, circular and mirror opt in to '
        'ring smoothing or its mirror variant. Prism uses the given number of intervals through '
        'the coating. ΔF is peak absolute complex error divided by the peak control.','',
        '| Sweep | DoF | Wall s | CPU s | MiB | Band | ≤1 dB | >3 | Worst dB | Weak | >3 | Weak dB | ΔF | Cross m | Wedge ° |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    warnings = []
    counts = Counter()
    with (ROOT/'edge_layer_misses.csv').open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('name theta_deg channel weak signed_dB absolute_m'.split())
        for r in rows:
            key = name(r)
            if r['case']=='refused':
                warnings.append(f"* {key} refused after {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
                continue
            data = r.get('details',{})
            x,y = field(r),field(controls[r['name']])
            row = (f"| {key} | {data.get('dof','–')} | {r['wall']:.2f} | "
                   f"{r['cpu_s']:.2f} | {r['peak_MiB']:.1f} |")
            if r['method']=='64':
                lines.append(row+' control |'+' – |'*9)
                continue
            d = score(x[:,:2],y)
            a = logged[key]['acute'] if key in logged else data.get('acute_wedges')
            cross = '–' if x.shape[1]==2 else f'{abs(x[:,2:]).max():.4g}'
            lines.append(row+f" {d['above_floor']} | {d['pct_1dB']:.2f}% | {d['over_3dB']} | "
                       f"{d['worst_dB']:.5g} | {d['looks']-d['above_floor']} | {d['weak_over_3dB']} | "
                       f"{d['weak_worst_dB']:.5g} | {d['relative_complex_peak']:.4g} | {cross} | {degree(a)} |")
            if r['name']!='medium' and data:
                assert bool(a)==(r['slope']<1./np.sqrt(3.))
                assert bool(a)==any('acute material' in m for m in data['alerts'])
                worst = max(d['worst_dB'],d['weak_worst_dB'])
                counts[bool(a),0 if worst<=1. else 1 if worst<=3. else 2] += 1
            warnings.extend(f"* {key}. {s}" for s in data.get('alerts',[]))
            peak = abs(y).max()
            db = 20.*np.log10(np.maximum(abs(x[:,:2])/peak,1.e-15)/np.maximum(abs(y)/peak,1.e-15))
            for i,j in np.argwhere(abs(db)>1.):
                w.writerow([key,i,('VV','HH')[j],int(abs(y[i,j])<.01*peak),db[i,j],abs(x[i,j]-y[i,j])])
    lines += ['','[All errors over 1 dB](edge_layer_misses.csv). The split is 40 dB below the '
              'reference peak. For medium the angle comes from replaying preflight. Its archived '
              'Maxwell runs predate the new warning.']
    if hold:
        lines += ['','Count completed 3-D runs on the three additional shapes by their single '
                  'worst look, including weak returns. This counts only the angle check.','',
                  '| Wedge alert | ≤1 dB | 1 to 3 dB | >3 dB |','|:---|---:|---:|---:|']
        for yes in (True,False):
            lines.append('| '+('Yes' if yes else 'No')+' | '+' | '.join(str(counts[yes,j]) for j in range(3))+' |')
    lines += ['','## Replay old preflights','',
              'Replan the previously run pilot and the [plain explicit interfaces](WEDGE.md) '
              'with the updated check. No currents are solved here. Check that dimension and '
              'options other than thread count agree. The first count includes all the alerts '
              'in the previous run. The second counts current preflight alerts only.','',
              '| Prior field | DoF | Prior alerts | Plan alerts | Wedge ° | Wall s | MiB |',
              '|:---|---:|---:|---:|---:|---:|---:|']
    for z,(file,old) in zip(angles,paired):
        q = old['details']
        assert (z['label'],z['file'],z['dof'])==(name(old),file,q['dof'])
        assert bool(z['acute'])==any('acute material' in m for m in z['alerts'])
        lines.append(f"| {z['label']} | {z['dof']} | {len(z['before'])} | {len(z['alerts'])} | "
                     f"{degree(z['acute'])} | {z['seconds']:.2f} | {z['peak_MiB']:.1f} |")
    lines += ['','## Alerts in the field runs','',*warnings,'','## Reproduce','',
              'The old pilot uses solver commit `0f670f9`, before the warning in `fe54735`. '
              'Use the archived pilot to check which diagnostics were originally quiet. '
              'Regenerating with current code includes the warning. Raw measurements are in '+
              ', '.join(f'[{f}]({f}.jsonl)' for f in [*by_name,'acute_replay'])+'.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    for file,group in by_name.items():
        lines += ['(']+['  '+command(r)+' || exit' for r in group]+[') >results/'+file+'.jsonl']
    lines += ['nice -n 19 python -m checks.acute_replay >results/acute_replay.jsonl',
              'python -m checks.edge_layer_report'+(' --hold' if hold else ''),'~~~','']
    (ROOT/'EDGE_LAYER.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--hold',action='store_true')
    build(p.parse_args().hold)
