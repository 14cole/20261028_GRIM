"""Recompute blind-slot reference refinement and full-wave errors from fields."""
from argparse import ArgumentParser
from pathlib import Path
import csv

import numpy as np

from .groove import THETA,FREQUENCIES,WIDTHS
from .metrics import score
from .rocket_report import read


ROOT = Path('results')


def value(row):
    q = np.array(row['fields']).view(complex)
    assert q.shape==(len(THETA),2 if row['method'].isdigit() else 4)
    assert np.isfinite(q).all()
    return q


def loc(s):
    i,j = divmod(s['index'],2)
    return f"{90.-THETA[i]:g}° {('VV','HH')[j]}"


def records():
    raw = []
    for key,n in [('control',28),('tight',4),('peak',4)]:
        part = read(ROOT/f'groove_{key}.jsonl')
        assert len(part)==n
        raw.extend(part)
    assert all(r['case']=='groove' for r in raw)
    return raw


def controls(raw):
    groups = {}
    for r in raw:
        groups.setdefault((r['mm'],r['ghz']),[]).append(r)
    assert len(groups)==len(WIDTHS)*len(FREQUENCIES)
    ref = {key:max(group,key=lambda t:int(t['method'])) for key,group in groups.items()}
    return groups,ref


def differences(file,key,r,b):
    x = value(r)[:,:2]
    ref = value(b)[:,:2]
    s = score(x,ref)
    peak = abs(ref).max()
    db = 20*np.log10(np.maximum(abs(x),1.e-15*peak)/np.maximum(abs(ref),1.e-15*peak))
    for (i,j),v in np.ndenumerate(db):
        file.writerow([key,r['method'],r['mm'],r['ghz'],b['method'],90.-THETA[i],('VV','HH')[j],
                       abs(ref[i,j])/peak,int(abs(ref[i,j])<.01*peak),v,
                       abs(x[i,j]-ref[i,j])/peak])
    return s


