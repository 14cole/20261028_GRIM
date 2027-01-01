"""Audit the projected clearance screen against explicit opposing patches."""
from pathlib import Path

import numpy as np

from .rocket_report import read


ROOT = Path('results')


def make():
    raw = read(ROOT/'slot_survey.jsonl')
    cpu, = {q['cpu'] for q in raw}
    assert len(raw)==26 and all(q['system']=='linux' and q['threads']==1 for q in raw)
    out = ['# Finding wide facing patches across narrow air gaps','',
        'Run before the [meridian grading change](GROOVE.md), at 1.2 GHz except for '
        'the 100 inch rocket at 3 GHz. Default cyclic treatment on complete rings, '
        'with a separate general mesher trial at a reduced minimum of 1,600. '
        'The input scan uses the prepared original surface. The final scan uses the '
        'solver mesh. Both are standalone tests of the [proposed screen](../checks/slot_survey.py).','',
        'Search outward from triangle centers for an opposed patch closer than half the '
        'target edge. Keep only normal alignment above 0.98 with the displacement and '
        'above 0.98 with the reversed opposing normal. Group surviving triangles that '
        'share vertices. For each group divide the square root of its area by the larger '
        'of four times its maximum sampled width and one tenth of a wavelength. '
        'Warn when the largest ratio reaches one. This heuristic can miss partial overlap, '
        'short resonators and openings smaller than the sampling grid. It cannot test '
        'the accuracy of a current calculation.','',
        'For the polygonal annulus, compare the area estimate to the outer channel '
        'wall area using the chord length at the outer lip and the groove depth. For '
        'the flat patches compare to the exact overlap area. Report absolute relative '
        'error. A dash means no sampled patch or no area control. The open case is a '
        'stack of separate slabs. Split and wire have a smaller upper conductor. Thin '
        'is a single metal plate. The close sphere pair has a curved gap. The notch '
        'is [the 2.7 μm opening](NONMATCHING.md) in an assembled conductor.','',
        f'Linux x64 on {cpu}, one low-priority worker on a shared four-core quota. '
        'Wall time includes mesh planning and the two scans. Each scan time is also '
        'given separately in milliseconds. Peak RSS in MiB includes earlier tests in '
        'the same process. [All coordinates, cases and measurements](slot_survey.jsonl).','',
        '| Body | Width mm | Mode | s | MiB | CAD ms | Final ms | CAD ratio | Final ratio | '
        'CAD area err | Final area err | Final gap mm | Alert |',
        '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|']
    bad = []
    for q in raw:
        if q['case']=='refused':
            bad.append(f"* {q['name']} {q['mm']:g} mm, {q['method']}. {q['reason']}")
            continue
        assert q['case']=='slot_scan'
        x,y = q['input'],q['final']
        def get(r,key,scale=1):
            value = (r['check'] or {}).get(key)
            if value is not None:
                assert np.isfinite(value)
                return f'{value*scale:.6g}'
            return '–'
        if q['name']=='annulus' and q['method']=='auto' and 0<q['mm']<8:
            assert x['check']['warn'] and y['check']['warn']
            assert max(x['check']['area_error'],y['check']['area_error'])<1.e-8
        if q['name'] in ('flat','thin','sphere','fin','outside'):
            assert not x['check'] and not y['check']
        width = q['mm'] if q['name']=='annulus' else '–'
        alarm = 'yes' if y['check'] and y['check']['warn'] else 'no'
        out += [f"| {q['name']} | {width} | {q['method']} | {q['seconds']:.3f} | {q['peak_MiB']:.1f} | "
                f"{x['seconds']*1000:.3f} | {y['seconds']*1000:.3f} | {get(x,'largest_merit')} | "
                f"{get(y,'largest_merit')} | {get(x,'area_error')} | {get(y,'area_error')} | "
                f"{get(y,'minimum_m',1000)} | {alarm} |"]
    out += ['','## Refusals before scanning','',*bad,'','## Repeat in tools/FULL_WAVE','',
            'Use the solver revision `08a1ffd` just before the rectangular groove refinement.','',
            '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
            'nice -n 19 python -m checks.slot_survey >results/slot_survey.jsonl',
            'python -m checks.slot_survey_report','~~~','']
    (ROOT/'SLOT_SURVEY.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    make()
