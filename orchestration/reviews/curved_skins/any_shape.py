"""any_shape.py CHECKOUT[,CHECKOUT...] RWG_FOLDER SHAPE[,SHAPE...] [GHZ=10] [SIZE=.085] [EXACT=FOLDER] [CUTS]

A very small metal half sphere on the skin of a metal body that isn't round, as Assembly puts it there, against a full-wave solution of the bare body: the small part answers with the field on the skin (as in
exact_small.py), and that field comes from the currents of my own moment-method solver (mom.py and rwg.so in RWG_FOLDER; not part of GRIM). The bodies are outlines drawn along z, with flat ends; sizes in
wavelengths. The part sits on the side at +x, half way up, at each of the places told.
  box         2 wide, 0.8 deep, 2.5 long: middle, 0.25 and 0.5 from a long edge
  block       1.2 wide, 1.2 deep, 2.5 long: middle, 0.25 from an edge
  tube        round, radius 0.5, 2.5 long (against exact_round.py's kind of body, to judge the script)
  finned      the same tube with four fins 0.5 high and 0.12 thick, 45 degrees beside the part
  pod         the same tube with a second one of radius 0.25 beside it, joined by a web
  halfround   a half tube of radius 0.6 on a box, such as a fairing: on top, and on the flat beside it
  channel     a box with a channel 0.8 wide and 0.3 deep: in the middle of the channel's floor, which walls stand beside
  oval        an ellipse of 0.8 and 0.35: on the blunt side, on the flat side
Told for each version: looks within 20 dB of the strongest of that polarization and within 3 dB, without a correction | the versions; then the same for the lowest 20 degrees above the part's horizon."""
import inspect, os, sys, tempfile, time
import numpy as np
trees, rwg, shapes = sys.argv[1].split(','), os.path.abspath(sys.argv[2]), sys.argv[3].split(','); opt = dict(a.split('=') for a in sys.argv[4:] if '=' in a); here = os.path.dirname(os.path.abspath(__file__)); tree = os.path.abspath(trees[0])
if len(trees) > 1 or 'ONE' not in opt:            # each version in a process of its own, after the exact answers
    import subprocess
    lines = {}
    for i, t in enumerate(['old:' + trees[0]] + trees):
        out = subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__), t.replace('old:', ''), rwg, sys.argv[3], *sys.argv[4:], 'ONE=' + ('old' if i == 0 else 'new')], capture_output=True, text=True)
        if out.returncode: print(out.stderr[-900:]); sys.exit(1)
        for l in out.stdout.split('\n'):
            if '|' in l: k, v = l.split('|'); lines.setdefault(k, []).append(v)
            elif l.strip(): print(('no correction ' if i == 0 else f'{os.path.basename(t):13s} ') * l.startswith('      ') + l)
    print('   ' + ' ' * 58 + 'no correction   ' + '   '.join(f'{os.path.basename(t):15s}' for t in trees)); [print('   ' + k + ' | '.join(v)) for k, v in lines.items()]; sys.exit()
sys.path[:0] = [tree, tree + '/tools/GHOST', here, here + '/../UPD-264', here + '/../../cross_review/results/third_round/scripts']; sys.dont_write_bytecode = True
from scipy.spatial import Delaunay
from exact import half_sphere
from ghost_backend.assembly.fields import save_fastener_grim
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
from GRIM_Backend.assembly.headless import Vehicle
from GRIM_Backend.datasets.grid import RcsGrid
import assembly_lab as lab
ghz = float(opt.get('GHZ', 10)); wave = .299792458 / ghz; k0 = 2 * np.pi / wave; small = .02 * wave; size = float(opt.get('SIZE', .085)); folder = tempfile.mkdtemp(prefix='any_shape_'); at = lambda n: os.path.join(folder, n)


def arc(r, a, b, x=0., y=0., ry=None): t = np.radians(np.linspace(a, b, 4 * max(1, int(np.ceil(abs(b - a) / 180 * np.pi * r / size / 4))) + 1)); return [(x + r * np.cos(s), y + (ry or r) * np.sin(s)) for s in t]
def outline(name):
    """Corners (x, y) counterclockwise, and the places on it: (title, corner)."""
    if name in ('box', 'block'):
        w, d = (2., .8) if name == 'box' else (1.2, 1.2); return [(d / 2, -w / 2), (d / 2, w / 2), (-d / 2, w / 2), (-d / 2, -w / 2)], [('middle', (d / 2, 0.)), ('0.25 from the edge', (d / 2, w / 2 - .25))] + [('0.5 from the edge', (d / 2, w / 2 - .5))] * (name == 'box'), 2.5
    if name == 'tube': return arc(.5, 0, 360)[:-1], [('side', (.5, 0.))], 2.5
    if name == 'finned':
        p = []; half = np.degrees(np.arcsin(.06 / .5))
        for q in range(4):
            c = 45 + 90 * q; p += arc(.5, c - 90 + half, c - half); u, v = np.array([np.cos(np.radians(c)), np.sin(np.radians(c))]), np.array([-np.sin(np.radians(c)), np.cos(np.radians(c))]); p += [tuple(1. * u - .06 * v), tuple(1. * u + .06 * v)]
        return p, [('between two fins', (.5, 0.))], 2.2
    if name == 'pod':
        a, b = np.degrees(np.arcsin(.1 / .5)), np.degrees(np.arcsin(.1 / .25)); p = arc(.5, 90 + a, 360) + arc(.5, 360, 450 - a)[1:] + [(x, y) for x, y in arc(.25, -90 + b, 270 - b, 0., 1.05)]; return p, [('beside the pod', (.5, 0.))], 2.2
    if name == 'halfround': return arc(.6, -90, 90, .2) + [(.2, 1.3), (-.2, 1.3), (-.2, -1.3), (.2, -1.3)], [('on top', (.8, 0.)), ('on the flat beside it', (.2, .95))], 2.
    if name == 'channel': return [(.5, .4), (.5, 1.), (-.3, 1.), (-.3, -1.), (.5, -1.), (.5, -.4), (.2, -.4), (.2, .4)], [('on its floor', (.2, 0.)), ('on the rim beside it', (.5, .7))], 2.2
    if name == 'oval': return arc(.8, 0, 360, ry=.35)[:-1], [('blunt side', (.8, 0.)), ('flat side', (0., .35))], 2.5


