"""Frequency-dependent, surface-constrained isotropic triangle remeshing."""
from __future__ import annotations

import numpy as np

from .native import project, independent
from .topology import Mesh, norm, unit, normals, edge_index, check, priority


def dot(a, b):
    return np.sum(a*b, axis=-1)


def _edges(mesh):
    e, order, off = edge_index(mesh.faces)
    return e, order, off, np.diff(off)


def _feature_edges(mesh, angle):
    e, order, off, degree = _edges(mesh)
    n = normals(mesh.triangles)
    a, b = order[off[:-1]]//3, order[off[1:]-1]//3
    return e[(degree!=2) | (dot(n[a], n[b]) < np.cos(np.deg2rad(angle))) |
             (mesh.block[a]!=mesh.block[b])]


def cone_tips(mesh, lines=None):
    """Isolated angular deficits, excluding edges already treated as features."""
    if lines is None:
        lines = _feature_edges(mesh, 24.)
    t = mesh.triangles
    edges = unit(np.roll(t, -1, axis=1)-t)
    angle = np.arccos(np.clip(-dot(edges, np.roll(edges, 1, axis=1)), -1, 1))
    sums = np.bincount(mesh.faces.ravel(), weights=angle.ravel(), minlength=len(mesh.points))
    sharp = (sums>0.) & (sums<np.deg2rad(300.))
    sharp[lines.ravel()] = False
    return mesh.points[sharp]


def _flags(p, lines, corner_angle, anchors):
    fixed = np.zeros(len(p), bool)
    on = np.zeros(len(p), bool)
    if len(lines):
        k = np.bincount(lines.ravel(), minlength=len(p))
        on = k>0
        fixed = on & (k!=2)
        direction = unit(p[lines[:, 1]]-p[lines[:, 0]])
        d = np.zeros_like(p)
        np.add.at(d, lines[:, 0], direction)
        np.add.at(d, lines[:, 1], -direction)
        fixed |= norm(d)>2*np.sin(np.deg2rad(corner_angle)/2)
    if len(anchors):
        from scipy.spatial import cKDTree
        dist, location = cKDTree(p).query(anchors)
        fixed[location[dist==0]] = True
        on |= fixed
    return on, fixed


def _split(mesh, lines, size):
    """Red-green subdivision, taking the shorter diagonal on two-edge splits."""
    p, f = mesh.points, mesh.faces
    e, order, off, degree = _edges(mesh)
    long = norm(p[e[:, 0]]-p[e[:, 1]]) > 1.38*np.minimum(size[e[:, 0]], size[e[:, 1]])
    if not long.any():
        return mesh, lines, 0
    return split_marked(mesh, lines, e, order, degree, long)


def split_marked(mesh, lines, e, order, degree, long):
    """Subdivide selected indexed edges once, sharing midpoints across all faces."""
    p, f = mesh.points, mesh.faces
    m = np.full(len(e), -1, int)
    m[long] = len(p)+np.arange(long.sum())
    p = np.vstack([p, p[e[long]].mean(1)])
    midway = np.empty(f.size, int)
    midway[order] = np.repeat(m, degree)
    mids = midway.reshape(-1, 3)
    codes = (mids>=0) @ np.array([1, 2, 4])
    faces, tags = [], []
    for code in range(8):
        ids = np.flatnonzero(codes==code)
        if not len(ids):
            continue
        k = {1: 0, 2: 1, 4: 2, 3: 2, 5: 1, 6: 0}.get(code, 0)
        a, b, c = np.roll(f[ids], -k, axis=1).T
        x, y, z = np.roll(mids[ids], -k, axis=1).T
        if code==0:
            pieces = [(a, b, c)]
        elif code==7:
            pieces = [(a, z, y), (b, x, z), (c, y, x), (x, y, z)]
        elif code in (1, 2, 4):
            pieces = [(a, b, x), (a, x, c)]
        else:
            first = norm(p[b]-p[y])<=norm(p[c]-p[z])
            pieces = [(a, z, y), (b, c, np.where(first, y, z)),
                      (z, np.where(first, b, c), y)]
        for sub in pieces:
            faces.append(np.column_stack(sub))
            tags.append(mesh.block[ids])
    if len(lines):
        base = np.int64(len(p))
        lookup = e[:, 0]*base+e[:, 1]
        mid = m[np.searchsorted(lookup, lines[:, 0]*base+lines[:, 1])]
        cut = mid>=0
        lines = np.vstack([lines[~cut], np.column_stack([lines[cut, 0], mid[cut]]),
                           np.column_stack([lines[cut, 1], mid[cut]])])
    return Mesh(p, np.vstack(faces), np.concatenate(tags), mesh.notes), lines, int(long.sum())


