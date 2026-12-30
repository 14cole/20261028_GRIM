"""PO Solver, UPD-256: random rockets with beveled fins in ordinary meshes against the same rockets in fine ones, all bounces.

finned_levels.py CHECKOUT GHZ SEED FIRST LAST OUT.npz [curved]   solve these bodies (numbers FIRST to LAST-1) in an ordinary and in a fine mesh
finned_levels.py compare OLD.npz NEW.npz                         how far each version's ordinary mesh is from the fine mesh of the new version

The fins are flat plates with bevels of 1.5 to 9 degrees at front and rear, swept or not, set into the tube as solids of their own. curved: airfoil fins with a round front edge instead.
Ordinary meshes: the tube with 24 to 48 sides; the flat faces cut once from corner to corner, or into irregular triangles as a mesher does.
"""
import sys
import time

import numpy as np

sys.dont_write_bytecode = True
FLOOR = 40.                                                              # looks within so many dB of the body's peak count


def compare(old, new):
    old, new = np.load(old), np.load(new)
    level = lambda f: 10 * np.log10(4 * np.pi * abs(f) ** 2 + 1e-30)
    truth, before, now, before_fine = level(new['fine']), level(old['plain']), level(new['plain']), level(old['fine'])
    count = truth > truth.max(axis=(1, 2), keepdims=True) - FLOOR
    def tell(name, one, other, some):
        d = abs(one - other)[some]
        print(f'  {name:46s} {some.sum():5d} looks: middle {np.median(d):5.2f} dB, over 1 dB {100 * (d > 1).mean():4.1f}%, over 3 dB {100 * (d > 3).mean():4.1f}%, average level off by {np.mean((one - other)[some]):+5.2f} dB')
    print(f'{len(truth)} rockets, looks within {FLOOR:g} dB of the peak, VV and HH together, {float(new["ghz"]):g} GHz')
    tell('before, ordinary mesh against the fine one', before, truth, count)
    tell('now, ordinary mesh against the fine one', now, truth, count)
    tell('before against now, both in the fine mesh', before_fine, truth, count)
    for name in sorted(set(new['mesh'])):
        these = new['mesh'] == name
        for who, got in (('before', before), ('now', now)):
            tell(f'{who}, fins {name}', got[these], truth[these], count[these])
    share = lambda got: np.array([(abs(g - t)[c] > 3).mean() for g, t, c in zip(got, truth, count)])
    a, b = share(before), share(now)
    print(f'  rockets with fewer looks over 3 dB now: {(b < a - .02).sum()}, with more: {(b > a + .02).sum()}; the worst change: body {int(new["number"][np.argmax(b - a)])} from {100 * a[np.argmax(b - a)]:.0f} to {100 * b[np.argmax(b - a)]:.0f}% ({new["text"][np.argmax(b - a)]})')


if sys.argv[1] == 'compare':
    compare(*sys.argv[2:4])
    sys.exit()

tree, ghz, seed, first, last, out = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
sys.path[:0] = [tree, tree + '/tools/GHOST']
from scipy.spatial import Delaunay                                       # noqa: E402
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape  # noqa: E402


def outward(t):
    t = np.asarray(t, float)
    t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-13]
    return t if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else t[:, ::-1]


def rocket_body(line, n):
    """A profile (radius, z) from axis to axis, turned around z with n sides."""
    a = 2 * np.pi * np.arange(n) / n
    at = np.stack([line[:, None, 0] * np.cos(a), line[:, None, 0] * np.sin(a), np.repeat(line[:, 1:], n, 1)], -1)
    p, q = at[:-1], at[1:]
    pn, qn = np.roll(p, -1, 1), np.roll(q, -1, 1)
    return outward(np.concatenate([np.stack([p, q, qn], 2).reshape(-1, 3, 3), np.stack([p, qn, pn], 2).reshape(-1, 3, 3)]))


