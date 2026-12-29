"""random_solids.py CHECKOUT SEED COUNT [SECONDS]: random rockets of two to five solids and sleeves; is the outline that is found the true one, and can GHOST take it?

Sections of different radius, one behind the other, joined by flat faces (with or without a gap), by a shoulder in a bore (with or without play) or drawn as one solid;
zero to two sleeves or bands around a section, 0.5 to 15 mm thick, some flush with a joint; flat or tapered rear; none, 3, 4 or 8 fins; triangles alike or not; turned, moved,
in single precision, through the reader of the PO Solver. Printed: every body whose outline is more than 0.3% of its length off, that is refused, or whose outline crosses itself.
"""
import sys, pathlib, warnings
tree, seed, count, seconds = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 100.
source = pathlib.Path(__file__).with_name('other_solids.py'); __file__ = str(source)
exec(source.read_text().split("\ncases = {")[0]); warnings.simplefilter('ignore')
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape

def crossings(o):
    """Pieces of the outline that cross or lie on each other, and corners where it turns back."""
    p, q = o[:-1], o[1:]; d = q - p; n = len(p); cross = lambda a, b: a[..., 0]*b[..., 1] - a[..., 1]*b[..., 0]; u = d/np.maximum(np.linalg.norm(d, axis=1), 1e-300)[:, None]
    back = int((np.einsum('ij,ij->i', u[:-1], u[1:]) < -.9999).sum())
    i, j = np.triu_indices(n, 2); a = cross(d[i], p[j]-p[i]); b = cross(d[i], q[j]-p[i]); c = cross(d[j], p[i]-p[j]); e = cross(d[j], q[i]-p[j]); return back, int(((a*b < -1e-18) & (c*e < -1e-18)).sum())

def one(rng):
    """The solids of one rocket and its true outline, top down."""
    n = int(rng.integers(2, 6)); length = rng.uniform(1.2, 3.); cut = np.sort(rng.uniform(.25, .95, n-1))[::-1]; low = np.append(cut, 0.)*length; radius = [rng.uniform(.05, .12)]
    while np.min(np.abs(np.diff([length, *low]))) < .08*length: cut = np.sort(rng.uniform(.1, .8, n-1))[::-1]; low = np.append(cut, 0.)*length
    for _ in range(n-1): radius.append(radius[-1] if rng.random() < .5 else radius[-1] + rng.choice([-1, 1])*rng.uniform(.0005, .03))
    radius = np.maximum(radius, .03); high = np.append(length, low[:-1]); said = []
    nose = ogive_line(length, radius[0], min(.7*(length-low[0]), rng.uniform(2, 5)*radius[0]), 12)[:-2]; sides = lambda: int(rng.choice([24, 36, 36, 40, 48])); tilt_ = lambda: rng.choice([0, 0, 3., 7.])
    joints = [str(rng.choice(['flat', 'gap', 'shoulder', 'play', 'one'])) for _ in range(n-1)]; solids, top, now = [], [], None
    outline = [*nose]; last_n, last_a = 36, 0.
    def close(rear): solids.append(np.array([*now, *rear], float))
    now = [*nose]
    taper = rng.random() < .3; rear_radius = radius[-1]*(rng.uniform(.5, .9) if taper else 1.); knee = low[-1] + min(.5*(high[-1]-low[-1]), .1)
    for k in range(n):
        if k: outline += [[radius[k-1], high[k]], [radius[k], high[k]]]
        if k == n-1:
            tail = [[radius[k], knee], [rear_radius, 0.]] if taper else [[radius[k], 0.]]; outline += [*tail, [0., 0.]]; close([*tail, [0., 0.]]); break
        joint, z = joints[k], low[k]; plug = .85*min(radius[k], radius[k+1]); deep = .3*(high[k+1]-low[k+1])
        if joint == 'one': now += [[radius[k], z], [radius[k+1], z]] if abs(radius[k]-radius[k+1]) > 1e-9 else []; continue
        gap = 0. if joint in ('flat', 'shoulder') else rng.uniform(1e-4, 1.2e-3)*length
        if joint in ('flat', 'gap'): close([[radius[k], z+gap], [0., z+gap]]); now = [[0., z], [radius[k+1], z]]
        else: play = 0. if joint == 'shoulder' else rng.uniform(5e-5, 1e-3)*length; close([[radius[k], z], [plug-play, z], [plug-play, z-deep], [0., z-deep]]); now = [[0., z-deep], [plug, z-deep], [plug, z], [radius[k+1], z]]
    parts = []; same = rng.random() < .4; n0, a0 = sides(), 0.
    for s in solids: s = s[np.append(True, np.linalg.norm(np.diff(s, axis=0), axis=1) > 1e-9)]; parts.append(solid(s, n0 if same else sides(), 0 if same else tilt_()))
    step = [];                                                     # sleeves: they raise the outline over a stretch of one section
    for k in rng.permutation(n)[:int(rng.integers(0, 3))]:
        a, b = (knee if taper and k == n-1 else low[k]), (nose[-1][1] if k == 0 else high[k])
        if b-a < .06: continue
        w = rng.uniform(.01, .8*(b-a)); at = rng.uniform(a+.002*length, b-w-.002*length) if rng.random() < .6 else rng.choice([a, b-w]); t = rng.uniform(.0005, .015); off = rng.choice([0., 0., 1e-4, 3e-4])
        if (at == a and k < n-1 and radius[k+1] > radius[k]) or (at == b-w and k and radius[k-1] > radius[k]): at = a+.3*(b-a-w)
        step.append((at, at+w, radius[k]+t)); parts.append(sleeve(tube(radius[k]+off, radius[k]+t, at, at+w), sides(), tilt_())); said.append(f'sleeve {1e3*t:.1f} mm = {100*t/length:.2f}% of the length')
    dots = lambda z: [z-1e-9, z+1e-9]; line = np.array(outline, float); keep = np.append(True, np.linalg.norm(np.diff(line, axis=0), axis=1) > 1e-9); line = line[keep]
    for a, b, r in step:                                           # put the sleeve in: points of the outline between its ends are replaced by it
        z = line[:, 1]; before = [p for p in line if p[1] > b+1e-9 or (abs(p[1]-b) <= 1e-9 and False)]; after = [p for p in line if p[1] < a-1e-9]
        r_at = lambda h, side: next((line[i][0] + (line[i][1]-h)/(line[i][1]-line[i+1][1])*(line[i+1][0]-line[i][0]) for i in range(len(line)-1) if line[i][1] > h > line[i+1][1]), None)
        rb_, ra_ = r_at(b+1e-7, 1), r_at(a-1e-7, -1); line = np.array([*before, [rb_, b], [r, b], [r, a], *([[ra_, a]] if ra_ is not None else [[0., a]]), *after], float)
        line = line[np.append(True, np.linalg.norm(np.diff(line, axis=0), axis=1) > 1e-9)]
    many = int(rng.choice([0, 0, 3, 4, 8])); root = min(.25, .8*(high[-1]-low[-1])); wide = radius[-1]
    for i in range(many): f = fin(360*i/max(many, 1), z0=.01, root=root); spot = np.hypot(f[..., 0], f[..., 1]); parts.append(np.concatenate([f[..., :2]*((spot-R+wide)/spot)[..., None], f[..., 2:]], -1))
    turn = rot((0, 0, 1), rng.uniform(0, 360)) if rng.random() < .5 else np.eye(3); way = rng.integers(4)
    turn = {0: np.eye(3), 1: rot((0, 1, 0), 90), 2: rot((1, 0, 0), 90), 3: rot(rng.normal(size=3), rng.uniform(5, 85))}[int(way)]@turn
    return parts, line, turn, ', '.join([f'{n} sections, radii ' + ' '.join(f'{1e3*r:.1f}' for r in radius) + ' mm', 'joints ' + ' '.join(joints), *said, f'{many} fins', 'same triangles' if same else 'other triangles', 'taper' if taper else 'flat rear'])

