"""Round radomes with metal inside at 10 GHz, solved as GHOST's window does, against the exact series.

    python studies/bounded_regions/radomes.py [DIAMETER ...] [--wall thin|half] [--shape round|plate] [--potential standard]

Diameters are in wavelengths of 3 cm (12 unless given). Walls: 1.5 mm with eps 4.4-0.07j (thin) or 8.4 mm with eps 3.2-0.03j
(half a wave). ``plate`` puts a flat metal plate across half of the radome instead of a round cylinder of a quarter of the
diameter. It has no series, so its result is compared with cubic elements that use the same potential on a finer mesh.
Four threads. 36 wavelengths take about four minutes.
"""
import argparse
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
import numpy as np

import campaign
import series
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.runs.setup import DEFAULT_QUALITY
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified

WAVE, ANGLES = series.C0/10, [0., 31., 77., 142.]
WALLS = {'thin': (.0015, 4.4-.07j), 'half': (.0084, 3.2-.03j)}


def plate(radius, wall, eps, sides, density):
    """The same radome with a plate of 4 mm, as wide as the radius, across its middle."""
    ring = campaign.drawing([(radius, eps, 1), (radius-wall, 1, 1)], 0, sides, density)
    x, y = radius/2, .002
    lines = ['Title: plate', 'Segment: plate', 'properties: 2 -{} 0 0 0'.format(density)]
    lines += ['{:.17g} {:.17g} {:.17g} {:.17g}'.format(*p, *q) for p, q in zip([(-x, -y), (-x, y), (x, y), (x, -y)], [(-x, y), (x, y), (x, -y), (-x, -y)])]
    metal = build_geometry_snapshot(*parse_geometry('\n'.join(lines+['IBCS_Resistances:', 'Dielectrics:', ''])))
    return dict(ring, segments=ring['segments']+metal['segments'], segment_count=ring['segment_count']+metal['segment_count'])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('diameters', nargs='*', type=float, default=[12.])
    p.add_argument('--wall', choices=WALLS, default='thin'); p.add_argument('--shape', choices=('round', 'plate'), default='round')
    p.add_argument('--potential', choices=('reversed', 'standard'), help='instead of the one that GHOST chooses')
    a = p.parse_args()
    wall, eps = WALLS[a.wall]
    common = dict(geometry_units='meters', material_base_dir='.')
    options = dict(factorization='automatic', assembly_threads=4, blas_threads=4)
    for d in a.diameters:
        radius, sides = d/2*WAVE, 4*int(np.ceil(np.pi*d/.25/4))
        layers, core = [(radius, eps, 1), (radius-wall, 1, 1)], radius/4 if a.shape == 'round' else 0
        drawing = lambda density: campaign.drawing(layers, core, sides, density) if a.shape == 'round' else plate(radius, wall, eps, sides, density)
        os.environ[campaign.FLAG], started = a.potential or '', time.perf_counter()
        name = '{:g} wavelengths ({:.2f} m), {} wall, {}'.format(d, 2*radius, a.wall, a.shape)
        try:
            with execution_scope(dict(options, mesh_strategy='adaptive'), limit_blas=True):
                result = solve_monostatic_rcs_2d_certified(drawing(20), [10.], ANGLES, **common, quality_thresholds=dict(DEFAULT_QUALITY))
        except ValueError as refused:
            print('{}: refused after {:.0f} s: {}'.format(name, time.perf_counter()-started, str(refused)[:200]), flush=True)
            continue
        seconds, meta = time.perf_counter()-started, result['metadata']
        field = campaign.amplitudes(result)
        if core:
            errors = series.error(field, layers, core, 10.)
        else:
            os.environ[campaign.FLAG] = 'reversed'
            with execution_scope(dict(options, mesh_strategy='global', basis_order=3), limit_blas=True):
                true = campaign.amplitudes(solve_monostatic_rcs_2d(drawing(7), [10.], ANGLES, **common, strict_quality_gate=False))
            errors = abs(field-true).max(1)/abs(true).max(1)
        print('{}: {:.0f} s, {}, condition {:.1e}, error VV {:.1e}, HH {:.1e}, {} unknowns'.format(
            name, seconds, 'reversed potential' if meta.get('reversed_potential_used') else 'usual potential', meta['condition_est_max'], *errors,
            meta['dense_largest_system']), flush=True)


if __name__ == '__main__':
    main()
