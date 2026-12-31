"""NAME GHZ SIZE OUT.npy: a vehicle as an exact solid (round body from a spline, fins from their facets, joined by OpenCASCADE) with even triangles by gmsh, sides about SIZE wavelengths. Meters, axis z. Not the trial's mesher."""
import math, sys, numpy as np
import places; import gmsh, cad
def make(name, size_in, curved=True):
    line, fins = cad.build(name); line = [(r, z) for r, z in line]; g = gmsh.model.occ; gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.model.add('v')
    # the outline: smooth nose as a spline, the rest as straight pieces
    corner = [0]; 
    for i in range(1, len(line) - 1):
        a, b, c = (np.array(line[j]) for j in (i - 1, i, i + 1)); u, v = b - a, c - b
        if u @ v < math.cos(math.radians(12)) * np.linalg.norm(u) * np.linalg.norm(v) or max(np.linalg.norm(v), np.linalg.norm(u)) > 5 * min(np.linalg.norm(u), np.linalg.norm(v)): corner.append(i)
    corner.append(len(line) - 1); p = [g.addPoint(r, 0, z) for r, z in line]; w = []
    for a, b in zip(corner, corner[1:]): w.append(g.addSpline(p[a:b + 1]) if b - a > 1 else g.addLine(p[a], p[b]))
    w.append(g.addLine(p[-1], p[0])); f = g.addPlaneSurface([g.addCurveLoop(w)]); v = g.revolve([(2, f)], 0, 0, 0, 0, 0, 1, 2 * math.pi); body = [x for x in v if x[0] == 3]; tools = []
    for t in fins:
        q, n = np.unique(np.round(t.reshape(-1, 3), 9), axis=0, return_inverse=True); n = n.reshape(-1, 3); pt = [g.addPoint(*x) for x in q]; ln = {}; faces = []
        # facets in one plane are one face
        nn = np.cross(q[n[:, 1]] - q[n[:, 0]], q[n[:, 2]] - q[n[:, 0]]); nn /= np.linalg.norm(nn, axis=1)[:, None]; dd = (nn * q[n[:, 0]]).sum(1); left = list(range(len(n))); groups = []
        while left: k = left[0]; same = [j for j in left if nn[j] @ nn[k] > 1 - 1e-10 and abs(dd[j] - dd[k]) < 1e-7]; groups.append(same); left = [j for j in left if j not in same]
        for s in groups:
            e = [(n[j][i], n[j][(i + 1) % 3]) for j in s for i in range(3)]; rim = {a: b for a, b in e if (b, a) not in e}; at = start = next(iter(rim)); loop = []
            while True:
                b = rim[at]; key = (min(at, b), max(at, b)); ln.setdefault(key, None); ln[key] = ln[key] or g.addLine(pt[key[0]], pt[key[1]]); loop.append(ln[key] if at < b else -ln[key]); at = b
                if at == start: break
            faces.append(g.addPlaneSurface([g.addCurveLoop(loop)]))
        tools.append((3, g.addVolume([g.addSurfaceLoop(faces)])))
    if tools: g.fuse(body, tools)
    g.synchronize(); vol = gmsh.model.getEntities(3); mass = sum(g.getMass(3, x[1]) for x in vol); keep = gmsh.model.getBoundary(vol, oriented=False); keep = {x[1] for x in keep}
    for k, x in {'Mesh.MeshSizeMin': size_in * .999, 'Mesh.MeshSizeMax': size_in, 'Mesh.MeshSizeExtendFromBoundary': 0, 'Mesh.MeshSizeFromPoints': 0, 'Mesh.Algorithm': 6, 'Mesh.MeshSizeFromCurvature': 0}.items(): gmsh.option.setNumber(k, x)
    gmsh.model.mesh.generate(2); tag, xyz, _ = gmsh.model.mesh.getNodes(); xyz = xyz.reshape(-1, 3); at = np.zeros(int(tag.max()) + 1, int); at[tag.astype(int)] = np.arange(len(tag)); t = []
    for x in keep:
        kinds, _, nodes = gmsh.model.mesh.getElements(2, x)
        for k, n in zip(kinds, nodes):
            if k == 2: t.append(xyz[at[n.astype(int)]].reshape(-1, 3, 3))
    gmsh.finalize(); return np.concatenate(t), len(vol), mass
if __name__ == '__main__':
    name, ghz, size, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; lam = 299792458. / ghz / 1e9 / .0254; t, nv, mass = make(name, size * lam)
    l = np.linalg.norm(t - np.roll(t, 1, 1), axis=2); ar = .5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); q = 4 * 3 ** .5 * ar / (l ** 2).sum(1); p, f = np.unique(np.round(t.reshape(-1, 3), 7), axis=0, return_inverse=True); f = f.reshape(-1, 3); e, n = np.unique(np.sort(np.stack([f, np.roll(f, -1, 1)], 2).reshape(-1, 2), 1), axis=0, return_counts=True)
    print(name, nv, 'solid,', len(t), 'triangles,', len(e), 'sides, open', (n != 2).sum(), '; sides max %.3f median %.3f min %.4f wavelengths' % (l.max() / lam, np.median(l) / lam, l.min() / lam), 'shape 1%%: %.2f median %.2f' % (np.quantile(q, .01), np.median(q)), 'volume %.1f' % mass, 'area %.0f in2' % ar.sum()); np.save(out, t * .0254)
