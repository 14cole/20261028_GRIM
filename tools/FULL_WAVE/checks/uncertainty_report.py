"""Apply the fixed calibration choice to controls outside the selection data."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from fullwave.materials import C0
from fullwave.refinement import compare_samples
from . import prime_audit,prime_audit_report as aircraft
from .austin import tables
from .prime import surface
from .reliability_report import analyze,select,RUNS
from .rocket_report import read
from .uncertainty import rules,score,table


ROOT = Path('results')


def selected():
    data = []
    for r in read(RUNS):
        if r['case']=='checked':
            values,_ = analyze(r)
            data.extend(values)
        else:
            assert r['case']=='refused'
    return select(data)


def size(t,ghz):
    span = float(np.linalg.norm(np.ptp(t.reshape(-1,3),axis=0)))
    return np.pi*ghz*1.e9/C0*span


def prime(paged):
    records = read(aircraft.RUNS)
    if paged:
        records += read(aircraft.PAGE_RUN)
    for r in records:
        if r['case']=='refused':
            continue
        key = aircraft.key(r)
        name,g = r['name'],r['ghz']
        az,refs = tables(name,r['band'])[g]
        fine,coarse = aircraft.load(key)
        t = surface(name,r['mesh'])
        _,db,visible,_,original,_ = prime_audit.samples(fine,coarse,refs['ref'])
        assert int((visible&(abs(db)>3.)).sum())==r['check']['fine']['off']
        yield 'PRIME '+r['mesh'],key,fine,coarse,az,[0.],size(t,g),r,db,visible,original


def rocket():
    from . import checked_report as current
    from .baseline import fixture
    old = current.restore()
    for r in read(current.DATA):
        if r['case']=='refused':
            continue
        g = r['ghz']
        t,az,_,_ = fixture('rocket',g)
        fine = current.load(current.label(r),current.CSV)
        coarse = current.earlier(g)
        _,original,_ = prime_audit.flags(fine,coarse)
        for group,y in [('original',old[g,'reference']),('tight',current.load(f'tight-{g:g}',current.CSV))]:
            s = compare_samples(fine[:,:2],y[:,:2],reference=True)
            yield 'Rocket '+group,f'{group}-{g:g}',fine,coarse,az,[0.],size(t,g),r,s.db,s.main,original


def blind():
    from .blind import AZ,EL
    from .blind_report import local,pair,controls
    for r,c in zip(read(ROOT/'blind_test.jsonl'),controls(read(ROOT/'blind_control.jsonl')),strict=True):
        assert r['name']==c['name']
        if r['case']=='test' and c['case']=='control':
            coarse,fine = pair(r)
            s = compare_samples(fine,pair(c)[1],reference=True)
            yield 'Oblique',r['name'],fine,coarse,AZ,EL,r['kR'],r,s.db,s.main,local(fine,coarse)


def measure(cases,choice,w):
    sums = {}
    rows = []
    for group,key,f,c,az,el,kR,r,db,visible,original in cases:
        mesh = r['details']['mesh_comparison']
        labels = list(dict.fromkeys(('point',choice)))
        methods = dict(rules(f,c,az,el,kR,mesh,monostatic=r.get('tx') is None))
        masks = {k:methods[k][:,:db.shape[1]] for k in labels}
        np.testing.assert_array_equal(masks['point'],original)
        assert not (original&~masks[choice]).any()
        for method,mask in masks.items():
            row = dict(rule=method,main=score(db,visible,mask),weak=score(db,~visible,mask))
            sums.setdefault(group,[]).append(row)
            main,weak = row['main'],row['weak']
            rows.append(f"| {key} | {method} | {kR:.4g} | {mesh['edge_ratio']:.4f} | "
                        f"{main['flags']} | {main['missed']}/{main['off']} | {main['quiet']:.4f} | "
                        f"{weak['flags']} | {weak['missed']}/{weak['off']} | {weak['quiet']:.4f} |")
        for i,j in np.argwhere((abs(db)>1.) | (original!=masks[choice])):
            a,b = divmod(i,len(el))
            w.writerow([key,r['ghz'],az[a],el[b],('VV','HH','VH','HV')[j],int(not visible[i,j]),
                        db[i,j],abs(f[i,j]),abs(f[i,j]-c[i,j]),int(original[i,j]),int(masks[choice][i,j])])
    return sums,rows


def write(choice,paged,include_rocket,include_blind):
    if choice!=selected():
        raise ValueError("Use the original calibration choice")
    cases = list(prime(paged))
    if include_rocket:
        cases.extend(rocket())
    if include_blind:
        cases.extend(blind())
    with (ROOT/'warning_changes.csv').open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['case','GHz','az_deg','el_deg','channel','weak','signed_dB',
                    'fine_magnitude_m','absolute_change_m','point','selected'])
        sums,rows = measure(cases,choice,w)
    lines = ['# Checking the calibrated warning on different bodies','',
        f'Apply **{choice}** as chosen by [the round-body experiment](CALIBRATION.md). '
        'Use that rule as is. Inputs for the rules are the two computed fields, their '
        'direction labels, the electrical radius from the input bounding box and the '
        'ratio of area-weighted RMS longest sides. No reference value enters the flags. '
        'Use independent controls where available to count errors on the fine mesh. '
        '[All errors above 1 dB and all new flags](warning_changes.csv).','',
        'This is an offline replay. No change to the predicted fields or to past '
        'solver logs. A quiet return lacks a local warning. It can still be subject to '
        'a global warning. Repeated angles and opposite directions count individually. '
        'An empty quiet set has maximum zero. Main reaches −40 dB from the control '
        'peak at the frequency. Weak includes every lower return.','',
        '* [PRIME](PRIME_AUDIT.md) uses the published computation for VV and HH. '
        'Keep AA and AB separate. The planes appear in earlier audits and were '
        'excluded from calibration. Use the intervals with completed solves only.']
    cmd = 'python -m checks.uncertainty_report '+choice
    if paged:
        cmd += ' --paged'
    if include_rocket:
        lines.append('* [Rocket](CHECKED.md) checks VV and HH separately against each of '
                     'two numerical controls. The three grids can share bias.')
        cmd += ' --rocket'
    if include_blind:
        lines.append('* [Oblique examples](BLIND.md) were put aside before running. '
                     'Include all four channels and both transmitter modes.')
        cmd += ' --blind'
    for key,group in sums.items():
        lines += ['','## '+key,'']+table(group)
    lines += ['','## Case by case','',
        'Missed / off counts the quiet subset of all errors above 3 dB. Max quiet is '
        'in dB. r denotes the size ratio, fine divided by coarse.','',
        '| Case | Rule | kR | r | Flags | Missed / off | Max quiet | Weak flags | Weak missed / off | Weak max quiet |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|',*rows,'',
        '## Reproduce','',
        'Obtain the pinned PRIME data as described in [the original audit](PRIME_AUDIT.md). '
        'Use the committed fields and diagnostics for each group. The report verifies '
        'the rule selection and reproduces every original pointwise mask.','',
        '~~~bash',cmd,'~~~','']
    (ROOT/'WARNINGS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('choice')
    p.add_argument('--paged',action='store_true')
    p.add_argument('--rocket',action='store_true',dest='include_rocket')
    p.add_argument('--blind',action='store_true',dest='include_blind')
    write(**vars(p.parse_args()))
