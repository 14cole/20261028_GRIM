"""Recheck the supplied round meridians with all four laboratory channels."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
from pathlib import Path

import numpy as np

from fullwave.files import CHANNELS
from orchestration.checks.full_wave import bodies
from .rocket_report import read


ROOT = Path('results')
TARGETS = [(name,g) for name,(_,frequencies) in bodies.ROUND.items() for g in frequencies]
GRID = ['standard','circular','fine','circular-fine']
AZ,EL = bodies.AZ,bodies.EL
# At these looks H or V is perpendicular to the symmetry axis (+y).
ZERO = np.zeros((len(AZ),4),bool)
ZERO[:,2:] = ((abs(AZ)==90.)|(AZ==0.)|(EL==0.))[:,None]


def inputs(tag,methods):
    rows = read(ROOT/f'family_{tag}.jsonl')
    found = {(r['name'],r['ghz'],r['method']):r for r in rows}
    assert len(rows)==len(found) and set(found)=={(*key,m) for key in TARGETS for m in methods}
    assert all(r['threads']==1 and r['system']=='linux' and r['case'] in ('angles','refused') for r in rows)
    return found


def value(r,kind='fields'):
    x = np.array(r[kind]).view(complex)
    assert x.shape==(len(AZ),4 if kind=='fields' else 2)
    assert np.isfinite(x).all()
    return x


def place(i,j):
    return f'{AZ[i]:g}° {EL[i]:g}° {CHANNELS[j]}'


def difference(x,y,tag=None,w=None):
    assert x.shape==y.shape
    peak = float(abs(y).max())
    assert peak>0.
    null = ZERO[:,:x.shape[1]]
    assert abs(y[null]).max(initial=0.)<peak*1.e-11
    # Preserve every weak sample except literal symmetry zeros, which
    # have no finite decibel ratio. Their absolute leakage is reported.
    high = (abs(y)>=.01*peak)&~null
    low = ~high&~null
    err = 20.*np.log10(np.maximum(abs(x)/peak,1.e-15)/np.maximum(abs(y)/peak,1.e-15))
    residual = abs(x-y)
    angle = np.angle(x*np.conj(y),deg=True)
    if w is not None:
        for i,j in np.argwhere((abs(err)>1.)&~null):
            w.writerow([*tag,AZ[i],EL[i],CHANNELS[j],int(low[i,j]),abs(y[i,j])/peak,
                        err[i,j],angle[i,j],residual[i,j]])
    i,j = np.unravel_index(np.argmax(np.where(high,abs(err),-1.)),x.shape)
    cross = high[:,2:]
    return dict(main=int(high.sum()),good=int(np.sum(high&(abs(err)<=1.))),
                bad=int(np.sum(high&(abs(err)>3.))),worst=float(abs(err[high]).max()),at=place(i,j),
                cross=int(cross.sum()),cross_bad=int(np.sum(cross&(abs(err[:,2:])>3.))),
                cross_worst=float(abs(err[:,2:][cross]).max(initial=0.)),
                weak=int(low.sum()),miss=int(np.sum(low&(abs(err)>3.))),
                weak_max=float(abs(err[low]).max(initial=0.)),nulls=int(null.sum()),
                leak_m=float(abs(x[null]).max(initial=0.)),leak=float(abs(x[null]).max(initial=0.)/peak),
                phase=float(abs(angle[high]).max(initial=0.)),complex=float(residual.max()/peak))


def make(high=False,public=False):
    source = inputs('control',['12','20','40'])
    methods = ['12','20','40']
    if high:
        source.update(inputs('high',['80']))
        methods.append('80')
    grids = inputs('grids',GRID) if public else {}
    cpu, = {q['cpu'] for q in [*source.values(),*grids.values()]}
    count, = {r['grim_panels'] for k,r in source.items() if k[2]=='20'}
    assert count==12
    assert all(r['case']=='angles' for r in source.values())
    final = methods[-1]
    lines = ['# All four polarizations on the supplied round-body angles','',
        'Revisit the [can, disk and spindle](FAMILY.md) on the complete direction list. '
        'Use the original meridian coordinates with the axis along y. The reference is circular. '
        'The CAD input has 72 planar sides. Use GHOST at every distinct polar angle, with no '
        'interpolation. Rotate the two meridian fields into laboratory VV, HH, VH and HV. '
        'The four elevations are 0°, 10°, 20° and 30°, each with azimuths −90° through 90° '
        'in 1° steps. At oblique angles the cross channels generally need both meridian fields.','',
        f'Linux x64, {cpu}, one low-priority worker with one BLAS thread, shared four-core '
        'quota. One process per case. Wall and process CPU seconds cover the solve with '
        'geometry and checks, excluding reading the common fixture. MiB is process peak RSS. '
        'P is the magnitude of the negative panel count passed to GHOST. Use '
        f'P{final} as the highest-resolution numerical reference in this study. '
        'Reference refinement measures sensitivity. It does not establish a rigorous error bound.','',
        'At each frequency use one joint peak and split the nonzero samples at −40 dB. '
        'When azimuth is 0° or ±90° or elevation is 0°, one of H and V is perpendicular to '
        'the meridian and there is no cross coupling on the ideal axisymmetric body. '
        'Give absolute leakage at these 380 cross-channel zeros per frequency. Do not '
        'assign dB ratios there. Every other weak look counts, including cross channels. '
        'Complex gives maximum absolute field error as a percentage of the joint peak. '
        'Phase uses the largest absolute wrapped phase difference in band.','',
        '## Which field did the fixture script actually generate?','',
        f'The comment in `bodies.py` mentions 20 panels per wavelength. At the GRIM base revision '
        f'`round_body._PER_WAVELENGTH` is {count}. The fixture uses that module. '
        'Compare the supplied VV and HH amplitudes with a fresh direct evaluation at each '
        'resolution. The comment is preserved in the unmodified reference file. '
        'These columns concern the controls and do not alter the original benchmark.','',
        '| Shape | GHz | P | Unique angles | Wall s | CPU s | MiB | Supplied dB | Supplied weak dB | '
        'Supplied complex % | All vs highest dB | Weak dB | Complex % |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    references = {}
    for name,g in TARGETS:
        ref = references[name,g] = value(source[name,g,final])
        supplied = value(source[name,g,'20'],'supplied')
        for m in methods:
            r = source[name,g,m]
            y = value(r)
            c = difference(supplied,y[:,:2])
            if m==str(count):
                assert c['complex']<1.e-6
            a = difference(y,ref)
            weak = f"{c['weak_max']:.5g}" if c['weak'] else '–'
            lines.append(f"| {name} | {g:g} | {m} | {r['incidences']} | {r['wall']:.3f} | "
                         f"{r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {c['worst']:.5g} | {weak} | "
                         f"{c['complex']*100:.5g} | {a['worst']:.5g} | {a['weak_max']:.5g} | "
                         f"{a['complex']*100:.5g} |")
    if public:
        add_solutions(lines,grids,references)
    names = ['control']+(['high'] if high else [])+(['grids'] if public else [])
    lines += ['','## Repeat in tools/FULL_WAVE','',
              'Use GRIM at the branch base and the named reference files. Recompute the '
              'tables offline from '+', '.join(f'[family_{k}](family_{k}.jsonl)' for k in names)+'.','',
              '~~~bash','mkdir -p scratch/fixtures',
              'python orchestration/checks/full_wave/bodies.py ../.. scratch/fixtures odd',
              'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
              'nice -n 19 python -m checks.family_angle 12 20 40 >results/family_control.jsonl']
    if high:
        lines += ['nice -n 19 python -m checks.family_angle 80 >results/family_high.jsonl']
    if public:
        lines += ['nice -n 19 python -m checks.family_angle standard circular fine circular-fine >results/family_grids.jsonl']
    lines += ['python -m checks.family_angle_report'+(' --high' if high else '')+(' --public' if public else ''),
              '~~~','']
    (ROOT/'FAMILY_ANGLE.md').write_text('\n'.join(lines),encoding='utf8')


def add_solutions(lines,grids,refs):
    lines += ['','## Current solver with and without a circular assumption','',
        'Standard and fine retain the input polygon. Circular and circular-fine permit '
        'additional vertices on the circle with standard and fine settings. The meridian '
        'remains piecewise linear. Resample only for an intended round part. Each group '
        'of columns uses the same highest reference resolution. VV and HH are generally '
        'stronger than the cross channels. X denotes in-band VH and HV. Quiet counts '
        'in-band misses over 3 dB on a run with no alerts. Counts in this table exclude '
        'refusals. Check the [individual exceptions over 1 dB](family_angle_misses.csv).','',
        '| Grid | Runs | Main | ≤1 dB | >3 | Quiet | Worst dB | X | X >3 | X dB | Weak | Weak >3 | Weak dB | '
        'Zeros | Leak m | Phase ° | Complex % |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    details = []
    cross = []
    warnings = []
    groups = defaultdict(list)
    with (ROOT/'family_angle_misses.csv').open('w',encoding='ascii',newline='') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow('body GHz method az_deg el_deg channel weak ref_to_peak signed_dB phase_deg error_m'.split())
        for name,g in TARGETS:
            for m in GRID:
                r = grids[name,g,m]
                key = f'{name} {g:g} {m}'
                if r['case']=='refused':
                    warnings.append(f"* {key} refused after {r['seconds']:.3f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
                    continue
                d = r['details']
                alerts = d['alerts']
                warnings.extend(f'* {key}. {v}' for v in alerts)
                x,y = value(r),refs[name,g]
                s = difference(x,y,(name,g,m),w)
                s['quiet'] = s['bad'] if not alerts else 0
                groups[m].append(s)
                assert s['main']+s['weak']+s['nulls']==x.size
                details.append(f"| {key} | {d['dof']:,} | {r['wall']:.3f} | {r['cpu_s']:.3f} | "
                               f"{r['peak_MiB']:.1f} | {len(alerts)} | {s['main']} | "
                               f"{100*s['good']/s['main']:.3f}% | {s['bad']} | {s['worst']:.5g} | "
                               f"{s['at']} | {s['weak']} | {s['miss']} | {s['weak_max']:.5g} | "
                               f"{s['phase']:.4g} | {100*s['complex']:.5g} |")
                cross.append(f"| {key} | {s['cross']} | {s['cross_bad']} | {s['cross_worst']:.5g} | "
                             f"{s['nulls']} | {s['leak_m']:.5g} | {s['leak']:.5g} |")
    for m,group in groups.items():
        total = {k:sum(s[k] for s in group) for k in ['main','good','bad','quiet','weak','miss','cross','cross_bad','nulls']}
        mx = {k:max(s[k] for s in group) for k in ['worst','weak_max','cross_worst','leak_m','phase','complex']}
        lines.append(f"| {m} | {len(group)} | {total['main']:,} | {100*total['good']/total['main']:.4f}% | "
                     f"{total['bad']} | {total['quiet']} | {mx['worst']:.5g} | {total['cross']:,} | "
                     f"{total['cross_bad']} | {mx['cross_worst']:.5g} | {total['weak']:,} | {total['miss']} | "
                     f"{mx['weak_max']:.5g} | {total['nulls']:,} | {mx['leak_m']:.5g} | {mx['phase']:.4g} | "
                     f"{100*mx['complex']:.5g} |")
    lines += ['','### Individual cases','',
        'Locations are azimuth, elevation and channel. The weak count omits the separately '
        'listed cross nulls. The field error includes them.','',
        '| Body, GHz, grid | DOF | Wall s | CPU s | MiB | Alerts | Main | ≤1 dB | >3 | Worst dB | At | Weak | Weak >3 | Weak dB | Phase ° | Complex % |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|---:|---:|',
        *details,'','### Cross-polarized samples','',
        '| Body, GHz, grid | X | X >3 | Worst X dB | Zeros | Leak m | Leak / peak |',
        '|:---|---:|---:|---:|---:|---:|---:|',*cross,
        '','### Alerts and refusals','',*(warnings or ['None.'])]


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--high',action='store_true')
    p.add_argument('--public',action='store_true')
    make(**vars(p.parse_args()))
