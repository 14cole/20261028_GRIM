"""The two rings of at_once.py (resonant, seed 21) whose result moved most, with finer polygons: do both versions go to the exact series?

    beside_resonance.py NEW OLD [SIDES,SIDES] [PROCESSES]

They lie a tenth of a half width beside a resonance that is only 2e-4 and 5e-4 of the frequency wide. A polygon in place of the circle, or a mesh, that
shifts the resonance by a hundredth of a percent shows in the field there. So the field at one frequency says little; the change with the polygon says it.
"""
import copy
import os
import sys

import numpy as np

import at_once as check

def error(field, truth):
    turned = np.exp(1j * np.angle(np.sum(field * truth.conj())))        # the phase of the whole field is GHOST's own
    return (np.abs(field - turned * truth).max(1) / np.abs(truth).max(1)).max()


if __name__ == '__main__':
    new, old = (os.path.abspath(a) for a in sys.argv[1:3])
    sides = [int(n) for n in (sys.argv[3] if len(sys.argv) > 3 else '120,240,480').split(',')]
    jobs = []
    for one in check.base.resonant_bodies(32, 21):
        if one['note'] in ('n=7, width 2e-04, 0.1 half widths beside it', 'n=9, width 5e-04, 0.1 half widths beside it'):
            for n in sides:
                jobs.append(dict(copy.deepcopy(one), sides=n))
    found = check.campaign(new, old, 'resonant', jobs, int(sys.argv[4]) if len(sys.argv) > 4 else 2)
    for i, one in enumerate(jobs):
        truth, line = check.number(found['truth'][i]), f"{one['note']}, {one['sides']} sides:"
        for which in ('old', 'new'):
            said, field = found[which].get(i), check.number(found[which].get(i))
            app = (said or {}).get('app') or {}
            condition = app.get('condition') if isinstance(app, dict) else None
            line += f"  {'before' if which == 'old' else 'now'} " + ('refused' if field is None else f'{error(field, truth):.2%} off' + (f' (condition {condition:.1e})' if condition else ''))
        print(line, flush=True)
