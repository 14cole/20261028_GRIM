"""Field error against unknowns for linear, quadratic and cubic elements, with deeper corner grading.

    python orders.py kite 10 3,10,1 1,20,1 2,5,1 3,4,1          # degree, panels per wavelength, grading factor
    python orders.py duct 10 3,12,3,.5 1,20,1,.5 1,20,1         # and the size of a corner panel over its neighbour's

The first mesh is the reference. The grading factor multiplies the number of times that GHOST divides the
panels next to a sharp corner. The ratio is GHOST's own, a fifth, unless given. Both are patched in for this
process only. Prints one JSON line per mesh. ``orders.jsonl`` holds the study's results. Those without a
``ratio`` were measured while GHOST halved the panels: they need a ratio of .5 now. In those with
``layer_ends``, panels halve where a coating ends on metal, as GHOST does now whatever the ratio. The
airfoil's other rows with a ratio of .2 come from commit 434a634e, which used the ratio there too.
"""
import json
import math
import sys
import time

import numpy as np

import pipeline
from ghost_backend.twod import geometry


def main():
    body, frequency, meshes = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
    levels, factor, reference, today = geometry._sharp_grading_levels, 1., None, geometry.JUNCTION_GRADING_RATIO
    geometry._sharp_grading_levels = lambda *a, **k: math.ceil(factor*levels(*a, **k))
    for mesh in meshes:
        degree, density, factor, *ratio = (kind(v) for kind, v in zip((int, int, float, float), mesh.split(',')))
        geometry.JUNCTION_GRADING_RATIO = ratio[0] if ratio else today
        started = time.perf_counter()
        report, fields = pipeline.run(body, frequency, 'fmm', 181, 4, degree, density, 64, condition=False,
                                      settings=dict(profile='direct', checked=False))
        record = dict(body=body, f=frequency, deg=degree, den=density, grade=factor,
                      ratio=geometry.JUNCTION_GRADING_RATIO, n=report['unknowns'], s=round(time.perf_counter()-started, 1))
        if reference is None:
            reference = fields
            record['ref'] = True
        else:
            record['err'] = float((abs(fields-reference).max(0)/abs(reference).max(0)).max())
            record['dB'] = [round(float(v), 4) for v in abs(20*np.log10(abs(fields)/abs(reference))).max(0)]
        print(json.dumps(record), flush=True)


if __name__ == '__main__':
    main()
