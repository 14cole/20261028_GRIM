"""Does "Coated area" find the triangles that are meant, however the area is meshed and drawn?

    area_cases.py CHECKOUT

For every case the coated triangles of the body are known. Said are the share that should be coated, the share that is, and whether the
estimate warns or refuses. A wrong share without a word is what hurts. About 15 seconds.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
root = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(root / 'tools/GHOST'), str(root)]
import numpy as np
from scipy.spatial.transform import Rotation

from ghost_backend.assembly.mesh_estimate import MeshShape, _area_warning, _coated_share

wrong = silent = 0
coated_in = lambda shape: shape.coated if hasattr(shape, 'coated') else shape.skin > 0          # its name before UPD-061


def quad(a, b, c, d, cuts=1):
    """A flat quadrilateral of 2 * cuts * cuts triangles, counterclockwise seen from outside."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    at = lambda s, t: (a + (b - a) * s) * (1 - t) + (d + (c - d) * s) * t
    out = []
    for i in range(cuts):
        for j in range(cuts):
            p, q, r, s = (at((i + x) / cuts, (j + y) / cuts) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1)))
            out += [(p, q, r), (p, r, s)]
    return np.array(out)


def box(size, at=(0, 0, 0), cuts=1):
    """The six sides of a box: x-, x+, y-, y+, z-, z+."""
    x, y, z = np.array(size, float) / 2
    corners = [np.array(p, float) + at for p in ((-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z))]
    return [quad(*(corners[i] for i in side), cuts) for side in ((0, 4, 7, 3), (1, 2, 6, 5), (0, 1, 5, 4), (3, 7, 6, 2), (0, 3, 2, 1), (4, 5, 6, 7))]


def tube(radius, low, high, sides, rings=1, turn=0.):
    t = turn + 2 * np.pi * np.arange(sides + 1) / sides
    y = np.linspace(low, high, rings + 1)
    out = []
    for y0, y1 in zip(y, y[1:]):
        for a, b in zip(t, t[1:]):
            p, q = (radius * np.cos(a), radius * np.sin(a)), (radius * np.cos(b), radius * np.sin(b))
            out.append(quad((p[0], y1, p[1]), (q[0], y1, q[1]), (q[0], y0, q[1]), (p[0], y0, p[1])))
    return np.concatenate(out)


def ends(radius, low, high, sides):
    t = 2 * np.pi * np.arange(sides + 1) / sides
    ring = np.stack([radius * np.cos(t), 0 * t, radius * np.sin(t)], 1)
    front = [((0, high, 0), b + [0, high, 0], a + [0, high, 0]) for a, b in zip(ring, ring[1:])]
    back = [((0, low, 0), a + [0, low, 0], b + [0, low, 0]) for a, b in zip(ring, ring[1:])]
    return np.array(front + back, float)


def ball(radius, step):
    lat = np.radians(np.arange(-90, 90.1, step))
    lon = np.radians(np.arange(0, 360.1, step))
    at = lambda a, o: radius * np.array([np.cos(a) * np.cos(o), np.cos(a) * np.sin(o), np.sin(a)])
    out = np.concatenate([quad(at(a, o), at(a, p), at(b, p), at(b, o)) for a, b in zip(lat, lat[1:]) for o, p in zip(lon, lon[1:])])
    return out[np.linalg.norm(np.cross(out[:, 1] - out[:, 0], out[:, 2] - out[:, 0]), axis=1) > 1e-9 * radius ** 2]


def judge(name, body, coated, area, may_speak=False):
    """body: triangles; coated: which of them are meant; area: the mesh that is handed in; may_speak: a warning is enough."""
    global wrong, silent
    size = np.linalg.norm(np.cross(body[:, 1] - body[:, 0], body[:, 2] - body[:, 0]), axis=1)
    meant = size[coated].sum() / size.sum()
    try:
        shape = MeshShape(body, coated_area=area)
    except ValueError as error:
        wrong += 1
        print(f'WRONG {name}: refused although the area lies on the skin: {str(error)[:90]}', flush=True)
        return
    got, said = _coated_share(shape), _area_warning(shape)
    middle, flags = shape.triangles.mean(axis=1), coated_in(shape)           # the shape may have turned or dropped triangles
    from scipy.spatial import cKDTree
    off, which = cKDTree(body.mean(axis=1)).query(middle)
    normals = np.cross(body[:, 1] - body[:, 0], body[:, 2] - body[:, 0])
    alike = np.einsum('ij,ij->i', shape.normals, normals[which]) > 0
    share_wrong = shape.area[(flags != coated[which]) & alike].sum() / shape.area.sum()
    bad = share_wrong > .02 * max(meant, .05) and not (may_speak and said)
    wrong += bad
    silent += bad and not said
    print(f"{'WRONG' if bad else 'right'} {name}: {100 * meant:.1f}% of the skin is meant, {100 * got:.1f}% is coated"
          + (f", {100 * share_wrong:.1f}% is the wrong skin, {'with a warning' if said else 'NOTHING SAID'}" if bad else ''), flush=True)


