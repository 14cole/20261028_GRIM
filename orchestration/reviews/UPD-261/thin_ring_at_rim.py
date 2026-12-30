"""thin_ring_at_rim.py CHECKOUT [GHZ=1.5] [LENGTH=1.41] [SIDES=36]: a round body whose rear carries a thin ring that ends a little before the rear rim, as two solids and as one.
Rows are the ring's thickness, columns how far before the rim it ends, both in mm; the number is the length of rear edge that counts in the two solids over that in the one."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np
tree = sys.argv[1]; sys.path[:0] = [tree, tree + '/tools/GHOST']; more = dict(a.split('=') for a in sys.argv[2:]); ghz = float(more.get('GHZ', 1.5)); L = float(more.get('LENGTH', 1.41)); sides = int(more.get('SIDES', 36))
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
R = .0369
def turned(line):
    """Triangles of the closed outline (radius, height), from the axis to the axis, or of a closed ring."""
    line = np.array(line, float); a = np.linspace(0, 2 * np.pi, sides + 1); got = []
    for (r0, z0), (r1, z1) in zip(line, np.roll(line, -1, axis=0) if line[0, 0] > 0 else line[1:]):
        if (r0, z0) == (r1, z1): continue
        for p, q in zip(a, a[1:]):
            A, B, C, D = ([r0 * np.cos(p), r0 * np.sin(p), z0], [r0 * np.cos(q), r0 * np.sin(q), z0], [r1 * np.cos(q), r1 * np.sin(q), z1], [r1 * np.cos(p), r1 * np.sin(p), z1])
            if r0 > 0: got.append([A, B, C])
            if r1 > 0: got.append([A, C, D])
    t = np.array(got); return t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 0]
def edge(t):
    b = MeshBody(MeshShape(t), bounces=1); e = b.edges_at(np.array([ghz])); w = (e.share @ e.rungs)[:, 0]; near = e.middle[:, 2] < .003; return float((w * e.length)[near].sum())
nose = [(0, L), (R * .5, L - .05), (R, L - .15)]; thick, before = (.1, .2, .3, .5), (0, .1, .2, .3, .4, .5, .6, .8, 1.0, 1.5)
print(f'{tree.rstrip("/").split("/")[-1]}: body {L} m long, level {L * .25:.2f} mm, {ghz} GHz; the ring ends this many mm before the rim: ' + ' '.join(f'{d:5.1f}' for d in before))
for t in thick:
    row = []
    for d in before:
        a, t_, d_ = R, t * 1e-3, d * 1e-3; body = nose + [(R, .08), (R, d_), (R, 0), (0, 0)] if d else nose + [(R, .08), (R, 0), (0, 0)]
        ring = [(R, .08), (R + t_, .08), (R + t_, d_), (R, d_)]; one = nose + [(R, .08), (R + t_, .08), (R + t_, d_)] + ([(R, d_), (R, 0)] if d else [(R, 0)]) + [(0, 0)]
        body, ring, one = (turned(l) for l in (body, ring, one)); row.append(edge(np.concatenate([body, ring])) / edge(one))
    print(f'   ring {t:.1f} mm thick: ' + ' ' * 63 + ' '.join(f'{x:5.2f}' for x in row))
