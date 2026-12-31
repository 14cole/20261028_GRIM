"""NAME SIDES OUT.npy: a missile as a CAD program exports it: a round body with long strips, each wing and fin a solid of 12 triangles that goes into the body, joined to one solid (manifold3d, used here only)."""
import math, sys, numpy as np
import places; import manifold3d as mf
from GRIM_Backend.tests.test_assembly_mesh import round_mesh
def ogive(R, length, tip, blunt=0., n=18):
    s = np.linspace(0, 1, n + 1)
    if blunt: s = 1 - np.cos(s * math.pi / 2); r = R * np.sqrt(np.clip(1 - (1 - s) ** 2, 0, 1))
    else: rho = (R * R + length * length) / (2 * R); r = np.sqrt(rho * rho - (length * (1 - s)) ** 2) + R - rho
    r[0] = 0; r[-1] = R; return [(float(a), float(tip - length * b)) for a, b in zip(r, s)]
def fin(R, root, tip, span, sweep, back, thick, turn):
    """As in vehicles.py: sharp front and rear edges, along x at 0 degrees, nose toward +y. Here in the frame along the axis: x, y (nose), z -> z, x, y."""
    inner = .6 * R; full = R + span; k = math.tan(math.radians(sweep)); le = lambda x: back + root - (x - R) * k; te_tip = le(full) - tip; te = lambda x: back + (x - R) / span * (te_tip - back); s = []
    for x in (inner, full):
        a, b = le(x), te(x); c = a - b; h = thick / 2 * (1 if x < R else max(tip / root, .35)); s.append([(x, y, z) for y, z in [(a, 0), (a - .25 * c, h), (b + .25 * c, h), (b, 0), (b + .25 * c, -h), (a - .25 * c, -h)]])
    s = np.array(s); a, b = s; t = []
    for i in range(6): j = (i + 1) % 6; t += [(a[i], a[j], b[j]), (a[i], b[j], b[i])]
    for i in range(1, 5): t += [(a[0], a[i + 1], a[i]), (b[0], b[i], b[i + 1])]
    t = np.array(t); v = np.einsum('ti,ti->', t[:, 0], np.cross(t[:, 1], t[:, 2])); t = t if v > 0 else t[:, ::-1]; w = math.radians(turn); c, d = math.cos(w), math.sin(w); x, y, z = t[..., 0], t[..., 1], t[..., 2]; x, z = c * x - d * z, d * x + c * z; return np.stack([z, x, y], -1)
def slab(a, b, c, d, r0, r1, thick, turn):
    """Flat fin with square edges: root from a to b, tip from c to d along the axis, r0 inside the body to r1."""
    h = thick / 2; s = np.array([[(r0, y, h * k) for y, k in ((b, -1), (b, 1), (a, 1), (a, -1))], [(r1, y, h * k) for y, k in ((d, -1), (d, 1), (c, 1), (c, -1))]]); a, b = s; t = []
    for i in range(4): j = (i + 1) % 4; t += [(a[i], a[j], b[j]), (a[i], b[j], b[i])]
    t += [(a[0], a[2], a[1]), (a[0], a[3], a[2]), (b[0], b[1], b[2]), (b[0], b[2], b[3])]
    t = np.array(t); v = np.einsum('ti,ti->', t[:, 0], np.cross(t[:, 1], t[:, 2])); t = t if v > 0 else t[:, ::-1]; w = math.radians(turn); c, d = math.cos(w), math.sin(w); x, y, z = t[..., 0], t[..., 1], t[..., 2]; x, z = c * x - d * z, d * x + c * z; return np.stack([z, x, y], -1)
X, PLUS = (45, 135, 225, 315), (0, 90, 180, 270)
def build(name):
    if name == 'cruciform': return ogive(3.5, 20, 100) + [(3.5, 0), (0, 0)], [fin(3.5, 22, 5, 9, 60, 38, .35, a) for a in X] + [fin(3.5, 9, 5, 7, 30, 1, .3, a) for a in X]
    if name == 'canards': return ogive(3, 3, 84, blunt=1) + [(3, 0), (0, 0)], [fin(3, 5, 2.5, 4, 35, 66, .25, a) for a in PLUS] + [fin(3, 11, 7, 8, 25, 1, .3, a) for a in PLUS]
    if name == 'cruise': return ogive(4, 9, 96, blunt=1) + [(4, 10), (2.8, 0), (0, 0)], [fin(4, 8, 6, 20, 5, 46, .5, a) for a in (0, 180)] + [fin(4, 8, 5, 8, 25, 11, .3, a) for a in PLUS]
    if name == 'codex': # the 96 x 8 in rocket of Codex's trial; the root is taken inward along the line from tip to root
        k = lambda q: (2 + (2 - .667) * q, 8 + (8 - 3.667) * q); q = .5; a, b = k(q); return ogive(4, 24, 96) + [(4, 10), (8 / 3, 0), (0, 0)], [slab(a, b, .667, 3.667, 3.4 - 3 * q, 3.4 + 3, .197, w) for w in (12, 102, 192, 282)]
def solid(t):
    p, f = np.unique(np.round(t.reshape(-1, 3), 9), axis=0, return_inverse=True); m = mf.Manifold(mf.Mesh64(vert_properties=p, tri_verts=f.reshape(-1, 3).astype(np.uint64))); assert m.status() == mf.Error.NoError, m.status(); return m
def cad(name, sides):
    line, fins = build(name); m = solid(round_mesh(line, sides))
    if name: 
        for f in fins: m = m + solid(f)
    q = m.to_mesh64(); return np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts).astype(int)] * .0254, len(fins)
if __name__ == '__main__':
    t, n = cad(sys.argv[1], int(sys.argv[2])); l = np.linalg.norm(t - np.roll(t, 1, 1), axis=2) / .0254; print(sys.argv[1], len(t), 'triangles, longest side %.1f in' % l.max(), 'volume %.1f in3' % (np.einsum('ti,ti->', t[:, 0], np.cross(t[:, 1], t[:, 2])) / 6 / .0254 ** 3)); np.save(sys.argv[3], t)
