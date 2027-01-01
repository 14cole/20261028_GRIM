"""Check surface error warnings, circular projection and extrapolation on retained fields."""
from collections import defaultdict
import csv

import numpy as np

from fullwave.materials import C0
from fullwave.refinement import angular_change,compare_samples
from .family_angle import co_rotate,FRAME
from .family_angle_report import AZ,EL,ZERO,GRID,TARGETS,ROOT,difference,value,inputs,bodies
from .uncertainty import score


def circular(x):
    """Project onto the response of any body of revolution with a known y axis."""
    _,t,q = co_rotate(AZ,EL,FRAME)
    adjoint = q.transpose(0,2,1)
    field = x[:,[0,2,3,1]].reshape(-1,2,2)
    diag = np.diagonal(q@field@adjoint,axis1=1,axis2=2).copy()
    # The axis is a degenerate direction. Every linear basis is equivalent.
    axial = (t==0.)|(t==180.)
    diag[axial] = diag[axial].mean(1)[:,None]
    result = adjoint@(diag[:,:,None]*q)
    return result[:,[0,1,0,1],[0,1,1,0]]


def flags(name,ghz,lo,hi):
    a,ia = np.unique(AZ,return_inverse=True)
    e,ie = np.unique(EL,return_inverse=True)
    index = ia.ravel()*len(e)+ie.ravel()
    np.testing.assert_array_equal(np.sort(index),np.arange(len(index)))
    def public(x):
        return x[np.argsort(index)]
    span = np.ptp(bodies.turned(bodies.ROUND[name][0]).reshape(-1,3),axis=0)
    kr = np.pi*ghz*1.e9*np.linalg.norm(span)/C0
    first,second,_ = angular_change(compare_samples(public(hi),public(lo)),public(hi),(a,e),kr,True)
    return first[index],(first|second)[index]


def trials(lo,hi,x,y):
    """Change the local coordinates or apply Richardson to complex amplitudes."""
    ratio = hi['target_m']/lo['target_m']
    assert 0.<ratio<1.
    yield 'standard',x
    yield 'fine',y
    for p in (1,2):
        yield f'order {p}',y+(y-x)*(ratio**p/(1.-ratio**p))


def make():
    ref = inputs('high',['80'])
    grids = inputs('grids',GRID)
    statistics = defaultdict(list)
    pooled = defaultdict(list)
    unexpected = []
    quiet = []
    with (ROOT/'family_change.csv').open('w',encoding='ascii',newline='') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow('body GHz setting transform method main good bad worst_dB location weak misses weak_dB '
                   'max_complex max_phase_deg null_max_m'.split())
        for name,g in TARGETS:
            control = value(ref[name,g,'80'])
            np.testing.assert_allclose(circular(control),control,atol=1.e-12)
            for setting,lo,hi in [('polygon','standard','fine'),('round','circular','circular-fine')]:
                coarse,detail = grids[name,g,lo],grids[name,g,hi]
                if any(r['case']=='refused' for r in (coarse,detail)):
                    unexpected.append(f'* {name} {g:g} GHz. No complete {setting} pair.')
                    continue
                x,y = value(coarse),value(detail)
                point,angular = flags(name,g,x,y)
                true = compare_samples(y,control,reference=True)
                for i,j in np.argwhere((abs(true.db)>1.)&~ZERO&~point):
                    quiet.append([name,g,setting,AZ[i],EL[i],('VV','HH','VH','HV')[j],
                                  int(not true.main[i,j]),true.db[i,j],int(angular[i,j]),
                                  abs(control[i,j]),abs(y[i,j]-control[i,j]),abs(y[i,j]-x[i,j])])
                for group,mask in [('main',true.main),('weak',~true.main&~ZERO)]:
                    for test,prediction in [('point',point),('angular',angular)]:
                        pooled[setting,group,test].append(score(true.db,mask,prediction))
                for method,z in trials(coarse['details'],detail['details'],x,y):
                    for transform,a in [('none',z),('project',circular(z))]:
                        d = difference(a,control)
                        statistics[setting,transform,method].append(d)
                        w.writerow([name,g,setting,transform,method,d['main'],d['good'],d['bad'],
                                    d['worst'],d['at'].replace('°',''),d['weak'],d['miss'],
                                    d['weak_max'],d['complex'],d['phase'],d['leak_m']])
    with (ROOT/'family_quiet.csv').open('w',encoding='ascii',newline='') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow('body GHz grid az_deg el_deg pol weak signed_dB angular_flag ref_m error_m change_m'.split())
        w.writerows(quiet)
    lines = ['# Weak-return checks on the full supplied angle grid','',
            'Use the [retained fields, timing, processor and reference controls](FAMILY_ANGLE.md). '
            'The comparisons here use the same P80 reference and exclude the identical symmetry '
            'zeros from dB ratios. There are no additional electromagnetic solves.','',
            '## Apply the existing warning tests','',
            'Apply the [preselected rules](CALIBRATION.md) to explicit standard and fine runs. '
            'The grid called round permits circular resampling in both. Polygon keeps the original '
            'surface. These mesh choices and angular interpolation differ from a `verify` call. '
            'Use the actual signed changes on the requested axes. The measured '
            'errors use only the fine field. Count errors over 3 dB with no corresponding '
            'local flag even if the frequency has a global alert. Include flags on accurate '
            'samples to show their cost.','',
            '| Grid | Group | Rule | Count | ≤1 | >3 | Missed >1 | Missed >3 | Flags on ≤1 |',
            '|:---|:---|:---|---:|---:|---:|---:|---:|---:|']
    for key,vals in pooled.items():
        numbers = [sum(v[k] for v in vals) for k in ('count','within','off','missed_one','missed','good_flags')]
        lines.append('| '+' | '.join([*key,*map(str,numbers)])+' |')
    lines += ['','[Every error above 1 dB missed by the point rule](family_quiet.csv). '
              'An angular_flag of 1 means the extra angular test caught the sample.','',
              '## Test two changes to the fields','',
              'Project rotates the scattering matrix to local meridian polarizations, '
              'keeps both diagonal terms and discards both cross terms before rotating back. '
              'At an axial look use the mean of the two diagonal terms. This would be exact '
              'for an ideal round part. A finite polygon has only discrete mirror planes. '
              'Order p attempts a complex extrapolation F_f + (F_f − F_c) rᵖ/(1 − rᵖ), '
              'where r is the ratio of requested fine and standard edge targets. The meshes '
              'can have different edge patterns and the actual convergence rate is unknown. '
              'All changes are offline experiments. Neither is applied to the stored solutions.','',
              '| Grid | Transform | Method | In band | ≤1 | >3 | Worst dB | Weak | Weak >3 | Weak dB | Complex % | Leakage m |',
              '|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for key,vals in statistics.items():
        n,ok,bad,low,weak = [sum(v[k] for v in vals) for k in ('main','good','bad','weak','miss')]
        worst,worst_low,z,zero = [max(v[k] for v in vals) for k in ('worst','weak_max','complex','leak_m')]
        lines.append(f"| {' | '.join(key)} | {n:,} | {100*ok/n:.4f}% | {bad} | {worst:.5g} | "
                     f"{low:,} | {weak} | {worst_low:.5g} | {100*z:.5g} | {zero:.4g} |")
    lines += ['','[Case by case table](family_change.csv). '
              'A projected zero follows from the assumed symmetry and supplies no independent '
              'information about accuracy. Keep the original leakage checks.',*unexpected,'',
              '~~~bash','python -m checks.family_change','~~~','']
    (ROOT/'FAMILY_CHANGE.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    make()
