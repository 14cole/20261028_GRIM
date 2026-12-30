"""uneven_rings.py CHECKOUT SEED SECONDS: hollow round tails (a dish in the end of a cylinder) with rings at random places, bounces before and with UPD-256, against the same body drawn finely with even rings.
"before" takes the directions that main took (corner_normals), "now" those of UPD-256, both from the one CHECKOUT. Looks within 60 degrees of the hollow side, within 30 dB of the peak."""
import sys
import time

sys.dont_write_bytecode = True
import numpy as np

tree, seed, seconds = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import mesh_estimate as m                # noqa: E402

C0 = 299792458.


def turned(line, n):
    a = 2 * np.pi * np.arange(n) / n
    at = np.stack([line[:, None, 0] * np.cos(a), line[:, None, 0] * np.sin(a), np.repeat(line[:, 1:], n, 1)], -1)
    p, q = at[:-1], at[1:]
    pn, qn = np.roll(p, -1, 1), np.roll(q, -1, 1)
    t = np.concatenate([np.stack([p, pn, qn], 2).reshape(-1, 3, 3), np.stack([p, qn, q], 2).reshape(-1, 3, 3)])
    t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-14]
    return t if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else t[:, ::-1]


def tail(radius, depth, at, length, sides):
    """The dish is an arc from the middle (deepest) to the rim; ``at`` are the rings' places on it, 0 to 1."""
    r = (radius ** 2 + depth ** 2) / (2 * depth)
    most = np.arcsin(radius / r) if depth <= radius else np.pi - np.arcsin(radius / r)
    a = most * at
    dish = np.column_stack([r * np.sin(a), length - depth + r * (1 - np.cos(a))])
    return turned(np.vstack([[[0., 0.], [radius, 0.]], [[radius, z] for z in np.linspace(0, length, 6)[1:-1]], dish[::-1]]), sides)


def level(t, looks, ghz, old=False):
    shape = m.MeshShape(t)
    changed = np.abs(shape.bounce_normals - shape.corner_normals).max() > 1e-9
    if old:
        shape.bounce_normals = shape.corner_normals
    f = m.MeshBody(shape, bounces=None).fields(looks, [ghz], workers=1)[:, 0, :2]
    return 10 * np.log10(4 * np.pi * abs(f) ** 2 + 1e-30), changed


rng, begun, all_, touched = np.random.default_rng(seed), time.time(), [], []
angle = np.radians(np.arange(2., 60.1, 3.))
while time.time() - begun < seconds:
    ghz = rng.choice([3., 5., 8.])
    wave = C0 / ghz / 1e9
    radius = rng.uniform(1., 2.5) * wave
    depth, rings, sides = rng.uniform(.3, .95) * radius, int(rng.integers(6, 14)), int(rng.choice([24, 36, 48]))
    at = np.concatenate([[0.], np.sort(rng.uniform(.03, .97, rings)), [1.]])
    turn = rng.uniform(0, 2 * np.pi)
    looks = np.column_stack([np.sin(angle) * np.cos(turn), np.sin(angle) * np.sin(turn), np.cos(angle)])
    fine = level(tail(radius, depth, np.linspace(0, 1, 25), 1.5 * wave, 72), looks, ghz)[0]
    coarse = tail(radius, depth, at, 1.5 * wave, sides)
    (before, changed), (now, _) = level(coarse, looks, ghz, True), level(coarse, looks, ghz)
    near = fine > fine.max() - 30
    row = [x for y in (before, now) for x in (np.median(abs(y - fine)[near]), (abs(y - fine)[near] <= 3).mean())]
    all_.append(row); touched.append(changed)
    print(f'{ghz:g} GHz, {radius / wave:.1f} wavelengths of radius, {depth / radius:.2f} deep, {rings} rings, {sides} sides, {"other" if changed else "same "} directions: before {row[0]:.1f} dB in the middle, {row[1]:.0%} within 3 dB; now {row[2]:.1f} dB, {row[3]:.0%}', flush=True)
all_, touched = np.array(all_), np.array(touched)
for name, some in (('all', np.ones(len(all_), bool)), ('with other directions now', touched)):
    if some.any():
        a = all_[some]
        print(f'{name}: {some.sum()} bodies, before {a[:, 0].mean():.2f} dB in the middle on average, {a[:, 1].mean():.0%} within 3 dB; now {a[:, 2].mean():.2f} dB, {a[:, 3].mean():.0%}; nearer {(a[:, 2] < a[:, 0] - .1).sum()}, farther {(a[:, 2] > a[:, 0] + .1).sum()}')
