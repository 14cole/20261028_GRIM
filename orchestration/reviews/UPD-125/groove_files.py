"""Real GHOST 2-D solves: a plate with and without a groove, drawn at the origin and drawn away from it."""
import sys, time
from pathlib import Path
import numpy as np
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.io.grim import export_result_to_grim
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from GRIM_Backend.datasets.grid import RcsGrid

work = Path(sys.argv[1]); work.mkdir(parents=True, exist_ok=True)
GHZ, LOOKS = [2., 3.], np.arange(0., 360., 2.)
AT = (0.02, 0.03)                       # where the middle of the groove meets the outer face, in the drawing that is off

def outline(groove, at):
    w, d, half, thick = .012, .010, .20, .02
    top = [(-half, 0.), *([(-w/2, 0.), (-w/2, -d), (w/2, -d), (w/2, 0.)] if groove else []), (half, 0.)]
    ends = [(half, -thick), (-half, -thick), (-half, 0.)]
    return [(x + at[0], y + at[1]) for x, y in (*top, *ends)]

for name, groove, at in (('with', True, (0, 0)), ('without', False, (0, 0)), ('off_with', True, AT), ('off_without', False, AT)):
    began = time.time()
    points = outline(groove, at)
    text = '\n'.join(['Title: t', 'Segment: body', 'properties: 2 0 0 0 0', *(' '.join(f'{v:.15g}' for v in (*a, *b)) for a, b in zip(points, points[1:])), 'IBCS_Resistances:', '', 'Dielectrics:', ''])
    title, segments, ibcs, dielectrics = parse_geometry(text)
    result = solve_monostatic_rcs_2d(build_geometry_snapshot(title, segments, ibcs, dielectrics), GHZ, LOOKS.tolist(), geometry_units='meters')
    print(name, export_result_to_grim(result, str(work / f'{name}.grim'))[0], f'{time.time() - began:.1f} s', flush=True)
for with_, without, out in (('with', 'without', 'groove'), ('off_with', 'off_without', 'off_groove')):
    RcsGrid.load(str(work / f'{with_}.grim')).coherent_subtract(RcsGrid.load(str(work / f'{without}.grim'))).save(str(work / f'{out}.grim'))
print(sorted(f.name for f in work.glob('*.grim')))
