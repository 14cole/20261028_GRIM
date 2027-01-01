"""Apply the fixed smooth-ring second-order field extrapolation to resonant slots."""
from collections import defaultdict
import csv

import numpy as np

from .family_change import trials
from .slot_report import (ROOT,HOLD,PILOT,dataset,records,controls,read,profile,
                          key,value,THETA,loc,score)


def make():
    pilot = dataset('groove_release',PILOT,['standard','smooth','fine'],'groove')
    original = dataset('slot_hold_release',HOLD,['plain','standard','fine'],'validation')
    current = dataset('slot_hold_circular',HOLD,['circular'],'validation')
    rows = pilot+original+current
    _,refs = controls(records())
    for r in read(ROOT/'slot_hold_tight.jsonl')+read(ROOT/'slot_hold_control.jsonl'):
        if r['case']!='refused':
            k = key(r)
            if k not in refs or int(r['method'])>int(refs[k]['method']):
                refs[k] = r
    assert set(refs)==PILOT|HOLD
    cpu, = {r['cpu'] for r in rows}
    sol = {(key(r),r['method']):r for r in rows}
    lines = ['# Carry the round-body extrapolation over to narrow slots','',
        'After the [noncoplanar trials](FAMILY_CHANGE.md), keep the second-order formula and '
        'apply it without a polarization projection to the [groove](GROOVE.md) and '
        '[three other slot profiles](SLOTS.md). Use the tighter GHOST reference for each case. '
        'The references themselves have finite errors. Preserve each of the two solutions. '
        'For complex fields let r be the fine target length divided by the standard length. '
        'The extrapolation is F_f + (F_f − F_s) r²/(1 − r²). Both solves have smooth_rings '
        'enabled. Count VV and HH at each angle and split at 40 dB below each reference peak.','',
        f'Linux on {cpu}, four-core quota, one low-priority worker per solve with other '
        'jobs. The extrapolated cost sums the two sequential field times and uses the larger '
        'peak RSS. The reported cost excludes offline analysis.','',
        '| Profile | GHz | GHOST | r | Method | Wall s | MiB | Band | ≤1 | >3 | Worst dB | Weak | >3 | Weak dB | ΔF / peak | Worst look |',
        '|:---|---:|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|']
    groups = defaultdict(list)
    with (ROOT/'round_change.csv').open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('shape GHz order el_deg pol weak signed_dB diff_m'.split())
        for k in sorted(PILOT)+sorted(HOLD):
            lo = sol[k,'smooth' if k in PILOT else 'circular']
            hi = sol[k,'fine']
            ref = refs[k]
            if any(r['case']=='refused' for r in (lo,hi)):
                lines.append(f"| {profile(lo)} | {k[1]} | {ref['method']} | – | refused |"+' – |'*11)
                continue
            x,y,target = value(lo),value(hi),value(ref)
            ratio = hi['details']['target_m']/lo['details']['target_m']
            assert lo['options']['smooth_rings'] and hi['options']['smooth_rings']
            for name,a in trials(lo['details'],hi['details'],x,y):
                if name=='order 1':
                    continue
                rows = [lo] if name=='standard' else [hi] if name=='fine' else [lo,hi]
                s = score(a[:,:2],target)
                groups['pilot' if k in PILOT else 'reserved',name].append(s)
                wall = sum(r['wall'] for r in rows)
                rss = max(r['peak_MiB'] for r in rows)
                lines.append(f"| {profile(lo)} | {k[1]} | {ref['method']} | {ratio:.4f} | {name} | "
                    f"{wall:.2f} | {rss:.1f} | {s['above_floor']} | {s['pct_1dB']:.3f}% | {s['over_3dB']} | "
                    f"{s['worst_dB']:.5g} | {s['looks']-s['above_floor']} | {s['weak_over_3dB']} | "
                    f"{s['weak_worst_dB']:.5g} | {s['relative_complex_peak']:.5g} | {loc(s)} |")
                peak = abs(target).max()
                db = 20.*np.log10(np.maximum(abs(a[:,:2])/peak,1.e-15)/np.maximum(abs(target)/peak,1.e-15))
                for i,j in np.ndindex(db.shape):
                    w.writerow([profile(lo),k[1],name,90.-THETA[i],('VV','HH')[j],
                               int(abs(target[i,j])<.01*peak),db[i,j],abs(a[i,j]-target[i,j])])
    lines += ['','[Every sample after re-scoring](round_change.csv).','',
              '| Group | Method | Runs | Band | ≤1 | >3 | Worst dB | Weak >3 | Weak dB |',
              '|:---|:---|---:|---:|---:|---:|---:|---:|---:|']
    for (group,method),samples in groups.items():
        n = sum(r['above_floor'] for r in samples)
        good = sum(round(r['pct_1dB']*.01*r['above_floor']) for r in samples)
        lines.append(f"| {group} | {method} | {len(samples)} | {n} | {good} | "
            f"{sum(r['over_3dB'] for r in samples)} | {max(r['worst_dB'] for r in samples):.5g} | "
            f"{sum(r['weak_over_3dB'] for r in samples)} | {max(r['weak_worst_dB'] for r in samples):.5g} |")
    lines += ['','## Reproduce','',
              'Start with the archived [groove and slot runs](SLOTS.md) and '
              '[additional circular samples](slot_hold_circular.jsonl).','',
              '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
              'nice -n 19 python -m checks.slot_hold circular >results/slot_hold_circular.jsonl',
              'python -m checks.round_change','~~~','']
    (ROOT/'ROUND_CHANGE.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    make()
