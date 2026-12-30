"""cone_gaps.py CHECKOUT [CONE=45] [SIDES=24,36,48,72,120,180]: a rocket 2 m long, 0.2 m across, whose nose cone (half angle in degrees) is a solid of its own, with a gap in between.
How much of the ring at the joint counts as an edge, by the sides of the mesh and the gap in mm; 1 is right up to 2 mm, the play of a joint."""
import os, sys, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
tree = sys.argv[1]; opt = dict(a.split('=') for a in sys.argv[2:]); cone = float(opt.get('CONE', 45)); sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
def turned(line, n):
    a = 2 * np.pi * np.arange(n) / n; ring = [np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], axis=1) for r, z in line]; got = []
    for one, two in zip(ring[:-1], ring[1:]):
        for i in range(n):
            j = (i + 1) % n; got += [t for t in ((one[i], one[j], two[j]), (one[i], two[j], two[i])) if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-12]
    return np.array(got)
def share(t, z, n):
    e = MeshBody(MeshShape(t), bounces=1).edges_at(np.array([3.])); w = (e.share @ e.rungs)[:, 0]; q = (np.abs(e.middle[:, 2] - z) < .003) & (np.abs(e.along[:, 2]) < .1)
    return (w[q] * e.length[q]).sum() / (2 * n * .1 * np.sin(np.pi / n))
gaps = (0., .1, .3, .5, .7, .9, 1.1, 1.3, 1.5, 1.7, 1.9, 1.99)
print(f'{tree.rstrip("/").split("/")[-1]}, nose cone of {cone:g} degrees, share of the ring that counts\n  gap in mm                       ' + ' '.join(f'{g:5g}' for g in gaps))
for n in (int(x) for x in opt.get('SIDES', '24,36,48,72,120,180').split(',')):
    for word, front, rows in (('pointed', 0., 3), ('blunt', .03, 3), ('blunt, one row', .03, 1)):
        high = (.1 - front) / np.tan(np.radians(cone)); top = 2. - high; nose = [(.1 + (front - .1) * x, top + high * x) for x in np.linspace(0, 1, rows + 1)] + ([(0., 2.)] if front else [])
        a, b = turned([(0., 0.), (.1, 0.), (.1, top), (0., top)], n), turned([(0., top), *nose], n)
        print(f'  {n:3d} sides, {word:14s}:       ' + ' '.join(f'{share(np.concatenate([a, b + [0., 0., g * 1e-3]]), top, n):5.2f}' for g in gaps), flush=True)