def meshed(faces, h, rng):
    """Flat convex faces that share their sides, in irregular triangles of about the size h."""
    out = []
    for face in faces:
        face = np.array(face, float)
        ring = []
        for p, q in zip(face, np.roll(face, -1, 0)):
            m = max(1, int(np.ceil(np.linalg.norm(q - p) / h - 1e-9)))
            ring += [p + (q - p) * i / m for i in range(m)]
        ring = np.array(ring)
        x = face[1] - face[0]
        x /= np.linalg.norm(x)
        normal = sum(np.cross(face[i] - face[0], face[i + 1] - face[0]) for i in range(1, len(face) - 1))
        normal /= np.linalg.norm(normal)
        y = np.cross(normal, x)
        flat = np.stack([(ring - face[0]) @ x, (ring - face[0]) @ y], 1)
        corner = np.stack([(face - face[0]) @ x, (face - face[0]) @ y], 1)
        low, high = flat.min(0), flat.max(0)
        u, v = np.meshgrid(np.arange(low[0], high[0], h), np.arange(low[1], high[1], h * .866))
        u = u + .5 * h * (np.arange(len(v))[:, None] % 2)
        points = np.stack([u.ravel(), v.ravel()], 1) + rng.uniform(-.2, .2, (u.size, 2)) * h
        side = np.roll(corner, -1, 0) - corner
        off = ((points[:, None, 1] - corner[None, :, 1]) * side[None, :, 0] - (points[:, None, 0] - corner[None, :, 0]) * side[None, :, 1]) / np.linalg.norm(side, axis=1)
        points = np.r_[flat, points[(off > .45 * h).all(1)]]
        cells = Delaunay(points).simplices
        a, b, c = points[cells].transpose(1, 0, 2)
        area = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]
        cells = np.where(area[:, None] > 0, cells, cells[:, ::-1])[abs(area) > 1e-6 * h * h]
        out.append(face[0] + points[cells][..., :1] * x + points[cells][..., 1:] * y)
    return np.concatenate(out)


def cut_once(faces):
    return np.array([(np.array(f[0], float), np.array(f[i], float), np.array(f[i + 1], float)) for f in faces for i in range(1, len(f) - 1)])


def section(design, curved, n):
    """Front to rear over the upper side, back below: (along the chord from the front edge, or from the rear edge, height)."""
    T, w0, w1 = design['thick'] / 2, design['front'], design['rear']
    if not curved:
        return [(0, 0, 0), (w0, 0, T), (0, -w1, T), (0, 0, None), (0, -w1, -T), (w0, 0, -T)]


def fin(design, deg, curved, mesh, h, rng):
    R, inside, span, chord, sweep, tip = (design[k] for k in ('R', 'inside', 'span', 'chord', 'sweep', 'tip'))
    r = np.array([R - inside, R + span])
    # The front edge falls back by `sweep` over the span; the rear edge stands at the rear of the tip chord. z counts up to the nose.
    at = lambda radius: ((radius - R) / span)
    front = lambda radius: design['z'] + chord - sweep * at(radius)
    rear = lambda radius: design['z'] + (chord - sweep - tip) * at(radius)
    T, w0, w1 = design['thick'] / 2, design['front'], design['rear']
    if curved:
        n = curved
        x = (1 - np.cos(np.pi * np.arange(n + 1) / n)) / 2
        y = 5 * design['thick'] / design['chord'] * (.2969 * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4)
        y[-1] = 0
        ring = [(a, b) for a, b in zip(x, y)] + [(a, -b) for a, b in zip(x[-2:0:-1], y[-2:0:-1])]
        place = lambda p, radius: (radius, p[1] * (front(radius) - rear(radius)), front(radius) - p[0] * (front(radius) - rear(radius)))
        many = 1 if mesh == 'cut once' else max(1, int(np.ceil((r[1] - r[0]) / h)))
        stations = np.linspace(r[0], r[1], many + 1)
        t, m = [], len(ring)
        for one, two in zip(stations, stations[1:]):
            for i in range(m):
                a, b, c, d = place(ring[i], one), place(ring[(i + 1) % m], one), place(ring[(i + 1) % m], two), place(ring[i], two)
                t += [(a, b, c), (a, c, d)]
        for radius in r:
            t += [(place(ring[0], radius), place(ring[i], radius), place(ring[i + 1], radius)) for i in range(1, m - 1)]
            if radius == r[0]:
                t[-(m - 2):] = [x[::-1] for x in t[-(m - 2):]]
        t = np.array(t)
    else:
        corners = lambda radius: [np.array(p) for p in ((radius, 0, front(radius)), (radius, T, front(radius) - w0), (radius, T, rear(radius) + w1), (radius, 0, rear(radius)), (radius, -T, rear(radius) + w1), (radius, -T, front(radius) - w0))]
        one, two = corners(r[0]), corners(r[1])
        faces = [[one[i], one[(i + 1) % 6], two[(i + 1) % 6], two[i]] for i in range(6)] + [one[::-1], two]
        t = cut_once(faces) if mesh == 'cut once' else meshed(faces, h, rng)
    # The same way around everywhere, seen from outside: the plate is convex.
    middle = t.reshape(-1, 3).mean(0)
    normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    wrong = np.einsum('ij,ij->i', normal, t.mean(1) - middle) < 0
    if not curved:
        t[wrong] = t[wrong][:, ::-1]
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return t @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.]])


