"""cylinders.py CHECKOUT SEED COUNT: is a plain round body in any position found with its true radius and axis? For each shape and number of sides: how many are not found,
how many have a radius or an axis more than 1% of the radius off, the largest of them. Shapes: tube of 1 to 3 radii, tube of 5 to 20 radii (one length of triangles, flat ends), the same in rings, cone or ogive on a tube, sphere."""
import sys, time
sys.dont_write_bytecode = True
tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation import round_body as rb, mesh_estimate as m
rng = np.random.default_rng(seed)
def turn():
    q = rng.normal(size=4); q /= np.linalg.norm(q); w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def revolved(line, n, start=0.):
    a = start+2*np.pi*np.arange(n)/n; ring = lambda r, z: np.stack([r*np.cos(a), r*np.sin(a), np.full(n, z)], 1); t = []
    for (r0, z0), (r1, z1) in zip(line, line[1:]):
        p, q = ring(r0, z0), ring(r1, z1); k = np.roll(np.arange(n), -1)
        if r0 > 0: t.append(np.stack([p, p[k], q], 1))
        if r1 > 0: t.append(np.stack([q, p[k], q[k]], 1))
    return np.concatenate(t)
def shape(kind):
    R = 1.
    if kind == 'short tube': h = rng.uniform(1, 3); return [(0, 0), (R, 0), (R, h), (0, h)]
    if kind == 'long tube': h = rng.uniform(5, 20); return [(0, 0), (R, 0), (R, h), (0, h)]
    if kind == 'long tube in rings': h = rng.uniform(5, 20); return [(0, 0), *[(R, z) for z in np.linspace(0, h, int(h)+1)], (0, h)]
    if kind == 'cone on a tube': h = rng.uniform(5, 20); return [(0, 0), (R, 0), (R, h), (0, h+rng.uniform(2, 5))]
    if kind == 'ogive on a tube':
        h, L = rng.uniform(5, 20), rng.uniform(2, 5); s = np.linspace(0, 1, 9); return [(0, 0), (R, 0), *[(R*(1-u*u), h+L*u) for u in s]]
    t = np.linspace(0, np.pi, 25); return [(max(0., R*np.sin(v)) if 0 < v < np.pi else 0., -R*np.cos(v)) for v in t]
for kind in ('short tube', 'long tube', 'long tube in rings', 'cone on a tube', 'ogive on a tube', 'sphere'):
    row = []
    for n in (16, 24, 36, 48, 64):
        lost = off = 0; worst = 0.
        for _ in range(count):
            line = np.array(shape(kind))*(size := 10**rng.uniform(-1.3, 0)); Q = turn(); move = rng.uniform(-4, 4, 3)*size; t = revolved(line, n, rng.uniform(0, 1))@Q.T+move
            if rng.random() < .5: t = t.astype(np.float32).astype(float)
            body = rb.find_round_body(m.MeshShape(t).triangles)
            if body is None: lost += 1; continue
            axis = Q[:, 2]; e = max(abs(body.outline[:, 0].max()/size-1), np.linalg.norm(np.cross(move-body.foot, body.axis))/size, 0. if kind == 'sphere' else np.linalg.norm(np.cross(axis, body.axis))*np.ptp(line[:, 1])/size)
            off += e > .01; worst = max(worst, e)
        row.append(f'{n} sides: {lost} lost, {off} off (at most {100*worst:.1f}%)')
    print(f'{tree[-4:]} {kind:20s}', '; '.join(row), flush=True)
