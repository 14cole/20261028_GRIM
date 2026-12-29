"""small_faults.py CHECKOUT zero|parts|units [SEED]: the four small faults of Codex's review, checked in other ways than in the session's tests.
zero: random rockets with fins and two coatings, one of them exactly 0 ohm at some of the frequencies. There the level must be that of the same rocket with bare metal in its place, with one bounce and with all; at the other frequencies nothing may change by it.
parts: a coated rocket at 601 frequencies and two looks with all bounces, in parts of 500 and whole, with one worker and with two.
units: a tiny plate solved with every name for the units that GRIM accepts; what its result holds and what the tab makes of it."""
import sys, time, warnings, tempfile, pathlib; warnings.simplefilter('ignore')
import numpy as np
tree, part = sys.argv[1:3]; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1; sys.path[:0] = [tree, tree+'/tools/GHOST']; name = tree.rsplit('/', 1)[-1]
from GRIM_Backend.po.calculation import mesh_estimate as m
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
def revolve(line, sides):
    turn = 2*np.pi*(np.arange(sides)+.3)/sides; ring = [np.stack([r*np.cos(turn), r*np.sin(turn), np.full(sides, z)], 1) for r, z in line]; out, which = [], []
    for k, (a, b) in enumerate(zip(ring, ring[1:])):
        for i in range(sides):
            j = (i+1) % sides
            for t in ((a[i], b[i], b[j]), (a[i], b[j], a[j])):
                if np.linalg.norm(np.cross(t[1]-t[0], t[2]-t[0])) > 1e-14: out.append(t); which.append(k)
    return np.array(out), np.array(which)
def fin(angle, r, z, chord, span, thick):
    p = np.array([(r, z), (r+span, z+.3*chord), (r+span, z+.8*chord), (r, z+chord)]); c, s = np.cos(angle), np.sin(angle); side = lambda y: np.stack([p[:, 0]*c-y*s, p[:, 0]*s+y*c, p[:, 1]], 1); a, b = side(-thick/2), side(thick/2); t = [(a[0], a[1], a[2]), (a[0], a[2], a[3]), (b[0], b[2], b[1]), (b[0], b[3], b[2])]
    for i in range(4): j = (i+1) % 4; t += [(a[i], b[j], a[j]), (a[i], b[i], b[j])]
    return np.array(t)
def rocket(rng):
    R, L, nose = rng.uniform(.05, .12), rng.uniform(.8, 1.6), rng.uniform(.2, .4); line = [(0., L)]+[(R*(1-(1-t)**2), L-nose*t) for t in np.linspace(.15, .85, 5)]+[(R, L-nose), (R, .5*(L-nose)), (R, 0.), (0., 0.)]; t, k = revolve(line, 24); skin = np.where(k < 6, 1, np.where(k == 6, 2, 0))
    if rng.random() < .5: skin[k >= 7] = 2
    for i in range(4): f = fin(np.pi/4+i*np.pi/2, R*.9, .02, .2, .12, .008); t = np.concatenate([t, f]); skin = np.append(skin, np.full(len(f), rng.integers(0, 3) if i == 0 else skin[-1]))
    return t, skin
