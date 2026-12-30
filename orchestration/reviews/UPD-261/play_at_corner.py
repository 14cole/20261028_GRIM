"""play_at_corner.py CHECKOUT [CHECKOUT ...]: two solids with play between them, and the outside turns right at the joint. How much edge counts there, over that of one solid (1 is right up to the play, 2 beyond it)?
A cone on a tube, with as many and with other sides, a roof on a block (flat faces), a block on a block of another coating, and a step of two levels in a flat joint."""
import os, subprocess, sys, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
if len(sys.argv) > 2:
    for t in sys.argv[1:]: subprocess.run([sys.executable, '-W', 'ignore', __file__, t])
    sys.exit()
import numpy as np
tree = sys.argv[1]; sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import joints
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
GAPS = (0, .3, .7, .95, 1.05, 1.5, 1.95, 2.05, 2.5, 3, 3.5, 3.9, 4.2, 6)
def turned(line, sides):
    line, a, got = np.array(line, float), np.linspace(0, 2 * np.pi, sides + 1), []
    for (r0, z0), (r1, z1) in zip(line, line[1:]):
        for p, q in zip(a, a[1:]):
            A, B, C, D = ([r0 * np.cos(p), r0 * np.sin(p), z0], [r0 * np.cos(q), r0 * np.sin(q), z0], [r1 * np.cos(q), r1 * np.sin(q), z1], [r1 * np.cos(p), r1 * np.sin(p), z1])
            if r0 > 0: got.append([A, B, C])
            if r1 > 0: got.append([A, C, D])
    return np.array(got)
def ears(p):
    """Triangles of a simple outline, its corners in counterclockwise order."""
    left, got = list(range(len(p))), []; cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(left) > 3:
        for k in range(len(left)):
            i, j, l = left[k - 1], left[k], left[(k + 1) % len(left)]
            if cross(p[i], p[j], p[l]) > 1e-15 and not any(min(cross(p[i], p[j], p[m]), cross(p[j], p[l], p[m]), cross(p[l], p[i], p[m])) >= -1e-15 for m in left if m not in (i, j, l)): break
        got.append((i, j, l)); left.pop(k)
    return got + [tuple(left)]
def prism(outline, width):
    """Triangles of the outline (x, z), drawn counterclockwise seen from -y, over the width in y."""
    p = np.array(outline, float); n = len(p); a, b = (np.c_[p[:, 0], np.full(n, y), p[:, 1]] for y in (0., width)); got = []
    for i, j, l in ears(p): got += [[a[i], a[j], a[l]], [b[i], b[l], b[j]]]
    for i in range(n): j = (i + 1) % n; got += [[a[i], b[i], b[j]], [a[i], b[j], a[j]]]
    return np.array(got)
def count(t, z, extent, skin=None):
    shape = MeshShape(t) if skin is None else MeshShape(t, skin=skin); e = MeshBody(shape, bounces=1).edges_at(np.array([1.])); w = (e.share @ e.rungs)[:, 0]
    return float((w * e.length)[(np.abs(e.middle[:, 2] - z) < 8 * joints._LEVEL * extent) & (np.abs(e.along[:, 2]) < .02)].sum())
L, Z = 2., 1.; level = joints._LEVEL * L
print(f'{tree.rstrip("/").split("/")[-1]}: bodies 2 m high, play up to 4 levels; gap in levels:'.ljust(70) + ' '.join(f'{g:4.2f}' for g in GAPS))
def told(name, two, whole, skin=False):
    got = []
    for g in GAPS:
        a, b = two(g * level); got.append(count(np.concatenate([a, b]), Z, L, np.r_[np.zeros(len(a), int), np.ones(len(b), int)] if skin else None) / whole)
    print(f'  {name:68s}' + ' '.join(f'{x:4.2f}' for x in got), flush=True)
R = .1; rim = lambda n: 2 * n * R * np.sin(np.pi / n)
for up, down in ((36, 36), (36, 48)):
    told(f'long cone on a tube, {up} and {down} sides', lambda g: (turned([(0, L), (R, Z + g), (0, Z + g)], up)[:, ::-1], turned([(0, Z), (R, Z), (R, 0), (0, 0)], down)[:, ::-1]), rim(up), True)
    told(f'cone of 45 degrees on a tube with a spike, {up} and {down} sides', lambda g: (turned([(0, L), (.01, Z + .09), (R, Z + g), (0, Z + g)], up)[:, ::-1], turned([(0, Z), (R, Z), (R, 0), (0, 0)], down)[:, ::-1]), rim(up))
W, H = .3, .2
told('roof with its ridge in the middle on a block, metal', lambda g: (prism([(0, Z + g), (W, Z + g), (W / 2, L)], H), prism([(0, 0), (W, 0), (W, Z), (0, Z)], H)), 2 * W + 2 * H, True)
told('block with chamfered foot on a block, metal', lambda g: (prism([(0, Z + g), (W, Z + g), (W - .1, Z + .1), (W - .1, L), (.1, L), (.1, Z + .1)], H), prism([(0, 0), (W, 0), (W, Z), (0, Z)], H)), 2 * H)
told('block on a block of another coating', lambda g: (prism([(0, Z + g), (W, Z + g), (W, L), (0, L)], H), prism([(0, 0), (W, 0), (W, Z), (0, Z)], H)), 2 * W + 2 * H, True)
told('the same, the lower block one level wider', lambda g: (prism([(0, Z + g), (W, Z + g), (W, L), (0, L)], H), prism([(-level, 0), (W + level, 0), (W + level, Z), (-level, Z)], H)), 2 * W + 2 * H, True)