def _valid(p, f, q, threshold=.08):
    a, b, c = p[f].transpose(1, 0, 2)
    before = np.cross(b-a, c-a)
    a, b, c = q[f].transpose(1, 0, 2)
    after = np.cross(b-a, c-a)
    return dot(before, after)>threshold*norm(before)*np.maximum(norm(before), norm(after))


def _collapse(mesh, lines, size, corner_angle, anchors):
    """Collapse disjoint short edges only when the link and normal tests pass."""
    p, f = mesh.points, mesh.faces
    e, order, off, degree = _edges(mesh)
    on, fixed = _flags(p, lines, corner_angle, anchors)
    a, b = e.T
    length = norm(p[a]-p[b])
    ratio = length/np.minimum(size[a], size[b])
    # Keep constrained curves separate, even when they are very close.
    can = ~(fixed[a]&fixed[b])
    if len(lines):
        base = np.int64(len(p))
        marked = np.zeros(len(e), bool)
        marked[np.searchsorted(a*base+b, lines[:, 0]*base+lines[:, 1])] = True
        can &= ~(on[a]&on[b]) | marked
        can &= ~marked | (degree<=2)
    select = np.flatnonzero((ratio<.68) & can & (degree<=2))
    if not len(select):
        return mesh, lines, 0
    i, j = e[select].T
    # Link condition via sparse adjacency. Reject pinches and tetrahedron collapses.
    from scipy.sparse import csr_matrix
    adj = csr_matrix((np.ones(2*len(a), np.int32), (np.r_[a, b], np.r_[b, a])), shape=(len(p), len(p)))
    links = np.asarray(adj[i].multiply(adj[j]).sum(1)).ravel()
    valence = np.diff(adj.indptr)
    select = select[(links==degree[select]) & (valence[i]+valence[j]>2*degree[select]+2)]
    if not len(select):
        return mesh, lines, 0
    select = select[priority(ratio[select])]
    pairs = e[select]
    u, v = pairs[independent(pairs, adj)].T
    change = (on[v]&~on[u]) | fixed[v]
    u, v = np.where(change, v, u), np.where(change, u, v)
    q = p.copy()
    move = ~fixed[u] & (on[u]==on[v])
    q[u[move]] = (p[u[move]]+p[v[move]])/2
    q[v] = q[u]
    remap = np.arange(len(p))
    remap[v] = u
    new = remap[f]
    dying = (new==np.roll(new, 1, 1)).any(1)
    invalid = np.zeros(len(p), bool)
    invalid[f[~dying & ~_valid(p, f, q)]] = True
    rejected = invalid[u]|invalid[v]
    q[u[rejected]], q[v[rejected]] = p[u[rejected]], p[v[rejected]]
    remap[v[rejected]] = v[rejected]
    new = remap[f]
    alive = (new!=np.roll(new, 1, 1)).all(1)
    if alive.all():
        return mesh, lines, 0
    if not alive.any():
        raise ValueError("Mesh is too coarse to retain an entire component")
    used, ids = np.unique(new[alive], return_inverse=True)
    if len(lines):
        lines = np.sort(remap[lines], axis=1)
        lines = lines[lines[:, 0]!=lines[:, 1]]
        lines = np.unique(np.searchsorted(used, lines), axis=0)
        if np.any(lines>=len(used)):
            raise ValueError("Mesh collapse lost a constrained line")
    return Mesh(q[used], ids.reshape(-1, 3), mesh.block[alive], mesh.notes), lines, int((~rejected).sum())