def body(name):
    p, places, long = outline(name); p = [np.array(a) for a in p]; marks = [np.array(b) for _, b in places]; ring = []
    for a, b in zip(p, p[1:] + p[:1]):
        stops = [a] + sorted([m for m in marks if abs(np.cross(b - a, m - a)) < 1e-9 and 1e-6 < (m - a) @ (b - a) < (b - a) @ (b - a) - 1e-6], key=lambda m: (m - a) @ (b - a)) + [b]
        for c, d in zip(stops, stops[1:]): n = max(1, int(np.ceil(np.linalg.norm(d - c) / size - 1e-6))); ring += [c + (d - c) * i / n for i in range(n)]
    ring = np.array(ring); n = len(ring); high = 2 * int(np.ceil(long / (2 * size * .9))); z = np.linspace(-long / 2, long / 2, high + 1); low, up = ring.min(0), ring.max(0)
    def inside(q): c = np.zeros(len(q), bool); a, b = ring, np.roll(ring, -1, 0); [c.__ixor__(((s[1] > q[:, 1]) != (e[1] > q[:, 1])) & (q[:, 0] < (e[0] - s[0]) * (q[:, 1] - s[1]) / (e[1] - s[1] + 1e-300) + s[0])) for s, e in zip(a, b)]; return c
    gy, gx = np.meshgrid(np.arange(low[1], up[1], size * .92), np.arange(low[0], up[0], size), indexing='ij'); gx = gx + (np.arange(len(gx)) % 2)[:, None] * size / 2; g = np.stack([gx.ravel(), gy.ravel()], 1); g = g[inside(g)]; g = g[np.linalg.norm(g[:, None] - ring[None], axis=2).min(1) > .55 * size]
    flat_ = np.concatenate([ring, g]); t = Delaunay(flat_).simplices; t = t[inside(flat_[t].mean(1))]; a = flat_[t]; turn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); t = np.where((turn > 0)[:, None], t, t[:, ::-1]); t = t[np.abs(turn) > 1e-9]
    top = np.concatenate([flat_[t], np.full((len(t), 3, 1), long / 2)], 2); bottom = np.concatenate([flat_[t][:, ::-1], np.full((len(t), 3, 1), -long / 2)], 2); w = []
    for j in range(high):
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]; c = [np.array([*a, z[j]]), np.array([*b, z[j]]), np.array([*b, z[j + 1]]), np.array([*a, z[j + 1]])]; w += [[c[0], c[1], c[2]], [c[0], c[2], c[3]]] if (i + j) % 2 else [[c[0], c[1], c[3]], [c[1], c[2], c[3]]]
    return np.concatenate([np.array(w), top, bottom]) * wave, [(title, np.array([*b, 0.]) * wave) for title, b in places]


def on_skin(mom, x, spot):
    """(E across, 377 ohm times H along) at a corner of the mesh, for each solution: the mean over the triangles that meet there."""
    near = np.linalg.norm(mom.tri - spot, axis=2) < 1e-6 * wave; rows = np.flatnonzero(near.any(1)); assert len(rows) >= 3, 'no corner of the mesh there'
    x = np.concatenate([x, np.zeros((1, x.shape[1]))]); e, h, weight, face = 0, 0, 0, 0
    for r in rows:
        t = mom.tri[r]; area = mom.area[r]; c = x[mom.loc.reshape(-1, 3)[r]] * mom.sg.reshape(-1, 3)[r][:, None]; up = np.cross(t[1] - t[0], t[2] - t[0]); up /= np.linalg.norm(up); part = area
        j = np.einsum('as,ax->sx', c, spot - t) / (2 * area) / (1j * mom.k); e = e + part * c.sum(0) / area / mom.k ** 2; h = h + part * np.cross(j, up); weight += part; face = face + part * up
    return e / weight, h / weight, face / np.linalg.norm(face)


