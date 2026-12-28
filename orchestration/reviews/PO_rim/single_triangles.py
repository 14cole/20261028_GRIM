"""Bodies in which no two triangles join without an edge: single_triangles.py CHECKOUT

A tetrahedron, a corner reflector of three triangles, one triangle: as triangles, and through the complete step from an STL file.
"""
import sys
import tempfile
import traceback
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root / 'tools/GHOST'), str(root)]
import numpy as np

from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape, estimate_body_from_mesh

p = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)], float) * .1
o, x, y, z = np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], float) * .2
BODIES = {'tetrahedron': p[[(0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2)]], 'corner reflector': np.array([(o, x, y), (o, y, z), (o, z, x)]), 'one triangle': np.array([(o, x, y)]),
          'corner reflector drawn from both sides': np.array([(o, x, y), (o, y, z), (o, z, x), (o, y, x), (o, z, y), (o, x, z)])}
look = np.array([(1, 1, 1)]) / np.sqrt(3)
wrong = 0
for name, mesh in BODIES.items():
    try:
        field = MeshBody(MeshShape(mesh)).fields(look, [10.], workers=1)[0, 0, :2]
        text = f'from (1, 1, 1) at 10 GHz VV {10 * np.log10(4 * np.pi * np.abs(field[0]) ** 2):.2f} dBsm'
        with tempfile.TemporaryDirectory() as folder:
            stl = Path(folder) / 'body.stl'
            stl.write_text('solid b\n' + ''.join('facet normal 0 0 0\nouter loop\n' + ''.join(f'vertex {a:.9g} {b:.9g} {c:.9g}\n' for a, b, c in t) + 'endloop\nendfacet\n' for t in mesh) + 'endsolid b\n')
            estimate_body_from_mesh(str(stl), units='meters', output_grim=str(Path(folder) / 'out.grim'), frequencies_ghz=[10.], azimuths_deg=[0., 45., 90.], elevations_deg=[0., 35.])
        print(f'right  {name}: {text}; from the file too')
    except Exception as error:
        wrong += 1
        where = traceback.extract_tb(error.__traceback__)[-1]
        print(f'WRONG  {name}: {type(error).__name__}: {error} ({Path(where.filename).name}, {where.name})')
print(f'{wrong} WRONG')
