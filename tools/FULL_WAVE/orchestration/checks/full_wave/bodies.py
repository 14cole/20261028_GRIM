"""bodies.py CHECKOUT FOLDER [odd]: bare metal bodies with known answers, for checking a 3-D full-wave solver.

CHECKOUT is a checkout of main. FOLDER gets for each body NAME.stl (meters, long axis along y) and NAME.npz with
  ghz, az, el   frequencies, and for each look its azimuth and elevation as GRIM counts them (degrees)
  level         (look, frequency, [VV, HH]) in dBsm, named as GRIM names them
  field         the same as complex far-field amplitudes F in meters, sigma = 4 pi |F|^2, exp(+jwt), phase of the mesh's origin

GRIM's looks: with a = azimuth, e = elevation, r = (cos e cos a, cos e sin a, sin e) points at the radar,
H = (-sin a, cos a, 0) and V = H x r. A mesh whose front is at +y is seen from the front at azimuth 90.

ball     radius 0.1 m, exact series. Its first interior resonance is at 1.3091 GHz
can      0.2 m wide, 0.5 m long, square rims        } GHOST's round-body solver, 20 panels per wavelength. The drawn facets
disk     0.232 m wide, 0.036 m thick, square rims   } are 72 sides around, the reference is truly round
spindle  1.6 m long, 0.2 m wide, pointed at +y, narrower at the flat rear end

With "odd" also meshes that a solver has to join, repair, solve right or refuse in plain words. Their names say what they are.
"""
import pathlib
import struct
import sys

import numpy as np
from scipy.special import spherical_jn, spherical_yn

C0 = 299792458.
AZ, EL = (q.ravel() for q in np.meshgrid(np.arange(-90., 91.), [0., 10., 20., 30.]))


def looks_of(az, el):
    """Unit vectors r toward the radar, V and H, each (look, 3)."""
    a, e = np.radians(az), np.radians(el)
    r = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 1)
    h = np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
    return r, np.cross(h, r), h


def dbsm(field):
    return 20 * np.log10(np.abs(field) + 1e-15) + 10 * np.log10(4 * np.pi)


def ball_field(radius, ghz):
    """F straight back from a metal sphere, exact."""
    k = 2e9 * np.pi * ghz / C0
    x = k * radius
    n = np.arange(1, int(x + 4.05 * x ** (1 / 3) + 12) + 1)
    j, y = spherical_jn(n, x), spherical_yn(n, x)
    h = j - 1j * y                                             # outgoing for exp(+jwt)
    dj = x * spherical_jn(n - 1, x) - n * j
    dh = x * (spherical_jn(n - 1, x) - 1j * spherical_yn(n - 1, x)) - n * h
    return -((-1.) ** n * (n + .5) * (dj / dh - j / h)).sum() / (1j * k)


def round_field(line, ghz, az, el):
    """(look, frequency, [VV, HH]) of the round body with this outline [(radius, y), ...] from +y to -y, by GHOST."""
    from GRIM_Backend.po.calculation import mesh_estimate, round_body
    from ghost_backend.assembly.line_expansion import _pol_unit_vectors
    frame = mesh_estimate.to_axis_frame(np.eye(3))             # GHOST's round body has its axis along z
    r, v, h = looks_of(az, el)
    own = np.stack([np.asarray(p) @ frame.T for p in _pol_unit_vectors(r @ frame)])
    body = round_body.RoundBody(np.array([0., 0., 1.]), np.zeros(3), np.array(line, float), np.zeros(len(line) - 1, int), 1., 0., 72)
    f = round_body.solved_fields(body, r @ frame, list(ghz))   # (look, frequency, [VV, HH, VH]) about the axis
    turn = np.einsum('aix,bix->iab', own, np.stack([v, h]))
    return np.einsum('iac,ifab,ibc->ifc', turn, f[..., [0, 2, 2, 1]].reshape(len(r), len(ghz), 2, 2), turn)


def ball_mesh(radius, halvings):
    """An icosahedron whose triangles are cut in four again and again, corners on the sphere."""
    g = (1 + 5 ** .5) / 2
    p = np.array([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)])
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
         (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    unit = lambda q: q / np.linalg.norm(q, axis=-1, keepdims=True)
    t = unit(p[np.array(f)])
    for _ in range(halvings):
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        d, e, g = unit(a + b), unit(b + c), unit(c + a)
        t = np.concatenate([np.stack(q, 1) for q in ((a, d, g), (d, b, e), (g, e, c), (d, e, g))])
    return radius * t


def turned(line, sides=72):
    """The outline turned about y, as a CAD program draws it: long strips and fans, faces outward."""
    p = np.arange(sides) * 2 * np.pi / sides
    ring = lambda r, y: np.stack([r * np.sin(p), 0 * p + y, r * np.cos(p)], 1)
    t = []
    for (r0, y0), (r1, y1) in zip(line, line[1:]):
        a, b = ring(r0, y0), ring(r1, y1)
        a1, b1 = np.roll(a, -1, 0), np.roll(b, -1, 0)
        if r1 > 0:
            t.append(np.stack([a, b, b1], 1))
        if r0 > 0:
            t.append(np.stack([a, b1, a1], 1))
    return np.concatenate(t)


def volume(t):
    return np.einsum('ti,ti->', t[:, 0], np.cross(t[:, 1], t[:, 2])) / 6


def box(low, high):
    """A box of twelve triangles, faces outward."""
    c = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]) * (np.subtract(high, low)) + low
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([c[[a, b, d]] for a, b, d, _ in faces] + [c[[a, d, e]] for a, _, d, e in faces])