rot = globals()['rot']; right = wrong = folded = refused = none = 0; begun = time.time(); print(pathlib.Path(tree).name, 'seed', seed, flush=True)
for number in range(count):
    if time.time()-begun > seconds: count = number; break
    rng = np.random.default_rng([seed, number])
    try: parts, true, turn, said = one(rng)
    except Exception as e: print(number, 'my generator:', type(e).__name__, e); continue
    T = np.concatenate(parts)@turn.T + rng.uniform(-1, 1, 3)*(rng.random() < .5); T = np.asarray(T, np.float32).astype(float)
    try: b = rb.find_round_body(MeshShape(T).triangles)
    except rb.PartsApart as e: refused += 1; print(f'{number:4d} REFUSED {str(e)[37:80]}: {said}', flush=True); continue
    except Exception as e: refused += 1; print(f'{number:4d} {type(e).__name__} {str(e)[:80]}: {said}', flush=True); continue
    if b is None: none += 1; print(f'{number:4d} NONE: {said}', flush=True); continue
    o = b.outline; size = np.ptp(true[:, 1]); o = o - [0, o[:, 1].min()]; o2 = np.stack([o[:, 0], o[:, 1].max()-o[:, 1]], 1)[::-1]; true = true - [0, true[:, 1].min()]
    fill = lambda l: np.concatenate([p + (q-p)*np.linspace(0, 1, 2+int(np.linalg.norm(q-p)/.002))[:, None] for p, q in zip(l[:-1], l[1:])])
    away = min(max(rb._nearest_piece(true/size, fill(x)/size)[0].max(), rb._nearest_piece(x/size, fill(true)/size)[0].max()) for x in (o, o2)); back, cross = crossings(o/size)
    if back or cross: folded += 1; print(f'{number:4d} FOLDED ({back} turns back, {cross} crossings), {100*away:.2f}% off: {said}', flush=True)
    elif away > .003: wrong += 1; print(f'{number:4d} WRONG {100*away:.2f}% off, {np.ptp(o[:, 1])/size:.3f} of the length: {said}', flush=True)
    else: right += 1
print(f'=== {right} of {count} right, {wrong} wrong, {folded} folded, {refused} refused, {none} not found, {time.time()-begun:.0f} s')
