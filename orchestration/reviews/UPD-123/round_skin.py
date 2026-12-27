"""UPD-123, second commit: the outward direction on a mesh of flat triangles against that of the true shape.

    PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python round_skin.py

Shapes with a known direction everywhere (tube, cone, ogive, sphere, a leaning ellipse), meshed coarsely and finely, regularly and at random; and shapes
with edges, steps, fins and thin plates, where the direction has to stay that of the triangle. Points lie on the triangles, as those of a CSV from CAD would
nearly do. Prints how far the flat triangle and the new direction are off, in degrees.
"""
import sys
import time

import numpy as np

from GRIM_Backend.assembly.line_points import Skin
from GRIM_Backend.geometry.surface import TriangleSurface

rng = np.random.default_rng(3)
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)


def sheet(place, u, v, closed=True):
    """Two triangles for each cell of a grid; place(u, v) gives points."""
    grid = place(*np.meshgrid(u, v, indexing='ij'))
    a, b, c, d = grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]
    flip = rng.random(a.shape[:2])[..., None] < .5
    one = np.where(flip[..., None], np.stack([a, b, c], 2), np.stack([a, b, d], 2)).reshape(-1, 3, 3)
    two = np.where(flip[..., None], np.stack([a, c, d], 2), np.stack([b, c, d], 2)).reshape(-1, 3, 3)
    tri = np.concatenate([one, two])
    return tri[np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) > 1e-12]


def on(tri, count):
    """Random points on the triangles, by area."""
    area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    pick = tri[rng.choice(len(tri), count, p=area / area.sum())]
    s, t = np.sqrt(rng.random(count)), rng.random(count)
    return (1 - s)[:, None] * pick[:, 0] + (s * (1 - t))[:, None] * pick[:, 1] + (s * t)[:, None] * pick[:, 2]


def outward_first(tri, true):
    """Turn the triangles so that they face out, by the true direction at their middle."""
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    back = np.einsum('ij,ij->i', normal, true(tri.mean(1))) < 0
    tri = tri.copy()
    tri[back] = tri[back][:, ::-1]
    return tri


def off(one, two):
    return np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i', one, two), -1, 1)))


def tell(name, tri, true, count=1500, limit=1e-3, keep=None):
    tri = outward_first(tri, true)
    points = on(tri, count)
    if keep is not None:
        points = points[keep(points)]
    skin = Skin(TriangleSurface(tri))
    start = time.perf_counter()
    flat, new, wanted = skin.nearest(points)[1], skin.outward(points, limit=limit), true(points)
    took = time.perf_counter() - start
    a, b = off(flat, wanted), off(new, wanted)
    worse = b > a + .3
    print(f'{name}: {len(tri)} triangles; flat off by {np.median(a):.2f} (median), {np.percentile(a, 95):.2f} (95%), {a.max():.2f} (most); '
          f'new {np.median(b):.2f}, {np.percentile(b, 95):.2f}, {b.max():.2f}; worse than flat at {worse.mean():.1%}'
          + (f', by up to {(b - a).max():.2f}' if worse.any() else '') + f'; {1e6 * took / len(points):.0f} us a point', flush=True)
    return points, flat, new, wanted


def tube_true(q):
    return unit(q * [1, 0, 1])


TURN = lambda n: np.linspace(0, 2 * np.pi, n + 1)
for n, rows in ((24, 2), (24, 40), (72, 2), (72, 60)):
    tell(f'tube, {n} around, {rows} along', sheet(lambda u, v: np.stack([.1 * np.cos(u), v, .1 * np.sin(u)], -1), TURN(n), np.linspace(-.5, .5, rows + 1)), tube_true,
         keep=lambda q: abs(q[:, 1]) < .48)
half = np.arctan(.1 / .4)
cone = lambda q: unit(np.concatenate([tube_true(q)[:, :1] * np.cos(half), np.full((len(q), 1), np.sin(half)), tube_true(q)[:, 2:] * np.cos(half)], 1))
for n, rows in ((36, 2), (36, 20)):
    tell(f'cone, {n} around, {rows} along', sheet(lambda u, v: np.stack([.1 * (1 - v / .4) * np.cos(u), v, .1 * (1 - v / .4) * np.sin(u)], -1), TURN(n), np.linspace(0, .36, rows + 1)), cone,
         keep=lambda q: (q[:, 1] > .02) & (q[:, 1] < .33))
