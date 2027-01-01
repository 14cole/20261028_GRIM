"""Select a warning rule with round targets before evaluating harder geometries."""
import csv
from pathlib import Path

import numpy as np

from fullwave.refinement import compare_samples
from .metrics import score as verify
from .reliability import KEYS,PROFILES,MEDIA
from .rocket_report import read
from .uncertainty import rules,score,table,aggregate


ROOT = Path('results')
RUNS = ROOT/'reliability.jsonl'


def analyze(r):
    f,c,y = [np.array(r[k],float).view(complex) for k in ('fine','coarse','control')]
    mesh = r['details']['mesh_comparison']
    masks = dict(rules(f,c,[0.],r['elevation'],r['kR'],mesh))
    for key,value in verify(f[:,:2],y).items():
        np.testing.assert_allclose(value,r[key],rtol=1.e-10,atol=1.e-11)
    s = compare_samples(f[:,:2],y,reference=True)
    scores = [dict(profile=r['profile'],name=r['name'],rule=k,main=score(s.db,s.main,m[:,:2]),
                   weak=score(s.db,~s.main,m[:,:2])) for k,m in masks.items()]
    assert scores[0]['main']['off']==r['over_3dB']
    assert scores[0]['weak']['off']==r['weak_over_3dB']
    rows = []
    for i,j in np.argwhere(abs(s.db)>1.):
        rows.append([r['profile'],r['name'],r['ghz'],r['elevation'][i],('VV','HH')[j],
                     'main' if s.main[i,j] else 'weak',s.db[i,j],abs(s.delta[i,j]),
                     *[int(m[i,j]) for m in masks.values()]])
    return scores,rows


def select(data):
    """Minimize severe misses, then flags on good samples, then one-dB misses."""
    def objective(rule):
        sums = aggregate(r[k] for r in data if r['rule']==rule for k in ('main','weak'))
        return sums['missed'],sums['good_flags'],sums['missed_one']
    return min(dict.fromkeys(r['rule'] for r in data),key=objective)


def write():
    runs = read(RUNS)
    assert [(a['name'],a['profile']) for a in runs]==[(k,p) for p in PROFILES for k in KEYS]
    assert all(r['system']=='linux' and r['threads']==4 for r in runs)
    cpu, = {r['cpu'] for r in runs}
    lines = ['# Can one mesh comparison warn about a missed null?','',
        'Calibration on round bodies with independent meridian solutions. These cases were '
        'available during method development. Keep both the Austin aircraft and the long '
        'finned body out of this comparison. No rule uses the external control to raise a '
        'flag. The rules do not change the fields.','',
        'Compare the final VV and HH magnitudes against GHOST. Use the control peak at each '
        'frequency for scoring. Main includes the first 40 dB. Weak includes **every** lower '
        'sample. For deciding when to warn, the floor is 80 dB below the fine peak over all '
        'channels. Use the larger of the two amplitudes at each sample to determine visibility. '
        'A quiet sample is one without a local flag. Global alerts can still apply.','',
        '* **point** uses the existing magnitude and complex tests. The tolerances are '
        '1 dB through 40 dB down and 3 dB below that. The corresponding complex thresholds '
        'are 1 − 10^(−L/20) times the larger amplitude.',
        '* Keep point flags. Each remaining rule also flags a visible sample when a predicted '
        'perturbation exceeds (1 − 10^(−3/20)) times the fine amplitude. This change could '
        'reduce that return by 3 dB in an adverse direction.',
        '* **quadratic** and **linear** scale the absolute complex change by r^p / (1 − r^p) '
        'for p = 2 or 1. Here r is the fine/coarse ratio of area-weighted RMS longest '
        'triangle sides. Skip this term on repeat or inverted scales. Actual errors can '
        'oscillate, change order and follow a different length scale at a corner.',
        '* **angular** takes the largest absolute change in that channel within '
        '1 / [2 (1 + kR)] radians along either angular cut. R is half the diagonal of the '
        'input bounding box. This approximates one radian of change in scattering phase '
        'with allowance for the moving polarization basis. No extrapolation across empty '
        'parts of the grid.',
        '* **joint** takes the larger of linear and angular. **product** scales angular '
        'by the larger of one and the linear multiplier. These are sensitivity tests, '
        'without a bound on the field error.','']
    data,misses = [],[]
    for r in runs:
        if r['case']=='checked':
            values,bad = analyze(r)
            data.extend(values)
            misses.extend(bad)
        else:
            assert r['case']=='refused'
    with (ROOT/'calibration_exceptions.csv').open('w',encoding='ascii',newline='') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow(['profile','name','GHz','el_deg','channel','band','signed_dB','error_m',
                    *dict.fromkeys(v['rule'] for v in data)])
        w.writerows(misses)
    lines += ['## Selection','',
        'Pool both profiles and both bands. Minimize quiet errors over 3 dB, then flags on '
        'samples within 1 dB, then quiet errors over 1 dB. Break ties in table order. '
        f'The chosen rule is **{select(data)}**. Repeated angles and symmetric pairs are '
        'retained. These counts are descriptive, without a statistical independence '
        'assumption.','']
    for p in PROFILES:
        lines += ['## '+p.capitalize(),'']+table([v for v in data if v['profile']==p])+['']
    lines += ['## Calibration runs','',f'Linux x64, {cpu}, four CPU workers. Seconds include '
        'both meshes. MiB is the process high water mark. One process per row. '
        'The four-core quota was shared with checks and report generation. '
        '[All looks over 1 dB and their flags](calibration_exceptions.csv). '
        '[All fields and diagnostics](reliability.jsonl).','',
        '| Target | GHz | Profile | r | s | MiB | Within 1 dB (%) | >3 dB | Worst dB | Weak >3 dB | Weak worst dB |',
        '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in runs:
        key = f"| {r['name']} | {r['ghz']:g} | {r['profile']} |"
        if r['case']=='checked':
            ratio = r['details']['mesh_comparison']['edge_ratio']
            lines.append(key+f" {ratio:.4f} | {r['elapsed']:.3f} | {r['peak_MiB']:.1f} | "
                f"{r['pct_1dB']:.2f} | {r['over_3dB']} | {r['worst_dB']:.4f} | "
                f"{r['weak_over_3dB']} | {r['weak_worst_dB']:.4f} |")
        else:
            lines.append(key+f" refused | {r['seconds']:.3f} | {r['peak_MiB']:.1f} | — | — | — | — | — |")
    lines += ['']+[f"* {r['name']} ({r['profile']}) refused. {r['reason']}" for r in runs
                   if r['case']=='refused']
    lines += ['## Reproduce','',
        'Use the supplied control fields from [rim trials](COMPETE.md) and the tip trials. '
        'For the last four geometries prepare the [meridian controls](MERIDIANS.md) first. '
        'Use the usual four-thread limits for FULL_WAVE. The report alone uses the archived '
        'fields and requires no GHOST run.','', '~~~bash',
        'for n in '+' '.join(MEDIA)+'; do python -m checks.ghost_compare "$n" --prepare; done',
        'for profile in '+' '.join(PROFILES)+'; do',
        '  for n in '+' '.join(KEYS)+'; do',
        '    python -m checks.reliability "$n" "$profile" || exit',
        '  done','done >results/reliability.jsonl','python -m checks.reliability_report','~~~','']
    (ROOT/'CALIBRATION.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
