"""post_on_strips.py CHECKOUT [CHECKOUT ...] CSG=FOLDER [GHZ=1,3] [SIDES=24,48] [coated]: a nose cone, a tube and a boat tail in long strips, one triangle pair over the whole length of each, with a small post on one strip, as ONE solid. The long sides of the strips bend by 7.5 or 15 degrees and are no edges, with the post beside their middle or without it. The body in rows of triangles every 50 mm with the post as a solid of its own has to give the same.
Printed: the length of all sharp and joined edges times what they count, for both, and the levels within 30 dB of the peak that differ by more than 3 dB. coated: the tube has a coating of 377 ohm, so that a seam runs around each of its ends."""
import sys, os, subprocess, warnings; warnings.simplefilter('ignore')
import numpy as np
opt = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a); trees = [a for a in sys.argv[1:] if '=' not in a and a != 'coated']
if len(trees) > 1: sys.exit(max(subprocess.call([sys.executable, '-W', 'ignore', __file__, t, *(a for a in sys.argv[1:] if a not in trees)]) for t in trees))
tree = trees[0]; sys.path[:0] = [tree, tree + '/tools/GHOST', opt['CSG'], os.path.dirname(os.path.abspath(__file__))]
import manifold3d as m3
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
GHZ = [float(x) for x in opt.get('GHZ', '1,3').split(',')]; coated = 'coated' in sys.argv
L = [(0., 0.), (.07, 0.), (.1, .3), (.1, 1.4), (0., 1.9)]
def closed(t):
    t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-14]
    return t if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else t[:, ::-1]
def turned(line, n):
    b = 2 * np.pi * np.arange(n) / n; rings = [np.stack([r * np.cos(b), r * np.sin(b), np.full(n, z)], 1) for r, z in line]; j = np.roll(np.arange(n), -1)
    return closed(np.concatenate([x for one, two in zip(rings[:-1], rings[1:]) for x in (np.stack([one, one[j], two[j]], 1), np.stack([one, two[j], two], 1))]))
def rows(line, step):
    out = [line[0]]
    for p, q in zip(np.array(line), np.array(line[1:])): k = max(1, int(np.ceil(np.linalg.norm(q - p) / step))); out += [tuple(p + (q - p) * i / k) for i in range(1, k + 1)]
    return out
def solid(t):
    v, at = np.unique(np.round(t.reshape(-1, 3), 12), axis=0, return_inverse=True); s = m3.Manifold(m3.Mesh64(vert_properties=v, tri_verts=at.reshape(-1, 3).astype(np.uint64))); assert s.status() == m3.Error.NoError and s.volume() > 0; return s
def corners(s): m = s.to_mesh64(); return np.asarray(m.vert_properties)[:, :3][np.asarray(m.tri_verts).astype(int)]
def post(n, z, wide=.008, high=.03, long=.02):
    """In the middle of the strip at azimuth 180/n degrees, beside its sides."""
    t = np.pi / n; r = np.interp(z, [p[1] for p in L[1:]], [p[0] for p in L[1:]]); b = m3.Manifold.cube((high + .03, wide, long), True).translate((r + (high - .03) / 2, 0., z)); return b.rotate((0., 0., np.degrees(t)))
a = np.radians(np.arange(1., 180., 2.)); looks = np.concatenate([np.stack([np.sin(a) * np.cos(w), np.sin(a) * np.sin(w), np.cos(a)], 1) for w in (0., .7, np.pi / 2, 2.4)])
skin = lambda t: np.where((t[:, :, 2].min(axis=1) > .3 - 1e-9) & (t[:, :, 2].max(axis=1) < 1.4 + 1e-9), 1, 0) if coated else None
def look(t):
    s = MeshShape(t, skin=skin(t)); b = MeshBody(s, bounces=1); f = b.fields(looks, GHZ, workers=1, **(dict(impedance=np.array([[1.]])) if coated else {}))[:, :, :2]; counted = []
    for g in GHZ: e = b.edges_at(np.array([g])); counted.append(((e.share @ e.rungs)[:, 0] * e.length).sum())
    return f, counted
for n in [int(x) for x in opt.get('SIDES', '24,48').split(',')]:
    for name, z in (('no post', None), ('middle of the tail', .15), ('middle of the tube', .85), ('middle of the cone', 1.65), ('cone, nearer the tip', 1.8)):
        got = []
        s = solid(turned(L, n)); s = s if z is None else s + solid(corners(post(n, z))); assert len(s.decompose()) == 1; got.append(look(corners(s)))
        two = turned(rows(L, .05), n); got.append(look(two if z is None else np.concatenate([two, corners(post(n, z))])))
        (f, one), (g, many) = got; A, B = (20 * np.log10(np.abs(x) + 1e-12) for x in (f, g))
        for k, ghz in enumerate(GHZ):
            near = np.maximum(A, B)[:, k] > max(A[:, k].max(), B[:, k].max()) - 30; d = np.abs(A - B)[:, k]
            print(f'{tree.rstrip("/").split("/")[-1]}, {n} sides, {ghz:g} GHz{", tube coated" if coated else ""}: post {name:20s} edges count {one[k]:7.3f} m as one solid in long strips, {many[k]:7.3f} m as two in rows; {int((d[near] > 3).sum())} of {int(near.sum())} levels over 3 dB, most {d[near].max():.1f} dB', flush=True)