R = (.1 ** 2 + .4 ** 2) / .2            # a tangent ogive, .1 m thick, .4 m long
ogive_r = lambda v: np.sqrt(R ** 2 - v ** 2) - (R - .1)


def ogive(q):
    around = tube_true(q)
    r = np.hypot(q[:, 0], q[:, 2])
    return unit(np.stack([around[:, 0] * (r + R - .1), q[:, 1], around[:, 2] * (r + R - .1)], 1))


tell('ogive, 36 around, 16 along', sheet(lambda u, v: np.stack([ogive_r(v) * np.cos(u), v, ogive_r(v) * np.sin(u)], -1), TURN(36), np.linspace(0, .38, 17)), ogive,
     keep=lambda q: (q[:, 1] > .03) & (q[:, 1] < .34))
tell('sphere, 24 by 12', sheet(lambda u, v: .1 * np.stack([np.cos(u) * np.cos(v), np.sin(v), np.sin(u) * np.cos(v)], -1), TURN(24), np.radians(np.linspace(-80, 80, 13))), unit,
     keep=lambda q: abs(q[:, 1]) < .09)
axes = np.array([.1, .3, .04])
tell('flat ellipsoid, 48 by 30', sheet(lambda u, v: axes * np.stack([np.cos(u) * np.cos(v), np.sin(v), np.sin(u) * np.cos(v)], -1), TURN(48), np.radians(np.linspace(-80, 80, 31))), lambda q: unit(q / axes ** 2),
     keep=lambda q: abs(q[:, 1]) < .28)

# Where the triangles are meant as they are.
def slab(low, high, pieces=1):
    x, y, z = [np.linspace(a, b, pieces + 1) for a, b in zip(low, high)]
    faces = []
    for axis in range(3):
        for end in (0, -1):
            u, v = [(x, y, z)[each] for each in range(3) if each != axis]
            def put(a, b, axis=axis, end=end):
                out = np.empty(a.shape + (3,)); rest = [each for each in range(3) if each != axis]
                out[..., axis], out[..., rest[0]], out[..., rest[1]] = (x, y, z)[axis][end], a, b
                return out
            faces.append(sheet(put, u, v))
    return np.concatenate(faces)


def flat_true(tri):
    surface = TriangleSurface(tri)
    return lambda q: surface.nearest(q)[2]


for name, tri in (('box', slab((-.2, -.3, -.05), (.2, .3, .05))), ('box in 8 pieces', slab((-.2, -.3, -.05), (.2, .3, .05), 8)), ('thin plate, 1 mm', slab((-.2, -.3, -.0005), (.2, .3, .0005), 4))):
    middle = tri.reshape(-1, 3).mean(0)
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    back = np.einsum('ij,ij->i', normal, tri.mean(1) - middle) < 0
    tri[back] = tri[back][:, ::-1]
    tell(name + ' (the flat direction is right)', tri, flat_true(tri))
# A bend of 15 degrees in a skin of flat panels: is it an edge or a round skin? Both are possible.
for bend in (5., 15., 19., 25.):
    c, s = np.cos(np.radians(bend)), np.sin(np.radians(bend))
    tri = np.concatenate([sheet(lambda u, v: np.stack([u, v, 0 * u], -1), np.linspace(-.3, 0, 7), np.linspace(-.3, .3, 9)), sheet(lambda u, v: np.stack([u * c, v, -u * s], -1), np.linspace(0, .3, 7), np.linspace(-.3, .3, 9))])
    up = lambda q: np.tile([0., 0, 1], (len(q), 1))
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); tri[normal[:, 2] < 0] = tri[normal[:, 2] < 0][:, ::-1]
    points, flat, new, _ = tell(f'two flat panels with a bend of {bend:.0f} deg (against the flat direction)', tri, flat_true(tri), keep=lambda q: abs(q[:, 1]) < .28)
    changed = off(flat, new) > .05
    print(f'      changed within {np.abs(points[changed, 0]).max() * 1000 if changed.any() else 0:.0f} mm of the bend, triangles are 50 mm wide')
