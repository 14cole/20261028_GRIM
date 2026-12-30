"""fine_skin_large_fins.py CHECKOUT SEED COUNT [SIDES=180] [ROWS=20] [show] [nofins] [coarsetube]

Is the round body of a rocket found when its skin is meshed finely and its fins are plates of 12 large triangles each?
Nose, tube and three to six fins, 1 to 4 m long, each a solid of its own that touches or goes into the skin, in any
direction and beside the mesh's origin. SIDES around the axis; ROWS: the longest row, in 1,000ths of the length.
nofins: the same without fins. coarsetube: the tube in 48 sides and one row, so that its triangles are the large ones.
Found: the outline has the length and the radius of the body, both within 0.1% of the length.
"""
import os, sys, time
for n in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'): os.environ.setdefault(n, '1')
tree = os.path.abspath(sys.argv[1]); sys.path[:0] = [tree, tree + '/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
from GRIM_Backend.po.calculation import round_body as rb
seed, count = int(sys.argv[2]), int(sys.argv[3])
opt = dict(a.split('=') for a in sys.argv[4:] if '=' in a); SIDES, ROWS = int(opt.get('SIDES', 180)), float(opt.get('ROWS', 20)) / 1e3


def turned(line, sides, step):
    fine = [line[0]]
    for p, q in zip(np.array(line, float), np.array(line[1:], float)):
        m = 1 if abs(p[1] - q[1]) < 1e-9 else max(1, int(np.ceil(np.linalg.norm(q - p) / step)))
        fine += [p + (q - p) * (i + 1) / m for i in range(m)]
    l = np.array(fine); turn = 2 * np.pi * np.arange(sides) / sides
    at = np.stack([l[:, None, 0] * np.cos(turn), l[:, None, 0] * np.sin(turn), np.repeat(l[:, 1:], sides, 1)], -1)
    a, b, c, d = at[:-1], np.roll(at, -1, 1)[:-1], at[1:], np.roll(at, -1, 1)[1:]
    t = np.concatenate([np.stack([a, c, d], 2).reshape(-1, 3, 3), np.stack([a, d, b], 2).reshape(-1, 3, 3)])
    t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-14]
    return t if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else t[:, ::-1]


def plate(root, tip, low, high, back, chord, thick):
    """A fin as a plate with swept edges: 8 corners, 12 triangles, spanning x from ``root`` to ``tip``."""
    c = np.array([[root, s * thick / 2, z] for s in (-1, 1) for z in (low, high)] + [[tip, s * thick / 2, z] for s in (-1, 1) for z in (low + back, low + back + chord)])
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    t = np.array([c[[q[0], q[i], q[i + 1]]] for q in quads for i in (1, 2)])
    o = t - c.mean(axis=0)
    return t if np.einsum('ij,ij->i', o[:, 0], np.cross(o[:, 1], o[:, 2])).sum() > 0 else t[:, ::-1]


lost, off, spent, sizes = [], [], 0., []
for number in range(count):
    rng = np.random.default_rng([seed, number])
    L = rng.uniform(1., 4.); R = L * rng.uniform(.02, .06); nose = R * rng.uniform(3., 7.); rho = (R * R + nose * nose) / (2 * R)
    arc = [(0. if i == 0 else np.sqrt(rho ** 2 - (nose - v) ** 2) - (rho - R), L - v) for i, v in enumerate(np.linspace(0, nose, 12))]
    around = (48, 10. * L) if 'coarsetube' in sys.argv else (SIDES, ROWS * L)
    body = [turned([*arc, (0., L - nose)], SIDES, ROWS * L), turned([(0., L - nose), (R, L - nose), (R, 0.), (0., 0.)], *around)]
    n, span, root, thick = int(rng.integers(3, 7)), R * rng.uniform(1., 3.5), L * rng.uniform(.06, .2), R * rng.uniform(.03, .1)
    tip = root * rng.uniform(.3, 1.); start = rng.choice([0., L * rng.uniform(0., .1)]); one = plate(R * rng.uniform(.9, .995), R + span, start, start + root, (root - tip) * rng.uniform(-.2, 1.), tip, thick)
    turn = 2 * np.pi * (np.arange(n) + rng.uniform()) / n
    fins = [one @ np.array([[np.cos(a), np.sin(a), 0.], [-np.sin(a), np.cos(a), 0.], [0., 0., 1.]]) for a in turn]
    q, _ = np.linalg.qr(rng.normal(size=(3, 3))); q = q if np.linalg.det(q) > 0 else -q
    if 'nofins' in sys.argv: fins = []
    t = np.concatenate([*body, *fins]) @ q + rng.uniform(-1., 1., 3) * L; sizes.append(len(t))
    shape = MeshShape(t); begin = time.process_time()
    try: found = rb.find_round_body(shape.triangles, shape.skin)
    except rb.PartsApart as error: found = None; print(f'  {number}: PartsApart')
    spent += time.process_time() - begin
    if found is None:
        lost.append(number)
        if 'show' in sys.argv: print(f'  {number}: not found: length {L:.2f} m, radius {R:.3f}, {n} fins, span {span:.3f}, root {root:.3f}, thickness {thick:.4f}, {len(t)} triangles', flush=True)
        continue
    long, wide = np.ptp(found.outline[:, 1]), found.outline[:, 0].max()
    if abs(long - L) > 1e-3 * L or abs(wide - R) > 1e-3 * L: off.append((number, round((long - L) * 1e3, 2), round((wide - R) * 1e3, 2)))
print(f'{os.path.basename(tree)}, seed {seed}, {SIDES} sides, {min(sizes)} to {max(sizes)} triangles: {len(lost)} of {count} not found {lost}; {len(off)} found but off (number, length mm, radius mm) {off}; {spent / count:.2f} CPU s each')
