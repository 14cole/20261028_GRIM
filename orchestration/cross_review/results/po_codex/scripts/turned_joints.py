"""turned_joints.py CHECKOUT SEED COUNT [GHZ=3,5,10] [own] [CSG=FOLDER] [show]: random rockets with two to six fins that stand on or in the tube, bare metal, all bounces.
Each is computed as it is and turned about its axis by a random angle together with the radar. The right answer is no difference at all. Levels within 30 dB of the peak of all looks,
at 0, 30 and 60 degrees from broadside toward the nose. Codex's thirteenth review, R6: where a fin touches a triangle of the tube at its farthest corner only, rounding decided whether that triangle
gets more rays. Rounding also chose which of two equally long sides of a triangle is halved. Pieces of a body with more than 20,000 of them share
their shadow rays by a grid that does not turn with the body; with `own` each has one of its own, and only rounding is left. With CSG the tube and its fins are ONE solid, so that they share corners;
FOLDER holds the library that forms the union: pip install --no-deps --target FOLDER manifold3d (used by this check only, not part of GRIM)."""
import os, sys, time
sys.dont_write_bytecode = True
tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); opt = dict(a.split('=') for a in sys.argv[4:] if '=' in a); ghz = np_ghz = [float(v) for v in opt.get('GHZ', '3,5,10').split(',')]
sys.path[:0] = [tree, tree + '/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation import mesh_estimate as m
from ghost_backend.assembly.line_expansion import _pol_unit_vectors


if 'own' in sys.argv: m._MAX_TRACED = 10 ** 9


def turned(line, n):
    a = 2 * np.pi * np.arange(n) / n; line = np.asarray(line, float); at = np.stack([line[:, None, 0] * np.cos(a), line[:, None, 0] * np.sin(a), np.repeat(line[:, 1:], n, 1)], -1)
    p, q = at[:-1], at[1:]; pn, qn = np.roll(p, -1, 1), np.roll(q, -1, 1); t = np.concatenate([np.stack([p, pn, qn], 2).reshape(-1, 3, 3), np.stack([p, qn, q], 2).reshape(-1, 3, 3)])
    t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-14]; return t if np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 else t[:, ::-1]


def fin(inner, outer, root, tip, sweep, low, thick):
    """A closed plate in the plane y = 0 from the radius ``inner`` to ``outer``."""
    one = np.array([[inner, low], [inner, low + root], [outer, low + root - sweep], [outer, low + root - sweep - tip]]); a = np.column_stack([one[:, 0], np.full(4, -thick / 2), one[:, 1]]); b = a + [0, thick, 0]; t = []
    for i in range(4): j = (i + 1) % 4; t += [(a[i], a[j], b[j]), (a[i], b[j], b[i])]
    t += [(a[0], a[2], a[1]), (a[0], a[3], a[2]), (b[0], b[1], b[2]), (b[0], b[2], b[3])]; t = np.array(t); return t if np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 else t[:, ::-1]


def in_one(parts):
    """The union of closed solids, which share no corners before."""
    sys.path.insert(0, opt['CSG']); import manifold3d as m3; whole = None
    for t in parts:
        v, at = np.unique(np.round(t.reshape(-1, 3), 12), axis=0, return_inverse=True); s = m3.Manifold(m3.Mesh64(vert_properties=v, tri_verts=at.reshape(-1, 3).astype(np.uint64))); assert s.status() == m3.Error.NoError and s.volume() > 0, s.status(); whole = s if whole is None else whole + s
    mesh = whole.to_mesh64(); return np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts)]


def about(angle): c, s = np.cos(angle), np.sin(angle); return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.]])


off, most, places, shared, begun = [], [], 0, 0, time.time()
for number in range(count):
    rng = np.random.default_rng([seed, number, 613]); L = rng.uniform(.8, 2.); R = L / rng.uniform(18, 30); nose = R * rng.uniform(2, 5); sides, rows = int(rng.integers(6, 19)) * 4, rng.uniform(.02, .06); fins = int(rng.integers(2, 7)); step = 2 * np.pi / sides
    line = [(0, L), *[(R * np.sin(np.pi / 2 * i / 8), L - nose + nose * np.cos(np.pi / 2 * i / 8)) for i in range(1, 9)]]; low = L - nose; line += [(R, low * (1 - i / max(1, round(low / rows)))) for i in range(1, max(1, round(low / rows)) + 1)] + [(0, 0)]
    inner = R * (1. if rng.random() < .5 and 'CSG' not in opt else rng.uniform(.7, .97)); plate = fin(inner, R + R * rng.uniform(1, 2.5), rng.uniform(.1, .25), rng.uniform(.05, .1), rng.uniform(0, .12), rng.uniform(0, .05), R * rng.uniform(.03, .1)); begin = rng.uniform(0, 6)
    parts = [turned(line, sides), *[plate @ about(begin + 2 * np.pi * i / fins) for i in range(fins)]]; body = in_one(parts) if 'CSG' in opt else np.concatenate(parts); a = np.radians(np.arange(0, 360, 10.) + rng.uniform(0, 10)); e = np.radians([0., 30., 60.]); a, e = (v.ravel() for v in np.meshgrid(a, e))
    looks = np.column_stack([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)]); turn = rng.uniform(0, 6); level = []
    for spin in (np.eye(3), about(turn)):
        mesh = m.MeshBody(m.MeshShape(body @ spin)); shared += mesh._cells is not None; level.append(20 * np.log10(np.abs(mesh.fields(looks @ spin, ghz, workers=1)[:, :, :2]) + 1e-12) + 10 * np.log10(4 * np.pi))
    strong = level[0] > level[0].max((0,), keepdims=True) - 30; apart = np.where(strong, np.abs(level[1] - level[0]), 0); off.append(apart.max((0, 2))); places += strong.sum(); most.append((apart > .5).sum())
    if 'show' in sys.argv: print(f'  {number}: {fins} fins, {sides} sides, ' + ('in one solid with' if 'CSG' in opt else 'on' if inner == R else 'in') + ' the tube: ' + ', '.join(f'{f:g} GHz {v:.2g} dB' for f, v in zip(ghz, off[-1])) + f'; {most[-1]} levels over 0.5 dB', flush=True)
off = np.array(off); print(f'{os.path.basename(tree)}, seed {seed}, {count} rockets, {time.time() - begun:.0f} s: turned with the radar, {sum(most)} of {places} levels change by more than 0.5 dB, in {np.count_nonzero(most)} rockets; most ' + ', '.join(f'{f:g} GHz {v:.2f} dB' for f, v in zip(ghz, off.max(0))) + f'; {(off.max(1) < 1e-6).sum()} rockets the same to a millionth of a dB; shared rays in {shared // 2}')
