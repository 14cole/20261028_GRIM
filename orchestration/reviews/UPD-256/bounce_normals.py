"""PO Solver, UPD-256: the direction in which the skin reflects a ray, against the exact one of the body that the mesh was made from.

bounce_normals.py CHECKOUT curved SEED SECONDS [show]   smooth bodies in meshes of many kinds; exact: the normal of the smooth surface at each triangle corner
bounce_normals.py CHECKOUT flat SEED SECONDS       bodies with flat faces and shallow creases; exact: the normal of each flat face

In the version with the change, a mesh holds both directions: corner_normals (what bounces took before) and bounce_normals (now).
Errors in degrees, averaged over the skin; "worse" are bodies whose average grew by more than 0.1 degrees.
"""
import collections
import sys
import time

import numpy as np

sys.dont_write_bytecode = True
tree, what, seed, limit = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
show, told = 'show' in sys.argv, {}
sys.path[:0] = [tree, tree + '/tools/GHOST']
from scipy.spatial import Delaunay                                      # noqa: E402
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape         # noqa: E402

rng = np.random.default_rng(seed)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-300)


def grid(at_u, at_v, around, flips):
    """Triangles of a net of points, as numbers of its points (row u, column v)."""
    out, n = [], len(at_v)
    for i in range(len(at_u) - 1):
        for j in range(n if around else n - 1):
            a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
            out += [(a, b, c), (a, c, d)] if rng.random() < flips else [(a, b, d), (b, c, d)]
    return np.array(out)


def spaced(n, way):
    """n numbers from 0 to 1."""
    if way == 'even':
        return np.linspace(0, 1, n)
    if way == 'mild':                                                    # neighbors up to about twice as wide
        w = rng.uniform(1, 2, n - 1)
    elif way == 'growing':                                               # each a little wider than the one before
        w = rng.uniform(1.05, 1.5) ** np.arange(n - 1)
        w = w if rng.random() < .5 else w[::-1]
    else:                                                                # wild
        w = np.exp(rng.uniform(0, 2.5, n - 1))
    return np.r_[0, np.cumsum(w) / w.sum()]


def turned_surface(kind):
    """r(z), its slope, the length, and whether the skin is the hollow inside."""
    L, R = rng.uniform(.3, 1.5), rng.uniform(.05, .3)
    if kind == 'tube':
        return lambda u: (R + 0 * u, 0 * u), L, False
    if kind == 'cone':
        s = rng.uniform(.05, .6)
        return lambda u: (R + s * L * u, 0 * u + s), L, False
    if kind in ('ogive', 'bell inside'):
        end = rng.uniform(.1, .7)                                       # the radius left at the small end
        return lambda u: (R * (1 - (1 - end) * u * u), -2 * R * (1 - end) * u / L), L, kind != 'ogive'
    if kind == 'flare':
        more = rng.uniform(.3, 1.5)
        return lambda u: (R * (1 + more * u * u), 2 * R * more * u / L), L, False
    ends = np.sort(rng.uniform(-.9, .9, 2))                             # a zone of a sphere
    zz = lambda u: R * (ends[0] + (ends[1] - ends[0]) * u)
    return lambda u: (np.sqrt(R * R - zz(u) ** 2), -zz(u) / np.sqrt(R * R - zz(u) ** 2)), R * (ends[1] - ends[0]), False


