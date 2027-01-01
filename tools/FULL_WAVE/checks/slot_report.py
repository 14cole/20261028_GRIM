"""Validate the automatic groove rule on its pilot and three reserved shapes."""
from pathlib import Path
from itertools import product
import csv

import numpy as np

from .groove import THETA,WIDTHS,FREQUENCIES
from .groove_report import records,controls,value,loc
from .metrics import score
from .rocket_report import read
from .slot_hold import CASES


ROOT = Path('results')
PILOT = set(product(WIDTHS,FREQUENCIES))
HOLD = {(tag,g) for tag,(_,frequencies) in CASES.items() for g in frequencies}


def key(r):
    return (r.get('mm',r.get('name')),r['ghz'])


def profile(r):
    if 'mm' in r:
        return f"{r['mm']:g} mm"
    return r['name']


def dataset(stem,cases,methods,kind):
    rows = read(ROOT/(stem+'.jsonl'))
    expected = set(product(cases,methods))
    assert len(rows)==len(expected)
    assert {(key(r),r['method']) for r in rows}==expected
    for r in rows:
        assert r['threads']==1 and r['system']=='linux'
        assert r['case'] in ('refused',kind)
    return rows


def measure(w,stage,row,ref):
    x,y = value(row)[:,:2],value(ref)
    s = score(x,y)
    peak = abs(y).max()
    db = 20*np.log10(np.maximum(abs(x)/peak,1.e-15)/np.maximum(abs(y)/peak,1.e-15))
    for (i,j),v in np.ndenumerate(db):
        w.writerow([stage,profile(row),row['ghz'],row['method'],ref['method'],
                    90.-THETA[i],('VV','HH')[j],abs(y[i,j])/peak,
                    int(abs(y[i,j])<.01*peak),v,abs(x[i,j]-y[i,j])/peak])
    return s


