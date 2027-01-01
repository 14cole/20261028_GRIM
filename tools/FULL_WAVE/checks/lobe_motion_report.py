"""Replay geometric sensitivity indicators with and without solving two grids."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
from pathlib import Path

import numpy as np

from fullwave.files import CHANNELS
from fullwave.refinement import compare_samples
from .austin import tables
from .lobe_motion import indicators,single,shapes,angle
from .prime_audit import samples
from .uncertainty import score,table


ROOT = Path('results')


def controls(case):
    group,_,f,c,_,_,_,r,d,main,_ = case
    if group.startswith('PRIME'):
        ref = tables(r['name'],r['band'])[r['ghz']][1]['ref']
        coarse,df,valid,*_ = samples(f,c,ref)
        np.testing.assert_array_equal(main,valid)
        np.testing.assert_allclose(df,d,atol=1.e-12)
    elif group.startswith('Meridians'):
        y = np.array(r['control'],float).view(complex)
        s = compare_samples(c[:,:2],y,reference=True)
        np.testing.assert_array_equal(s.main,main)
        coarse = s.db
    else:
        coarse = None
    return coarse,d,main


def run(case,results,w):
    group,key,f,c,az,el,kR,r,_,_,_ = case
    axes = az,el
    ec,ef,main = controls(case)
    fields = [c,f]
    records = [dict(details=r['details']['coarser'],tx=r.get('tx')),r]
    old,new = [dict(single(v,axes,kR,rec)) for v,rec in zip(fields,records)]
    from fullwave.refinement import motion_values
    for v,rec,mask in zip(fields,records,(old,new)):
        flagged,_ = motion_values(v,rec['details'],axes,kR,rec.get('tx') is None)
        np.testing.assert_array_equal(flagged,mask['change'])
    check = dict(indicators(f,c,axes,kR,r))
    if key.endswith('-paged'):
        group += ' (paged)'
    base = check['angular']
    assert all(np.all(m|~base) for m in check.values())
    for name in ('period','change','swing'):
        check['pair-'+name] = base|new[name]|old[name]
    check['mixed'] = base|new['change']|old['swing']
    check['coarse-change'] = base|old['change']
    assert np.all(check['pair-change']|~base)
    for kind,err,masks in [('first',ec,old),('fine',ef,new),('verified',ef,check)]:
        if err is None:
            continue
        for name,flags in masks.items():
            m = flags[:,:err.shape[1]]
            results[kind,group].append(dict(rule=name,main=score(err,main,m),weak=score(err,~main,m)))
        for i,j in np.argwhere(abs(err)>3.):
            a,b = divmod(i,len(el))
            w.writerow([group,key,kind,r['ghz'],az[a],el[b],CHANNELS[j],int(not main[i,j]),err[i,j],
                        angle(records[0]),angle(r),int(old['change'][i,j]),int(new['change'][i,j]),
                        int(base[i,j]),int(check['pair-change'][i,j])])


def write(paged=False,assembly=False,oblique=False):
    by_kind = defaultdict(list)
    with (ROOT/'motion_misses.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['group','case','field','GHz','az_deg','el_deg','channel','weak','signed_dB',
                    'coarse_phase','fine_phase','coarse_motion','fine_motion','angular','pair_motion'])
        for case in shapes(paged,assembly,oblique):
            run(case,by_kind,w)
    lines = ['# Can a single mesh warn about an angular null?','',
        'These are retrospective tests on stored complex fields. Runtime and memory of the '
        'underlying solves are in [meridians](CALIBRATION.md) and [aircraft](PRIME_AUDIT.md). '
        'All main samples reach at least −40 dB of the independent reference peak in each case. '
        'Keep all weaker co-polar values. A flag on a sample within 1 dB counts against a rule. '
        'Quiet means no local flag for that channel, independent of global warnings. '
        '[All errors exceeding 3 dB](motion_misses.csv) include the fields tested and both grid flags.','',
        '## Geometric perturbation and directional amplitude','',
        'Let P be the smaller of one and twice the free-space wavenumber times the largest sampled '
        'distance between the input and solver meshes. On rotational grids also consider the two-way '
        'radial chord phase reported by the mesher and take the larger phase, still capped at one. '
        'A deliberately polygonal body can receive an unnecessary warning. '
        'The scattering phase of a displaced source can change by the sum of the incoming and '
        'outgoing path changes. A common translation changes phase alone. Differential changes '
        'can upset cancellation, particularly when a nearby direction has a much larger return. '
        'P is a scale for testing sensitivity, not a bound on a shape derivative or error.','',
        'Use W = 1 / [D (1 + kR)] radians where D is two for monostatic and one for fixed '
        'transmitter. R is half the input bounding box diagonal. Search along either sampled '
        'angular cut separately. Azimuth wraps. Cap the search just below 180°. '
        'For a channel with amplitude A, flag when P times the candidate scale exceeds '
        '(1 − 10^(−3/20)) A. Ignore amplitudes below −80 dB of that grid’s peak. '
        'No condition can test angular neighbors that were never requested.','',
        '* Half uses the largest amplitude H within πW. Swing uses H − A.',
        '* Period uses the largest amplitude B within 2πW. **Change** uses B − A.',
        '* RMS uses the root mean square across all looks of this polarization. Both uses the '
        'larger of RMS and H − A. Cut uses the channel maximum.',
        '* For a single grid no_check provides the denominator. First means the first solve '
        'in each pair. Fine means the direct second solve. Score each field against its control.',
        '* On the verified fine result retain [the point and angular flags](WARNINGS.md) in '
        'every row. Wider increases the change window to πW. Radian, half, swing and cut add '
        'the respective tests on the fine result, with radian using W and the local maximum. '
        'These four variants accept either field reaching the visibility cutoff. '
        'Pair adds the single-grid rule for each grid, with each using its own visibility. '
        'Mixed uses coarse swing and fine change. Coarse-change tests change on the first grid alone.','',
        '## Decision','',
        'Keep **change** as a separate advisory and pair-change alongside verification. '
        'The period maximum catches more misses in some experiments. It also flags many '
        'accurate directions with little local variation. Subtracting A gives zero for '
        'a constant magnitude, even when the inferred phase scale is large. '
        'Previous aircraft scores and the meridian data informed this decision. '
        'Do not interpret them as held-out validation. Keep the original rule and the '
        'additional geometry test visible separately. The indicator cannot validate input CAD, '
        'resolve a resonance or establish an RCS tolerance.']
    args = []
    if paged:
        args.append('--paged')
        lines += ['','The paged high-band resin case was still running when this rule was chosen.']
    if assembly:
        args.append('--assembly')
        lines += ['','Also use [the finned assembly](CHECKED.md) with both controls. '
                  'The two numerical controls can share bias.']
    if oblique:
        args.append('--oblique')
        lines += ['','The [oblique checks](BLIND.md) use all four polarizations. '
                  'No parameter was selected from these cases.']
    for mode in ('verified','first','fine'):
        for (kind,group),data in by_kind.items():
            if mode==kind:
                lines += ['',f'## {group} on {kind} fields','',*table(data)]
    lines += ['','## Reproduce','','Use the raw fields from the linked comparisons. '
              'Download the Austin data using [these commands](PRIME.md).','',
              '~~~sh','python -m checks.lobe_motion_report'+''.join(' '+s for s in args),'~~~','']
    (ROOT/'MOTION.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    for flag in ('paged','assembly','oblique'):
        p.add_argument('--'+flag,action='store_true')
    write(**vars(p.parse_args()))
