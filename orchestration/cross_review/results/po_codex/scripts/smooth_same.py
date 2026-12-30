"""smooth_same.py CHECKOUT SEED: do smooth curved bodies keep the normals for bounces that they have elsewhere (bounce_normals against corner_normals)?
Largest angle between the two over all triangle corners, for tubes, cones, ogives, spheres (12 to 64 sides, regular and irregular rings), airfoils (cosine, even and random spacing) and tapered, swept, twisted wings."""
import sys; sys.dont_write_bytecode = True
tree, seed = sys.argv[1], int(sys.argv[2]); sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
rng = np.random.default_rng(seed)
def revolved(line, n, jitter=0., flips=False):
    a = 2*np.pi*(np.arange(n)+jitter*rng.uniform(-.5, .5, n))/n; t = []
    for (r0, z0), (r1, z1) in zip(line, line[1:]):
        p, q = (np.stack([r*np.cos(a), r*np.sin(a), np.full(n, z)], 1) for r, z in ((r0, z0), (r1, z1))); k = np.roll(np.arange(n), -1); other = rng.random(n) < .5 if flips else np.zeros(n, bool)
        for i in range(n):
            j = k[i]; quad = [p[i], p[j], q[j], q[i]]; two = ((0, 1, 2), (0, 2, 3)) if other[i] else ((0, 1, 3), (1, 2, 3))
            for c in two:
                v = np.array([quad[m] for m in c])
                if np.linalg.norm(np.cross(v[1]-v[0], v[2]-v[0])) > 1e-12: t.append(v)
    return np.array(t)
def airfoil(n, spacing, thick):
    s = np.linspace(0, 1, n+1); x = {'cosine': (1-np.cos(np.pi*s))/2, 'even': s, 'random': np.sort(np.r_[0, rng.random(n-1), 1])}[spacing]
    y = 5*thick*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1036*x**4); return np.r_[np.stack([x, y], 1), np.stack([x, -y], 1)[-2:0:-1]]
def wing(section, stations, sweep, taper, twist):
    rows = [];
    for u in stations:
        c = 1-(1-taper)*u; a = np.radians(twist*u); p = (section-[.25, 0])*c; rows.append(np.stack([p[:, 0]*np.cos(a)+p[:, 1]*np.sin(a)+sweep*u, np.full(len(p), 2*u), -p[:, 0]*np.sin(a)+p[:, 1]*np.cos(a)], 1))
    t = []; n = len(section)
    for A, B in zip(rows, rows[1:]):
        for i in range(n):
            j = (i+1) % n; t += [[A[i], A[j], B[j]], [A[i], B[j], B[i]]] if rng.random() < .5 else [[A[i], A[j], B[i]], [A[j], B[j], B[i]]]
    for A, way in ((rows[0], 1), (rows[-1], -1)): t += [[A[0], A[i], A[i+1]][::way] for i in range(1, n-1)]
    return np.array(t)
def turned(shape):
    c = np.einsum('...i,...i', shape.bounce_normals, shape.corner_normals)/np.linalg.norm(shape.bounce_normals, axis=-1)/np.linalg.norm(shape.corner_normals, axis=-1); a = np.degrees(np.arccos(np.clip(c, -1, 1))); return a.max(), 100*(a.max(axis=1) > .5).mean()
def tell(name, bodies):
    r = np.array([turned(MeshShape(t)) for t in bodies]); print(f'{name:52s} {len(r)} bodies: normals turned in {(r[:, 0] > .5).sum()}, by at most {r[:, 0].max():.1f} deg, on at most {r[:, 1].max():.0f}% of the triangles', flush=True)
z = lambda n, irregular: np.linspace(0, 1, n) if not irregular else np.sort(np.r_[0, rng.uniform(.02, .98, n-2), 1])
for irregular in (False, True):
    tag = ' irregular' if irregular else ''; J = dict(jitter=.6, flips=True) if irregular else {}
    tell('tubes'+tag, [revolved([(0, 0), *[(.1, 1.5*u) for u in z(m, irregular)], (0, 1.5)], n, **J) for n in (12, 16, 24, 36, 48, 64) for m in (2, 6, 15)])
    tell('cones and flares'+tag, [revolved([(0, 0), *[(.02+.1*u*s, u) for u in z(m, irregular)], (0, 1)], n, **J) for n in (12, 24, 36, 64) for m in (2, 6) for s in (.3, 1)])
    tell('ogives'+tag, [revolved([(0, 0), *[(.1*(1-u*u) if u < 1 else 0., 1+.4*u) for u in z(m, irregular)]], n, **J) for n in (12, 24, 36, 64) for m in (5, 9, 17)])
    tell('spheres'+tag, [revolved([(max(0., .1*np.sin(np.pi*u)) if 0 < u < 1 else 0., -.1*np.cos(np.pi*u)) for u in z(m, irregular)], n, **J) for n in (12, 24, 48) for m in (9, 17, 33)])
for spacing in ('cosine', 'even', 'random'):
    tell(f'wings, {spacing} spacing', [wing(airfoil(n, spacing, th), np.linspace(0, 1, m), sw, tp, tw) for n in (8, 14, 24) for th in (.06, .12) for m in (2, 5) for sw, tp, tw in ((0, 1, 0), (.8, .4, 0), (.5, .5, 5))])