def _quality(a, b, c):
    u, v = b-a, c-a
    return norm(np.cross(u, v))/np.maximum(dot(u, u)+dot(v, v)-dot(u, v), 1.e-100)


def _flip(mesh, lines):
    """Swap a maximal subset of diagonals increasing the lesser triangle quality."""
    p, f = mesh.points, mesh.faces
    e, order, off, degree = _edges(mesh)
    base = np.int64(len(p))
    keys = e[:, 0]*base+e[:, 1]
    can = degree==2
    if len(lines):
        can[np.searchsorted(keys, lines[:, 0]*base+lines[:, 1])] = False
    left, right = order[off[:-1][can]], order[off[:-1][can]+1]
    i, j = left//3, right//3
    a, b, c = (f[i, (left+k)%3] for k in (0, 1, 2))
    d = f[j, right%3]
    opposite = (f[j, (right+1)%3]==c)&(f[j, (right+2)%3]==b)
    pa, pb, pc, pd = p[a], p[b], p[c], p[d]
    before = np.minimum(_quality(pa, pb, pc), _quality(pd, pc, pb))
    after = np.minimum(_quality(pa, pb, pd), _quality(pa, pd, pc))
    normal = np.cross(pb-pa, pc-pa)+np.cross(pc-pd, pb-pd)
    n1, n2 = np.cross(pb-pa, pd-pa), np.cross(pd-pa, pc-pa)
    good = (dot(n1, n2)>.8*norm(n1)*norm(n2)) & (dot(normal, n1)>0) & (dot(normal, n2)>0)
    improve = np.flatnonzero((after>before*1.02)&opposite&good)
    newkey = np.minimum(a, d)*base+np.maximum(a, d)
    improve = improve[~np.isin(newkey[improve], keys)]
    if not len(improve):
        return 0
    improve = improve[priority((before-after)[improve])]
    _, once = np.unique(newkey[improve], return_index=True)
    improve = improve[np.sort(once)]
    rank = np.arange(len(improve))
    best = np.full(len(f), len(f)*3)
    np.minimum.at(best, i[improve], rank)
    np.minimum.at(best, j[improve], rank)
    q = improve[(best[i[improve]]==rank)&(best[j[improve]]==rank)]
    f[i[q]] = np.column_stack([a[q], b[q], d[q]])
    f[j[q]] = np.column_stack([a[q], d[q], c[q]])
    return len(q)


def _relax(mesh, lines, cad, boundary, corner_angle, anchors):
    p, f = mesh.points, mesh.faces
    on, fixed = _flags(p, lines, corner_angle, anchors)
    s = np.zeros_like(p)
    k = np.zeros(len(p))
    for pair, take in ((f[:, [0, 1]], ~on), (f[:, [1, 2]], ~on), (f[:, [2, 0]], ~on), (lines, on)):
        for i in range(2):
            a, b = pair[:, i], pair[:, 1-i]
            keep = take[a]
            np.add.at(s, a[keep], p[b[keep]]-p[a[keep]])
            np.add.at(k, a[keep], 1.)
    q = p+.55*s/np.maximum(k, 1)[:, None]
    normal = np.zeros_like(p)
    np.add.at(normal, f.ravel(), np.repeat(normals(mesh.triangles), 3, axis=0))
    # Project back to the same CAD skin. Limit jumps across narrow gaps.
    for mask, original in ((~on, cad), (on&~fixed, boundary)):
        if mask.any():
            trial = q[mask]
            snapped = project(original, trial, normal[mask] if original is cad else None)[0]
            # The projection should never move farther than the relaxation itself.
            q[mask] = snapped
    q[fixed] = p[fixed]
    for _ in range(4):
        fail = ~_valid(p, f, q)
        if not fail.any():
            mesh.points = q
            return
        q[f[fail]] = p[f[fail]]


def target_sizes(p, h, boundary, ratio, anchors):
    cap = np.full(len(p), h)
    if len(anchors):
        from scipy.spatial import cKDTree
        cap = np.minimum(cap, .14*h+.21*cKDTree(anchors).query(p)[0])
    if ratio>=1 or not len(boundary):
        return cap
    q, _ = project(boundary, p)
    return np.minimum(cap, ratio*h+.65*norm(p-q))


