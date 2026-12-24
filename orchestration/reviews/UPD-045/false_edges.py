"""Does the rule for shallow edges find edges on smooth skin that is drawn with coarse, irregular triangles?

    false_edges.py CHECKOUT

Ellipsoids, a cylinder with round ends and a torus-like fuselage, with their points in rows, scattered, or at random. None of them has an edge
in the ranges of turns that are used here. Printed: sides that turn by 10 to 30 degrees, how many of them were taken for edges, and what that
does to the average level against the same mesh without shallow edges, and against a fine mesh.
"""
import sys
from pathlib import Path

TREE = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(TREE), str(TREE / 'tools/GHOST')]
import numpy as np
from scipy.spatial import ConvexHull

from ghost_backend.assembly import mesh_estimate
from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape

GHZ, rng = [3., 10.], np.random.default_rng(4)
turn = np.radians(np.arange(0., 360., 3.) + .4)
LOOKS = np.stack([np.cos(turn) * .94, np.sin(turn) * .94, np.full(len(turn), .341)], 1)
LOOKS /= np.linalg.norm(LOOKS, axis=1)[:, None]


def even(count):
    """Points spread evenly over the unit sphere."""
    z, phi = 1 - (2 * np.arange(count) + 1) / count, np.pi * (1 + 5 ** .5) * np.arange(count)
    return np.stack([np.sqrt(1 - z * z) * np.cos(phi), np.sqrt(1 - z * z) * np.sin(phi), z], 1)


def points(kind, count):
    p = even(count)
    if kind == 'scattered':
        p = p + rng.normal(size=p.shape) * 1.2 / np.sqrt(count)
    elif kind == 'random':
        p = rng.normal(size=p.shape)
    elif kind == 'rows':
        rows = max(4, int(np.sqrt(count / 2)))
        t, f = np.meshgrid(np.pi * (np.arange(rows) + .5) / rows, np.pi * np.arange(2 * rows) / rows, indexing='ij')
        p = np.stack([np.sin(t) * np.cos(f), np.sin(t) * np.sin(f), np.cos(t)], -1).reshape(-1, 3)
    return p / np.linalg.norm(p, axis=1)[:, None]


def body(name, p):
    if name == 'ball':
        return p * .15
    if name == 'ellipsoid':
        return p * [.3, .12, .08]
    return p * .1 + np.sign(p[:, :1]) * [.15, 0, 0]                 # capsule: a cylinder with round ends


def level(field):
    return 10 * np.log10(np.mean(np.abs(field[..., :2]) ** 2, axis=(0, 2)))


def edges(shape, crease):
    mesh_estimate.CREASE_DEG = crease
    return MeshShape(shape)


worst = 0.
for name in ('ball', 'ellipsoid', 'capsule'):
    fine = body(name, even(20000))
    truth = level(MeshBody(MeshShape(fine[ConvexHull(fine).simplices]), bounces=1).fields(LOOKS, GHZ))
    for kind in ('even', 'rows', 'scattered', 'random'):
        for count in (150, 500):
            p = body(name, points(kind, count))
            mesh = p[ConvexHull(p).simplices]
            with_, without = edges(mesh, 10.), edges(mesh, 30.)
            a, b = (level(MeshBody(shape, bounces=1).fields(LOOKS, GHZ)) for shape in (with_, without))
            more = len(with_.edges) - len(without.edges)
            # All sides that turn by 10 to 30 degrees:
            normal = np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]); normal /= np.linalg.norm(normal, axis=1)[:, None]
            hull = ConvexHull(p)
            outward = hull.equations[:, :3]
            t = np.degrees(np.arccos(np.clip(np.einsum('ij,ikj->ik', outward, outward[hull.neighbors]), -1, 1)))
            shallow = int(np.count_nonzero((t > 10) & (t < 30)) / 2)
            worst = max(worst, np.abs(a - b).max())
            print(f'{name:9s} {kind:9s} {len(mesh):4d} triangles: {shallow:4d} sides turn by 10 to 30 degrees, {more:3d} taken for edges; level {a[0] - b[0]:+.2f}/{a[1] - b[1]:+.2f} dB with them '
                  f'at 3/10 GHz, {a[0] - truth[0]:+.1f}/{a[1] - truth[1]:+.1f} dB against 40,000 triangles, {b[0] - truth[0]:+.1f}/{b[1] - truth[1]:+.1f} without them', flush=True)
print(f'largest change by edges that are none: {worst:.2f} dB')

# The second bounce: a ball beside a wall, where curvature decides how far the rays spread.
wall = np.array([[[-.3, .25, -.3], [.3, .25, -.3], [.3, .25, .3]], [[-.3, .25, -.3], [.3, .25, .3], [-.3, .25, .3]]])
side = np.radians(np.arange(200., 341., 4.))
looks = np.stack([np.cos(side) * .98, np.sin(side) * .98, np.full(len(side), .199)], 1)
looks /= np.linalg.norm(looks, axis=1)[:, None]
for kind, count in (('even', 150), ('even', 2000), ('scattered', 150), ('scattered', 500), ('scattered', 2000), ('random', 500)):
    p = body('ball', points(kind, count))
    mesh, found = np.concatenate([p[ConvexHull(p).simplices], wall]), {}
    for crease in (10., 30.):
        shape = edges(mesh, crease)
        two, one = (MeshBody(shape, bounces=n).fields(looks, GHZ) for n in (2, 1))
        found[crease] = level(two - one)
    print(f'ball beside a wall, {kind:9s} {len(mesh):4d} triangles: second bounce {found[10.][0]:.1f}/{found[10.][1]:.1f} dB at 3/10 GHz, without shallow edges {found[30.][0]:.1f}/{found[30.][1]:.1f}', flush=True)
