"""NAME GHZ SIZE: the same vehicle in full wave as one skin and as separate solids that go into each other (body, each fin), as many meshes are drawn. My own solver."""
import sys, numpy as np
import places; import gm, cad, mom
from looks import looks_of, az, el, TURN, dB
name, ghz, size = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); lam = 299792458. / ghz / 1e9 / .0254; line, fins = cad.build(name)
one = gm.make(name, size * lam)[0]; parts = []
cad.build = lambda _: (line, []); parts.append(gm.make(name, size * lam)[0])
import gmsh
def solid(t, h):
    g = gmsh.model.occ; gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.model.add('f'); q, n = np.unique(np.round(t.reshape(-1, 3), 9), axis=0, return_inverse=True); n = n.reshape(-1, 3); pt = [g.addPoint(*x) for x in q]; ln = {}; faces = []
    for x in n:
        loop = []
        for a, b in zip(x, np.roll(x, -1)): key = (min(a, b), max(a, b)); ln[key] = ln.get(key) or g.addLine(pt[key[0]], pt[key[1]]); loop.append(ln[key] if a < b else -ln[key])
        faces.append(g.addPlaneSurface([g.addCurveLoop(loop)]))
    g.synchronize()
    for k, x in {'Mesh.MeshSizeMin': h * .999, 'Mesh.MeshSizeMax': h, 'Mesh.MeshSizeExtendFromBoundary': 0, 'Mesh.MeshSizeFromPoints': 0, 'Mesh.Algorithm': 6}.items(): gmsh.option.setNumber(k, x)
    gmsh.model.mesh.generate(2); tag, xyz, _ = gmsh.model.mesh.getNodes(); at = np.zeros(int(tag.max()) + 1, int); at[tag.astype(int)] = np.arange(len(tag)); k, _, e = gmsh.model.mesh.getElements(2); out = xyz.reshape(-1, 3)[at[e[list(k).index(2)].astype(int)]].reshape(-1, 3, 3); gmsh.finalize(); v = np.einsum('ti,ti->', out[:, 0], np.cross(out[:, 1], out[:, 2])); return out if v > 0 else out[:, ::-1]
parts += [solid(f, size * lam) for f in fins]; many = np.concatenate(parts); d, v, h = looks_of(az, el); F = {}
for k, t in (('one skin', one), ('body and fins as separate solids', many), ('the bare body', parts[0])):
    m = mom.Mom(t * .0254, ghz, threads=2, most=16000); F[k] = dB(m.fields(d @ TURN.T, v @ TURN.T, h @ TURN.T)); print(k, m.N, 'unknowns, open sides', m.open, flush=True)
near = np.repeat(az[:, None] <= 30, 2, 1)
for k in list(F)[1:]: e = np.abs(F[k] - F['one skin']); print(f'{name} {ghz:g} GHz, {k} against one skin: within 1 / 3 dB {100 * (e <= 1).mean():.1f} / {100 * (e <= 3).mean():.1f}%, near the nose {100 * (e[near] <= 1).mean():.1f} / {100 * (e[near] <= 3).mean():.1f}%, most {e.max():.1f} dB, average {(F[k] - F["one skin"]).mean():+.2f} dB')
