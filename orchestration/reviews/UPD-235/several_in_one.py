"""several_in_one.py CHECKOUT SEED SECONDS: random bodies of two or three touching solids with a step, a thin lip or a ring where they meet, some under a third solid
that shades the joint. One frequency solved alone against the same frequency in a run with lower ones: no level may change. Bare metal, without bounces
(those follow the highest frequency of a run). Half of the steps lie within 0.06 mm of a height at which the rule for joints changes its mind."""
import sys
import time
import warnings

warnings.simplefilter('ignore')
sys.dont_write_bytecode = True
TREE, SEED, SECONDS = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
sys.path[:0] = [TREE, TREE + '/tools/GHOST']
import numpy as np

from GRIM_Backend.po.calculation import small_roundings
from GRIM_Backend.po.calculation.mesh_estimate import C0, MeshBody, MeshShape


def box(low, high, flip=False):
    p = np.array([[x, y, z] for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])])
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    split = ((1, 2, 3), (1, 3, 0)) if flip else ((0, 1, 2), (0, 2, 3))
    return np.array([p[[quad[k] for k in three]] for quad in quads for three in split])


def turned(line, sides, start=0.):
    """A closed round solid about x with this outline (x, r), both ends on the axis."""
    turn = 2 * np.pi * np.arange(sides) / sides + start
    p = np.array([[[x, r * np.cos(t), r * np.sin(t)] for t in turn] for x, r in line])
    a, b, c, d = p[:-1], np.roll(p, -1, 1)[:-1], p[1:], np.roll(p, -1, 1)[1:]
    t = np.concatenate([np.stack([a, b, d], 2).reshape(-1, 3, 3), np.stack([a, d, c], 2).reshape(-1, 3, 3)])
    return t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-14]


def body(rng, ghz):
    rungs = np.ravel(small_roundings.rungs_of(np.array([C0 / (ghz * 1e9)]))[0])
    near = .1 * rng.choice(rungs) + rng.choice([-60, -10, -1, 0, 1, 10, 60]) * 1e-6
    step = near if rng.random() < .5 else 10 ** rng.uniform(-3.3, -1.6)
    kind = rng.choice(['boxes', 'lip', 'round'])
    if kind == 'round':
        radius, length, sides = rng.uniform(.05, .15), rng.uniform(.3, .6), int(rng.integers(16, 40))
        solids = [turned([(0, 0), (0, radius), (length, radius), (length, 0)], sides),
                  turned([(length, 0), (length, radius + step), (length + rng.uniform(.02, .3), radius + step), (length + .3, 0)][:3] + [(length + .3, 0)], sides, rng.choice([0, np.pi / sides]))]
        high = radius + step
    else:
        long, more, wide, tall = rng.uniform(.1, .4), rng.uniform(.1, .4), rng.uniform(.06, .2), rng.uniform(.03, .1)
        low = tall - rng.uniform(.0003, .002) if kind == 'lip' else 0.
        solids = [box((-long, 0, low), (0, wide, tall), rng.random() < .5), box((0, 0, 0), (more, wide, tall + step), rng.random() < .5)]
        high = tall + step
    shaded = rng.random() < .5
    if shaded:
        size, above = rng.uniform(.03, .15, 3), high + rng.uniform(.02, .1)
        corner = np.array([solids[1][:, :, 0].min() - rng.uniform(0, size[0]), rng.uniform(-.05, .05), above])
        solids.append(box(corner, corner + size))
    return np.concatenate(solids), kind + ', shaded' * shaded, step


rng, start, told = np.random.default_rng(SEED), time.time(), {}
worst = (0., '')
while time.time() - start < SECONDS:
    ghz = float(np.round(rng.uniform(1.5, 10), 1))
    lower = sorted(set(np.round(rng.uniform(1., ghz - .1, int(rng.integers(1, 4))), 2)))
    triangles, kind, step = body(rng, ghz)
    azimuth, elevation = np.radians(rng.uniform(0, 360, 60)), np.radians(rng.uniform(5, 65, 60))
    looks = np.stack([np.cos(elevation) * np.cos(azimuth), np.cos(elevation) * np.sin(azimuth), np.sin(elevation)], 1)
    solver = MeshBody(MeshShape(triangles), bounces=1)
    alone = solver.fields(looks, [ghz], workers=1)[:, 0, :2]
    beside = solver.fields(looks, [*lower, ghz], workers=1)[:, -1, :2]
    moved = abs(20 * np.log10(np.maximum(abs(beside), 1e-300) / np.maximum(abs(alone), 1e-300)))
    row = told.setdefault(kind, [0, 0, 0, 0, 0.])
    row[0] += 1
    row[1] += moved.max() > 1e-6
    row[2] += moved.size
    row[3] += np.count_nonzero(moved > 3)
    row[4] = max(row[4], moved.max())
    if moved.max() > worst[0]:
        worst = moved.max(), f'{kind}, {ghz} GHz beside {lower}, step {1e3 * step:.4f} mm'
name = TREE.rstrip('/').split('/')[-1]
for kind, (bodies, changed, samples, far, most) in sorted(told.items()):
    print(f'{name} seed {SEED} {kind:14s} {bodies:4d} bodies, {changed:3d} with a changed level; more than 3 dB: {far} of {samples}; at most {most:.3f} dB')
print(f'=== {name}: {sum(r[1] for r in told.values())} of {sum(r[0] for r in told.values())} bodies change, at most {worst[0]:.3f} dB ({worst[1]})')
