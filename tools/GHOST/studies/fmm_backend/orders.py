"""Field error against unknowns for linear, quadratic and cubic elements, with deeper corner grading.

    python orders.py kite 10 3,10,1 1,20,1 2,5,1 3,4,1          # degree, panels per wavelength, grading factor

The first mesh is the reference. The grading factor multiplies the number of times that GHOST halves the
panels next to a sharp corner. It is patched in for this process only. Prints one JSON line per mesh.
``orders.jsonl`` holds the study's results. They were measured while each corner panel was half of its
neighbour, so this script keeps that ratio; GHOST now uses a fifth.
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
    levels, factor, reference = geometry._sharp_grading_levels, 1., None
    geometry._sharp_grading_levels = lambda *a, **k: math.ceil(factor*levels(*a, **k))
    geometry.JUNCTION_GRADING_RATIO = .5
    for mesh in meshes:
        degree, density, factor = (kind(v) for kind, v in zip((int, int, float), mesh.split(',')))
        started = time.perf_counter()
        report, fields = pipeline.run(body, frequency, 'fmm', 181, 4, degree, density, 64, condition=False,
                                      settings=dict(profile='direct', checked=False))
        record = dict(body=body, f=frequency, deg=degree, den=density, grade=factor, n=report['unknowns'],
                      s=round(time.perf_counter()-started, 1))
        if reference is None:
            reference = fields
            record['ref'] = True
        else:
            record['err'] = float((abs(fields-reference).max(0)/abs(reference).max(0)).max())
            record['dB'] = [round(float(v), 4) for v in abs(20*np.log10(abs(fields)/abs(reference))).max(0)]
        print(json.dumps(record), flush=True)


if __name__ == '__main__':
    main()
