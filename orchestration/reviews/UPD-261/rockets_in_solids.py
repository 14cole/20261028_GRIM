"""rockets_in_solids.py CHECKOUT SEED COUNT EXACT=FOLDER [show] [GHZ=1,3] [JOBS=3] [ONLY=NUMBER]: random round rockets drawn as several solids and as one, against GHOST's exact round-body solution of the one.

2 m long at most, 0.1 to 0.36 m across: a nose (cone of 8 to 70 degrees per side, pointed or cut off, or an ogive), one or two tubes, and a rear (flat, a flare or a boat tail), each a solid of its own.
At each joint the radii are equal or differ by up to 5 mm, and the solids touch, have a gap, go into each other or stand off sideways, by up to a thousandth of the length. Half of the bodies have parts with other sides (36 to 72, turned).
The one solid has the outside of all of them together, with the gaps closed. Bare metal, PO alone, elevation 0, every degree from the nose (0) to the rear, VV and HH.
FOLDER keeps the exact solutions for the next version. Printed, for levels within 40 dB of the highest: how many are within 3 dB of the exact solution, for the one solid and for the several, by sector;
how far the two are apart, by depth below the highest level; and with "show" the rockets whose levels are more often wrong assembled than as one solid (by at least 6 levels), with the rings that count differently, and the eight that are furthest apart within 20 dB of the highest level."""
import json, os, pathlib, subprocess, sys, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
opt = dict(a.split('=') for a in sys.argv[1:] if '=' in a); tree, seed, count = [a for a in sys.argv[1:] if '=' not in a and a != 'show'][:3]; seed, count = int(seed), int(count)
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import round_body as rb
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
bands = [float(x) for x in opt.get('GHZ', '1,3').split(',')]
AZ = np.arange(0., 180.1, 1.); a = np.radians(AZ); looks = np.stack([np.sin(a), np.zeros(len(a)), np.cos(a)], axis=1)
def turned(line, n, at=0., rows=9.):
    """A closed solid of revolution about z from rows of (radius, z), rear to nose; no wall longer than rows."""
    line = [np.array(line[0], float), *[p + (q - p) * k / m for p, q in zip(np.array(line[:-1], float), np.array(line[1:], float)) for m in [max(1, int(np.ceil(abs(q[1] - p[1]) / rows)))] for k in range(1, m + 1)]]
    b = 2 * np.pi * np.arange(n) / n + at; ring = [np.stack([r * np.cos(b), r * np.sin(b), np.full(n, z)], axis=1) for r, z in line]; got = []
    for one, two in zip(ring[:-1], ring[1:]):
        j = np.roll(np.arange(n), -1)
        for t in (np.stack([one, one[j], two[j]], axis=1), np.stack([one, two[j], two], axis=1)): got.append(t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-13])
    return np.concatenate(got)
def together(parts):
    """The outline of all parts together; a gap between two of them is closed with the smaller radius."""
    parts = [np.array(p, float) for p in parts]; Z = np.unique(np.round(np.concatenate([p[:, 1] for p in parts]), 12))
    def ends(z1, z2):
        h = z2 - z1; got = []
        for p in parts:
            if p[0, 1] <= z1 + 1e-12 and p[-1, 1] >= z2 - 1e-12:
                x, y = np.interp([z1 + .25 * h, z1 + .75 * h], p[:, 1], p[:, 0]); got.append((1.5 * x - .5 * y, 1.5 * y - .5 * x))
        return got
    more = []
    for z1, z2 in zip(Z[:-1], Z[1:]):
        g = ends(z1, z2)
        for i in range(len(g)):
            for k in range(i):
                d1, d2 = g[i][0] - g[k][0], g[i][1] - g[k][1]
                if d1 * d2 < -1e-18: more.append(z1 + (z2 - z1) * d1 / (d1 - d2))
    Z = np.unique(np.concatenate([Z, more])) if more else Z; walls = []
    for z1, z2 in zip(Z[:-1], Z[1:]):
        g = ends(z1, z2); walls.append([z1, z2, max(x for x, _ in g), max(y for _, y in g)] if g else [z1, z2, None, None])
    for i, w in enumerate(walls):
        if w[2] is None: w[2] = w[3] = min(walls[i - 1][3], walls[i + 1][2])
    line = [(0., Z[0])]
    for z1, z2, x, y in walls: line += [(x, z1), (y, z2)]
    line.append((0., Z[-1])); kept = [np.array(line[0])]
    for p in map(np.array, line[1:]):
        if np.linalg.norm(p - kept[-1]) < 1e-9: continue
        if len(kept) > 1:
            u, v = kept[-1] - kept[-2], p - kept[-1]
            if abs(u[0] * v[1] - u[1] * v[0]) < 1e-9 * np.linalg.norm(u) * np.linalg.norm(v) and u @ v > 0: kept.pop()
        kept.append(p)
    return np.array(kept)
