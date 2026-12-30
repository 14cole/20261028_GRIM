"""Point R2 of Codex's sixth PO Solver review, measured again: which search finds a solid that covers the face beside an edge?

joint_search.py CHECKOUT SEED COUNT [strip=FOLDER] [thin]   random blocks with one or two shelves of another solid against their side, turned and moved at random.
How much of the block's rim counts as an edge? None if the first shelf within the solver's play begins less than a tenth of a wavelength below it, all of it if that shelf begins farther down.
Four ways: as the checkout does it; a ray that goes along the face right outside of it; that ray and a second one as far off the face as the play reaches; with strip= Codex's ray and strip (its file first.py lies in FOLDER).
With "thin" (its seventh review): shelves of 0.02 to 1 times the height by which solids may be apart and still count as level (0.00025 of the body), half of them beginning 0.1 to 3 times that height below the rim.
"""
import sys
import warnings

import numpy as np

warnings.simplefilter('ignore')
tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
strip = [a[6:] for a in sys.argv if a.startswith('strip=')]
thin = 'thin' in sys.argv
sys.path[:0] = [tree, tree + '/tools/GHOST'] + strip
from GRIM_Backend.po.calculation import joints, mesh_estimate as m              # noqa: E402

CORNERS = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
FACES = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6], [1, 2, 6], [1, 6, 5], [0, 4, 7], [0, 7, 3]])


def box(a, b):
    a, b = np.array(a, float), np.array(b, float)
    return (a + CORNERS * (b - a))[FACES] * .001


def rays(self, points, into, normals, rise, part, farthest, outer=False):
    """The search with one ray along the face, or two."""
    many = (*points.shape[:2], 2)
    flat = lambda value: np.broadcast_to(value, (*many, *value.shape[3:])).reshape(-1, *value.shape[3:])
    points, into, normals = (flat(value) for value in (points[:, :, None], into[:, None], normals[:, None]))
    rise, part = flat(rise[:, None]), flat(part[:, None, None])
    on, gap = self._covered(points + self.level * into, into, normals, rise, part)
    foot = np.where(on, 0., np.inf)
    left = np.flatnonzero(~on)
    for off in (np.full(len(points), self.lift), self.play + rise)[:1 + outer]:
        face, far = self.occluder.nearest(points[left] + off[left, None] * normals[left], into[left], self.occluder.bias, self.cancel_check)
        hit = (face >= 0) & (far <= farthest) & self.shape.closed[face] & (self.shape.part[face] != part[left]) & (np.einsum('ij,ij->i', into[left], self.shape.normals[face]) < 0)
        foot[left[hit]] = np.minimum(foot[left[hit]], far[hit])
    found = left[np.isfinite(foot[left])]                                       # how far off the other skin is there
    on, way = self._covered(points[found] + (foot[found, None] + self.level) * into[found], into[found], normals[found], rise[found], part[found])
    gap[found] = np.where(on, way, 0.)
    return foot.reshape(many), gap.reshape(many)


ways = {'as it is': joints.Joints._feet, 'one ray': rays, 'two rays': lambda *a, **k: rays(*a, **k, outer=True)}
if strip:
    import first                                                                # noqa: E402
    ways['ray and strip'] = lambda *a, **k: first.search(*a, **k, ribbon=True)


def turn(rng):
    w, x, y, z = (q := rng.normal(size=4)) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


wrong, rows = {}, {}
for number in range(count):
    rng = np.random.default_rng([seed, number])
    ghz = rng.uniform(1.5, 9.)
    wave = 299.792458 / ghz
    wide, deep, long, height = wave * rng.uniform((1., .8, 1.2, .8), (2.5, 2., 3., 1.6))
    play = joints._PLAY * max(wide, deep + long, height)                         # a little less than the solver's
    which = number % 4
    kind = ('touching', 'gap within the play', 'gap beyond the play', 'gap within the play, a deeper shelf touches')[which]
    gap = (0., rng.uniform(.15, .7) * play, rng.uniform(3., 6.) * play, rng.uniform(.15, .7) * play)[which]
    down = wave * (rng.uniform(.01, .075) if rng.random() < .7 else rng.uniform(.14, .2))
    thick = wave * (rng.uniform(.004, .03) if rng.random() < .7 else rng.uniform(.1, .4))
    if thin:
        level = joints._LEVEL * max(wide, deep + long, height)
        thick = level * rng.uniform(.02, 1.)
        down = down if number // 4 % 2 else level * rng.uniform(.1, 3.)
    parts = [box([0, 0, 0], [deep, wide, height]), box([-long - gap, 0, height - down - thick], [-gap, wide, height - down])]
    if which == 3:
        lower = down + thick + wave * rng.uniform(.01, .02)
        parts.append(box([-long, 0, max(height - lower - wave * .1, 0.)], [0, wide, height - lower]))
    Q, shift = turn(rng), rng.uniform(-.2, .2, 3)
    shape = m.MeshShape(m.to_axis_frame(np.concatenate(parts) @ Q + shift))
    assert shape.open_part_count == 0 and shape.part_count == len(parts), (shape.open_part_count, shape.part_count)
    counts = down < .1 * wave
    expected = 0. if counts and which != 2 else 1.
    middle = m.to_axis_frame((np.array([[0, .5 * wide, height]]) * .001 @ Q + shift)[None])[0, 0]
    along = m.to_axis_frame((np.array([[0, 1., 0]]) @ Q)[None])[0, 0]
    for name, way in ways.items():
        joints.Joints._feet = way
        edges = m.MeshBody(shape, bounces=1).edges_at(np.array([ghz]))
        beside = edges.middle - middle
        on = np.linalg.norm(beside - (beside @ along)[:, None] * along, axis=1) < 1e-7
        share = (edges.length * (edges.share @ edges.rungs)[:, 0])[on].sum() / (wide * .001)
        rows[kind, name] = rows.get((kind, name), 0) + 1
        if abs(share - expected) > .05:
            wrong.setdefault((kind, name), []).append((number, round(share, 3), expected))
    joints.Joints._feet = ways['as it is']
name = tree.rstrip('/').rsplit('/', 1)[-1]
for kind in dict.fromkeys(k for k, _ in rows):
    print(f'{name}, seed {seed}, {kind} ({rows[kind, "as it is"]} bodies), rim counted wrongly: ' + ', '.join(f'{way} {len(wrong.get((kind, way), []))}' for way in ways), flush=True)
if 'show' in sys.argv:
    for key, cases in wrong.items():
        print(' ', key, cases[:12])
