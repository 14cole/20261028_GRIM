"""Does fitting to curved input edges detect an error in the original angular cut?"""
from collections import defaultdict
import csv
from pathlib import Path

import numpy as np

from fullwave.refinement import angular_change,compare_samples
from .airframe_report import SOLVES
from .austin import tables,compare
from .austin_download import REV
from .prime import surface
from .prime_audit_report import load
from .rocket_report import read
from .uncertainty import score,aggregate
from .uncertainty_report import size


ROOT = Path('results')


def field(r,az,refs):
    x = np.array(r['fields'],float).view(complex)
    assert x.shape==(361,4) and np.isfinite(x).all()
    for key,ref in refs.items():
        data = compare(x[:,:2],az,ref)
        for k in ('worst_dB','pct_1dB','over_3dB','weak_worst_dB','weak_over_3dB'):
            np.testing.assert_allclose(data[k],r['scores'][key][k])
    return x


def warnings(x,y,az,kR):
    point,extra,_ = angular_change(compare_samples(x,y),x,(az,[0.]),kR,True)
    return (point|extra)[:,:2]


def make():
    plans = read(ROOT/'chord_plan.jsonl')
    trials = read(ROOT/'chord_fields.jsonl')
    original = read(SOLVES)
    cpu, = {r['cpu'] for r in original+plans+trials}
    assert all(r['system']=='linux' and r['revision']==REV for r in original+plans+trials)
    assert all(r['threads']==4 for r in original+trials) and all(r['threads']==1 for r in plans)
    assert (len(plans),len(original),len(trials))==(4,12,8)
    source = {(r['name'],r['ghz'],r['choice']):r for r in original+trials}
    assert len(source)==20
    lines = ['# Does a smooth target for the mesh fit improve the field?','',
        'Apply the [two chord rules](CHORD.md) to the original AA input only. Subdivide every triangle '
        'into four and displace its three edge midpoints. Refuse a self-intersection. Use this '
        'surface only as the target of the vertex fit. Keep the same AA starting points, '
        'connectivity, fitting iterations, movement limits and complete field calculation as in the '
        '[independent refit](AIRFRAME.md). Recheck the resulting surface against the CC input. '
        'Refit uses CC as its target. CC itself changes the triangulation before meshing. '
        'Compare VV and HH with the published [UT Austin PRIME calculations](PRIME.md), '
        '361 directions at half-degree increments, and split the samples 40 dB below each peak. '
        'These are follow-up tests on known problem cases.','',
        f'Linux on {cpu}, four-core quota. Fresh process per run, four workers except for one-worker '
        'preflight at low priority. Wall time includes loading meshes, making the additional '
        'fits and measuring distances in both directions. MiB is process peak RSS.','',
        '## Plan only','',
        '| Body | Fit | Time s | MiB | Result |',
        '|:---|:---|---:|---:|:---|']
    for r in plans:
        info = r['reason'] if r['case']=='refused' else f"{r['details']['dof']:,} currents"
        lines.append(f"| {r['name']} | {r['choice']} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | {info} |")
    lines += ['','## Complete sweeps','',
              'Shape is the sampled RMS distance to CC in micrometers. ΔF is the maximum complex '
              'change in any polarization from the original AA field divided by its peak. '
              'All measurements and controls are retained in the linked JSON records.','',
              '| Body | GHz | Fit | DoF | Shape | s | MiB | ΔF | Band | ≤1 dB | >3 | Worst dB | Weak | >3 | Weak dB |',
              '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    missed = []
    pool = defaultdict(list)
    with (ROOT/'chord_fields.csv').open('w',newline='',encoding='ascii') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow('name GHz fit az_deg channel weak signed_dB base_dB original_alert shape_alert'.split())
        for case in original:
            if case['choice']!='AA':
                continue
            n,g = case['name'],case['ghz']
            az,refs = tables(n,case['band'])[g]
            truth = 10.**(refs['ref']/20)/np.sqrt(4.*np.pi)
            base = field(case,az,refs)
            fine,old = load(f'{n}-AA-{g:g}')
            np.testing.assert_allclose(base,old,atol=1.e-8,rtol=5.e-8)
            kr = size(surface(n,'AA'),g)
            verified = warnings(fine,base,az,kr)
            prior = compare_samples(base[:,:2],truth,reference=True)
            for choice in ('AA','tangent','crease','refit','CC'):
                r = source[n,g,choice]
                if r['case']=='refused':
                    missed.append(f"* {n} {g:g} {choice} refused after {r['seconds']:.2f} s, "
                                  f"{r['peak_MiB']:.1f} MiB. {r['reason']}")
                    continue
                x = field(r,az,refs)
                d = r['scores']['ref']
                m = r['fit']
                q = m['ending'] or m['starting']
                if choice!='CC':
                    assert m['connectivity']==case['fit']['connectivity']
                    assert r['details']['dof']==case['details']['dof']
                change = abs(x-base).max()/abs(base).max()
                lines.append(f"| {n} | {g:g} | {choice} | {r['details']['dof']:,} | "
                  f"{q['rms_m']*1.e6:.3f} | {r['elapsed']:.2f} | {r['peak_MiB']:.1f} | {change:.4g} | "
                  f"{d['above_floor']} | {d['pct_1dB']:.2f}% | {d['over_3dB']} | {d['worst_dB']:.5g} | "
                  f"{d['looks']-d['above_floor']} | {d['weak_over_3dB']} | {d['weak_worst_dB']:.5g} |")
                flags = warnings(x,base,az,kr) if choice!='AA' else np.zeros_like(verified)
                test = compare_samples(x[:,:2],truth,reference=True)
                for label,mask in [('band',prior.main),('weak',~prior.main)]:
                    pool[choice,label].append(score(prior.db,mask,verified|flags))
                for i,j in np.argwhere((abs(test.db)>1.)|(abs(prior.db)>1.)|(flags&~verified)):
                    out.writerow([n,g,choice,az[i],('VV','HH')[j],int(not prior.main[i,j]),
                                  test.db[i,j],prior.db[i,j],int(verified[i,j]),int(flags[i,j])])
    lines += ['',*missed,'','## Could a second geometry have exposed a miss on the original grid?','',
        'Keep the original AA field fixed when scoring the flags. The AA row uses the existing '
        '[angular warning](WARNINGS.md) from a comparison with the finer AA solve. Also compare '
        'each changed field with original AA using the same rule and take the union of both sets '
        'of flags. This measures the possible gain from an extra field calculation. If a run is '
        'refused the corresponding case is excluded from its method total.','',
        '| Fit | Group | Count | >3 dB | Missed >3 | Worst quiet dB | Flags | Flags on ≤1 |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|']
    for (choice,label),data in pool.items():
        d = aggregate(data)
        lines.append(f"| {choice} | {label} | {d['count']} | {d['off']} | {d['missed']} | "
                     f"{d['quiet']:.5g} | {d['flags']} | {d['good_flags']} |")
    lines += ['','[Every sample over 1 dB on either field and every extra flag](chord_fields.csv). '
              'The input fields are in [the earlier comparison](air_source.jsonl), '
              '[the holdout comparison](verified_aircraft.csv), [shape trials](chord_fields.jsonl) '
              'and [plans](chord_plan.jsonl). Repeat after downloading the [UT Austin tables](PRIME.md).','',
              '~~~bash']
    for group,file in [(plans,'chord_plan'),(trials,'chord_fields')]:
        t = group[0]['threads']
        lines += [f'export OPENBLAS_NUM_THREADS={t} OMP_NUM_THREADS={t} MKL_NUM_THREADS={t}','(']
        for r in group:
            cmd = f"python -m checks.airframe {r['name']} {r['choice']} --band {r['band']}"
            lines.append('  '+('nice -n 19 '+cmd+' --plan' if t==1 else cmd)+' || exit')
        lines.append(f') >results/{file}.jsonl')
    lines += ['python -m checks.chord_fields_report','~~~','']
    (ROOT/'CHORD_FIELDS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    make()
