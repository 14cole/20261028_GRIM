"""stacked_prisms.py CHECKOUT SEED COUNT [show] [GHZ=2]: random stacks of 2 to 4 flat-sided solids whose outside turns by any angle right at the joints, against the same shape as one solid.
2 m high, 0.06 to 0.5 m wide; the solids touch, have a gap up to 3.9 of the 4 levels of play (a level is 0.00025 of the body), or stand up to 0.9 levels sideways; a third of the stacks has two coatings; turned and moved at random.
Compared for each joint: the length of the edges that count there, along the joint. Prints how many joints are off by more than a tenth of that edge, by the turn of the outside.
Left out is what the rule for one solid decides by the skin beside a joint: turns of 10 to 30 degrees where the outside turns by more than 1 degree at another joint as well, and seams of two coatings that turn inward by 9 to 31 degrees."""
import os, sys, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ghz = float(([a[4:] for a in sys.argv if a.startswith('GHZ=')] or [2])[0]); sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import joints
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
L = 2.
def turn(rng):
    w, x, y, z = (q := rng.normal(size=4)) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def section(a0, b0, z0, a1, b1, z1, H, ends=(True, True)):
    """Triangles of the prism with the corners (a0, z0), (b0, z0), (b1, z1), (a1, z1): two caps, the left and the right side, and the wanted end faces."""
    p, q = (np.array([[a0, y, z0], [b0, y, z0], [b1, y, z1], [a1, y, z1]]) for y in (0., H)); got = [[p[0], p[1], p[2]], [p[0], p[2], p[3]], [q[0], q[2], q[1]], [q[0], q[3], q[2]]]
    for i, j, there in ((3, 0, True), (1, 2, True), (0, 1, ends[0]), (2, 3, ends[1])):
        if there: got += [[p[i], q[i], q[j]], [p[i], q[j], p[j]]]
    return np.array(got)
def edges(t, skin, turned, away, zs, level):
    """Length that counts along y at each joint, on the left and the right side."""
    e = MeshBody(MeshShape(t @ turned.T + away, skin=skin), bounces=1).edges_at(np.array([ghz])); w = (e.share @ e.rungs)[:, 0] * e.length; at, along = (e.middle - away) @ turned, e.along @ turned
    y = np.abs(along[:, 1]) > .98
    return np.array([[w[y & (np.abs(at[:, 2] - z) < 8 * level) & ((at[:, 0] < m) if left else (at[:, 0] >= m))].sum() for left in (True, False)] for z, m in zs])
rows = []
for number in range(count):
    rng = np.random.default_rng([seed, number]); n = int(rng.integers(2, 5)); H = rng.uniform(.15, .4); z = np.sort(np.r_[0., rng.uniform(.25, L - .25, n - 1), L])
    while np.diff(z).min() < .2: z = np.sort(np.r_[0., rng.uniform(.2, L - .2, n - 1), L])
    a, b = -rng.uniform(.05, .25, n + 1), rng.uniform(.05, .25, n + 1); kind = rng.choice(['touch', 'gap', 'step']); coat = rng.integers(0, 2, n) if rng.random() < .33 else np.zeros(n, int); T, away = turn(rng), rng.uniform(-1, 1, 3)
    for k in range(1, n):                        # a steep turn at some joints: a short flare below or above
        if rng.random() < .5: a[k], b[k] = -rng.uniform(.03, .06), rng.uniform(.03, .06)
    one, two, s1, s2, low = [], [], [], [], 0.
    corner = np.array([[x, y, h] for left, right, h in zip(a, b, z) for x in (left, right) for y in (0., H)]) @ T.T; level = joints._LEVEL * np.ptp(corner, axis=0).max()
    for k in range(n):
        one.append(section(a[k], b[k], z[k], a[k + 1], b[k + 1], z[k + 1], H, (k == 0, k == n - 1))); s1 += [coat[k]] * len(one[-1])
        g = level * rng.uniform(.05, 3.9) * (kind == 'gap') * (k > 0); step = level * rng.uniform(-.9, .9) * (kind == 'step')
        two.append(section(a[k] + step, b[k] + step, z[k] + g, a[k + 1] + step, b[k + 1] + step, z[k + 1], H)); s2 += [coat[k]] * len(two[-1])
    zs = [(z[k], .5 * (a[k] + b[k])) for k in range(1, n)]; A, B = edges(np.concatenate(one), np.array(s1), T, away, zs, level), edges(np.concatenate(two), np.array(s2), T, away, zs, level)
    for k in range(1, n):
        for side, x in enumerate((a, b)):
            lean = [np.degrees(np.arctan2((x[i + 1] - x[i]) * (1 if side else -1), z[i + 1] - z[i])) for i in range(n)]; turns = np.r_[0., -np.diff(lean), 0.]; t, other = turns[k], coat[k - 1] != coat[k]
            bent = np.abs(turns) > 1; beside = [next((True for i in row if bent[i]), False) for row in (range(k - 1, 0, -1), range(k + 1, n))]
            if 9 < abs(t) < 31 and (any(beside) or other and t < 0): continue
            rows.append((t, other, ('touch', 'gap', 'step').index(kind), A[k - 1, side] / H, B[k - 1, side] / H, number, k))
r = np.array(rows, float); off = np.abs(r[:, 3] - r[:, 4]) > .1
print(f'{tree.rstrip("/").split("/")[-1]}, seed {seed}, {ghz:g} GHz: {count} stacks, {len(r)} sides of joints, {off.sum()} off by more than a tenth')
for lo, hi in ((-90, -10), (-10, 10), (10, 30), (30, 60), (60, 90)):
    q = (r[:, 0] >= lo) & (r[:, 0] < hi)
    print(f'  outside turns by {lo:3d} to {hi:3d} degrees: ' + '; '.join(f'{("touching", "with a gap", "a step sideways")[i]} {(off & q & (r[:, 2] == i)).sum()} of {(q & (r[:, 2] == i)).sum()}' for i in range(3)))
if 'show' in sys.argv:
    for x in r[off][:30]: print(f'   stack {int(x[5])}, joint {int(x[6])}: turn {x[0]:.1f}, {"other coating" if x[1] else "same skin"}, {("touching", "gap", "step")[int(x[2])]}: one solid {x[3]:.2f}, assembled {x[4]:.2f}')