def looks(rng, n): v = rng.normal(size=(n, 3)); return v/np.linalg.norm(v, axis=1)[:, None]
db = lambda f: 10*np.log10(np.maximum(4*np.pi*np.abs(f)**2, 1e-30))
if part == 'zero':
    rng = np.random.default_rng(seed); begun = time.time(); f = np.array([1., 1.7, 2.6, 4.]); most, count, bad, wrong = 0., 0, 0, 0
    while time.time()-begun < 75:
        t, skin = rocket(rng); d = looks(rng, 24); z = np.array([rng.uniform(20, 400, 4)+1j*rng.uniform(-200, 200, 4), rng.uniform(20, 400, 4)+1j*rng.uniform(-200, 200, 4)])/376.730313668; gone = rng.integers(1, 3); at = rng.random(4) < .6; at[rng.integers(4)] = True; z[gone-1, at] = 0; bounces = [1, None][count % 2]
        got = MeshBody(MeshShape(t, skin=skin), bounces=bounces).fields(d, f, impedance=z, workers=1); bare = MeshBody(MeshShape(t, skin=np.where(skin == gone, 0, skin)), bounces=bounces).fields(d, f, impedance=z, workers=1); off = np.abs(got-bare)[:, at]; low = np.abs(db(got)-db(bare))[:, at, :2]; most = max(most, off.max()); bad += (low > .01).sum(); wrong += (low > 3).sum(); count += low.size
        one = z.copy(); one[gone-1, at] = .3; other = MeshBody(MeshShape(t, skin=skin), bounces=bounces).fields(d, f, impedance=one, workers=1); same = np.abs(got-other)[:, ~at].max(initial=0.); most_other = max(same, locals().get('most_other', 0.))
    print(f'=== {name}, seed {seed}: {count} levels in VV and HH where one coating is 0 ohm, against bare metal there: {bad} more than 0.01 dB off, {wrong} more than 3 dB, fields at most {most:.1e} m off; at the other frequencies {most_other:.1e} m')
elif part == 'parts':
    import resource
    rng = np.random.default_rng(seed); t, skin = rocket(rng); d = looks(rng, 2); f = np.linspace(1., 4., 601); z = np.array([100+50j*np.sin(f), 377*np.ones(601)+0j])/376.730313668; whole = getattr(m, '_FREQUENCIES_AT_ONCE', None); seen = {}
    for kind, at_once, workers in (('in parts', whole, 1), ('in parts, 2 workers', whole, 2), ('whole', 10**9, 1)):
        if whole is not None: m._FREQUENCIES_AT_ONCE = at_once
        told = []; begun = time.time(); body = MeshBody(MeshShape(t, skin=skin), bounces=None); seen[kind] = body.fields(d, f, impedance=z, workers=workers, report=lambda a, b: told.append(a/b)), body.most_bounces.copy(), body.left_over.copy(); print(f'{name}, {kind}: {time.time()-begun:.1f} s, up to {resource.getrusage(0).ru_maxrss/1024:.0f} MB, progress goes up: {told == sorted(told) and told[-1] == 1}', flush=True)
        if whole is None: break
    a = seen.get('whole', seen['in parts']); print(f'=== {name}:', ', '.join(f'{k}: at most {np.abs(v[0]-a[0]).max():.1e} m off, bounces and what is left the same: {np.array_equal(v[1], a[1]) and np.allclose(v[2], a[2])}' for k, v in seen.items()))
elif part == 'units':
    from GRIM_Backend.assembly.model import UNIT_SCALE_M; from GRIM_Backend.geometry.frames import UNIT_SCALE; good = 0; folder = pathlib.Path(tempfile.mkdtemp()); (folder/'p.stl').write_text('solid p\n'+''.join('facet normal 0 0 1\nouter loop\n'+''.join(f'vertex {x} {y} {z}\n' for x, y, z in t)+'endloop\nendfacet\n' for t in revolve([(0., 1.), (.5, 0.), (0., 0.)], 8)[0])+'endsolid\n')
    for given in UNIT_SCALE:
        for text in (given, ' '+given.upper()+' '):
            r = m.estimate_body_from_mesh(folder/'p.stl', units=text, output_grim=folder/f'{good}_{given}.grim', frequencies_ghz=[1.], azimuths_deg=[0., 40.], elevations_deg=[0.]); kept = m.mesh_estimate_record(dict(np.load(r['output']))); u = kept['mesh_units']; ok = u in UNIT_SCALE_M and UNIT_SCALE_M[u] == UNIT_SCALE[given]; good += ok; print(f'{name}: {text!r} -> {u!r} {"" if ok else "<-- Assembly and the tab do not know it"}')
    print(f'=== {name}: {good} of {2*len(UNIT_SCALE)} names kept as the tabs know them')