def design(rng):
    R = rng.uniform(.04, .09)
    chord, span = rng.uniform(1.2, 3) * R, rng.uniform(.8, 2) * R
    d = dict(R=R, inside=.4 * R, span=span, chord=chord, sweep=rng.uniform(0, .6) * chord, z=rng.uniform(0, .5) * R, many=int(rng.choice([3, 4, 4])), roll=rng.uniform(0, 90))
    d['tip'] = rng.uniform(.3, .95) * (chord - d['sweep']) + 0
    room = min(d['tip'], chord)
    d['front'], d['rear'] = rng.uniform(.1, .42, 2) * room
    d['bevel'] = rng.uniform(1.5, 9)
    d['thick'] = 2 * d['front'] * np.tan(np.radians(d['bevel']))
    d['length'], d['nose'] = rng.uniform(6, 11) * R, rng.uniform(2, 5) * R
    return d


def built(d, mesh, fine, curved, rng):
    wave = .299792458 / ghz
    n = 144 if fine else int(d['sides'])
    step = 2 * np.pi * d['R'] / n * (2 if fine else 1.5)
    rho = (d['R'] ** 2 + d['nose'] ** 2) / (2 * d['R'])
    h = np.linspace(0, d['nose'], 40 if fine else 14)
    nose = [(max(0., np.sqrt(max(rho ** 2 - (d['nose'] - z) ** 2, 0)) - (rho - d['R'])) if i else 0., d['length'] + d['nose'] - z) for i, z in enumerate(h)]
    nose[-1] = (d['R'], d['length'])
    many = max(2, int(np.ceil(d['length'] / step)))
    tube = [(d['R'], d['length'] * (1 - (i + 1) / many)) for i in range(many)]
    parts = [rocket_body(np.array(nose + tube + [(0., 0.)]), n)]
    size = wave / 10 if fine else max(wave / 5, d['front'] / 1.01)
    section_points = (28 if fine else 12) if curved else 0
    for k in range(d['many']):
        parts.append(fin(d, d['roll'] + 360 * k / d['many'], section_points, 'irregular' if fine else mesh, size, rng))
    return np.concatenate(parts)


curved = 'curved' in sys.argv
rows = dict(fine=[], plain=[], mesh=[], text=[], number=[])
begun = time.time()
for number in range(first, last):
    rng = np.random.default_rng([seed, number])
    d = design(rng)
    d['sides'] = rng.choice([24, 32, 36, 48])
    if curved:
        d['thick'] = rng.uniform(.05, .13) * d['chord']
    mesh = str(rng.choice(['cut once', 'irregular']))
    angle, roll = np.radians(np.arange(3., 180., 4.) + rng.uniform(0, 3)), np.radians(rng.uniform(0, 360, 2))
    looks = np.concatenate([np.stack([np.sin(angle) * np.cos(w), np.sin(angle) * np.sin(w), np.cos(angle)], 1) for w in roll])
    count = []
    for key, fine in (('plain', False), ('fine', True)):
        t = built(d, mesh, fine, curved, np.random.default_rng([seed, number, 5]))
        rows[key].append(MeshBody(MeshShape(t)).fields(looks, [ghz], workers=1)[:, 0, :2])
        count.append(len(t))
    rows['mesh'].append(mesh)
    rows['number'].append(number)
    rows['text'].append(f'{d["many"]} fins, chord {1e3 * d["chord"]:.0f}, span {1e3 * d["span"]:.0f}, {1e3 * d["thick"]:.1f} mm thick, bevels {d["bevel"]:.1f} deg, {1e3 * d["front"]:.0f} and {1e3 * d["rear"]:.0f} mm wide, swept by {1e3 * d["sweep"]:.0f} mm; {d["sides"]} sides, {mesh}, {count[0]} and {count[1]} triangles')
    print(f'{number}: {rows["text"][-1]}, {time.time() - begun:.0f} s', flush=True)
np.savez(out, ghz=ghz, **{k: np.array(v) for k, v in rows.items()})
print('saved', out)
