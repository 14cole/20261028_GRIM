"""Score the public round-body calculation and its direct-grid alarms."""
import csv
from argparse import ArgumentParser

import numpy as np

from fullwave.files import CHANNELS
from fullwave.refinement import angular_change,compare_samples
from .family_angle_report import AZ,EL,ZERO,ROOT,inputs,value
from .point_cases import ANGLES
from .point_report import restore
from .ring_cut import WEAK,TIPS
from .rocket_report import read


def measure(row,control,writer):
    d = row['details']
    x,y,z = [np.array(row[t]).view(complex) for t in ('standard','fine','corrected')]
    assert x.shape==y.shape==z.shape==control.shape
    name = row['name']
    if name in WEAK:
        az,el,zeros = AZ,EL,ZERO
    else:
        az,el = np.zeros_like(ANGLES),90.-ANGLES
        zeros = np.zeros_like(control,bool)
        zeros[:,2:] = True
    a,i = np.unique(az,return_inverse=True)
    e,j = np.unique(el,return_inverse=True)
    pos = i.ravel()*len(e)+j.ravel()
    np.testing.assert_array_equal(np.sort(pos),np.arange(len(pos)))
    q = np.argsort(pos)
    flags = d['check_angular']
    point,extra,_ = angular_change(compare_samples(y[q],x[q]),y[q],(a,e),
                                  flags['electrical_radius'],True)
    assert (point.sum(),extra.sum())==(flags['point_count'],flags['extra_count'])
    warn = (point|extra)[pos]
    chk = d['ring_extrapolation']
    factor = d.get('extrapolation_scale',0.)
    assert bool(factor)==chk['applied']
    np.testing.assert_allclose(z,y+factor*(y-x),rtol=1.e-12,atol=1.e-14)
    peak = abs(control).max()
    assert peak>0. and abs(control[zeros]).max()<=1.e-11*peak
    main = (abs(control)>=.01*peak)&~zeros
    weak = ~zeros&~main
    for method,F in [('standard',x),('fine',y),('output',z)]:
        db = compare_samples(F,control,reference=True).db
        abs_db = abs(db)
        large = abs_db>3.
        quiet = large&~zeros&~warn
        for u,v in np.argwhere((abs_db>1.)&~zeros):
            writer.writerow([name,row['ghz'],method,az[u],el[u],CHANNELS[v],
                             int(weak[u,v]),int(warn[u,v]),abs(control[u,v])/peak,
                             db[u,v],abs(F[u,v]-control[u,v]),np.angle(F[u,v]*control[u,v].conjugate(),deg=True)])
        yield dict(name=name,method=method,n=int(main.sum()),good=int((main&(abs_db<=1.)).sum()),
                   bad=int((large&main).sum()),worst=abs_db[main].max(),
                   nw=int(weak.sum()),badw=int((large&weak).sum()),
                   weak=abs_db[weak].max(initial=0.),miss=int(quiet.sum()),
                   leak=abs(F[zeros]).max(),error=abs(F-control).max()/peak)


def rerun():
    rows = read(ROOT/'ring_cut.jsonl')
    repeat = read(ROOT/'ring_repeat.jsonl')
    assert [r['name'] for r in repeat]==['can','spindle','cone','ogive']
    part = ['','## Rerun with the motion advisory','',
        'These four solves preceded the new geometry alert. Replay them under the same '
        'conditions, including the tip examples, and require exact equality of every '
        'stored real and imaginary component on both grids and after correction. '
        'The error of each new field relative to the original run is zero. The '
        'advisory can still change the frequency warnings.','',
        '| Body | GHz | Wall s | CPU s | MiB | Alerts before | After | Added |',
        '|:---|---:|---:|---:|---:|---:|---:|:---|']
    for old,new in zip(rows,repeat):
        for k in ('name','ghz','options','cpu','system','threads','case'):
            assert old[k]==new[k]
        for k in ('standard','fine','corrected'):
            np.testing.assert_array_equal(old[k],new[k])
        a,b = [r['details']['alerts'] for r in (old,new)]
        assert set(a)<=set(b)
        delta = [s for s in b if s not in a]
        assert all(s.startswith('Geometry sensitivity') for s in delta)
        part.append(f"| {new['name']} | {new['ghz']:g} | {new['wall']:.3f} | "
                    f"{new['cpu_s']:.3f} | {new['peak_MiB']:.1f} | {len(a)} | "
                    f"{len(b)} | {' '.join(delta) or '—'} |")
    return part


