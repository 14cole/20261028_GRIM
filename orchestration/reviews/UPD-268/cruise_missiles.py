"""cruise_missiles.py CHECKOUT SEED COUNT [SIDES=48] [WIDE=3,8] [PODS=0] [CHORD=.06,.16] [flat] [FINE=1] [SHAKEN=0] [curved] [aligned] [show] [FROM=0]

Does "Solve the round body with GHOST" find the body of a cruise missile? A round body with an ogive nose and a blunt tail, one straight or swept wing (each half WIDE
radii long, through the middle, high or low on the body, as one solid from tip to tip or as two halves), two to four tail fins at the usual angles, an inlet box
under half of them, and up to PODS round pods below the wings or beside the body. Turned and moved at random; aligned: its axis is that of the mesh, through the origin, as most are drawn. CHORD: the wing at the body in parts of the body's length. flat: the wing is a plate with square edges. FINE=20: each side of the triangles of wings, fins and inlet is cut into 20 pieces. curved: a body without any tube, thickest in the middle. SHAKEN=0.3: the corners of the body are moved along its skin by up to 0.3 of a cell, for irregular triangles. "off": it found something else than the body, such as a pod.
"""
import os, sys, time
keep = sys.argv; sys.argv = [keep[0], keep[1], keep[2], keep[3]]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'UPD-216', 'fine_skin_large_fins.py'), encoding='utf-8').read().split('lost, off, spent')[0]); sys.argv = keep; opt = dict(a.split('=') for a in keep[4:] if '=' in a)
sides = int(opt.get('SIDES', 48)); low, high = (float(v) for v in opt.get('WIDE', '3,8').split(',')); pods = int(opt.get('PODS', 0)); chords = [float(v) for v in opt.get('CHORD', '.06,.16').split(',')]; told = {}; begun = time.time()


def shaken(t, line, share, rng):
    """The mesh with each corner between the ends moved along the skin by up to this share of a cell."""
    p, which = np.unique(np.round(t.reshape(-1, 3), 9), axis=0, return_inverse=True); r = np.hypot(p[:, 0], p[:, 1]); a = np.arctan2(p[:, 1], p[:, 0]); l = np.array(line)[::-1]; l = l[1:] if abs(l[0, 1] - l[1, 1]) < 1e-9 else l
    levels = np.unique(np.round(p[:, 2], 7)); i = np.searchsorted(levels, p[:, 2] - 1e-6); free = (i > 0) & (i < len(levels) - 1) & (r > 1e-9) & ~np.isin(np.round(p[:, 2], 6), np.round(l[1:-1, 1], 6)[np.abs(np.diff(np.arctan2(np.diff(l[:, 0]), np.diff(l[:, 1])))) > .05])
    low_, high_ = levels[np.maximum(i - 1, 0)], levels[np.minimum(i + 1, len(levels) - 1)]; move = rng.uniform(-share, share, (2, len(p))) * free; z = p[:, 2] + np.where(move[0] > 0, move[0] * (high_ - p[:, 2]), move[0] * (p[:, 2] - low_)); a = a + move[1] * 2 * np.pi / sides
    r = np.where(free, np.interp(z, l[:, 1], l[:, 0]), r); return np.column_stack([r * np.cos(a), r * np.sin(a), z])[which.ravel()].reshape(-1, 3, 3)


def body(R, L, nose, rows, tail=1.):
    """A tube with an ogive nose, along z from 0 to L, whose rear end is ``tail`` times as wide."""
    rho = (R * R + nose * nose) / (2 * R); arc = [(0. if i == 0 else np.sqrt(rho ** 2 - (nose - v) ** 2) - (rho - R), L - v) for i, v in enumerate(np.linspace(0, nose, 12))]
    line = [*arc, (R, .12 * L), (R * tail, 0.), (0., 0.)]
    if 'curved' in keep: x = np.linspace(1., .04, 40); line = [(0., L), *zip(R * (4 * (1 - x[1:]) * x[1:]) ** .6, x[1:] * L)]; line += [(line[-1][0], 0.), (0., 0.)]
    t = turned(line, sides, rows); return shaken(t, line, float(opt['SHAKEN']), np.random.default_rng([seed, int(1e6 * R)])) if 'SHAKEN' in opt else t


def cut(t, n):
    """Each triangle in n * n equal ones."""
    a, u, v = t[:, 0], (t[:, 1] - t[:, 0]) / n, (t[:, 2] - t[:, 0]) / n; at = lambda i, j: a + i * u + j * v
    return np.concatenate([np.stack([at(i, j), at(i + 1, j), at(i, j + 1)], 1) for i in range(n) for j in range(n - i)] + [np.stack([at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)], 1) for i in range(n) for j in range(n - i - 1)])


def loft(sections):
    """A closed solid through four corners at each of these places, each a (4, 3) array, counterclockwise seen from its first end."""
    t = []
    for a, b in zip(sections, sections[1:]):
        for i in range(4): j = (i + 1) % 4; t += [(a[i], b[j], b[i]), (a[i], a[j], b[j])]
    a, b = sections[0], sections[-1]; t += [(a[0], a[2], a[1]), (a[0], a[3], a[2]), (b[0], b[1], b[2]), (b[0], b[2], b[3])]; t = np.array(t, float); v = np.einsum('ti,ti->', t[:, 0], np.cross(t[:, 1], t[:, 2]))
    return t if v > 0 else t[:, ::-1]


