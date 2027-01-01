"""Surface topology, orientation and geometric intersection checks in meters."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

import numpy as np
from scipy.spatial import cKDTree


def check(cancel):
    if cancel is not None and cancel():
        raise InterruptedError("Full-wave calculation canceled")


def norm(a):
    return np.sqrt(np.sum(a*a, axis=-1))


def priority(keys):
    """Use the sorted geometric edge or vertex ID to break equal priorities.

    NumPy quicksort breaks ties differently across CPU dispatch targets.
    A different independent collapse set changes subsequent current bases.
    """
    return np.argsort(keys,kind="stable")


def unit(a):
    length = norm(a)
    if np.any(length == 0):
        raise ValueError("Degenerate face or zero vector in geometry")
    return a/length[..., None]


def normals(t):
    return unit(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]))


def signed_volume(t):
    a, b, c = (t-t[0, 0]).transpose(1, 0, 2)
    return np.einsum('ij,ij->', a, np.cross(b, c))/6


def edge_index(f):
    """Undirected edges and side numbers. Local side i opposes vertex i."""
    a = f[:, [1, 2, 0]].ravel()
    b = f[:, [2, 0, 1]].ravel()
    base = np.int64(f.max())+1
    key = np.minimum(a, b)*base+np.maximum(a, b)
    order = np.argsort(key, kind="stable")
    offsets = np.r_[0, np.where(np.diff(key[order]))[0]+1, len(a)]
    unique = key[order[offsets[:-1]]]
    return np.column_stack(divmod(unique, base)), order, offsets


@dataclass
class Mesh:
    points: np.ndarray
    faces: np.ndarray
    block: np.ndarray
    notes: list[str] = field(default_factory=list)
    joined: bool = False

    @property
    def triangles(self):
        return self.points[self.faces]

    @property
    def size(self):
        return float(np.ptp(self.points, axis=0).max())


def index(t, block=None, weld=None):
    """Weld only small clusters. A chain cannot close a gap larger than weld."""
    t = np.asarray(t, float)
    if t.ndim != 3 or t.shape[1:] != (3, 3) or not len(t) or not np.isfinite(t).all():
        raise ValueError("Expected finite triangles of shape (count, 3, 3)")
    block = np.zeros(len(t), int) if block is None else np.asarray(block, int)
    if block.shape != (len(t),) or block.min() < 0:
        raise ValueError("Every triangle needs a nonnegative block index")
    p, ids = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    size = float(np.ptp(p, axis=0).max())
    if not size > 0:
        raise ValueError("Mesh has no extent")
    tol = size*1.e-10 if weld is None else float(weld)
    if not 0 <= tol < size*.01:
        raise ValueError("Weld tolerance must be nonnegative and below one percent of the span")
    if np.max(np.abs(p))*np.finfo(float).eps > size*1.e-9:
        raise ValueError("The origin is too distant to resolve the mesh. Recenter the coordinates")
    pairs = cKDTree(p).query_pairs(tol, output_type='ndarray')
    notes = []
    f = ids.reshape(-1, 3)
    if len(pairs):
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        adjacency = coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(p), len(p)))
        count, group = connected_components(adjacency, directed=False)
        sort = priority(group)
        starts = np.r_[0, np.cumsum(np.bincount(group))]
        for i in np.where(np.diff(starts)>2)[0]:
            members = p[sort[starts[i]:starts[i+1]]]
            if len(members) > 256 or norm(members[:, None]-members).max()>tol:
                raise ValueError("Ambiguous weld chain. Reduce the weld tolerance")
        notes.append(f"Welded {len(p)-count} near-coincident vertices within {tol:g} m")
        p = p[sort[starts[:-1]]]
        f = group[f]
    a, b, c = p[f].transpose(1, 0, 2)
    if np.any(norm(np.cross(b-a, c-a)) < size**2*1e-18):
        raise ValueError("Zero-area or collapsed triangle. Repair the mesh or reduce the weld tolerance")
    _, keep, group = np.unique(np.sort(f, axis=1), axis=0, return_index=True, return_inverse=True)
    if len(keep) != len(f):
        if not np.array_equal(block[keep[group.ravel()]], block):
            raise ValueError("Coincident faces disagree about their material blocks")
        notes.append(f"Removed {len(f)-len(keep)} duplicate triangles")
        keep.sort()
        f, block = f[keep], block[keep]
    return Mesh(p, f, block.copy(), notes)


def orient(mesh, allow_open=False, junctions=False):
    """Propagate winding across two-face edges and return patches and closure flags."""
    f = mesh.faces
    edges, order, offsets = edge_index(f)
    degree = np.diff(offsets)
    if np.any(degree>2) and not junctions:
        raise ValueError("More than two faces share an edge. Declare a sheet junction or separate the solids")
    if np.any(degree==1) and not allow_open:
        raise ValueError("Open rim or missing triangle. Declare an open sheet explicitly or close the solid")
    pairs = order[offsets[:-1][degree==2, None]+np.arange(2)]
    way = (f[:, [1, 2, 0]]<f[:, [2, 0, 1]]).ravel()
    flip = way[pairs[:, 0]] == way[pairs[:, 1]]
    adj = [[] for _ in f]
    for (a, b), rev in zip((pairs//3).tolist(), flip.tolist()):
        adj[a].append((b, rev))
        adj[b].append((a, rev))
    part = np.full(len(f), -1)
    reverse = np.zeros(len(f), bool)
    closed = []
    for seed in range(len(f)):
        if part[seed] >= 0:
            continue
        name = len(closed)
        part[seed] = name
        todo = deque([seed])
        component = []
        boundary = False
        while todo:
            i = todo.popleft()
            component.append(i)
            boundary |= len(adj[i]) < 3
            for j, invert in adj[i]:
                parity = reverse[i] ^ invert
                if part[j] == -1:
                    part[j], reverse[j] = name, parity
                    todo.append(j)
                elif reverse[j] != parity:
                    raise ValueError("Nonorientable surface. Check twisted seams and duplicate faces")
        closed.append(not boundary)
        if not boundary:
            idx = np.array(component)
            local = f[idx].copy()
            local[reverse[idx]] = local[reverse[idx], ::-1]
            t = mesh.points[local]
            volume = signed_volume(t)
            if abs(volume) < 1e-14*np.ptp(t.reshape(-1, 3), axis=0).max()**3:
                raise ValueError("A closed component has vanishing signed volume")
            if volume < 0:
                reverse[idx] ^= True
    if np.any(reverse):
        mesh.notes.append(f"Reoriented {int(reverse.sum())} triangles")
        mesh.faces = f.copy()
        mesh.faces[reverse] = f[reverse, ::-1]
    return part, np.array(closed)


def candidates(t, tol, cancel=None):
    """AABB pairs, with separate radius bins for disparate triangle sizes."""
    low, high = t.min(1), t.max(1)
    center = (low+high)/2
    radius = norm(high-low)/2
    bins = np.frexp(radius)[1]
    for key in np.unique(bins):
        right = np.flatnonzero(bins==key)
        tree = cKDTree(center[right])
        left = np.flatnonzero(bins<=key)
        width = radius[right].max()+tol
        for start in range(0, len(left), 1024):
            check(cancel)
            l = left[start:start+1024]
            hits = tree.query_ball_point(center[l], radius[l]+width)
            i = np.repeat(l, [len(x) for x in hits])
            if not len(i):
                continue
            j = right[np.concatenate(hits).astype(int)]
            keep = ((bins[i]<key) | (i<j)) & np.all((low[i]<=high[j]+tol)&(low[j]<=high[i]+tol), 1)
            if keep.any():
                yield i[keep], j[keep]


def _interval(t, distances, line, tol):
    """Project the two ends of each triangle/plane cut onto its line."""
    proj = np.einsum('bij,bj->bi', t, line)
    q = np.roll(proj, 1, axis=1)
    d = np.where(abs(distances)<=tol, 0., distances)
    e = np.roll(d, 1, axis=1)
    cross = d*e<0
    w = np.divide(d, d-e, out=np.zeros_like(d), where=cross)
    values = np.where(cross, proj+(q-proj)*w, proj)
    include = cross | (d==0)
    return np.min(np.where(include, values, np.inf), 1), np.max(np.where(include, values, -np.inf), 1)


def _overlap(a, b, n):
    edge_normal = np.cross(unit(np.roll(a, -1, 1)-a), n[:, None])
    d = np.einsum('bijk,bik->bij', b[:, None]-a[:, :, None], edge_normal)
    return d.min(axis=2).max(axis=1)


def contacts(mesh, cancel=None, tol=None):
    """Return intersecting triangle pairs beyond conforming shared features.

    Also catches nonconforming point/edge contacts in coplanar patches.
    """
    t, f = mesh.triangles, mesh.faces
    n = normals(t)
    tol = mesh.size*2.e-10 if tol is None else tol
    pairs = []
    for i, j in candidates(t, tol, cancel):
        common = (f[i, :, None]==f[j, None]).sum((1, 2))
        cop = norm(np.cross(n[i], n[j]))<1.e-10
        use = (common<2) | cop
        i, j, common, cop = (v[use] for v in (i, j, common, cop))
        a, b = t[i], t[j]
        da = np.einsum('bqi,bi->bq', a-b[:, :1], n[j])
        db = np.einsum('bqi,bi->bq', b-a[:, :1], n[i])
        use = ((da.min(1)<=tol) & (da.max(1)>=-tol) & (db.min(1)<=tol) & (db.max(1)>=-tol))
        # Near-parallel triangle planes from float32 CAD data can both be
        # entirely in the tolerance slab. A projected line then has no
        # well-defined cut. Use separating axes in the common plane.
        cop |= (abs(da).max(1)<=tol) & (abs(db).max(1)<=tol)
        idx = np.flatnonzero(use & ~cop)
        if len(idx):
            # A separating in-plane edge axis excludes crossing, even if
            # the planes differ slightly and their projected cuts overlap.
            sep = np.maximum(_overlap(a[idx], b[idx], n[i[idx]]),
                             _overlap(b[idx], a[idx], n[j[idx]]))
            idx = idx[sep<=tol]
        if len(idx):
            line = unit(np.cross(n[i[idx]], n[j[idx]]))
            cut_tol = np.where(common[idx, None]==1, 1.e-14*mesh.size, tol)
            al, ah = _interval(a[idx], da[idx], line, cut_tol)
            bl, bh = _interval(b[idx], db[idx], line, cut_tol)
            overlap = np.minimum(ah, bh)-np.maximum(al, bl)
            selected = idx[overlap > np.where(common[idx]==0, -tol, 3*tol)]
            pairs.extend(zip(i[selected].tolist(), j[selected].tolist()))
        idx = np.flatnonzero(use & cop)
        if len(idx):
            sep = np.maximum(_overlap(a[idx], b[idx], n[i[idx]]), _overlap(b[idx], a[idx], n[j[idx]]))
            hit = (sep < -tol) | ((sep <= tol) & (common[idx]==0))
            # Two collinear edges may share one vertex but stop at different points.
            single = np.flatnonzero((common[idx]==1) & (sep <= tol) & ~hit)
            if len(single):
                aa, bb = a[idx[single]], b[idx[single]]
                who = np.argmin(norm(aa[:, :, None]-bb[:, None]).min(2), 1)
                origin = aa[np.arange(len(who)), who]
                ua, ub = aa-origin[:, None], bb-origin[:, None]
                cross = norm(np.cross(ua[:, :, None], ub[:, None]))
                dot = np.einsum('bqi,bri->bqr', ua, ub)
                hit[single] |= ((dot>tol**2)&(cross<=tol*np.minimum(norm(ua)[:, :, None],
                                                                    norm(ub)[:, None]))).any((1, 2))
            selected = idx[hit]
            pairs.extend(zip(i[selected].tolist(), j[selected].tolist()))
    return np.asarray(pairs, int).reshape(-1, 2)


def winding(t, p):
    """Signed solid-angle winding number of outward triangles at each point."""
    result = np.zeros(len(p))
    for i in range(0, len(p), max(1, 100000//len(t))):
        idx = slice(i, i+max(1, 100000//len(t)))
        a, b, c = (t[None]-p[idx, None, None]).transpose(2, 0, 1, 3)
        la, lb, lc = norm(a), norm(b), norm(c)
        den = la*lb*lc+(a*b).sum(-1)*lc+(b*c).sum(-1)*la+(c*a).sum(-1)*lb
        num = np.sum(a*np.cross(b, c), axis=-1)
        result[idx] = np.arctan2(num, den).sum(1)/(2*np.pi)
    return result


def _split_polygon(poly, origin, n, tol):
    d = (poly-origin)@n
    if d.min() >= -tol or d.max() <= tol:
        return [poly]
    d[abs(d)<=tol] = 0.
    low, high = [], []
    for i in range(len(poly)):
        if d[i-1]*d[i] < 0:
            w = d[i-1]/(d[i-1]-d[i])
            x = (1-w)*poly[i-1]+w*poly[i]
            low.append(x)
            high.append(x)
        if d[i] <= 0:
            low.append(poly[i])
        if d[i] >= 0:
            high.append(poly[i])
    return [np.asarray(low), np.asarray(high)]


def _conform(polygons, blocks, tol, cancel):
    """Split every polygon side at all coincident vertices before fanning."""
    p = np.unique(np.vstack(polygons), axis=0)
    tree = cKDTree(p)
    triangles, labels = [], []
    for i, (poly, label) in enumerate(zip(polygons, blocks)):
        if i % 1000 == 0:
            check(cancel)
        vertices = []
        for a, b in zip(poly, np.roll(poly, -1, axis=0)):
            length = norm(b-a)
            if length <= tol:
                continue
            vertices.append(a)
            candidates = p[tree.query_ball_point((a+b)/2, length/2+tol)]
            v = (b-a)/length
            s = (candidates-a)@v
            distance = norm(candidates-a-s[:, None]*v)
            along = np.sort(s[(s>tol)&(s<length-tol)&(distance<=tol)])
            if len(along):
                vertices.extend(a+step*v for step in along[np.r_[True, np.diff(along)>tol]])
        if len(vertices)<3:
            continue
        if len(vertices)==3:
            triangles.append(vertices)
            labels.append(label)
        else:
            center = np.mean(vertices, axis=0)
            for j, vertex in enumerate(vertices):
                triangles.append([center, vertices[j-1], vertex])
                labels.append(label)
    return index(triangles, labels, tol*1.1)


def partition_faces(mesh,hits,cancel):
    """Cut polygons by intersecting planes and coplanar edge lines."""
    t = mesh.triangles
    n = normals(t)
    tol = mesh.size*5.e-10
    cuts = {}
    for i, j in hits:
        for a, b in ((i, j), (j, i)):
            if norm(np.cross(n[a], n[b]))>1e-10:
                cuts.setdefault(a, []).append((t[b, 0], n[b]))
            else:
                for u, v in zip(t[b], np.roll(t[b], 1, axis=0)):
                    cuts.setdefault(a, []).append((u, unit(np.cross(u-v, n[b]))))
    polygons, parent = [], []
    for i, tri in enumerate(t):
        if i % 512 == 0:
            check(cancel)
        pieces = [tri]
        for origin, normal in cuts.get(i, []):
            pieces = [sub for piece in pieces for sub in _split_polygon(piece, origin, normal, tol)]
            if len(pieces)>20000:
                raise ValueError("Too many intersecting faces at one location. Supply a Boolean union")
        polygons.extend(pieces)
        parent.extend([i]*len(pieces))
    parent = np.array(parent)
    centers = np.array([poly.mean(0) for poly in polygons])
    return polygons,parent,centers,n,tol


def _union(mesh, part, hits, cancel):
    """Construct an exterior PEC skin by splitting at incident face planes.

    Planar overlap adds edge cuts. Winding on both sides distinguishes
    same-facing duplicates from a buried shared interface.
    """
    t = mesh.triangles
    polygons,parent,centers,n,tol = partition_faces(mesh,hits,cancel)
    keep = np.ones(len(parent), bool)
    for i in np.unique(part):
        check(cancel)
        skin = t[part==i]
        lo, hi = skin.min((0, 1))-tol, skin.max((0, 1))+tol
        mask = (part[parent]!=i)&np.all((centers>=lo)&(centers<=hi), 1)&keep
        if not mask.any():
            continue
        q = centers[mask]
        delta = 4*tol*n[parent[mask]]
        plus = winding(skin, q+delta)
        minus = winding(skin, q-delta)
        if max(abs(plus-np.rint(plus)).max(), abs(minus-np.rint(minus)).max()) > .01:
            raise ValueError("Nearly coincident solids make the exterior ambiguous. Supply a clean union")
        keep[mask] = (plus<.5) & ((minus<.5) | (part[parent[mask]]<i))
    if not keep.any():
        raise ValueError("No exterior remained after the solid union")
    out = _conform([polygons[i] for i in np.flatnonzero(keep)], mesh.block[parent[keep]], tol, cancel)
    remaining,_ = orient(out)
    owner = np.full(len(out.points),-1)
    owner[out.faces] = remaining[:,None]
    if np.any(owner[out.faces]!=remaining[:,None]):
        raise ValueError("Solids share just a point. Give them finite contact area or a gap")
    if len(contacts(out, cancel)):
        raise ValueError("Solid union left a nonconforming intersection. Supply a clean union")
    out.notes = mesh.notes + [f"Joined {int(part.max())+1} solids by cutting at contact faces"]+out.notes
    return _joined(_remove_hidden(out,remaining,cancel))


def _joined(m):
    """Give all routes to the same oriented exterior a common face order."""
    # The indexer sorts points. Preserve winding, rotate each triangle
    # to start at its first vertex and order by the three vertex IDs.
    f = m.faces
    order = (np.argmin(f,axis=1)[:,None]+np.arange(3))%3
    f = np.take_along_axis(f,order,axis=1)
    take = np.lexsort(f.T[::-1])
    m.faces,m.block = f[take],m.block[take]
    m.joined = True
    return m


def _sequential_groups(t,cancel):
    """Recover consecutive closed shells before welding shared coordinates.

    Only accept complete runs of paired edges. The caller still verifies
    winding, intersections and manifold closure on every candidate.
    """
    _,f = np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    f = f.reshape(-1,3)
    pending = set()
    groups = []
    start = 0
    for i,(a,b,c) in enumerate(f.tolist()):
        if i%4096==0:
            check(cancel)
        for x,y in ((a,b),(b,c),(c,a)):
            edge = (x,y) if x<y else (y,x)
            if edge in pending:
                pending.remove(edge)
            else:
                pending.add(edge)
        if not pending:
            groups.append(slice(start,i+1))
            start = i+1
    if pending or len(groups)<2:
        raise ValueError("Cannot separate the contact into independently closed shells")
    return groups


def _regular_groups(t,labels,cancel):
    """Cross only edges with two incident faces and exact endpoints.

    If this disconnects the mesh, the caller still checks that each
    candidate closes on its own, without adding or removing any face.
    """
    check(cancel)
    p,f = np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    part,_ = orient(Mesh(p,f.reshape(-1,3),labels),junctions=True)
    check(cancel)
    counts = np.bincount(part)
    if len(counts)<2 or counts.min()<4:
        raise ValueError("The ordinary edges do not identify independent solids")
    return np.split(np.argsort(part,kind='stable'),np.cumsum(counts[:-1]))


def separate_solids(t,block,weld,cancel,*,recover=False,strict_blocks=False):
    """Recover independent named blocks, consecutive skins or closed edge groups."""
    t = np.asarray(t,float)
    labels = np.zeros(len(t),int) if block is None else np.asarray(block,int)
    if t.shape!=(len(t),3,3) or labels.shape!=(len(t),) or len(t)<8:
        raise ValueError("Expected complete solid blocks")
    ids = np.unique(labels)
    def combine(groups):
        points,faces,tags,parts = [],[],[],[]
        offset = components = 0
        for sel in groups:
            check(cancel)
            piece = index(t[sel],labels[sel],weld)
            part,closed = orient(piece)
            if not closed.all():
                raise ValueError("Not every part is a watertight solid")
            parts.append(part+components)
            points.append(piece.points)
            faces.append(offset+piece.faces)
            tags.append(piece.block)
            offset += len(piece.points)
            components += len(closed)
        if components<2:
            raise ValueError("The mesh does not separate into multiple solids")
        m = Mesh(np.concatenate(points),np.concatenate(faces),np.concatenate(tags))
        owner = np.concatenate(parts)
        pairs = contacts(m,cancel)
        if len(pairs) and np.any(owner[pairs[:,0]]==owner[pairs[:,1]]):
            raise ValueError("An individual solid intersects itself")
        return m,owner,pairs
    if strict_blocks:
        return combine([np.flatnonzero(labels==i) for i in ids])
    if len(ids)>1:
        try:
            return combine([np.flatnonzero(labels==i) for i in ids])
        except ValueError:
            pass
    try:
        return combine(_sequential_groups(t,cancel))
    except ValueError:
        if not recover:
            raise
    m,owner,pairs = combine(_regular_groups(t,labels,cancel))
    m.notes.append("Separated interleaved conductors across ordinary two-face edges")
    return m,owner,pairs


def _assemble_pec(t,block,weld,cancel,*,paired):
    """Try ordinary surfaces and groups before considering a paired interface."""
    try:
        return _prepare_connected(t,block,weld=weld,cancel=cancel,join=True)
    except ValueError as cause:
        try:
            m,part,hits = separate_solids(t,block,weld,cancel,recover=True)
        except ValueError:
            if not paired:
                raise cause from None
            from .bonds import conforming
            try:
                return _joined(conforming(t,block,weld,cancel))
            except ValueError:
                raise cause from None
        if not len(hits):
            raise
        try:
            return _union(m,part,hits,cancel)
        except ValueError as exc:
            raise ValueError(f"Unable to join solids. {exc}") from exc


def prepare_pec(t, block=None, *, weld=None, cancel=None, join=True):
    """Handle general contacts and coincident assembly vertices."""
    if not join:
        return _prepare_connected(t,block,weld=weld,cancel=cancel,join=False)
    return _assemble_pec(t,block,weld,cancel,paired=True)


def _prepare_connected(t, block=None, *, weld=None, cancel=None, join=True):
    """Weld, repair winding, check intersections, union and remove hidden shells."""
    m = index(t, block, weld)
    part, closed = orient(m)
    hits = contacts(m, cancel)
    if len(hits) and np.any(part[hits[:, 0]] == part[hits[:, 1]]):
        raise ValueError("Self-intersecting solid. Split it into separate closed components")
    owners = np.full(len(m.points), -1)
    owners[m.faces] = part[:, None]
    if np.any(owners[m.faces]!=part[:, None]):
        raise ValueError("Solids share isolated vertices. Give them a finite contact area or a gap")
    if len(hits):
        if not join:
            raise ValueError("Solids intersect or touch. Join the solids into one skin first")
        try:
            return _union(m, part, hits, cancel)
        except ValueError as exc:
            raise ValueError(f"Unable to join solids. {exc}") from exc
    return _remove_hidden(m,part,cancel)


def _remove_hidden(m,part,cancel):
    """A metal union can seal an entire cavity. Exclude its separate skin."""
    count = int(part.max())+1
    if count>1:
        t = m.triangles
        keep = np.ones(len(t), bool)
        for i in range(count):
            check(cancel)
            own = t[part==i]
            lo, hi = own.min((0, 1)), own.max((0, 1))
            for j in range(count):
                if i==j:
                    continue
                other = t[part==j]
                if np.all(other.min((0, 1))>=lo) and np.all(other.max((0, 1))<=hi):
                    if winding(own, other[0, :1])[0]>.5:
                        keep[part==j] = False
        if not keep.all():
            prev = m.notes
            m = index(t[keep], m.block[keep])
            m.notes = prev+["Removed closed skins enclosed by PEC"]
    return m


def prepare_sheets(t, block, sheet_labels, *, weld=None, cancel=None,join=True):
    """Imprint nonmatching conducting seams. Keep only sheet pieces in air."""
    open_side = sheet_labels[block]
    if not np.all(open_side):
        body = prepare_pec(t[~open_side], block[~open_side], weld=weld, cancel=cancel,join=join)
        t = np.concatenate([body.triangles, t[open_side]])
        block = np.r_[body.block, block[open_side]]
    else:
        body = None
    mesh = index(t, block, weld)
    tol = mesh.size*5.e-10
    hits = contacts(mesh, cancel)
    t, tag = mesh.triangles, mesh.block
    if len(hits):
        n = normals(t)
        cuts = {}
        for i, j in hits:
            for a, b in ((i, j), (j, i)):
                if norm(np.cross(n[a], n[b]))<1.e-9:
                    if _overlap(t[a:a+1], t[b:b+1], n[a:a+1])[0]<-tol and _overlap(
                            t[b:b+1], t[a:a+1], n[b:b+1])[0]<-tol:
                        raise ValueError("Coplanar sheet overlap. Supply one surface per location")
                    continue
                cuts.setdefault(a, []).append((t[b, 0], n[b]))
        polys, labels = [], []
        for i, tri in enumerate(t):
            if i%512==0:
                check(cancel)
            pieces = [tri]
            for origin, normal in cuts.get(i, []):
                pieces = [sub for poly in pieces for sub in _split_polygon(poly, origin, normal, tol)]
            polys.extend(pieces)
            labels.extend([tag[i]]*len(pieces))
        mesh = _conform(polys, labels, tol, cancel)
        mesh.notes.append("Imprinted sheet contact lines on the adjoining panels")
    if body is not None:
        mask = sheet_labels[mesh.block]
        if mask.sum()*len(body.faces)>100_000_000:
            raise ValueError("Sheet-to-body inclusion check is too large. Simplify the CAD surface")
        inside = winding(body.triangles, mesh.triangles[mask].mean(1))
        if (abs(inside-np.rint(inside))>.01).any():
            raise ValueError("A sheet lies on the solid surface. Remove the overlap")
        if (inside>.5).any():
            keep = np.ones(len(mesh.faces), bool)
            keep[mask] = inside<.5
            notes = mesh.notes.copy()
            mesh = index(mesh.triangles[keep], mesh.block[keep])
            mesh.notes = notes+["Removed sheet panels inside PEC"]
    if len(contacts(mesh, cancel)):
        raise ValueError("Could not form a conforming sheet junction. Split the mesh at the contact line")
    orient(mesh, allow_open=True, junctions=True)
    return mesh