def make(pilot=False,repeat=False):
    rows = read(ROOT/'ring_cut.jsonl')
    expected = WEAK if pilot else WEAK+TIPS
    if pilot:
        rows = [r for r in rows if r['name'] in WEAK]
    assert [r['name'] for r in rows]==expected
    assert all(r['system']=='linux' and r['threads']==1 for r in rows)
    cpu, = {r['cpu'] for r in rows}
    refs = inputs('high',['80'])
    fields = {} if pilot else restore()
    lines = ['# End-to-end test of the smooth PEC correction','',
        'The public `ring_extrapolate` run returns a corrected complex field or the direct '
        'fine field with an alert. Check its two input grids and its output against '
        '[the independent circular solutions](FAMILY_ANGLE.md) at 80 panels per wavelength '
        'for the weak 2 GHz can and spindle examples.'+
        ('' if pilot else ' For [the pointed examples](POINTS.md) use the finer GHOST fields '
         'from the meridian study. Those profiles have different slopes, rims and tips. '
         'They were excluded from selection of the extrapolation order.'),
        '',f'Linux x64, {cpu}, four-core quota. One low-priority worker per process with concurrent jobs. '
        'Wall and process CPU seconds cover both grids, error checks and extrapolation. '
        'Memory is peak process RSS. Flags count point and additional nearby-direction '
        'warnings on the pair. Alerts count all frequency-level alerts.','',
        '| Shape | GHz | Currents | Wall s | CPU s | MiB | Scale | Applied | Flags | Alerts |',
        '|:---|---:|---:|---:|---:|---:|---:|:---|---:|---:|']
    scores = []
    with (ROOT/'ring_cut_misses.csv').open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['name','GHz','field','azimuth','elevation','channel','weak','local_flag',
                    'reference_over_peak','signed_dB','absolute_m','phase_deg'])
        for row in rows:
            name,g = row['name'],row['ghz']
            if row['case']=='refused':
                lines.append(f"| {name} | {g:g} | — | {row['seconds']:.3f} | — | "
                             f"{row['peak_MiB']:.1f} | — | {row['reason']} | — | — |")
                continue
            d = row['details']
            u = d['check_angular']
            line = (f"| {name} | {g:g} | {d['coarser']['dof']} + {d['dof']} | "
                    f"{row['wall']:.3f} | {row['cpu_s']:.3f} | {row['peak_MiB']:.1f} | "
                    f"{d.get('extrapolation_scale',0.):.6g} | {d['ring_extrapolation']['applied']} | "
                    f"{u['point_count']+u['extra_count']} | {len(d['alerts'])} |")
            lines.append(line)
            if name in WEAK:
                truth = value(refs[name,g,'80'])
            else:
                truth = np.pad(fields[name,'ghost'],((0,0),(0,2)))
            scores.extend(measure(row,truth,w))
    lines.extend(['','Through counts samples within 40 dB of the peak of the circular control. '
        'Weak includes every other nonzero reference. Give the cross-polar leakage at exact '
        'symmetry zeros in meters. Quiet counts errors over 3 dB in either group at directions '
        'with no local warning for that channel, even if the overall frequency raised an alert. '
        'None of the alerts give an error bound. [All discrepancies above 1 dB](ring_cut_misses.csv) '
        'and [fields with diagnostics](ring_cut.jsonl) include the azimuths and weaker returns.','',
        '| Shape | Field | Through | ≤1 | >3 | Worst dB | Weak | >3 | Worst weak dB | Quiet | Leakage m | Max ΔF / peak |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for s in scores:
        lines.append('| {name} | {method} | {n} | {good} | {bad} | {worst:.5g} | {nw} | '
                     '{badw} | {weak:.5g} | {miss} | {leak:.6g} | {error:.5g} |'.format(**s))
    if repeat:
        lines.extend(rerun())
    lines.extend(['','## Reproduce','',
        'Use [the same fixture and GHOST commands](FAMILY_ANGLE.md).'+
        ('' if pilot else ' Also reproduce [the tip controls](POINTS.md).')+
        ('' if not repeat else ' The first four rows of ring_cut predate the motion advisory. '
         'A fresh run of the full loop already contains the added alerts.'),'',
        '~~~sh','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'for name in '+' '.join(WEAK+TIPS if repeat else expected)+'; do',
        '  nice -n 19 python -m checks.ring_cut "$name" || exit',
        'done >results/ring_cut.jsonl'])
    if repeat:
        lines.extend(['for name in can spindle cone ogive; do',
            '  nice -n 19 python -m checks.ring_cut "$name" || exit',
            'done >results/ring_repeat.jsonl'])
    lines.extend(['python -m checks.ring_cut_report'+(' --pilot' if pilot else '')+
                  (' --repeat' if repeat else ''),'~~~',''])
    (ROOT/'RING_CUT.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--pilot',action='store_true')
    p.add_argument('--repeat',action='store_true')
    make(**vars(p.parse_args()))