def panel(start, stop, z, root, tip, sweep, thick, height=0., flat=False):
    """Half a wing or a fin from x = start to stop at y = height, its chord along z, front edge up."""
    if flat: plate = lambda x, front, chord, d: np.array([[x, height - d, front - chord], [x, height - d, front], [x, height + d, front], [x, height + d, front - chord]]); return loft([plate(start, z + root, root, thick / 2), plate(stop, z + root - sweep, tip, thick / 2)])
    corners = lambda x, front, chord, d: np.array([[x, height - d, front - .3 * chord], [x, height, front], [x, height + d, front - .3 * chord], [x, height, front - chord]])
    return loft([corners(start, z + root, root, thick / 2), corners(stop, z + root - sweep, tip, thick / 2)])


for number in range(int(opt.get('FROM', 0)), count):
    if 'ONLY' in opt and str(number) not in opt['ONLY'].split(','): continue
    rng = np.random.default_rng([seed, number, 731]); L = rng.uniform(2., 7.); R = L * rng.uniform(.035, .06); nose = R * rng.uniform(1.5, 5.); rows = L * .03; parts = [body(R, L, nose, rows, rng.choice([1., .8, .6]))]
    wide, chord, taper, thick = R * rng.uniform(low, high), L * rng.uniform(*chords), rng.uniform(.5, 1.), R * rng.uniform(.1, .25); sweep = rng.uniform(0., .6) * wide; z = L * rng.uniform(.35, .6) if chords[1] < .3 else L * rng.uniform(.02, .04 + .5 * (.9 - chords[1])); height = R * rng.choice([0., 0., .5, -.5, .9, -.9]); one = rng.random() < .5
    inner = 0. if one else .3 * R; right = panel(inner, R + wide, z, chord, chord * taper, sweep, thick, height, 'flat' in keep); left = right * [-1, 1, 1]; left = left[:, ::-1]
    if one:                                                                                         # one solid: the faces in the middle go
        flat = lambda t: t[~(np.abs(t[..., 0]) < 1e-12).all(1)]; right, left = flat(right), flat(left)
    parts.append(np.concatenate([right, left])); turn = {2: [0., 180.], 3: [90., 210., 330.], 4: [45., 135., 225., 315.]}[int(rng.choice([2, 3, 4]))]
    for a in np.radians(turn):
        f = panel(.5 * R, R * rng.uniform(2., 3.5), .01 * L, L * .09, L * .05, L * rng.uniform(0., .04), R * .12); parts.append(f @ np.array([[np.cos(a), np.sin(a), 0.], [-np.sin(a), np.cos(a), 0.], [0., 0., 1.]]))
    if rng.random() < .5:
        w, h, long = R * rng.uniform(.5, .9), R * rng.uniform(.4, .8), L * rng.uniform(.1, .25); s = lambda q: np.array([[-w, -R - h, q], [w, -R - h, q], [w, -.7 * R, q], [-w, -.7 * R, q]]); parts.append(loft([s(.25 * L), s(.25 * L + long)]))
    many = int(rng.integers(1, pods + 1)) if pods else 0
    for i in range(many):
        r, l = R * rng.uniform(.2, .6), L * rng.uniform(.12, .5); place = [(1 if i % 2 else -1) * rng.uniform(1.8, 1. + low), height / R - r / R - thick / R / 2, 0.] if rng.random() < .7 else [0., 1. + r / R, 0.]
        parts.append(body(r, l, min(3 * r, .5 * l), rows) + [place[0] * R, place[1] * R, L * rng.uniform(.2, .5)])
    q, _ = np.linalg.qr(rng.normal(size=(3, 3))); q = q if np.linalg.det(q) > 0 else -q; away = rng.uniform(-1., 1., 3) * L
    if 'aligned' in keep: q, away = np.eye(3), np.array([0., 0., -.4 * L])
    if 'FINE' in opt: parts[1:] = [cut(p, int(opt['FINE'])) if len(p) < 100 else p for p in parts[1:]]
    t = np.concatenate(parts) @ q + away; shape = MeshShape(t)
    try: found = rb.find_round_body(shape.triangles, shape.skin)
    except rb.PartsApart: found = None
    if found is None: word = 'none'
    else:
        long, wide_ = np.ptp(found.outline[:, 1]), found.outline[:, 0].max(); beside = np.linalg.norm(np.cross(found.foot - away, q[2])); lean = np.degrees(np.arccos(min(1., abs(float(found.axis @ q[2])))))
        word = 'right' if abs(long - L) < 1e-3 * L and abs(wide_ - R) < 1e-3 * L and beside < 1e-3 * L and lean < .1 else 'off'
    told.setdefault(many, []).append(word); area = lambda v: .5 * np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1).sum()
    if word == 'off' or 'show' in keep: print(f'  {number}, wing {wide / R:.1f} radii each side at {height / R:+.1f}, {"one solid" if one else "two halves"}, {len(turn)} fins, {many} pods; the body is {100 * area(parts[0]) / area(t):.0f}% of the skin: {word}' + ('' if found is None else f'; {1e3 * long:.0f} of {1e3 * L:.0f} mm long, radius {1e3 * wide_:.1f} of {1e3 * R:.1f} mm, axis {1e3 * beside:.1f} mm beside, {lean:.2f} degrees off'), flush=True)
print(f'{os.path.basename(tree)}, seed {seed}, {count} missiles, wings {low:g} to {high:g} radii each side, {sides} sides; {time.time() - begun:.0f} s: ' + '; '.join(f'{k} pods: ' + ', '.join(f'{v.count(w)} {w}' for w in ('right', 'off', 'none')) for k, v in sorted(told.items())))