def make(initial=False,trials=False):
    raw = records()
    groups,refs = controls(raw)
    cpu, = {q['cpu'] for q in raw}
    table = ['# Narrow rectangular groove in a metal cylinder','',
        'Cut a blind axial annulus at radius 35 mm in a PEC cylinder of radius 64 mm '
        'and height 86 mm. The cross section is rectangular, depth 60 mm. At '
        '1.2 GHz the depth is near a quarter wavelength. A shorted channel can support '
        'a large field at the opening. Its effective electrical depth also depends on '
        'the fringing field at the mouth. A width of zero denotes a plain cylinder. '
        'Rotate the [profile](../checks/groove.py) into a 64-sided CAD solid. '
        'The independent GHOST calculation uses a circular meridian. Neither code sees '
        'the fields of the other.','',
        f'Linux x64 on {cpu}, one low-priority native worker and one BLAS worker '
        'on a shared four-core quota. Wall seconds cover each call, including any lazy imports '
        'or first setup. CPU seconds cover that process. The resident MiB high-water mark '
        'includes earlier cases in the same command. Compare VV and HH at azimuth 0°, '
        'elevation +90° to −90° in steps of 3°. Use the largest magnitude over these '
        'channels as the reference peak and split at −40 dB. Complex reports the greatest '
        'absolute difference divided by that peak. The location is the worst in-band sample.','',
        '## Meridian resolution','',
        'Use GHOST from the pinned GRIM checkout. P is the absolute panel setting in the '
        'negative count passed to the GHOST segment. For each width and frequency, compare '
        'all levels to the highest P at the same settings. On the final row the difference '
        'from itself is zero. That row is a numerical control with no certified error bound. '
        'The last column gives the largest in-band change relative to the highest-resolution '
        'plain cylinder at that frequency. Read [initial controls](groove_control.jsonl), '
        '[extra resolutions](groove_tight.jsonl) and [finest calls](groove_peak.jsonl).','',
        '| Width mm | GHz | P | s | CPU s | MiB | Worst dB | Weak dB | Location | Complex | Versus plain dB |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|']
    commands = ['18 36 --ghz .83 1.2 >results/groove_control.jsonl',
                '54 72 108 144 --ghz 1.2 --width 2 >results/groove_tight.jsonl',
                '216 288 --ghz 1.2 --width 2 0 >results/groove_peak.jsonl']
    with (ROOT/'groove_samples.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('study method mm GHz control elevation channel ref_to_peak weak signed_dB complex_to_peak'.split())
        for key,group in groups.items():
            b = refs[key]
            for r in sorted(group,key=lambda q:int(q['method'])):
                assert r['cpu']==cpu and r['system']=='linux' and r['threads']==1
                s = differences(w,'meridian',r,b)
                closed = score(value(r),value(refs[0.,key[1]]))
                table += [f"| {key[0]:g} | {key[1]:g} | {r['method']} | {r['wall']:.3f} | {r['cpu_s']:.3f} | "
                          f"{r['peak_MiB']:.1f} | {s['worst_dB']:.6g} | {s['weak_worst_dB']:.5g} | "
                          f"{loc(s) if r is not b else '–'} | {s['relative_complex_peak']:.5g} | "
                          f"{closed['worst_dB']:.6g} |"]
        data = []
        if initial:
            data.append(('initial',42,'Standard and finer grids'))
            commands.append('standard smooth fine >results/groove_initial.jsonl')
            table += ['','Standard retains the input polygon. Smooth resamples ideal circles '
                      'at standard settings. Fine includes circular resampling. Compare the '
                      'maximum magnitude of VH or HV to the control peak in the cross column. '
                      'Symmetry calls for zero. A leakage alert does not identify co-polar errors.']
        if trials:
            data.append(('trial',27,'Near-resonance changes at 2 mm'))
            table += ['','The [experiment](../checks/groove_experiment.py) modifies only the trial '
                      'grid or equation at 1.2 GHz. Use the original polygon unless the name starts '
                      'with smooth or fine. Aligned starts meridian strips from both lips. Shifted '
                      'reverses the strip on the outer channel wall. Quarter, half and single place '
                      'one extra ring on each side of each lip at that multiple of the width. Paired '
                      'also adds one at 1.5 widths. Fixed uses one eighth of the bulk target. Grading '
                      'starts at one quarter width and grows the steps by 1.8. Depth and double '
                      'combine grading with extra wall samples spaced at most two widths and one '
                      'width, respectively, except at the bottom. Bottom also divides the end wall '
                      'in half. Even samples both walls uniformly. Mirror uses four triangles per '
                      'trapezoid. Edge-grade changes the global ratio to 0.22. Shorter increases '
                      'minimum to 10,000. Electric, partial and strong set the magnetic share to '
                      '0, 0.002 and 0.05. Filaments requests 1e−4 near integration tolerance.']
        for key,n,title in data:
            rows = read(ROOT/f'groove_{key}.jsonl')
            assert len(rows)==n
            if key=='trial':
                commands.append('_experiment '+' '.join(q['method'] for q in rows)+' >results/groove_trial.jsonl')
            table += ['',f'## {title}','',f'[All fields and diagnostics](groove_{key}.jsonl). '
                      'Alerts counts messages at each frequency.','',
                      '| Method | mm | GHz | DOF | s | CPU s | MiB | Alerts | ≤1 dB | >3 | Worst dB | Weak dB | Location | Complex | Cross |',
                      '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|']
            refused = []
            for r in rows:
                assert r['cpu']==cpu and r['threads']==1 and r['system']=='linux'
                if r['case']=='refused':
                    refused.append(f"* {r['method']} at {r['mm']:g} mm, {r['ghz']:g} GHz. {r['reason']}")
                    continue
                d = r['details']
                b = refs[r['mm'],r['ghz']]
                s = differences(w,key,r,b)
                cross = abs(value(r)[:,2:]).max()/abs(value(b)).max()
                table += [f"| {r['method']} | {r['mm']:g} | {r['ghz']:g} | {d['dof']} | "
                          f"{r['wall']:.4f} | {r['cpu_s']:.4f} | {r['peak_MiB']:.1f} | {len(d['alerts'])} | "
                          f"{s['pct_1dB']:.2f}% | {s['over_3dB']} | {s['worst_dB']:.6g} | {s['weak_worst_dB']:.5g} | "
                          f"{loc(s)} | {s['relative_complex_peak']:.5g} | {cross:.3g} |"]
            if refused:
                table.extend(['',*refused])
    table += ['','[All signed differences and normalized complex errors](groove_samples.csv).',
              '','## Repeat in tools/FULL_WAVE','',
              'The meridian runs require GHOST at the GRIM base commit and the named reference kit. '
              'Use `08a1ffd` for the original ungraded solver and a fresh process per line.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    table += ['nice -n 19 python -m checks.groove'+('' if s.startswith('_') else ' ')+s for s in commands]
    table += ['python -m checks.groove_report'+(' --initial' if initial else '')+(' --trials' if trials else ''),'~~~','']
    (ROOT/'GROOVE.md').write_text('\n'.join(table),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--initial',action='store_true')
    p.add_argument('--trials',action='store_true')
    make(**vars(p.parse_args()))