az, el = np.arange(-85., 86., 10.), np.arange(-80., 81., 10.); level = lambda x: 20 * np.log10(np.abs(x) + 1e-30); aspects = np.arange(0., 90.1, 1.); vv, hh = half_sphere(small, [], ghz, aspects)[:2]
takes = 'skin_impedances' in inspect.signature(save_fastener_grim).parameters and opt['ONE'] != 'old'; save_fastener_grim({ghz: dict(theta_deg=aspects, amp_vv=vv, amp_hh=hh)}, at('part.grim'), **(dict(skin_impedances={ghz: [[0, 0]] * 10}) if takes else {}))
for name in shapes:
    start = time.time(); mesh, places = body(name); kept = os.path.join(opt.get('EXACT', folder), f'shape_{name}_{ghz:g}_{size:g}.npz'); right = []
    if name == 'oval': places = [(t, s) for t, s in places]
    turns = []                                                   # looks are told in the part's own frame: +x out of the skin; a part on another side sees the body turned
    for title, spot in places: turns.append(90. if title == 'flat side' else 0.)
    A, E = np.meshgrid(np.radians(az), np.radians(el), indexing='ij'); own = np.stack([np.cos(E) * np.cos(A), np.cos(E) * np.sin(A), np.sin(E)], -1).reshape(-1, 3)
    if os.path.exists(kept): right = np.load(kept)['right']
    else:
        sys.path.insert(0, rwg); from mom import Mom
        from scipy.linalg import lu_solve
        mom = Mom(mesh, ghz, threads=2, most=9000); assert not mom.open
        for (title, spot), turn in zip(places, turns):
            c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn)); looks = own @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.]]); v, h = _pol_unit_vectors(looks); got = []
            for pol in (v, h): x = lu_solve(mom.lu, mom.rhs(looks, pol)); got.append(on_skin(mom, x, spot))
            (ev, hv, up), (eh, hh_, _) = got; right.append(np.stack([ev * ev / 2 + (hv * hv).sum(1) / 4, eh * eh / 2 + (hh_ * hh_).sum(1) / 4, ev * eh / 2 + (hv * hh_).sum(1) / 4], 1) * (k0 * small) ** 3 / k0)
        right = np.array(right); np.savez_compressed(kept, right=right); print(f'   {name}: {mom.N} unknowns, {time.time() - start:.0f} s')
    for (title, spot), turn, exact in zip(places, turns, right):
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn)); back = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]]); turned = mesh @ back; place = spot @ back
        lab.body(at('body.grim'), az, el, [ghz], 1e-12); lab.stl(at('body.stl'), turned); number = len(os.listdir(folder))
        with open(at('points.csv'), 'w') as f: f.write('x,y,z,roll_x,roll_y,roll_z\n' + ','.join(repr(float(x)) for x in place) + ',0,0,1\n')
        vehicle = Vehicle(at('body.grim'), at('body.stl'), units='meters'); vehicle.add_3d_part(at('part.grim'), at('points.csv'), onto_surface=True); built = vehicle.build(at(f'total_{number}.grim'))
        g = RcsGrid.load(str(built.features_only_output_path)); order = [list(map(str, g.polarizations)).index(p) for p in ('VV', 'HH')]; mine = (np.asarray(g.rcs)[:, :, 0][:, :, order] / np.sqrt(4 * np.pi)).reshape(-1, 2)
        rise = np.degrees(np.arcsin(own[:, 0])); words = ''
        if 'CUTS' in sys.argv:
            for p, n in enumerate(('VV', 'HH')): print(f'      {name}, {title}, {n} at elevation 0 by azimuth {az[0]:g}...{az[-1]:g}: ' + ' '.join(f'{x:+.0f}' for x in (level(mine[:, p]) - level(exact[:, p])).reshape(len(az), -1)[:, len(el) // 2]) + ' ; at azimuth -5 by elevation: ' + ' '.join(f'{x:+.0f}' for x in (level(mine[:, p]) - level(exact[:, p])).reshape(len(az), -1)[len(az) // 2 - 1]))
        if 'MAP' in sys.argv:
            for p, n in enumerate(('VV', 'HH')):
                d = (level(mine[:, p]) - level(exact[:, p])).reshape(len(az), -1); s = (level(exact[:, p]) - level(exact[:, p]).max()).reshape(len(az), -1); print(f'      {name}, {title}, {n}: off by azimuth (across) and elevation (down), "." = more than 20 dB below the strongest\n      ' + ' ' * 5 + ''.join(f'{x:5.0f}' for x in az))
                for j in range(len(el))[::-1]: print(f'      {el[j]:5.0f}' + ''.join('    .' if s[i, j] < -20 else f'{d[i, j]:+5.1f}' for i in range(len(az))))
        for low in (90, 20):
            for p in (0, 1): d = level(mine[:, p]) - level(exact[:, p]); s = (level(exact[:, p]) > level(exact[:, p]).max() - 20) & (rise <= low); words += f'{np.mean(np.abs(d[s]) < 3):4.0%}'.replace('%', '') + ('/' if p == 0 else ' ' if low == 90 else '')
        print(f'{name + ", " + title:44s} VV/HH all, lowest |{words}')
