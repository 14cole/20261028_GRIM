"""ledges_random.py CHECKOUT SEED COUNT [show] [GHZ=2]: random stacks of 2 or 3 flat-sided solids with a ledge at each joint, against the same shape as one solid. Bare metal.
2 m high; ledges of 0.6 to 40 mm (a level is 0.4 to 0.6 mm), on the lower or the upper solid; the sides lean by up to 50 degrees; turned and moved at random.
Compared for each side of each joint: the length of the edges along the joint that count there. Prints how many sides are off by more than a tenth of that edge, by how far the skin behind the ledge leans over it."""
import os, sys, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np, pathlib
source = pathlib.Path(__file__).with_name('stacked_prisms.py').read_text().split('\nrows = []')[0]; exec(source)
def ears(q):
    """Triangles of a simple polygon, its corners in order."""
    idx = list(range(len(q))); area = .5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]); s = np.sign(area); got = []
    cross = lambda a, b, c: s * ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    while len(idx) > 3:
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cross(q[i], q[j], q[l]) > 1e-15 and not any(min(cross(q[i], q[j], q[m]), cross(q[j], q[l], q[m]), cross(q[l], q[i], q[m])) >= -1e-15 for m in idx if m not in (i, j, l)): break
        else: raise ValueError('no ear')
        got.append((idx[k - 1], idx[k], idx[(k + 1) % len(idx)])); idx.pop(k)
    return got + [tuple(idx)]
def extruded(q, H):
    near, far = (np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], axis=1) for y in (0., H)); got = []
    for i in range(len(q)): j = (i + 1) % len(q); got += [(near[i], near[j], far[j]), (near[i], far[j], far[i])]
    for a, b, c in ears(q): got += [(near[c], near[b], near[a]), (far[a], far[b], far[c])]
    got = np.array(got); return got if np.einsum('ij,ij->', got[:, 0], np.cross(got[:, 1], got[:, 2])) > 0 else got[:, ::-1]
rows, lost = [], 0
for number in range(count):
    rng = np.random.default_rng([seed, number, 7]); n = int(rng.integers(2, 4)); H = rng.uniform(.15, .4); z = np.sort(np.r_[0., rng.uniform(.3, L - .3, n - 1), L])
    while np.diff(z).min() < .3: z = np.sort(np.r_[0., rng.uniform(.3, L - .3, n - 1), L])
    # each section: half widths below and above, for the left and the right side
    half = [np.zeros((n, 2)) for _ in range(2)]; ledge = np.zeros((2, n))
    for side in (0, 1):
        x = rng.uniform(.12, .25)
        for k in range(n):
            if k: ledge[side, k] = rng.choice([-1, 1]) * 10 ** rng.uniform(np.log10(.6e-3), np.log10(.04)); x = max(x + ledge[side, k], .05); ledge[side, k] = x - half[side][k - 1, 1]
            tall = z[k + 1] - z[k]; lean = np.radians(rng.uniform(-50, 50)); end = np.clip(x + np.tan(lean) * tall, .06, x + min(np.tan(np.radians(50)) * tall, .5)); half[side][k] = x, end; x = end
    T, away = turn(rng), rng.uniform(-1, 1, 3); left, right = half
    parts = [np.array([[-left[k, 0], z[k]], [right[k, 0], z[k]], [right[k, 1], z[k + 1]], [-left[k, 1], z[k + 1]]]) for k in range(n)]
    whole = [[-left[0, 0], z[0]]] + [p for k in range(n) for p in ([right[k, 0], z[k]], [right[k, 1], z[k + 1]])] + [p for k in range(n - 1, -1, -1) for p in ([-left[k, 1], z[k + 1]], [-left[k, 0], z[k]])][:-1]
    try: one = extruded(np.array(whole), H)
    except ValueError: lost += 1; continue
    two = np.concatenate([extruded(p, H) for p in parts]); level = joints._LEVEL * np.ptp((one.reshape(-1, 3) @ T.T), axis=0).max(); zs = [(z[k], 0.) for k in range(1, n)]
    A, B = (edges(t, np.zeros(len(t), int), T, away, zs, level) for t in (one, two))
    for k in range(1, n):
        for side in (0, 1):
            step = ledge[side, k]; behind = (k, -1.) if step < 0 else (k - 1, 1.); s = half[side][behind[0]]; over = np.degrees(np.arctan2(s[1] - s[0], z[behind[0] + 1] - z[behind[0]])) * (1 if step < 0 else -1)
            rows.append((over, abs(step) * 1e3, A[k - 1, side] / H, B[k - 1, side] / H, number, k, side, level * 1e3))
r = np.array(rows, float); off = np.abs(r[:, 2] - r[:, 3]) > .1
print(f'{tree.rstrip("/").split("/")[-1]}, seed {seed}, {ghz:g} GHz: {count - lost} stacks, {len(r)} ledges, {off.sum()} off by more than a tenth')
for lo, hi in ((-51, -15), (-15, 15), (15, 30), (30, 51)):
    q = (r[:, 0] >= lo) & (r[:, 0] < hi)
    print(f'  skin behind the ledge leans over it by {lo:3d} to {hi:3d} degrees: ' + '; '.join(f'{a:g} to {b:g} mm {(off & q & (r[:, 1] >= a) & (r[:, 1] < b)).sum()} of {(q & (r[:, 1] >= a) & (r[:, 1] < b)).sum()}' for a, b in ((0, 2), (2, 8), (8, 16), (16, 41))))
if 'show' in sys.argv:
    for x in r[off]: print(f'   stack {int(x[4])}, joint {int(x[5])} side {int(x[6])}: leans {x[0]:.1f}, ledge {x[1]:.2f} mm ({x[1] / x[7]:.2f} levels): one solid {x[2]:.2f}, assembled {x[3]:.2f}')
