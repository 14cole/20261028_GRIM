"""A finned rocket in metres, its outside out: ogive nose, tube with a boat tail and a nozzle one can look into, four swept fins, four canards, each a closed thin solid."""
import sys

import numpy as np


def turned_body(profile, around):
    """A closed solid of revolution about y from (radius, y) pairs, which begin and end on the axis."""
    phi = np.linspace(0., 2 * np.pi, around, endpoint=False)
    ring = np.stack([np.stack([r * np.cos(phi), np.full(around, y), r * np.sin(phi)], 1) for r, y in profile])
    a, b = ring[:-1], ring[1:]
    a2, b2 = np.roll(a, -1, 1), np.roll(b, -1, 1)
    mesh = np.concatenate([np.stack([a, b2, b], 2).reshape(-1, 3, 3), np.stack([a, a2, b2], 2).reshape(-1, 3, 3)])
    area = np.linalg.norm(np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1)
    return outward(mesh[area > 1e-12])


def outward(mesh):
    volume = np.einsum('ij,ij->i', mesh[:, 0], np.cross(mesh[:, 1], mesh[:, 2])).sum()
    return mesh if volume > 0 else mesh[:, ::-1]


def fin(root_y, root, tip, span, sweep, thick, base, across, along):
    """A swept fin with a diamond section, its root `base` from the axis: a closed solid of its own."""
    s = np.linspace(0., 1., across + 1)
    chord = np.concatenate([np.linspace(0, 1, along + 1), np.linspace(1, 0, along + 1)[1:-1]])
    half = np.concatenate([np.ones(along + 1), -np.ones(along - 1)]) * thick / 2 * (1 - np.abs(2 * chord - 1))
    ring = np.stack([np.stack([np.full(len(chord), base + span * k), root_y - sweep * k - (root + (tip - root) * k) * chord, half * (1 - .5 * k)], 1) for k in s])
    a, b = ring[:-1], ring[1:]
    a2, b2 = np.roll(a, -1, 1), np.roll(b, -1, 1)
    sides = [np.stack([a, b, b2], 2).reshape(-1, 3, 3), np.stack([a, b2, a2], 2).reshape(-1, 3, 3)]
    for end in (ring[0], ring[-1]):                         # the root and the tip
        n = len(end)
        for k in range(1, along):
            top, low = [end[k], end[k + 1]], [end[n - k], end[(n - k - 1)]]
            sides.append(np.array([[top[0], top[1], low[0]], [top[1], low[1], low[0]]]) if k < along - 1 else np.array([[top[0], top[1], low[0]]]))
        sides.append(np.array([[end[0], end[1], end[n - 1]]]))
    mesh = np.concatenate(sides)
    # each side out: away from the middle plane for the faces, along the span for root and tip
    normal = np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])
    middle = mesh.mean(axis=1)
    wrong = np.where(np.ptp(mesh[..., 0], axis=1) < 1e-9, normal[:, 0] * (middle[:, 0] - base - span / 2) < 0, normal[:, 2] * middle[:, 2] < 0)
    mesh[wrong] = mesh[wrong][:, ::-1]
    return mesh


def spun(mesh, angle):
    c, s = np.cos(angle), np.sin(angle)
    return mesh @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rocket(fine=1.):
    """{block: triangles}. Fineness 1 has about 10,000 triangles, 3 about 90,000."""
    n = lambda count: max(4, int(round(count * fine)))
    t = np.linspace(0., 1., n(24) + 1)[1:]
    nose = [(0., 1.5)] + [(.1 * np.sin(np.pi / 2 * k) ** .8, 1.5 - .55 * k) for k in t]
    y = np.linspace(.95, -1.25, n(40) + 1)[1:]
    tail = np.linspace(0., 1., n(6) + 1)[1:]
    tube = [(.1, k) for k in y] + [(.1 - .025 * k, -1.25 - .15 * k) for k in tail] + [(.075 - .03 * k, -1.4 + .2 * k) for k in tail] + [(0., -1.2)]
    hull = turned_body(nose + tube, n(48))                  # one closed skin in two blocks
    front = hull[..., 1].mean(axis=1) > .95
    fins = [fin(-.95, .36, .16, .2, .16, .006, .092, n(9), n(14)), fin(1.0, .12, .05, .09, .05, .004, .094, n(5), n(7))]
    quarter = lambda mesh: np.concatenate([spun(mesh, np.pi / 4 + k * np.pi / 2) for k in range(4)])
    return {'nose': hull[front], 'tube': hull[~front], 'fins': quarter(fins[0]), 'canards': quarter(fins[1])}


def cad_rocket(detail=30):
    """The same rocket as a CAD program exports it: long triangles along the tube, two for each flat face, and most of them on small round parts.

    `detail` 10 gives about 19,000 triangles, 30 about 57,000.
    """
    t = np.linspace(0., 1., 61)[1:]
    nose = [(0., 1.5)] + [(.1 * np.sin(np.pi / 2 * k) ** .8, 1.5 - .55 * k) for k in t]
    tail = [(.1, -1.25), (.075, -1.4)] + [(.075 - .03 * k, -1.4 + .2 * k) for k in np.linspace(0, 1, 13)[1:]] + [(0., -1.2)]
    hull = turned_body(nose + tail, 96)
    front = hull[..., 1].mean(axis=1) > .95
    quarter = lambda mesh: np.concatenate([spun(mesh, np.pi / 4 + k * np.pi / 2) for k in range(4)])
    turn = np.linspace(0, np.pi, detail + 1)
    lug = turned_body([(0., .012)] + [(.009 * np.sin(a), .012 * np.cos(a)) for a in turn[1:-1]] + [(0., -.012)], detail)
    lugs = np.concatenate([spun(lug + [.103, y, 0], angle) for y in np.linspace(.8, -1.1, 12) for angle in (0., np.pi)])
    duct = np.array([[x, y, z] for x in (.095, .115) for y in (-1.1, .8) for z in (-.01, .01)])
    faces = np.array([[0, 1, 3], [0, 3, 2], [4, 7, 5], [4, 6, 7], [0, 5, 1], [0, 4, 5], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    return {'nose': hull[front], 'tube': hull[~front], 'fins': quarter(fin(-.95, .36, .16, .2, .16, .006, .092, 1, 2)),
            'canards': quarter(fin(1.0, .12, .05, .09, .05, .004, .094, 1, 2)), 'lugs': lugs, 'duct': spun(outward(duct[faces]), np.pi / 2)}


if __name__ == '__main__':
    body = cad_rocket() if sys.argv[1:] == ['cad'] else rocket()
    body['hull'] = np.concatenate([body.pop('nose'), body.pop('tube')])
    for name, mesh in body.items():
        edges = np.round(mesh, 9)[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2, 3)
        key = {}
        for a, b in edges:
            key[(tuple(a), tuple(b))] = key.get((tuple(a), tuple(b)), 0) + 1
        open_sides = sum(key.get((b, a), 0) != count for (a, b), count in key.items())
        print(name, len(mesh), 'triangles; volume', round(float(np.einsum('ij,ij->i', mesh[:, 0], np.cross(mesh[:, 1], mesh[:, 2])).sum() / 6), 7), 'm3; sides without a partner', open_sides)
