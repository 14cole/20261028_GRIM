"""slanted_joints.py CHECKOUT SEED COUNT [show] [GHZ=2] [SLANT=60]: the stacks of stacked_prisms.py with joints cut at a slant of up to SLANT degrees, against the same shape as one solid. Bare metal.
The solids touch, have a gap of up to 3.9 levels across the joint, or stand up to 0.9 levels off along it (a level is 0.00025 of the body).
Compared for each joint: the length that counts along the corners on the left and the right side, as in stacked_prisms.py, and along the seam on the two flat faces, where nothing may count."""
import pathlib, sys
source = pathlib.Path(__file__).with_name('stacked_prisms.py').read_text().split('\nrows = []')[0]; exec(source)
slant = float(([a[6:] for a in sys.argv if a.startswith('SLANT=')] or [60])[0])
def piece(p, H, ends):
    """Triangles of the prism over the corners p (left low, right low, right high, left high), with the wanted end faces."""
    area = lambda i, j, k: (p[j][0] - p[i][0]) * (p[k][1] - p[i][1]) - (p[k][0] - p[i][0]) * (p[j][1] - p[i][1])
    cut = ((0, 1, 2), (0, 2, 3)) if min(area(0, 1, 2), area(0, 2, 3)) > 0 else ((1, 2, 3), (1, 3, 0)); assert all(area(*x) > 0 for x in cut)
    c, q = (np.array([[x, y, z] for x, z in p]) for y in (0., H)); got = [[c[i], c[j], c[k]] for i, j, k in cut] + [[q[i], q[k], q[j]] for i, j, k in cut]
    for i, j, there in ((3, 0, True), (1, 2, True), (0, 1, ends[0]), (2, 3, ends[1])):
        if there: got += [[c[i], q[i], q[j]], [c[i], q[j], c[j]]]
    return np.array(got)
def counted(t, turned, away, corners, level):
    """At each joint the length that counts along y at the left and the right corner, and along the seam between them."""
    e = MeshBody(MeshShape(t @ turned.T + away, skin=np.zeros(len(t), int)), bounces=1).edges_at(np.array([ghz])); w = (e.share @ e.rungs)[:, 0] * e.length; at, along = ((e.middle - away) @ turned)[:, [0, 2]], e.along @ turned
    across = np.abs(along[:, 1]) > .98; got = []
    for left, right in corners:
        line = right - left; far = np.abs((at - left) @ np.array([-line[1], line[0]])) / np.linalg.norm(line)
        got.append([w[across & (np.linalg.norm(at - c, axis=1) < 8 * level)].sum() for c in (left, right)] + [w[~across & (far < 8 * level) & (np.abs(along[:, [0, 2]] @ line) > .98 * np.linalg.norm(line))].sum() / np.linalg.norm(line)])
    return np.array(got)
rows = []
for number in range(count):
    rng = np.random.default_rng([seed, number, 77]); n = int(rng.integers(2, 5)); H = rng.uniform(.15, .4); kind = int(rng.integers(3)); T, away = turn(rng), rng.uniform(-1, 1, 3)
    while True:
        z = np.sort(np.r_[0., rng.uniform(.2, L - .2, n - 1), L]); a, b = -rng.uniform(.05, .25, n + 1), rng.uniform(.05, .25, n + 1); s = np.tan(np.radians(rng.uniform(-slant, slant, n + 1))); s[[0, -1]] = 0
        for k in range(1, n):
            if rng.random() < .5: a[k], b[k] = -rng.uniform(.03, .06), rng.uniform(.03, .06)
        left, right = np.stack([a, z + s * a], axis=1), np.stack([b, z + s * b], axis=1)
        if min(np.diff(left[:, 1]).min(), np.diff(right[:, 1]).min()) > .12: break
    whole = np.array([[x, y, h] for x, h in np.concatenate([left, right]) for y in (0., H)]) @ T.T; level = joints._LEVEL * np.ptp(whole, axis=0).max(); one, two, off = [], [], np.zeros(2)
    for k in range(n):
        p = np.array([left[k], right[k], right[k + 1], left[k + 1]]); one.append(piece(p, H, (k == 0, k == n - 1)))
        if k and kind: way = np.array([1., s[k]]) / np.hypot(1., s[k]); off = off + level * (rng.uniform(.05, 3.9) * np.array([-way[1], way[0]]) if kind == 1 else rng.uniform(-.9, .9) * way)
        two.append(piece(p + off, H, (True, True)))
    corners = [(left[k], right[k]) for k in range(1, n)]; A, B = (counted(np.concatenate(t), T, away, corners, level) for t in (one, two))
    for k in range(1, n):
        for side, x in enumerate((left, right)):
            lean = [np.degrees(np.arctan2((x[i + 1, 0] - x[i, 0]) * (1 if side else -1), x[i + 1, 1] - x[i, 1])) for i in range(n)]; turns = np.r_[0., -np.diff(lean), 0.]; t = turns[k]; bent = np.abs(turns) > 1
            if 9 < abs(t) < 31 and (bent[1:k].any() or bent[k + 1:n].any()): continue
            rows.append((t, np.degrees(np.arctan(s[k])) * (1 if side else -1), kind, A[k - 1, side] / H, B[k - 1, side] / H, number, k, side))
        rows.append((np.nan, np.degrees(np.arctan(s[k])), kind, A[k - 1, 2], B[k - 1, 2], number, k, 2))
r = np.array(rows, float); off = np.abs(r[:, 3] - r[:, 4]) > .1; NAMES = 'touching', 'with a gap', 'a step along the joint'
print(f'{tree.rstrip("/").split("/")[-1]}, seed {seed}, {ghz:g} GHz, slants up to {slant:g} degrees: {count} stacks, {len(r)} sides of joints, {off.sum()} off by more than a tenth')
for lo, hi in ((-100, -10), (-10, 10), (10, 30), (30, 60), (60, 120)):
    q = (r[:, 0] >= lo) & (r[:, 0] < hi); print(f'  outside turns by {lo:4d} to {hi:3d} degrees: ' + '; '.join(f'{NAMES[i]} {(off & q & (r[:, 2] == i)).sum()} of {(q & (r[:, 2] == i)).sum()}' for i in range(3)))
q = np.isnan(r[:, 0]); print('  seam on the flat faces: ' + '; '.join(f'{NAMES[i]} {(off & q & (r[:, 2] == i)).sum()} of {(q & (r[:, 2] == i)).sum()}' for i in range(3)))
if 'show' in sys.argv:
    for x in r[off]: print(f'   stack {int(x[5])}, joint {int(x[6])} {("left", "right", "seam")[int(x[7])]}: turn {x[0]:.1f}, slant {x[1]:.0f}, {NAMES[int(x[2])]}: one solid {x[3]:.2f}, assembled {x[4]:.2f}')
