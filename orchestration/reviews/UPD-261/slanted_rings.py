"""slanted_rings.py CHECKOUT SEED COUNT [show] [GHZ=2] [SLANT=50]: round bodies of 2 or 3 solids that are cut at a slant, such as a tube with a nose cone behind a raked cut, against the same shape as one solid. Bare metal.
2 m long, 0.12 to 0.4 m across, 24 to 72 sides; at a joint the outside goes on straight, or turns by about 35 to 70 degrees. The solids touch, have a gap of up to 3.9 levels, or stand up to 0.9 levels off sideways (a level is 0.00025 of the body).
Compared for each joint: the length of the edges that count there, as a share of the stretch of the ring in question: where the outside turns by more than 31 degrees, and where it goes on straight (less than 9).
Left out are turns of 9 to 31 degrees, where the one solid counts an edge only if the skin beside it is flat enough; the script says how much of the rings that is, and how much counts there."""
import pathlib, sys
source = pathlib.Path(__file__).with_name('stacked_prisms.py').read_text().split('\nrows = []')[0]; exec(source)
slant = float(([a[6:] for a in sys.argv if a.startswith('SLANT=')] or [50])[0])
def ring(radius, z, lean, way, sides, by=(0., 0., 0.)):
    """The corners of a ring whose plane leans toward the angle way."""
    a = 2 * np.pi * np.arange(sides) / sides; x, y = radius * np.cos(a), radius * np.sin(a)
    return np.stack([x, y, z + np.tan(lean) * (x * np.cos(way) + y * np.sin(way))], axis=1) + by
def solid(low, high, ends):
    """The wall between two rings, and the wanted flat ends."""
    m = len(low); j = np.roll(np.arange(m), -1); i = np.arange(m); got = [np.stack([low[i], low[j], high[j]], axis=1), np.stack([low[i], high[j], high[i]], axis=1)]
    if ends[0]: got.append(np.stack([low[j], low[i], np.broadcast_to(low.mean(axis=0), low.shape)], axis=1))
    if ends[1]: got.append(np.stack([high[i], high[j], np.broadcast_to(high.mean(axis=0), high.shape)], axis=1))
    return np.concatenate(got)
def turns(rings):
    """By how many degrees the outside turns at each side of each ring between two solids."""
    normal = lambda a, b, c: (n := np.cross(b - a, c - a)) / np.linalg.norm(n, axis=1)[:, None]; got = []
    for low, r, high in zip(rings[:-2], rings[1:-1], rings[2:]):
        j = np.roll(np.arange(len(r)), -1); got.append(np.degrees(np.arccos(np.clip((normal(low, r[j], r) * normal(r, r[j], high[j])).sum(axis=1), -1, 1))))
    return got
def counted(t, turned, away, rings, level):
    """For each ring the length that counts at each of its sides, and the sides' lengths."""
    e = MeshBody(MeshShape(t @ turned.T + away, skin=np.zeros(len(t), int)), bounces=1).edges_at(np.array([ghz])); w = (e.share @ e.rungs)[:, 0] * e.length; at, along = (e.middle - away) @ turned, e.along @ turned; got = []
    for r in rings:
        p, q = r, np.roll(r, -1, axis=0); long = np.linalg.norm(q - p, axis=1); d = (q - p) / long[:, None]; best, side = np.full(len(w), np.inf), np.zeros(len(w), int)
        for i, (a, u, l) in enumerate(zip(p, d, long)):
            s = (at - a) @ u; far = np.where((np.linalg.norm(at - a - s[:, None] * u, axis=1) < 8 * level) & (np.abs(along @ u) > .97), np.maximum(np.maximum(-s, s - l), 0), np.inf); nearer = far < best; best[nearer], side[nearer] = far[nearer], i
        near = best < 8 * level; got.append((np.bincount(side[near], w[near], len(p)), long))
    return got
