"""odd_fins.py CHECKOUT SEED COUNT [SIDES=48,300] [ROWS=60,5] [MOST=2.5] [show]

Rockets with one to four fins, or one straight wing, that are NOT spread evenly: at 0, 90 and 180 degrees, all on one side, or anywhere. Every rocket is
meshed twice, coarsely and finely (SIDES around the axis; ROWS: the longest row, in 1,000ths of the length), its fins are plates of 12 triangles, up to
MOST radii of the body high. Is its round body found, and is it the right one? The body lies in any direction and beside the mesh's origin.
Right: the outline has the length and the radius of the body, both within 0.1% of the length, and lies on its axis. "Off" would be a wrong answer,
"none" only means that the check box can't be checked.
"""
import os, sys, time
keep = sys.argv; sys.argv = [keep[0], keep[1], keep[2], keep[3]]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'UPD-216', 'fine_skin_large_fins.py'), encoding='utf-8').read().split('lost, off, spent')[0]); sys.argv = keep; opt = dict(a.split('=') for a in keep[4:] if '=' in a)
pairs = list(zip([int(x) for x in opt.get('SIDES', '48,300').split(',')], [float(x) / 1e3 for x in opt.get('ROWS', '60,5').split(',')])); most = float(opt.get('MOST', 2.5)); told = {}; begun = time.time()
for number in range(count):
    rng = np.random.default_rng([seed, number, 268]); L = rng.uniform(1., 4.); R = L * rng.uniform(.03, .07); nose = R * rng.uniform(2., 7.); rho = (R * R + nose * nose) / (2 * R)
    arc = [(0. if i == 0 else np.sqrt(rho ** 2 - (nose - v) ** 2) - (rho - R), L - v) for i, v in enumerate(np.linspace(0, nose, 12))]
    kind = str(rng.choice(['one', 'two square', 'three square', 'one side', 'anywhere', 'wing'])); n = {'one': 1, 'two square': 2, 'three square': 3, 'wing': 2}.get(kind, int(rng.integers(2, 5)))
    turn = {'one': np.zeros(1), 'two square': np.radians([0., 90.]), 'three square': np.radians([0., 90., 180.]), 'wing': np.radians([0., 180.])}.get(kind); turn = turn if turn is not None else (rng.uniform(0, np.pi / 2, n) if kind == 'one side' else rng.uniform(0, 2 * np.pi, n))
    fins = []
    for a in turn:
        span, root, thick = R * rng.uniform(.5, most), L * rng.uniform(.06, .3), R * rng.uniform(.03, .1); tip = root * rng.uniform(.3, 1.); start = rng.uniform(0., .5) * L
        one = plate(R * rng.uniform(.8, .995), R + span, start, start + root, (root - tip) * rng.uniform(-.2, 1.), tip, thick); fins.append(one @ np.array([[np.cos(a), np.sin(a), 0.], [-np.sin(a), np.cos(a), 0.], [0., 0., 1.]]))
    q, _ = np.linalg.qr(rng.normal(size=(3, 3))); q = q if np.linalg.det(q) > 0 else -q; away = rng.uniform(-1., 1., 3) * L; said = []
    for sides, rows in pairs:
        body = [turned([*arc, (0., L - nose)], sides, rows * L), turned([(0., L - nose), (R, L - nose), (R, 0.), (0., 0.)], sides, rows * L)]; t = np.concatenate([*body, *fins]) @ q + away; shape = MeshShape(t)
        try: found = rb.find_round_body(shape.triangles, shape.skin)
        except rb.PartsApart: found = None
        if found is None: word = 'none'
        else:
            long, wide = np.ptp(found.outline[:, 1]), found.outline[:, 0].max(); beside = np.linalg.norm(np.cross(found.foot - away, q[2])); lean = np.degrees(np.arccos(min(1., abs(float(found.axis @ q[2])))))
            word = 'right' if abs(long - L) < 1e-3 * L and abs(wide - R) < 1e-3 * L and beside < 1e-3 * L and lean < .1 else 'off'
        said.append(word); told.setdefault((kind, sides), []).append(word)
        if word == 'off' or 'show' in sys.argv: print(f'  {number}, {kind}, {len(t)} triangles: {word}' + ('' if found is None else f'; length {1e3 * (long - L):+.2f}, radius {1e3 * (wide - R):+.2f}, axis {1e3 * beside:.2f} mm beside and {lean:.2f} degrees'), flush=True)
print(f'{os.path.basename(tree)}, seed {seed}, {count} rockets, fins up to {most:g} radii high; {time.time() - begun:.0f} s')
for kind in sorted({k for k, _ in told}): print(f'   {kind:13s} ' + '; '.join(f'{sides} sides: ' + ', '.join(f'{told[kind, sides].count(w)} {w}' for w in ('right', 'off', 'none')) for sides, _ in pairs))