def round_mesh(kind, mesh):
    shape, L, hollow = turned_surface(kind)
    n, m = int(rng.integers(12, 72)), int(rng.integers(3, 25))
    told['mesh'] = f'{n} sides, {m} rings, {L:.2f} m long'
    if mesh == 'unstructured':
        # Points spread over the skin, joined by Delaunay in the plane (angle, length) and closed around.
        R = shape(np.array([.5]))[0][0]
        step = 2 * np.pi * R / n
        rows = max(3, int(round(L / (step * .87))) + 1)
        a, u = [], []
        for i in range(rows):
            jitter = .3 if 0 < i < rows - 1 else 0
            a.append((np.arange(n) + .5 * (i % 2) + rng.uniform(-jitter, jitter, n)) * 2 * np.pi / n)
            u.append(np.clip((i + rng.uniform(-jitter, jitter, n)) / (rows - 1), 0, 1))
        a, u = np.concatenate(a) % (2 * np.pi), np.concatenate(u)
        many = len(a)
        flat = np.stack([np.r_[a - 2 * np.pi, a, a + 2 * np.pi] * R, np.tile(u, 3) * L], 1)
        cells = Delaunay(flat).simplices
        middle = flat[cells].mean(axis=1)[:, 0] / R
        cells = cells[(middle >= 0) & (middle < 2 * np.pi)] % many
    else:
        u, turn = np.meshgrid(spaced(m, mesh), np.arange(n), indexing='ij')
        jitter = dict(even=0, growing=0, mild=.3, wild=.6)[mesh]
        a = (turn + (rng.uniform(-.5, .5, n) * jitter)[None]) * 2 * np.pi / n
        cells = grid(range(m), range(n), True, 0 if mesh in ('even', 'growing') else .5)
        a, u = a.ravel(), u.ravel()
    r, slope = shape(u)
    points = np.stack([r * np.cos(a), r * np.sin(a), u * L], 1)
    normals = unit(np.stack([np.cos(a), np.sin(a), -slope], 1)) * (-1 if hollow else 1)
    return points, normals, cells


def wing_mesh(mesh):
    """Upper and lower skin of a tapered, swept wing with an airfoil of four figures, open at root and tip; the nose is round, the rear edge sharp."""
    thick, taper, sweep, chord, span = rng.uniform(.04, .16), rng.uniform(.3, 1), rng.uniform(0, 1), rng.uniform(.2, 1), rng.uniform(.2, 1.5)
    n, m = int(rng.integers(8, 40)), int(rng.integers(2, 14))
    told['mesh'] = f'{n} points on each side of the section, {m} sections, {100 * thick:.0f}% thick'
    along = spaced(n, 'even' if mesh in ('even', 'unstructured') else mesh if mesh != 'growing' else 'mild')
    if mesh == 'growing':
        along = (1 - np.cos(np.pi * np.linspace(0, 1, n))) / 2           # the usual spacing of airfoils
    along = along * (1 - 1e-9)
    s = np.r_[-along[::-1], along[1:]]                                   # below, from the rear edge to the nose, then above
    x = abs(s)
    y = np.sign(s) * 5 * thick * (.2969 * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4)
    with np.errstate(divide='ignore'):
        dy = 5 * thick * (.14845 / np.sqrt(x) - .126 - .7032 * x + .8529 * x ** 2 - .4144 * x ** 3)
    flat = np.where(s[:, None] == 0, [[-1., 0.]], np.stack([-dy, np.sign(s)], 1))
    flat[x == 0] = [-1, 0]
    flat = unit(np.where(np.isfinite(flat), flat, 0))
    v = np.linspace(0, 1, m) if mesh == 'even' else spaced(m, 'mild')
    points, normals = [], []
    for each in v:
        c = chord * (1 - (1 - taper) * each)
        points.append(np.stack([x * c + sweep * span * each, np.full(len(x), span * each), y * c], 1))
        # The surface is ruled: its normal is square to the section and to the line along the span.
        cut = np.stack([flat[:, 1], 0 * x, -flat[:, 0]], 1)
        ruling = np.stack([sweep * span - x * chord * (1 - taper), np.full(len(x), span), -y * chord * (1 - taper)], 1)
        normal = unit(np.cross(cut, ruling))
        outward = np.stack([flat[:, 0], 0 * x, flat[:, 1]], 1)
        normals.append(normal * np.sign(np.einsum('ij,ij->i', normal, outward))[:, None])
    cells = grid(v, x, False, 0 if mesh in ('even', 'growing') else .5)
    return np.concatenate(points), np.concatenate(normals), cells