rows = []
for number in range(count):
    rng = np.random.default_rng([seed, number, 78]); n = int(rng.integers(2, 4)); sides = int(rng.choice([24, 36, 48, 72])); kind = int(rng.integers(3)); T, away = turn(rng), rng.uniform(-1, 1, 3)
    radius, z = [rng.uniform(.06, .2)], [0.]; bends = []; lean = np.zeros(n + 1); lean[1:n] = np.radians(rng.uniform(-slant, slant, n - 1)); way = rng.uniform(0, 2 * np.pi, n + 1)
    for k in range(1, n + 1):                    # straight on, or a cone that closes or opens behind a cut
        last = k == n; bend = last and rng.random() < .7; z.append(z[-1] + rng.uniform(.5, .9)); radius.append(radius[-1])
        if bend: radius[-1] = radius[-2] * rng.uniform(.1, .5); z[-1] = z[-2] + (radius[-2] - radius[-1]) / np.tan(np.radians(rng.uniform(38, 68))) + radius[-2] * np.tan(abs(lean[k - 1])) * 1.05 + .01
        bends.append(bend)
    rings = [ring(radius[k], z[k], lean[k], way[k], sides) for k in range(n + 1)]; whole = np.concatenate(rings) @ T.T; level = joints._LEVEL * np.ptp(whole, axis=0).max(); one, two, off = [], [], np.zeros(3)
    for k in range(n):
        one.append(solid(rings[k], rings[k + 1], (k == 0, k == n - 1)))
        if k and kind:
            up = np.array([-np.tan(lean[k]) * np.cos(way[k]), -np.tan(lean[k]) * np.sin(way[k]), 1.]); up /= np.linalg.norm(up); beside = np.cross(up, rng.normal(size=3)); beside /= np.linalg.norm(beside)
            off = off + level * (rng.uniform(.05, 3.9) * up if kind == 1 else rng.uniform(0, .9) * beside)
        two.append(solid(rings[k] + off, rings[k + 1] + off, (True, True)))
    A, B = (counted(np.concatenate(t), T, away, rings[1:-1], level) for t in (one, two))
    for k, turned_by in enumerate(turns(rings), 1):
        (x, long), (y, _) = A[k - 1], B[k - 1]
        for part, q in enumerate((turned_by < 9, (turned_by >= 9) & (turned_by <= 31), turned_by > 31)):
            if q.any(): rows.append((part, np.degrees(lean[k]), kind, x[q].sum() / long[q].sum(), y[q].sum() / long[q].sum(), number, k, sides, long[q].sum() / long.sum()))
r = np.array(rows, float); off = (np.abs(r[:, 3] - r[:, 4]) > .1) & (r[:, 0] != 1); NAMES = 'touching', 'with a gap', 'a step sideways'; PARTS = 'straight on', 'turns by 9 to 31 degrees', 'turns by more than 31 degrees'
print(f'{tree.rstrip("/").split("/")[-1]}, seed {seed}, {ghz:g} GHz, slants up to {slant:g} degrees: {count} round bodies, {(r[:, 0] != 1).sum()} stretches of rings, {off.sum()} off by more than a tenth')
for part in (0, 2): print(f'  {PARTS[part]}: ' + '; '.join(f'{NAMES[i]} {(off & q).sum()} of {q.sum()}' for i in range(3) if (q := (r[:, 0] == part) & (r[:, 2] == i)).any()))
q = r[:, 0] == 1
if q.any(): print(f'  left out, {PARTS[1]}: {q.sum()} stretches, on average {100 * r[q, 8].mean():.0f}% of the ring; of them count {100 * np.average(r[q, 3], weights=r[q, 8]):.0f}% in one solid, {100 * np.average(r[q, 4], weights=r[q, 8]):.0f}% assembled')
if 'show' in sys.argv:
    for x in r[off]: print(f'   body {int(x[5])}, joint {int(x[6])}, {int(x[7])} sides, {PARTS[int(x[0])]} ({100 * x[8]:.0f}% of the ring), slant {x[1]:.0f}, {NAMES[int(x[2])]}: one solid {x[3]:.2f}, assembled {x[4]:.2f}')