def rocket(rng):
    """The parts' outlines from rear to nose, what holds at each joint, and in words what it is."""
    R = rng.uniform(.05, .18); parts, said = [], []; z = 0.
    near = lambda r: r if rng.random() < .5 else r + rng.uniform(-5e-3, 5e-3)
    rear = rng.choice(['flat', 'flare', 'boat tail'])
    if rear != 'flat':
        lean = rng.uniform(5, 60) if rear == 'flare' else rng.uniform(5, 40); front = near(R); end = front * (rng.uniform(1.1, 1.6) if rear == 'flare' else rng.uniform(.5, .9)); long = abs(end - front) / np.tan(np.radians(lean))
        parts.append([(0., 0.), (end, 0.), (front, long), (0., long)]); z = long; said.append(f'{rear} of {lean:.0f} degrees that begins {1e3 * (front - R):+.1f} mm from the tube')
    for k in range(int(rng.integers(1, 3))):
        r = R if k == 0 else near(R); long = rng.uniform(.3, .7); parts.append([(0., z), (r, z), (r, z + long), (0., z + long)]); z += long; said.append(f'tube {1e3 * r:.1f}')
        last = r
    r = near(last); kind = rng.choice(['cone', 'cut cone', 'ogive'])
    if kind == 'ogive':
        fine = rng.uniform(1.2, 4); long = 2 * r * fine; rho = (r * r + long * long) / (2 * r); s = np.linspace(0, long, 13); line = [(np.sqrt(rho * rho - x * x) + r - rho, z + x) for x in s]; line[-1] = (0., z + long); parts.append([(0., z), *line]); said.append(f'ogive {1e3 * r:.1f}, {fine:.1f} long')
    else:
        lean = rng.uniform(8, 70); tip = 0. if kind == 'cone' else r * rng.uniform(.05, .6); long = (r - tip) / np.tan(np.radians(lean)); parts.append([(0., z), (r, z), (tip, z + long), *([(0., z + long)] if tip else [])]); said.append(f'{kind} {1e3 * r:.1f} of {lean:.0f} degrees')
    return parts, said
def level(body):
    f = body.fields(looks, bands, workers=1)[:, :, :2]; return 20 * np.log10(np.abs(f) + 1e-12) + 10 * np.log10(4 * np.pi)
def rings(body, line):
    """How much of the ring at each corner of the outline counts; corners less than 6 mm apart belong together. Versions before UPD-235 can't tell: nan."""
    if not hasattr(body, 'edges_at'): return [(z, np.full(len(bands), np.nan)) for r, z in line if r > 0]
    e = body.edges_at(np.array(bands)); w = (e.share @ e.rungs) * e.length[:, None]; flat = np.abs(e.along[:, 2]) < .12; groups = []
    for r, z in line:
        if r > 0:
            if groups and z - groups[-1][-1][1] < 6e-3: groups[-1].append((r, z))
            else: groups.append([(r, z)])
    return [(np.mean([z for _, z in g]), w[flat & (e.middle[:, 2] > g[0][1] - 3e-3) & (e.middle[:, 2] < g[-1][1] + 3e-3)].sum(axis=0) / (2 * np.pi * max(r for r, _ in g))) for g in groups]
