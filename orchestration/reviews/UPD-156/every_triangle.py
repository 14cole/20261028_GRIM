"""The compiled ray search against a test of every triangle, without a tree, and against the NumPy route.

    every_triangle.py [SEED]        with PYTHONPATH = the checkout and its tools/GHOST

Bodies: loose triangles, closed boxes, both sides of a sheet, needles, triangles without area, the same triangle many times, 1 to 1,025
triangles, tiny and huge bodies, bodies far from the origin. Rays: at places, edges and corners, along the axes, in the plane of a triangle,
away from the body, from on the skin.
"""
import sys
import time
from unittest import mock

import numpy as np

from ghost_backend.geometry.occlusion import Occluder
from ghost_backend.twod.assembly.native import rays as native

rng = np.random.default_rng(int((sys.argv[1:] or ['1'])[0]))
wrong = 0


def tell(right, text):
    global wrong
    wrong += not right
    print(('right ' if right else 'WRONG ') + text, flush=True)


def box(size=1.):
    p = np.array([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)], float) * size
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([p[list(t)] for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])


def bodies():
    loose = lambda n, size=.3: rng.uniform(-1, 1, (n, 1, 3)) + rng.normal(0, size, (n, 3, 3))
    for n in (1, 2, 3, 4, 5, 7, 8, 9, 63, 64, 65, 500, 1025):
        yield f'{n} loose triangles', loose(n)
    yield 'a box', box()
    yield 'a box in a box', np.concatenate([box(), .5 * box()[:, ::-1] + .25])
    sheet = np.array([[[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[1, 0, 0], [1, 1, 0], [0, 1, 0]]], float)
    yield 'a sheet', sheet
    yield 'both sides of a sheet', np.concatenate([sheet, sheet[:, ::-1]])
    yield 'both sides of a sheet, parted by rounding', np.concatenate([sheet, sheet[:, ::-1] + [0, 0, 3e-8]])
    yield 'needles', rng.uniform(-1, 1, (200, 1, 3)) + rng.normal(0, 1, (200, 1, 3)) * np.array([0., .5, 1.])[None, :, None] + rng.normal(0, 1e-5, (200, 3, 3))
    flat = loose(100)
    flat[::2, 2] = flat[::2, 1]
    yield 'half of the triangles without area', flat
    yield 'one triangle 50 times', np.repeat(loose(1), 50, axis=0)
    yield 'a tiny body', loose(200) * 1e-6
    yield 'a huge body', loose(200) * 1e6
    yield 'far from the origin', loose(200) + [1e4, -3e4, 2e4]
    yield 'one large triangle and many small ones', np.concatenate([loose(1, 30.), loose(300, .02)])


def rays(mesh, count=1500):
    size = np.linalg.norm(np.ptp(mesh.reshape(-1, 3), axis=0))
    weight = rng.dirichlet(np.ones(3), count)
    weight[:count // 10], weight[count // 10:count // 5] = (.5, .5, 0.), (1., 0., 0.)
    face = rng.integers(len(mesh), size=count)
    place = np.einsum('ni,nij->nj', weight, mesh[face])
    along = rng.normal(size=(count, 3))
    along[::4] = np.eye(3)[rng.integers(3, size=len(along[::4]))] * rng.choice([-1., 1.], (len(along[::4]), 1))
    inside = mesh[face, 1] - mesh[face, 0]                                                     # in the plane of the triangle
    good = np.linalg.norm(inside, axis=1) > 0
    along[1::9] = np.where(good[1::9, None], inside[1::9], along[1::9])
    along /= np.linalg.norm(along, axis=1)[:, None]
    back = rng.choice([0., 1.], (count, 1), p=[.3, .7]) * rng.random((count, 1)) * size
    return place - back * along, along, size


def each(mesh, start, along, least, size):
    """Every triangle for every ray, in the numbers of the library and with its limits."""
    edge1, edge2 = mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]
    normal = np.cross(edge1, edge2)
    facing = -(along @ normal.T)
    offset = start[:, None] - mesh[None, :, 0]
    usable = np.abs(facing) > 1e-14 * size ** 2
    turn = 1. / np.where(usable, facing, 1.)
    distance = np.einsum('rtj,tj->rt', offset, normal) * turn
    u = np.einsum('rtj,rtj->rt', offset, np.cross(along[:, None], edge2[None])) * turn
    v = np.einsum('rtj,rj->rt', np.cross(offset, edge1[None]), along) * turn
    return usable, distance, np.minimum(np.minimum(u, v), 1. - u - v), facing


if not native.available():
    print('no library here')
    raise SystemExit(1)
for name, mesh in bodies():
    occluder = Occluder(mesh)
    start, along, size = rays(mesh)
    least = occluder.bias
    began = time.perf_counter()
    clear, (face, reach) = occluder._rays_clear(start, along, least, None), occluder.nearest(start, along, least)
    spent = time.perf_counter() - began
    with mock.patch.object(native, 'ENABLED', False):
        other = occluder._rays_clear(start, along, least, None), *occluder.nearest(start, along, least)
    usable, distance, inside, facing = each(mesh, start, along, least, size)
    # Where the limits decide (an edge, the start on a triangle, a ray in the plane), rounding may choose.
    tight = 1e-7
    doubt = (usable & (np.abs(inside) < tight) & (distance > least * .5)) | (usable & (np.abs(distance - least) < 1e-6 * size + 1e-3 * least) & (inside > -tight)) | (
        (np.abs(facing) < 1e-10 * size ** 2) & (np.abs(facing) > 0))
    sure = ~doubt.any(axis=1)
    hit = usable & (distance > least) & (inside >= -1e-9)
    first = np.where(hit, distance, np.inf).min(axis=1)
    bad_clear = int((clear != ~hit.any(axis=1))[sure].sum())
    met = np.isfinite(reach)
    # Of the triangles at one place the one that faces the ray is chosen: the distance may lie 1e-6 of the size farther.
    near = np.isfinite(first) & met
    bad_reach = int((met != np.isfinite(first))[sure].sum() + (near & sure & ((reach < first - 1e-9 * size) | (reach > first + 1.001e-6 * size))).sum())
    chosen = np.arange(len(face))[near & sure]
    bad_face = int((np.abs(distance[chosen, face[chosen]] - reach[chosen]) > 1e-9 * size + 1e-9 * np.abs(reach[chosen])).sum())
    facing_one = np.where(hit & (distance <= first[:, None] + 1e-6 * size) & (facing > 0), 1, 0).any(axis=1)
    bad_side = int((facing_one[chosen] & ~(facing[chosen, face[chosen]] > 0)).sum())
    same = np.array_equal(clear, other[0]) and np.array_equal(np.isfinite(reach), np.isfinite(other[2])) and (
        np.abs(np.where(met, reach, 0) - np.where(met, other[2], 0)).max() <= 1e-9 * size)
    said = np.array_equal(clear, ~met)
    tell(not (bad_clear or bad_reach or bad_face or bad_side) and same and said,
         f'{name}: {len(start)} rays, {int(sure.sum())} without doubt, {int((~clear).sum())} meet something; wrong: clear {bad_clear}, distance {bad_reach}, triangle {bad_face}, side {bad_side}; '
         f'NumPy {"the same" if same else "DIFFERS"}, bit for bit in {np.mean((reach == other[2]) & (face == other[1])):.1%}; {spent * 1e3:.1f} ms')
print(f'{wrong} WRONG')
