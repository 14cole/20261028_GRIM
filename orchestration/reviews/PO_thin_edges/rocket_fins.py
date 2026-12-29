"""A whole rocket, 96 in long, with four thin fins: what changes when GRIM finds their front edges. rocket_fins.py CHECKOUT GHZ [THICK]

The front edges are round, meshed finely (12 steps, no edge found) or coarsely (4 steps, edge found), or cut square. Through GRIM's own function, with
"Solve the round body with GHOST", bare metal, elevations 0 and 10. There is no exact answer in it: it only shows how much is at stake.
Half a minute at 1.5 GHz, two minutes at 3.
"""
import sys
from pathlib import Path
base = Path(__file__).resolve().parent.parent / 'PO_rim' / 'irregular_rims.py'
text = base.read_text(encoding='utf-8')
__file__ = str(base)
exec(compile(text[:text.index("\nif __name__ == '__main__':")], str(base), 'exec'))
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
ghz, thick = float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else .25
sides = 36 if ghz < 2 else 72

def fin(front, turn):
    """One fin in the plane of r and z. front: number of facets around the round front edge, 1 is cut square; sharp rear edge."""
    h = thick / 2
    root, tip, back_tip, back_root = (np.array(p) for p in ((3.8, -80.), (10., -88.), (10., -95.), (3.8, -95.)))
    along = (tip - root) / np.linalg.norm(tip - root); inward = np.array([along[1], -along[0]])
    if inward[1] > 0: inward = -inward                                                     # to the rear
    a = np.radians(np.linspace(90, -90, front + 1))
    r, t = np.array([math.cos(turn), math.sin(turn), 0]), np.array([-math.sin(turn), math.cos(turn), 0])
    at = lambda p, side: p[0] * r + side * t + np.array([0, 0, p[1]])
    lines = []                                                                             # each a pair of points, at the root and at the tip
    rear = 2 * thick
    lines.append((at(back_root, 0.), at(back_tip, 0.)))
    lines.append((at(back_root + [0, rear], h), at(back_tip + [0, rear], h)))
    lines += [(at(root + h * inward * (1 - math.cos(v)), h * math.sin(v)), at(tip + h * inward * (1 - math.cos(v)), h * math.sin(v))) for v in a]
    lines.append((at(back_root + [0, rear], -h), at(back_tip + [0, rear], -h)))
    lines.append(lines[0])
    faces = []
    for (p, q), (s, u) in zip(lines, lines[1:]):
        faces += [(p, q, u), (p, u, s)]
    for k in (0, 1):                                                                       # both ends, as fans
        ring = [line[k] for line in lines[:-1]]; mid = np.mean(ring, 0)
        faces += [(mid, ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]
    faces = np.array(faces); middle = np.mean([p for line in lines for p in line], 0)
    away = np.einsum('ij,ij->i', np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]), faces.mean(1) - middle) < 0
    faces[away] = faces[away][:, ::-1]
    return faces * INCH

from_nose = np.round(np.arange(-90, 90.01, .5), 2)
kept = {'from_nose': from_nose}
body = rings(BODIES['rocket'], sides, 0., 0)
for name, front in (('fine', 12), ('coarse', 4), ('square', 1)):
    mesh = np.concatenate([body, *[fin(front, k * math.pi / 2) for k in range(4)]])
    faces = np.stack([mesh[..., 0], mesh[..., 2], -mesh[..., 1]], -1) / INCH
    normal = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]); good = np.linalg.norm(normal, axis=1) > 1e-12
    faces, normal = faces[good], normal[good]
    data = np.zeros(len(faces), [('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    data['n'], data['v'] = normal / np.linalg.norm(normal, axis=1)[:, None], faces
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'rocket.stl'
        path.write_bytes(bytes(80) + np.uint32(len(faces)).tobytes() + data.tobytes())
        estimate_body_from_mesh(str(path), units='inches', output_grim=str(Path(folder) / 'r.grim'), frequencies_ghz=[ghz],
                                azimuths_deg=(90 + from_nose).tolist(), elevations_deg=[0., 10.], round_body=True)
        kept[name] = np.asarray(RcsGrid.load(str(Path(folder) / 'r.grim')).rcs)[:, :, 0, :2]
    print(name, len(faces), flush=True)
level = lambda name, elevation, pol: 20 * np.log10(np.maximum(np.abs(kept[name][:, elevation, pol]), 1e-9))
for elevation, degrees in enumerate((0, 10)):
    for pol, name in enumerate(('VV', 'HH')):
        change = level('coarse', elevation, pol) - level('fine', elevation, pol)
        print(f'{ghz:g} GHz, elevation {degrees}, {name}, edge found less edge missed: ' + ', '.join(
            f'{low} to {high} deg from the nose {part.min():+.1f} to {part.max():+.1f} dB' for low, high in ((0, 30), (30, 60), (60, 90))
            for part in [change[(np.abs(from_nose) >= low) & (np.abs(from_nose) <= high)]]), flush=True)