turned = lambda triangles: triangles[:, ::-1]
flags = lambda *parts: np.concatenate([np.full(len(part), use) for part, use in parts])

# 1. Pieces of the area drawn differently, on a box of 0.4 x 2 x 0.3 m with both long sides coated.
sides = box((.4, 2., .3), cuts=6)
body, meant = np.concatenate(sides), flags(*[(side, number < 2) for number, side in enumerate(sides)])
left, right = box((.4, 2., .3), cuts=5)[:2]
judge('two sides, both drawn from outside', body, meant, np.concatenate([left, right]))
judge('two sides, both drawn from inside', body, meant, turned(np.concatenate([left, right])))
judge('two sides, one drawn from inside', body, meant, np.concatenate([left, turned(right)]))
judge('two sides, the smaller half of one drawn from inside', body, meant, np.concatenate([left, turned(right[:20]), right[20:]]))
for off in (1., 8., 30.):                                        # an area exported with the thickness of the coating
    judge(f'two sides, one of them {off:g} mm off the skin', body, meant, np.concatenate([left, right + [off / 1e3, 0, 0]]), may_speak=True)

# 2. Curved skin with another fineness than the body's, 2 m long and 0.8 m thick.
for around, coarse in ((120, 120), (120, 48), (120, 24), (120, 18), (24, 120)):
    hull = tube(.4, -1., 1., around, 10)
    body = np.concatenate([hull, ends(.4, -1., 1., around)])
    judge(f'round hull of {around} sides, area of {coarse} sides', body, flags((hull, True), (body[len(hull):], False)), tube(.4, -1., 1., coarse, 3, .01))
globe = ball(.5, 3.)
top = globe[:, :, 2].min(axis=1) > -1e-9
for step in (3., 6., 10.):
    cap = ball(.5, step)
    judge(f'ball in steps of 3 degrees, its upper half in steps of {step:.0f}', globe, top, cap[cap[:, :, 2].min(axis=1) > -1e-9])

# 3. Thin walls. The whole body is turned by lot, as a CAD model is never exactly along the axes.
rng = np.random.default_rng(1)
for thick in (4., 1.5):
    good = refused = other = 0
    for _ in range(20):
        turn = Rotation.random(random_state=int(rng.integers(1 << 31))).as_matrix().T
        fuselage, fin = np.concatenate(box((.3, 2., .3), cuts=4)), box((thick / 1e3, .5, .4), (0, -.6, .35), cuts=4)
        body = np.concatenate([fuselage, *fin]) @ turn
        meant = flags((fuselage, False), *[(side, number == 1) for number, side in enumerate(fin)])
        area = box((thick / 1e3, .5, .4), (0, -.6, .35), cuts=3)[1] @ turn
        try:
            shape = MeshShape(body, coated_area=area)
            same = np.array_equal(coated_in(shape), meant)
            good += same
            other += not same
        except ValueError:
            refused += 1
    wrong += good < 20
    silent += other > 0
    print(f"{'WRONG' if good < 20 else 'right'} one side of a fin of {thick:g} mm on a body of 2 m, 20 directions: {good} right, {other} with the wrong skin, {refused} refused", flush=True)
duct_out, duct_in = tube(.300, -2.5, 2.5, 60, 20), turned(tube(.296, -2.5, 2.5, 60, 20))
rim = []
for y, way in ((2.5, 1), (-2.5, -1)):
    t = 2 * np.pi * np.arange(61) / 60
    for a, b in zip(t, t[1:]):
        p = quad((.296 * np.cos(a), y, .296 * np.sin(a)), (.296 * np.cos(b), y, .296 * np.sin(b)), (.3 * np.cos(b), y, .3 * np.sin(b)), (.3 * np.cos(a), y, .3 * np.sin(a)))
        rim.append(p if way > 0 else turned(p))
body = np.concatenate([duct_out, duct_in, *rim])
meant = flags((duct_out, False), (duct_in, True), (np.concatenate(rim), False))
judge('inside of a duct with a wall of 4 mm, 5 m long', body, meant, turned(tube(.296, -2.5, 2.5, 60, 7)))
print('ALL RIGHT' if not wrong else f'{wrong} WRONG, {silent} of them without a word')
sys.exit(bool(wrong))