def angles(a, b):
    return np.degrees(np.arccos(np.clip(np.einsum('...i,...i', unit(a), unit(b)), -1, 1)))


def judged(triangles, exact):
    """Average error over the skin before and now, and the share of the skin that is more than 2 degrees off."""
    shape = MeshShape(triangles.copy(), skin=None)
    assert len(shape.triangles) == len(triangles), 'the mesh lost triangles'
    # The mesh may turn a triangle around: take its corners in its own order.
    order = np.array([[int(np.argmin(np.abs(own - corner).sum(axis=1))) for corner in new] for own, new in zip(triangles, shape.triangles)])
    exact = np.take_along_axis(exact, order[:, :, None], axis=1)
    side = np.sign(np.einsum('ti,tci->t', shape.normals, exact))
    exact = exact * side[:, None, None]
    share = shape.area / shape.area.sum()
    out = []
    for normals in (shape.corner_normals, shape.bounce_normals, np.repeat(shape.normals[:, None], 3, 1)):
        error = angles(normals, exact)
        out += [(error.mean(axis=1) * share).sum(), (share * (error.max(axis=1) > 2)).sum()]
    return out


def flat_body():
    """Closed bodies of flat faces with creases of 1 to 10 degrees; each face cut into triangles of its own. Returns triangles and the number of the face."""
    kind = str(rng.choice(['beveled fin', 'double wedge', 'flat pyramid', 'roof', 'chamfered plate']))
    shallow = lambda: np.tan(np.radians(rng.uniform(1.2, 9.5)))
    faces = []
    if kind in ('beveled fin', 'double wedge', 'roof'):
        c, half, span, taper, sweep = rng.uniform(.1, .5), 0, rng.uniform(.1, .5), rng.uniform(.4, 1), rng.uniform(0, 1)
        if kind == 'beveled fin':
            front, rear = rng.uniform(.1, .4, 2) * c
            half = front * shallow()
            section = [(0, 0), (front, half), (c - rear, half), (c, 0), (c - rear, -half), (front, -half)]
        elif kind == 'double wedge':
            at = rng.uniform(.3, .7) * c
            half = min(at, c - at) * shallow()
            section = [(0, 0), (at, half), (c, 0), (at, -half)]
        else:                                                            # a flat underside, two or three slopes above
            a, b = shallow(), shallow()
            section = [(0, 0), (.4 * c, .4 * c * a), (.7 * c, .4 * c * a), (c, .4 * c * a - .3 * c * b), (c, -.05), (0, -.05)]
        place = lambda p, u: np.array([p[0] * (1 - (1 - taper) * u) + sweep * span * u, span * u, p[1] * (1 - (1 - taper) * u)])
        n = len(section)
        for i in range(n):
            p, q = section[i], section[(i + 1) % n]
            faces.append([place(p, 0), place(q, 0), place(q, 1), place(p, 1)])
        faces += [[place(p, 0) for p in section[::-1]], [place(p, 1) for p in section]]
    else:
        a, b, h = *rng.uniform(.1, .5, 2), rng.uniform(.02, .1)
        low = [np.array(v) for v in ((0, 0, 0), (a, 0, 0), (a, b, 0), (0, b, 0))]
        high = [v + [0, 0, h] for v in low]
        for i in range(4):
            j = (i + 1) % 4
            faces.append([low[i], low[j], high[j], high[i]])
        faces.append(low[::-1])
        if kind == 'flat pyramid':
            top = np.array([a * rng.uniform(.3, .7), b * rng.uniform(.3, .7), h + min(a, b) / 2 * shallow()])
            faces += [[high[i], high[(i + 1) % 4], top] for i in range(4)]
        else:                                                            # a flat top inside four shallow chamfers
            w = min(a, b) * rng.uniform(.05, .35)
            up = w * shallow()
            top = [np.array([w, w, h + up]), np.array([a - w, w, h + up]), np.array([a - w, b - w, h + up]), np.array([w, b - w, h + up])]
            faces += [[high[i], high[(i + 1) % 4], top[(i + 1) % 4], top[i]] for i in range(4)] + [top]
    triangles, owner = [], []
    for number, face in enumerate(faces):
        cut = [(face[0], face[i], face[i + 1]) for i in range(1, len(face) - 1)]
        cut = [t for t in cut if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-12]
        for _ in range(pieces):                                          # every triangle into four, so that sides fit together
            cut = [s for a, b, c in cut for x, y, z in [((a + b) / 2, (b + c) / 2, (c + a) / 2)] for s in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))]
        triangles += cut
        owner += [number] * len(cut)
    return kind, np.array(triangles), np.array(owner)


