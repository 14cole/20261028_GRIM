"""apart.py CHECKOUT SEED COUNT: solids that do NOT touch each other must keep all of their edges. Boxes, plates and wedges in line, with faces in one plane, such as canards and tail fins of the same thickness, turned at random and in single precision.
Compared: the length of the edges that count (length times share), all solids together against each solid by itself."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np
tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
def hull(points, faces, cut):
    """Triangles of a convex solid with these faces (corner numbers in a row), each face cut to pieces of at most cut."""
    out = []
    for face in faces:
        p = points[list(face)]; middle = p.mean(axis=0)
        for a, b in zip(p, np.roll(p, -1, axis=0)):
            n = max(1, int(np.ceil(np.linalg.norm(b-a)/cut))); q = a+(b-a)*(np.arange(n+1)/n)[:, None]; out += [np.stack([q[i], q[i+1], middle]) for i in range(n)]
    out = np.array(out); center = points.mean(axis=0); normal = np.cross(out[:, 1]-out[:, 0], out[:, 2]-out[:, 0]); back = np.einsum('ij,ij->i', normal, out.mean(axis=1)-center) < 0
    out[back] = out[back][:, [0, 2, 1]]; return out
FACES = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
def fin(x0, x1, y0, y1, half, sweep=0., tip=1.):
    """A flat plate in the plane z = 0: from x0 to x1 at the root y0, swept and tapered to y1."""
    long = x1-x0; return hull(np.array([(x+(sweep if y == y1 else 0.)+(0. if x == x0 or y == y0 else (tip-1)*long), y, z) for x in (x0, x1) for y in (y0, y1) for z in (-half, half)], float), FACES, .08)
wrong = 0
for k in range(count):
    r = np.random.default_rng([seed, k]); half = r.choice([.002, .004, .02]); solids, x = [], 0.
    for _ in range(int(r.integers(2, 5))):
        long = r.uniform(.05, .3); solids.append(fin(x, x+long, r.choice([0., r.uniform(0, .05)]), r.choice([.2, r.uniform(.15, .3)]), half, r.choice([0., r.uniform(0, .1)]), r.choice([1., r.uniform(.5, 1.)]))); x += long+r.uniform(.12, .4)
    q, _ = np.linalg.qr(r.normal(size=(3, 3))); q *= np.sign(np.linalg.det(q)); move = r.uniform(-1, 1, 3)
    if r.random() < .3: q, move = np.eye(3)[r.permutation(3)], np.zeros(3); q *= np.sign(np.linalg.det(q))
    solids = [(s@q.T+move) for s in solids]
    if r.random() < .5: solids = [s.astype(np.float32).astype(float) for s in solids]
    def lengths(t):
        e = MeshBody(MeshShape(t), bounces=1).edges_at([3., 10.]); return (e.length[:, None]*e.share).sum(axis=0)
    together, alone = lengths(np.concatenate(solids)), sum(lengths(s) for s in solids)
    if abs(together/alone-1).max() > 1e-3: wrong += 1; print(f'  {k}: {len(solids)} plates {2e3*half:.0f} mm thick, edges together {together.round(4)} m, each by itself {alone.round(4)} m', flush=True) if wrong <= 8 else None
print(tree.rsplit('/', 1)[-1], f'{wrong} of {count} wrong')
