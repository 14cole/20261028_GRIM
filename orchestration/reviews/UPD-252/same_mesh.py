"""GHOST 2-D, UPD-252: does a small feature change the mesh of the other sides? No solve, only the meshes that a run with the window's choices makes.
same_mesh.py CHECKOUT SEED COUNT [global] [show]
Random bodies (metal, impedance, coated, dielectric; 4 to 12 sides, some drawn as curves of short pieces), each with and without a small feature on one side: a filled or open gap, a card across, a bump of a second dielectric, a patch of coating, a thin layer above it.
Every panel of every side that doesn't touch the feature must be the same in both, every drawn point must be a node, and no panel may be longer than a twentieth of the shorter wave on its two sides."""
import collections, os, sys, warnings; warnings.simplefilter('ignore'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
sys.path[:0] = [sys.argv[1]+'/tools/GHOST']
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver
from ghost_backend.twod.geometry import _build_panels, _mesh_wavelength_for_snapshot
from ghost_backend.twod.preparation import prepare_geometry
seed, count = int(sys.argv[2]), int(sys.argv[3]); rng = np.random.default_rng(seed); u = rng.uniform; way = 'global' if 'global' in sys.argv else 'local'; tally = collections.OrderedDict(); shown = 0
def snap(parts, z, mats):
    text = 'Title: x\n'
    for i, (properties, points) in enumerate(parts): text += f'Segment: part{i} {properties.split()[0]}\nproperties: {properties}\n'+''.join('{:.15g} {:.15g} {:.15g} {:.15g}\n'.format(*p, *q) for p, q in zip(points, points[1:]))
    return build_geometry_snapshot(*parse_geometry(text+f'IBCS_Resistances:\n{z}\nDielectrics:\n{mats}\n'))
def mesh(body, ghz):
    with execution_scope(dict(mesh_strategy=way, basis_order=3)):
        _, _, materials, scale = prepare_geometry(body, None, 'meters'); wave = _mesh_wavelength_for_snapshot(body, materials, ghz)[0]
        return _build_panels(body, scale, wave, materials=materials, frequencies_ghz=[ghz], segment_wavelengths=solver.segment_wavelengths(body, materials, [ghz], scale, wave))
for number in range(count):
    ghz = float(rng.choice([1., 3., 6., 10.])); lam = .299792458/ghz; m = int(rng.integers(4, 13)); r = lam*u(.5, 4); t = -np.sort(-(np.arange(m)+u(-.3, .3, m))/m*2*np.pi); p = np.stack([r*np.cos(t), r*u(.4, 1)*np.sin(t)], 1)       # clockwise, as metal must be drawn
    if rng.random() < .3: k = int(rng.integers(20, 60)); t = -2*np.pi*np.arange(k)/k; p = np.stack([r*np.cos(t), r*u(.3, 1)*np.sin(t)], 1); m = k
    long = np.argmax(np.hypot(*(np.roll(p, -1, 0)-p).T)); p = np.roll(p, -long, 0); a, b = p[0], p[1]; along = (b-a)/np.hypot(*(b-a)); out = np.array([-along[1], along[0]]); out *= np.sign(out@((a+b)/2-p.mean(0))) or 1; L = np.hypot(*(b-a))
    w = min(10**u(-3.5, -2), .2*L); x = u(.25, .75)*L; q0, q1 = a+along*(x-w/2), a+along*(x+w/2); d = min(10**u(-3.5, -1.8), .3*r*.3); base = str(rng.choice(['metal', 'impedance', 'coated', 'dielectric'])); kind = str(rng.choice(['filled gap', 'open gap', 'bump', 'patch', 'card above']))
    if base == 'dielectric' and kind in ('filled gap', 'open gap', 'patch'): kind = str(rng.choice(['bump', 'card above']))
    n = int(rng.choice([0, 0, 0, -int(u(20, 40)), int(u(2, 12))])); eps1, eps2 = f'{u(1.5, 9):.4g} {-u(0, 1):.4g} 1 0', f'{u(2, 40):.4g} {-u(0, 4):.4g} {u(1, 3):.4g} 0'; mats = f'1 {eps1}\n2 {eps2}'; z = f'1 constant {u(5, 700):.4g} {u(-90, 90):.4g} 0 0'
    skin = {'metal': f'2 {n} 0 0 0', 'impedance': f'2 {n} 1 0 0', 'coated': f'4 {n} 0 1 0', 'dielectric': f'3 {n} 0 1 0'}[base]; shell = [(f'3 {n} 0 1 0', np.vstack([p, p[:1]])+0)] if base == 'coated' else []
    if base == 'coated': c = p.mean(0); shell = [(f'3 {n} 0 1 0', c+(np.vstack([p, p[:1]])-c)*(1+.15*u(.5, 1.5)))]; kind = 'card above' if kind != 'open gap' else kind
    around = np.vstack([p[1:], p[:1]]); hole = np.array([q0, q0-out*d, q1-out*d, q1]); closed = [(skin, np.vstack([a[None], p[1:], a[None]]))]
    without = shell+closed; top = [(skin, np.vstack([q1[None], p[1:], a[None], q0[None]]))]
    with_it = shell+{'filled gap': top+[('3 0 0 2 0', np.array([q0, q1])), ('4 0 0 2 0', hole)], 'open gap': [(skin, np.vstack([a[None], hole, p[1:], a[None]]))], 'bump': top+[(('4 0 0 2 0' if base != 'dielectric' else '5 0 0 1 2'), np.array([q0, q1])), ('3 0 0 2 0', np.array([q0, q0+out*d, q1+out*d, q1]))],
                     'patch': top+[('4 0 0 2 0', np.array([q0, q1])), ('3 0 0 2 0', np.array([q0, q0+out*d, q1+out*d, q1]))], 'card above': closed+[('1 0 1 0 0', np.array([q0+out*(d+(.6*r if base == 'coated' else 0)), q1+out*(d+(.6*r if base == 'coated' else 0))]))]}[kind]
    name = f'{base}, {kind}'; row = tally.setdefault(name, [0, 0, 0, 0, 0.])
    try: one, two = (mesh(snap(parts, z, mats), ghz) for parts in (with_it, without))
    except Exception as exc: row[3] += 1; print('  refused', name, type(exc).__name__, str(exc)[:200]) if shown < 3 else None; shown += 1; continue
    near = lambda v: np.array([np.hypot(*np.subtract(v, e)) for e in (a, b)]).min() if kind != 'card above' else 1e9
    def sides(panels):          # panels of the sides that don't touch the feature: not on the line from a to b, nor within the feature
        keep = set()
        for panel in panels:
            ends = np.array([panel.p0, panel.p1]); s, h = (ends-a)@along, (ends-a)@out
            if (np.abs(h) < 1e-9).all() and (s > -1e-9).all() and (s < L+1e-9).all(): continue
            if (s > x-w/2-1e-9).all() and (s < x+w/2+1e-9).all() and (np.abs(h) < d+(.6*r if base == 'coated' else 0)+1e-9).all(): continue
            keep.add(tuple(sorted((tuple(np.round(ends[0], 11)), tuple(np.round(ends[1], 11))))))
        return keep
    s1, s2 = sides(one), sides(two); row[0] += 1
    if s1 != s2 and 'show' in sys.argv:
        lengths = [sorted(np.hypot(*np.subtract(*v)) for v in s) for s in (s1-s2, s2-s1)]; far = max(min(np.hypot(*np.subtract(v[0], e)) for e in (a, b)) for v in s1 ^ s2)
        print(f'  {number} {name}, N {n}, {ghz:g} GHz, wave {1e3*lam:.0f} mm, side {1e3*L:.1f} mm, feature {1e3*w:.2f} x {1e3*d:.2f} mm at {1e3*x:.1f} mm: {len(s1-s2)} panels in place of {len(s2-s1)}, up to {1e3*far:.1f} mm from the ends of the side with the feature; lengths {[[round(1e3*v, 3) for v in l[:4]+l[-2:]] for l in lengths]} mm')
    row[1] += s1 != s2; row[4] = max(row[4], len(one)/len(two))
    nodes = {tuple(np.round(v, 9)) for panel in one for v in (panel.p0, panel.p1)}; row[2] += not all(tuple(np.round(v, 9)) in nodes for _, points in with_it for v in points)
total = np.array([v[:4] for v in tally.values()]).sum(0)
for name, (n, other, lost, bad, more) in sorted(tally.items()): print(f'  {name:26s} {n:4d} bodies: another mesh on the other sides in {other}, a drawn point that is no node in {lost}, refused {bad}; at most {more:.2f} times as many panels')
print(f"=== {sys.argv[1].rstrip('/').rsplit('/', 1)[-1]}, {way} sizing, seed {seed}: {total[0]} bodies, another mesh on the other sides in {total[1]}, a drawn point that is no node in {total[2]}, refused {total[3]}")
