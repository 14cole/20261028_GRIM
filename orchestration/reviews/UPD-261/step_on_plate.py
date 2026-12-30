"""step_on_plate.py CHECKOUT OUT.npz [down=1] [heights=...] [before=4] [bounces=1]: step_alone.py's measurement on a long flat plate, against GHOST's exact 2-D solution. All lengths in wavelengths (3 GHz).
A plate 10 long and 1 thick has one step across its upper side; angle 0 looks along that side from the front, 90 straight down on it, 180 from the rear. before: how far the first of the 8 places
of the step lies behind the front edge. The plate of the PO Solver is 2 m wide, and its field per meter is brought to that of the 2-D solver with one constant, found straight above the plate."""
import sys
from pathlib import Path
here = Path(__file__).resolve(); source = (here.parent / 'step_alone.py').read_text()
if sys.argv[1] == 'show': exec(compile(source.split("\nif sys.argv[1] == 'show'")[0], 'step_alone', 'exec')); show(sys.argv[2:]); sys.exit()
exec(compile(source.split('\nNOSE, BODY = ')[0], 'step_alone', 'exec'))
sys.path.insert(0, str(here.parents[2] / 'cross_review/results/second_round/scripts')); import ghost_kit as G
before = float(options.get('before', 4)); places = -before - np.arange(8) * .3; LONG, THICK, WIDE = before + 6., 1., 2.
angle = np.arange(0., 180.1, 2.5); a = np.radians(angle); looks = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
def outline(x, h):
    b = -h if down else h
    return np.array([(0, 0), (0, -THICK), (-LONG, -THICK), (-LONG, 0), (-LONG + .2, 0), (-LONG + 2., b), (x, b), (x, 0)]) * WAVE       # clockwise seen with x to the right
def exact(p):
    s = G.snapshot([('2 -30 0 0 0', p, True)]); r = G.mono(s, GHZ, angle, order=3, mesh_strategy='local', mesh_grading=True); return np.stack([r['VV'], r['HH']], 1)
def body(p):
    near, far = (np.stack([p[:, 0], np.full(len(p), y), p[:, 1]], 1) for y in (-WIDE / 2, WIDE / 2)); out = []; q = [tuple(v) for v in p]
    for i in range(len(p)): j = (i + 1) % len(p); out += [(near[i], near[j], far[j]), (near[i], far[j], far[i])]
    for i, j, k in ears(p): out += [(near[k], near[j], near[i]), (far[i], far[j], far[k])]
    out = np.array(out); return out if np.einsum('ij,ij->i', out[:, 0], np.cross(out[:, 1], out[:, 2])).sum() > 0 else out[:, ::-1]
lib = (here.parents[2] / 'cross_review/results/fourth_round/scripts/po/lib.py').read_text(); exec(compile('def ears' + lib.split('\ndef ears')[1].split('\ndef exact2')[0], 'ears', 'exec'))
def po(p, joined):
    was = SR.JOINED; SR.JOINED = joined
    try: return ME.MeshBody(ME.MeshShape(body(p)), bounces=bounces).fields(looks, [GHZ], workers=1)[:, 0, :2] / WIDE
    finally: SR.JOINED = was
top = outline(places[0], 1e-9)[[0, 1, 2, 3]]; q = np.abs(angle - 90) < 6; x, f = exact(top)[q], po(top, .2)[q]
factor = [np.vdot(f[:, p], x[:, p]) / np.vdot(f[:, p], f[:, p]) for p in (0, 1)]; print('constant VV, HH', np.round(factor, 4), 'left over', [round(float(np.abs(x[:, p] - factor[p] * f[:, p]).max() / np.abs(x[:, p]).max()), 4) for p in (0, 1)], flush=True)
begun = time.time(); X, N, E, left = [], [], [], []
for h in heights:
    lines = [outline(x, h) for x in places]; three = [[exact(l) for l in lines], [po(l, 3. * h) * factor for l in lines], [po(l, .4 * h) * factor for l in lines]]; got = [fit(np.array(s), places, angle) for s in three]
    for keep, one in zip((X, N, E), got): keep.append(one[0])
    left.append([one[1] for one in got]); print(f'h {h}: {time.time() - begun:.0f} s', flush=True)
    np.savez(sys.argv[2], angle=angle, height=np.array(heights[:len(X)]), X=np.array(X), N=np.array(N), E=np.array(E), left=np.array(left), radius=0., down=down, bounces=str(bounces))
show([sys.argv[2]])
