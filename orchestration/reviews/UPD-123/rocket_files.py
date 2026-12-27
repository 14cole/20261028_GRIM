"""UPD-123: the files of a rocket with every kind of part, in inches, to put together by hand in GRIM's window.

    python rocket_files.py CHECKOUT FOLDER

rocket.grim + rocket.stl   the body, from the PO solver
inlet.grim                 a 3-D part that stays where it was solved: the rocket with a scoop less the rocket alone
latch.grim + latches.csv   a 3-D part with copies: a small block on a plate less the plate, and four places with an angle
joint.grim + joint.csv     a line expansion: a 2-D file and three points along the tube
"""
import json
import sys
from pathlib import Path

HERE, tree, folder = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
folder.mkdir(parents=True, exist_ok=True)
sys.path[1:1] = [str(tree), str(tree / 'tools/GHOST'), str(HERE.parent / 'UPD-093')]
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
from ghost_backend.assembly import fields
from rocket import rocket

INCH, GHZ = .0254, [1.5]


def stl(name, mesh):
    """Triangles in meters, written in inches."""
    mesh = np.asarray(mesh, float) / INCH
    normal = np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    data = np.zeros(len(mesh), [('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    data['n'], data['v'] = normal, mesh
    (folder / name).write_bytes(bytes(80) + np.uint32(len(mesh)).tobytes() + data.tobytes())


def box(low, high):
    """A closed block, its sides out."""
    x, y, z = zip(low, high)
    corners = np.array([[a, b, c] for a in x for b in y for c in z], float)
    sides = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([corners[list(t)] for a, b, c, d in sides for t in ((a, b, c), (a, c, d))])


def po(mesh, name, azimuths, elevations):
    stl(mesh_name := name.replace('.grim', '.stl'), mesh)
    estimate_body_from_mesh(folder / mesh_name, units='inches', output_grim=folder / name, frequencies_ghz=GHZ,
                            azimuths_deg=azimuths, elevations_deg=elevations, bounces=1)
    return RcsGrid.load(str(folder / name))


def less(one, other, name):
    """What GRIM's own "Coherent -" saves."""
    one.coherent_subtract(other).save(str(folder / name))


body = np.concatenate(list(rocket(1.).values()))
azimuths, elevations = np.arange(0., 360., 5.), np.array([0., 10., 20.])
alone = po(body, 'rocket.grim', azimuths, elevations)
scoop = box((-.03, .2, .085), (.03, .45, .14))
less(po(np.concatenate([body, scoop]), 'with_scoop.grim', azimuths, elevations), alone, 'inlet.grim')

plate, block = box((-.1, -.1, -.01), (.1, .1, 0.)), box((-.03, -.01, 0.), (.03, .01, .008))
around, up = np.arange(0., 361., 5.), np.arange(0., 91., 5.)
less(po(np.concatenate([plate, block]), 'with_block.grim', around, up), po(plate, 'plate.grim', around, up), 'latch.grim')
for spare in ('with_scoop', 'with_block', 'plate'):
    for kind in ('.grim', '.stl'):
        (folder / (spare + kind)).unlink(missing_ok=True)

turn = np.radians([60., -60., 120., -120.])                    # from the top toward the right side
rows = [(.1 * np.sin(t), y, .1 * np.cos(t), a) for t, y, a in zip(turn, (.6, .6, -.4, -.4), (90., 90., 90., 270.))]
(folder / 'latches.csv').write_text('x,y,z,angle\n' + ''.join(','.join(f'{v:.5f}' for v in (*np.divide(r[:3], INCH), r[3])) + '\n' for r in rows))
(folder / 'joint.csv').write_text('x,y,z\n' + ''.join(','.join(f'{v:.5f}' for v in np.divide(at, INCH)) + '\n' for at in ((.1, .7, 0.), (.1, .1, 0.), (.1, -.7, 0.))))

angles, k = np.arange(0., 181., 3.), 2 * np.pi * GHZ[0] * 1e9 / 299792458.
seen = np.radians(angles)
te, tm = .5 * (1 - .4 * np.cos(seen)) + 0j, .02j * GHZ[0] * (1 + .3 * np.cos(seen))
RcsGrid(angles, [0.], GHZ, ['VV', 'HH'], rcs=(np.stack([te, tm], -1) / (2 * np.sqrt(k)))[:, None, None],
        units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_2d', rcs_log_unit='dBsm'),
        extra=dict(time_convention='exp(+jwt)', complex_field_domain=fields.PHYSICAL_2D_FIELD_DOMAIN, phase_reference=fields.PHYSICAL_2D_PHASE_REFERENCE,
                   amplitude_convention=fields.PHYSICAL_2D_AMPLITUDE_CONVENTION)).save(str(folder / 'joint.grim'))
print('written:', ', '.join(sorted(path.name for path in folder.iterdir())))