def remesh(original, h, *, grading=.8, crease=24., corner=26., rounds=6,
           max_faces=300000, cancel=None,refinement=None,pinned=None):
    """Uniform target h (m) with optional linear grading near features."""
    if not (0<h<np.inf and .15<=grading<=1):
        raise ValueError("Specify positive target spacing and grading between 0.15 and 1")
    mesh = Mesh(original.points.copy(), original.faces.copy(), original.block.copy(), original.notes.copy())
    cad = original.triangles
    lines = _feature_edges(original, crease)
    anchors = cone_tips(original, lines)
    protected = anchors if pinned is None else np.vstack([anchors,pinned])
    boundary = original.points[lines[:, [0, 1, 1]]]
    def targets(p):
        cap = target_sizes(p,h,boundary,grading,anchors)
        return cap if refinement is None else np.minimum(cap,refinement(p))
    check(cancel)
    for cycle in range(rounds+24):
        check(cancel)
        size = targets(mesh.points)
        mesh, lines, splits = _split(mesh, lines, size)
        if len(mesh.faces)>max_faces:
            raise ValueError(f"Meshing would exceed {max_faces} triangles. Check units and frequency")
        if splits:
            if cycle<20 and norm(np.roll(mesh.triangles, -1, 1)-mesh.triangles).max()>3*h:
                _flip(mesh, lines)
                continue
        for _ in range(8 if rounds>=5 else 3):
            check(cancel)
            size = targets(mesh.points)
            mesh, lines, removed = _collapse(mesh, lines, size, corner, protected)
            if not removed:
                break
        for _ in range(3):
            if not _flip(mesh, lines):
                break
        _relax(mesh, lines, cad, boundary, corner, protected)
        rounds -= 1
        if rounds<=0:
            break
    return mesh


def fit_surface(mesh, original, symmetry, h, cancel=None,clearance=None):
    """Reduce the mean signed chord error on curved patches.

    Fit a small displacement per vertex to the normal offsets at three
    interior test points per triangle. Flat adjacent faces pin the normal
    on their own side of a crease. Average across geometric orbits to
    prevent CAD roundoff from breaking exact discrete symmetry.
    """
    from scipy.spatial import cKDTree
    p, f = mesh.points, mesh.faces
    cad = original.triangles
    op = list(symmetry.transforms())
    tree = cKDTree(p)
    remaps = []
    for transform in op[1:]:
        dist, image = tree.query((p-symmetry.center)@transform.T+symmetry.center)
        if dist.max()>mesh.size*1.e-9:
            raise ValueError("Remeshing lost a symmetry plane")
        remaps.append((image, transform))
    initial = p.copy()
    cap = .045*h
    if clearance is not None:
        bound = clearance.motion(p)
        cap = np.minimum(cap,bound)
        for image,_ in remaps:
            cap = np.minimum(cap,bound[image])
    for _ in range(2):
        check(cancel)
        t = p[f]
        n = normals(t)
        x = ((np.eye(3)/2+1/6)@t).reshape(-1, 3)
        matched, _ = project(cad, x, np.repeat(n, 3, axis=0))
        delta = dot((matched-x).reshape(-1, 3, 3).mean(1), n)
        weights = norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]))
        lhs = np.zeros((len(p), 3, 3))
        rhs = np.zeros_like(p)
        mat = weights[:, None, None]*(n[:, :, None]*n[:, None, :]+.05*np.eye(3))
        b = (delta*weights)[:, None]*n
        for i in range(3):
            np.add.at(lhs, f[:, i], mat)
            np.add.at(rhs, f[:, i], b)
        shift = np.linalg.solve(lhs, rhs[..., None])[..., 0]
        total = shift.copy()
        for image, transform in remaps:
            total += shift[image] @ transform
        d = p-initial+total/len(op)
        q = initial + d*np.minimum(1., cap/np.maximum(norm(d), 1.e-100))[:, None]
        if not _valid(p, f, q, .5).all():
            break
        p = q
    return Mesh(p, f, mesh.block, mesh.notes.copy())