def judged(number):
    """What there is to tell about one rocket."""
    rng = np.random.default_rng([seed, number, 263]); parts, said = rocket(rng); length = parts[-1][-1][1]; same = rng.random() < .5; sides = int(rng.choice([36, 48, 72])); rows = 9. if rng.random() < .5 else rng.uniform(.04, .15)
    shift, aside, placed, solids = 0., np.zeros(2), [], []
    for k, p in enumerate(parts):
        if k:
            how = rng.choice(['touch', 'gap', 'into', 'aside']); by = rng.uniform(0, 1e-3) * length
            if how == 'gap': shift += by
            if how == 'into': shift -= by
            if how == 'aside': w = rng.uniform(0, 2 * np.pi); aside = aside + by * np.array([np.cos(w), np.sin(w)])
            said[k] = f'({how}{"" if how == "touch" else f" {1e3 * by:.2f} mm"}) ' + said[k]
        q = [(r, z + shift) for r, z in p]; placed.append(q); n, at = (sides, 0.) if same or k == 0 else (int(rng.choice([36, 48, 72])), rng.uniform(0, 6)); solids.append(turned(q, n, at, rows) + [*aside, 0.])
    line = together(placed); one = MeshBody(MeshShape(turned(line, sides, 0., rows)), bounces=1); many = MeshBody(MeshShape(np.concatenate(solids)), bounces=1); A, B = level(one), level(many)
    kept = pathlib.Path(opt['EXACT']) / f'exact_{seed}_{number}_{"_".join(f"{b:g}" for b in bands)}.npy'
    if kept.exists(): E = np.load(kept)
    else:
        f = np.asarray(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line[::-1], np.zeros(len(line) - 1, int), 1., 0., sides), looks, bands))[:, :, :2]
        E = 20 * np.log10(np.abs(f) + 1e-12) + 10 * np.log10(4 * np.pi); np.save(kept, E)
    deep = E.max(axis=0, keepdims=True) - E; a, b, apart = np.abs(A - E) <= 3, np.abs(B - E) <= 3, np.abs(A - B); say = []
    if (lost := int(((a & ~b) & (deep < 40)).sum() - ((b & ~a) & (deep < 40)).sum())) >= 6 or 'ONLY' in opt:
        for (z, u), (_, v) in zip(rings(one, line), rings(many, line)):
            if (np.abs(u - v) > .1).any() or 'ONLY' in opt: say.append(f'z = {z:.3f} m: {np.round(u, 2).tolist()} in one solid, {np.round(v, 2).tolist()} assembled')
    sectors = []
    for p in (0, 1):
        for lo, hi in SECTORS:
            q = (deep[:, :, p] < 40) & (AZ[:, None] >= lo) & (AZ[:, None] <= hi); sectors.append([int((a[:, :, p] & q).sum()), int((b[:, :, p] & q).sum()), int(q.sum())])
    depths = [[int((apart[q] > 3).sum()), int(q.sum()), float(apart[q].max(initial=0))] for lo in (0, 10, 20, 30) for q in [(deep >= lo) & (deep < lo + 10)]]
    q = np.where(deep < 20, apart, 0); at = np.unravel_index(q.argmax(), q.shape); near = [int((q > 3).sum()), int((q[deep < 20] > -1).sum()), float(q[at]), float(AZ[at[0]]), float(bands[at[1]]), ['VV', 'HH'][at[2]], float(deep[at]), float((A - E)[at]), float((B - E)[at])]
    return dict(near=near, number=number, sectors=sectors, depths=depths, lost=lost, what=f'{length:.2f} m, {sides if same else "other"} sides: ' + '; '.join(said), rings=say)
SECTORS = (0, 30), (30, 60), (60, 120), (120, 180)
if 'PART' in opt:
    i, n = map(int, opt['PART'].split('/')); print(json.dumps([judged(k) for k in range(count)[i::n]])); sys.exit()
if 'ONLY' in opt: found = [judged(int(opt['ONLY']))]
else:
    n = int(opt.get('JOBS', 3)); work = [subprocess.Popen([sys.executable, '-W', 'ignore', __file__, *sys.argv[1:], f'PART={i}/{n}'], stdout=subprocess.PIPE, text=True) for i in range(n)]; found = sum((json.loads(w.communicate()[0]) for w in work), [])
s = np.sum([x['sectors'] for x in found], axis=0); d = np.array([x['depths'] for x in found])
print(f'{tree.rstrip("/").split("/")[-1]}, seed {seed}, {len(found)} rockets, {", ".join(f"{b:g}" for b in bands)} GHz')
for p, name in enumerate(('VV', 'HH')): print(f'  {name}, within 3 dB of the exact solution, one solid/several: ' + '; '.join(f'{lo}-{hi}: {100 * x[0] / x[2]:.1f}/{100 * x[1] / x[2]:.1f}% of {x[2]}' for (lo, hi), x in zip(SECTORS, s[4 * p:4 * p + 4])))
print('  all: {:.1f}/{:.1f}% of {}'.format(100 * s[:, 0].sum() / s[:, 2].sum(), 100 * s[:, 1].sum() / s[:, 2].sum(), s[:, 2].sum()) + '; one and several apart, by depth: ' + '; '.join(f'{lo}-{lo + 10} dB {d[:, i, 0].sum():.0f} of {d[:, i, 1].sum():.0f} over 3 dB, most {d[:, i, 2].max():.1f}' for i, lo in enumerate((0, 10, 20, 30))))
worse = sorted((x for x in found if x['lost'] >= 6), key=lambda x: -x['lost']); print(f'  {len(worse)} rockets with at least 6 more wrong levels assembled than as one solid, {sum(x["lost"] <= -6 for x in found)} the other way round')
if 'show' in sys.argv or 'ONLY' in opt:
    for x in worse if 'ONLY' not in opt else found:
        print(f'  {x["number"]}: {x["lost"]} more wrong levels; {x["what"]}')
        for r in x['rings']: print('       ' + r)
if 'show' in sys.argv or 'ONLY' in opt:
    print('  the furthest apart within 20 dB of the highest level:')
    for x in sorted(found, key=lambda x: -x['near'][2])[:8]: n = x['near']; print(f'  {x["number"]}: {n[0]} of {n[1]} levels over 3 dB, most {n[2]:.1f} dB at {n[3]:g} degrees, {n[4]:g} GHz {n[5]}, {n[6]:.0f} dB below the peak (one solid {n[7]:+.1f} dB off the exact solution, several {n[8]:+.1f}); {x["what"]}')