def make():
    _,refs = controls(records())
    pilot = dataset('groove_release',PILOT,['standard','smooth','fine'],'groove')
    original = dataset('groove_initial',PILOT,['standard','smooth','fine'],'groove')
    hold = dataset('slot_hold_release',HOLD,['plain','standard','fine'],'validation')
    meridian = dataset('slot_hold_control',HOLD,['54','108'],'validation')
    extra = read(ROOT/'slot_hold_tight.jsonl')
    expect = {(k,'216') for k in HOLD}|{(k,'288') for k in HOLD if k[0]!='radial'}
    assert len(extra)==len(expect) and {(key(r),r['method']) for r in extra}==expect
    assert all(r['threads']==1 and r['system']=='linux' for r in extra)
    all_refs = meridian+extra
    for r in all_refs:
        if r['case']=='refused':
            continue
        k = key(r)
        if k not in refs or int(r['method'])>int(refs[k]['method']):
            refs[k] = r
    assert set(refs)==PILOT|HOLD
    cpu, = {r['cpu'] for r in pilot+original+hold+all_refs}
    lines = ['# Automatic PEC groove refinement','',
             'Use the rule frozen at `2dc346e`. In the [pilot](GROOVE.md) the original '
             'discretization missed the return near a quarter-wave depth. Repeat the original '
             'widths with the public solver. Then compare three [reserved profiles](../checks/slot_hold.py) '
             'whose scores did not enter the choice of rule. The radial slot opens out the side, '
             'the twin slots have different depths, and the stepped mouth has unequal wall heights. '
             'All inputs originate as 64-sided solids. Standard retains that polygon. Smooth '
             'and fine permit circular resampling. Plain uses standard resolution without automatic '
             'groove grading. Fine changes meridian and angular resolution together.','',
             f'Linux x64 on {cpu}, one low-priority worker with one BLAS thread sharing a four-core '
             'quota. Wall and process CPU seconds cover one call. RSS in MiB is the process high-water '
             'mark including prior rows in the command. Independent GHOST meridians use circles. '
             'P denotes the absolute value of the requested negative segment count. Compare VV and '
             'HH at azimuth 0° and elevations +90° to −90° in 3° steps against the highest P available '
             'for each profile and frequency. Split at −40 dB from their joint peak. Report the '
             'worst in-band position, weaker errors separately and the maximum absolute complex error '
             'as a percentage of the same peak. Cross is the largest VH or HV relative to the peak. '
             'These channels should vanish by symmetry. A dash means no sample or no measurement.','',
             '## Independent meridian convergence','',
             'Inspect [controls](slot_hold_control.jsonl) and [additional resolutions](slot_hold_tight.jsonl). '
             'A zero in the highest P row denotes a self-comparison. Residual changes in the other rows '
             'measure sensitivity of the reference. For the pilot see [the earlier convergence study](GROOVE.md).','',
             '| Profile | GHz | P | Highest | Wall s | CPU s | MiB | Worst dB | Weak dB | Location | Complex % |',
             '|:---|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|']
    warnings = []
    totals = []
    old = {(key(r),r['method']):r for r in original if r['case']=='groove'}
    with (ROOT/'slot_samples.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('stage profile GHz method reference_P elevation channel ref_to_peak weak signed_dB complex_to_peak'.split())
        for r in sorted(all_refs,key=lambda t:(key(t),int(t['method']))):
            if r['case']=='refused':
                warnings.append(f"* GHOST {profile(r)} {r['ghz']:g} GHz P {r['method']}. {r['reason']}")
                continue
            b = refs[key(r)]
            s = measure(w,'control',r,b)
            weak = f"{s['weak_worst_dB']:.5g}" if s['looks']!=s['above_floor'] else '–'
            lines += [f"| {profile(r)} | {r['ghz']:g} | {r['method']} | {b['method']} | {r['wall']:.3f} | "
                      f"{r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {s['worst_dB']:.6g} | {weak} | "
                      f"{loc(s) if r is not b else '–'} | {s['relative_complex_peak']*100:.5g} |"]
        for stage,rows,file in [('Pilot',pilot,'groove_release'),('Reserved',hold,'slot_hold_release')]:
            lines += ['',f'## {stage} shapes','',
                      f'[Solver fields and details]({file}.jsonl). Add gives the number of inserted meridian '
                      'stations before final sizing. Alerts counts all solver messages marked as alerts. '
                      'Before gives the worst in-band error of the corresponding [earlier pilot](groove_initial.jsonl) '
                      'where available.','',
                      '| Shape | GHz | Method | P | Add | DOF | Wall s | CPU s | MiB | Alerts | Before dB | '
                      '≤1 dB | >3 | Worst dB | Location | Weak >3 | Weak dB | Complex % | Cross |',
                      '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|---:|']
            for r in sorted(rows,key=lambda t:(key(t),['plain','standard','smooth','fine'].index(t['method']))):
                which = f"{profile(r)} {r['ghz']:g} GHz {r['method']}"
                if r['case']=='refused':
                    warnings.append(f"* {which} refused after {r['seconds']:.3f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
                    continue
                d = r['details']
                add = d.get('grooves',{}).get('extra_rings',0)
                b = refs[key(r)]
                s = measure(w,stage,r,b)
                before = '–'
                if stage=='Pilot' and (key(r),r['method']) in old:
                    v = old[key(r),r['method']]
                    before = f"{measure(w,'ungraded',v,b)['worst_dB']:.5g}"
                cross = abs(value(r)[:,2:]).max()/abs(value(b)).max()
                weak = f"{s['weak_worst_dB']:.5g}" if s['looks']!=s['above_floor'] else '–'
                weak_n = s['weak_over_3dB'] if weak!='–' else '–'
                alerts = d['alerts']
                if alerts:
                    warnings.append(f"* {which}. "+' '.join(alerts))
                lines += [f"| {profile(r)} | {r['ghz']:g} | {r['method']} | {b['method']} | {add} | {d['dof']} | "
                          f"{r['wall']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {len(alerts)} | {before} | "
                          f"{s['pct_1dB']:.3f}% | {s['over_3dB']} | {s['worst_dB']:.6g} | {loc(s)} | "
                          f"{weak_n} | {weak} | {100*s['relative_complex_peak']:.5g} | {cross:.3g} |"]
                totals.append((stage,r['method'],s,len(alerts)))


    lines += ['','## All co-polar samples','',
              'Count each frequency and direction separately. Quiet misses count errors above 3 dB '
              'through the floor on runs without any alert. A message at a frequency need not '
              'identify an affected direction. [Signed errors](slot_samples.csv) include every '
              'look and the absolute complex error divided by the control peak.','',
              '| Study | Method | Cases | In band | ≤1 dB | >3 | Quiet misses | Worst dB | Weak | Weak >3 | Complex % |',
              '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for tag,method in sorted({(t,m) for t,m,_,_ in totals}):
        group = [(s,n) for t,m,s,n in totals if (t,m)==(tag,method)]
        target = sum(s['above_floor'] for s,_ in group)
        good = sum(round(s['pct_1dB']*s['above_floor']/100.) for s,_ in group)
        bad = sum(s['over_3dB'] for s,_ in group)
        quiet = sum(s['over_3dB'] for s,n in group if not n)
        weak = sum(s['looks']-s['above_floor'] for s,_ in group)
        bad_weak = sum(s['weak_over_3dB'] for s,_ in group)
        worst = max(s['worst_dB'] for s,_ in group)
        rel = max(s['relative_complex_peak'] for s,_ in group)
        lines += [f"| {tag} | {method} | {len(group)} | {target} | {100*good/target:.4f}% | "
                  f"{bad} | {quiet} | {worst:.6g} | {weak} | {bad_weak} | {100*rel:.5g} |"]
    lines += ['','## Alerts and refusals','',*warnings,'','## Reproduce in tools/FULL_WAVE','',
              'Use the GRIM base checkout with the supplied GHOST kit. Repeat the [ungraded pilot '
              'and meridian commands](GROOVE.md) at their recorded revision first if regenerating '
              'all inputs. Use `2dc346e` for the following solver runs. The last command reads '
              'the archived data in the current checkout.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
              'nice -n 19 python -m checks.groove standard smooth fine --width 2 8 .5 .125 .027 .0027 0 >results/groove_release.jsonl',
              'nice -n 19 python -m checks.slot_hold 54 108 >results/slot_hold_control.jsonl',
              'nice -n 19 python -m checks.slot_hold plain standard fine >results/slot_hold_release.jsonl',
              '(nice -n 19 python -m checks.slot_hold 216 && nice -n 19 python -m checks.slot_hold 288 --names two stepped) >results/slot_hold_tight.jsonl',
              'python -m checks.slot_report','~~~','']
    (ROOT/'SLOTS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    make()