def write_stl(path, triangles):
    rows = np.zeros(len(triangles), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    rows['v'] = triangles
    pathlib.Path(path).write_bytes(b'\0' * 80 + struct.pack('<I', len(triangles)) + rows.tobytes())


SPINDLE = [(0, .6), (.02, .54), (.04, .47), (.06, .39), (.08, .29), (.093, .19), (.1, .08), (.1, -.75), (.067, -1.), (0, -1.)]
CAN = [(0, .25), (.1, .25), (.1, -.25), (0, -.25)]
ROUND = {'can': (CAN, (.75, 1., 1.5, 2., 3.)), 'disk': ([(0, .018), (.116, .018), (.116, -.018), (0, -.018)], (1., 1.5, 2., 3., 5.)), 'spindle': (SPINDLE, (1., 1.5, 2.))}


def odd_meshes():
    can, ball, half = turned(CAN, 36), ball_mesh(.1, 3), np.cos(np.pi / 36)
    fins = [box((.09, -.24, -.003), (.2, -.1, .003)), box((-.2, -.24, -.003), (-.09, -.1, .003))]
    cube, cut = box((-.1, -.1, -.1), (.1, .1, .1)), np.random.default_rng(1).random(len(can)) < .4
    return {
        'two_balls_apart': np.concatenate([ball, ball + [0, .4, 0]]), 'ball_in_ball': np.concatenate([ball, .5 * ball]),
        'fins_go_into_can': np.concatenate([can, *fins]), 'fin_touches_can': np.concatenate([can, box((.1 * half, -.24, -.003), (.2, -.1, .003))]),
        'box_stands_on_box': np.concatenate([cube, box((-.05, -.05, .1), (.05, .05, .2))]), 'boxes_cross': np.concatenate([cube, box((0, 0, 0), (.2, .2, .2))]),
        'boxes_meet_at_corner': np.concatenate([box((-.1, -.1, -.1), (0, 0, 0)), box((0, 0, 0), (.1, .1, .1))]),
        'boxes_meet_at_edge': np.concatenate([box((-.1, -.1, -.1), (0, 0, .1)), box((0, 0, -.1), (.1, .1, .1))]),
        'can_without_lid': can[36:], 'can_one_triangle_missing': can[1:], 'can_some_faces_turned': np.where(cut[:, None, None], can[:, ::-1], can),
        'can_inside_out': can[:, ::-1], 'can_some_triangles_twice': np.concatenate([can, can[:20]]), 'can_in_millimeters': 1e3 * can,
        'open_square_plate': cube[[5, 11]] - [0, 0, .1], 'plate_2_in_thick': box((-.381, -.254, -.0254), (.381, .254, .0254)),
        'plate_half_inch_thick': box((-.381, -.254, -.00635), (.381, .254, .00635))}


if __name__ == '__main__':
    tree, out = sys.argv[1], pathlib.Path(sys.argv[2])
    sys.path[:0] = [tree, tree + '/tools/GHOST']
    out.mkdir(parents=True, exist_ok=True)
    ghz = np.array([.5, 1., 1.3091, 1.5, 2., 3.])
    found = {'ball': (ball_mesh(.1, 4), ghz, np.broadcast_to(np.array([ball_field(.1, g) for g in ghz])[None, :, None], (len(AZ), len(ghz), 2)))}
    for name, (line, ghz) in ROUND.items():
        found[name] = turned(line), np.array(ghz), round_field(line, ghz, AZ, EL)
    for name, (triangles, ghz, field) in found.items():
        assert volume(triangles) > 0
        write_stl(out / (name + '.stl'), triangles)
        np.savez(out / (name + '.npz'), ghz=ghz, az=AZ, el=EL, field=field, level=dbsm(field))
        front, side = (AZ == 90) & (EL == 0), (AZ == 0) & (EL == 0)
        print(f'{name}: {len(triangles)} triangles; VV and HH in dBsm from the front', *(f'{g:g} GHz {a:.1f} {b:.1f};' for g, (a, b) in zip(ghz, dbsm(field[front][0]))),
              'from the side', *(f'{a:.1f} {b:.1f};' for a, b in dbsm(field[side][0])), flush=True)
    if 'odd' in sys.argv[3:]:
        for name, triangles in odd_meshes().items():
            write_stl(out / (name + '.stl'), triangles)
        print('odd meshes:', ', '.join(odd_meshes()))