begun, rows, number = time.time(), collections.defaultdict(list), 0
while time.time() - begun < limit:
    if what == 'curved':
        kind = str(rng.choice(['tube', 'cone', 'ogive', 'flare', 'sphere', 'bell inside', 'wing']))
        mesh = str(rng.choice(['even', 'growing', 'mild', 'wild', 'unstructured']))
        if kind == 'wing' and mesh == 'unstructured':
            mesh = 'mild'
        points, normals, cells = wing_mesh(mesh) if kind == 'wing' else round_mesh(kind, mesh)
        triangles, exact = points[cells], normals[cells]
        size = np.linalg.norm(np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1)
        good = size > 1e-10
        triangles, exact = triangles[good], exact[good]
        # All triangles the same way around, or the mesh is no surface.
        facing = np.einsum('ti,ti->t', np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), exact.mean(axis=1))
        triangles[facing < 0] = triangles[facing < 0][:, ::-1]
        exact[facing < 0] = exact[facing < 0][:, ::-1]
    else:
        pieces = int(rng.integers(0, 4))
        kind, triangles, owner = flat_body()
        mesh = f'{4 ** pieces} pieces'
        own = unit(np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]))
        exact = np.repeat(own[:, None], 3, 1)
    try:
        found = judged(triangles, exact)
        rows[kind, mesh].append((number, *found))
        if show and found[2] > found[0] + .3:
            print(f'   body {number}, {kind}, {mesh}: {told["mesh"]}; average {found[0]:.2f} -> {found[2]:.2f} deg, over 2 deg {100 * found[1]:.0f} -> {100 * found[3]:.0f}% of the skin')
    except (AssertionError, ValueError) as error:
        rows['left out', str(error)[:60]].append((number,) + (np.nan,) * 6)
    number += 1
print(f'=== {tree.rstrip("/").rsplit("/", 1)[-1]}, {what}, seed {seed}: {number} bodies')
total = []
for key in sorted(rows):
    r = np.array(rows[key])
    if key[0] == 'left out':
        print(f'   left out, {key[1]}: {len(r)}')
        continue
    total.append(r)
    worse = r[:, 3] > r[:, 1] + .1
    better = r[:, 3] < r[:, 1] - .1
    print(f'{key[0]:16s} {key[1]:13s} {len(r):3d} bodies: average error before {r[:, 1].mean():5.2f}, now {r[:, 3].mean():5.2f}, each triangle flat {r[:, 5].mean():5.2f} deg; '
          f'better {better.sum():3d}, worse {worse.sum():3d}, most by {(r[:, 3] - r[:, 1]).max():+5.2f} deg (body {int(r[np.argmax(r[:, 3] - r[:, 1]), 0])}); '
          f'more than 2 deg off on {100 * r[:, 2].mean():3.0f}% of the skin before, {100 * r[:, 4].mean():3.0f}% now')
r = np.concatenate(total)
print(f'all {len(r)}: average error before {r[:, 1].mean():.3f}, now {r[:, 3].mean():.3f} deg; better {(r[:, 3] < r[:, 1] - .1).sum()}, worse {(r[:, 3] > r[:, 1] + .1).sum()}')
