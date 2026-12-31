"""Piecewise homogeneous transmission with shared interface currents."""
from __future__ import annotations

from collections import defaultdict, deque

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, hstack, vstack

from .assembly import fluxes, Operator
from .boundary import opaque_maps
from .materials import bulk
from .symmetry import sectors, flux_sectors
from .topology import (index, orient, edge_index, contacts, normals,
                       check, winding, signed_volume, norm)


def sides(specs):
    return [(spec['minus'], spec['plus']) for spec in specs]


def media_at(materials, root, ghz):
    found = {'air': (1.+0j, 1.+0j)}
    for name, spec in materials.items():
        if not name or name in ('pec', 'air'):
            raise ValueError("The material names air and pec are reserved")
        eps, mu = bulk(spec, ghz, root)
        if eps.real<=0 or mu.real<=0:
            raise ValueError("Surface transmission requires positive real relative eps and mu")
        found[name] = eps, mu
    return found


def simplify(pairs, media):
    """Remove fictitious interfaces even when equal media have different names."""
    seen = {}
    equivalent = {'pec': 'pec'}
    for name, value in media.items():
        equivalent[name] = seen.setdefault(value, name)
    try:
        return [(equivalent[a], equivalent[b]) for a,b in pairs]
    except KeyError as exc:
        raise ValueError(f"Missing material {exc.args[0]!r}") from exc


def incidence_sign(pair, name):
    return int(pair[1]==name)-int(pair[0]==name)


def orient_regions(mesh, pairs, cancel=None, *, validate=True):
    """Orient each material's induced skin; require one closed fan per region."""
    f, labels = mesh.faces, mesh.block
    _, order, off = edge_index(f)
    if (np.diff(off)<2).any():
        raise ValueError("An interface has an open rim. Close every named material region")
    adj = [[] for _ in f]
    forward = (f[:, [1, 2, 0]]<f[:, [2, 0, 1]]).ravel()
    for i, (start, end) in enumerate(zip(off[:-1], off[1:])):
        if i%8192==0:
            check(cancel)
        fan = defaultdict(list)
        for side in order[start:end]:
            tri = side//3
            a, b = pairs[labels[tri]]
            fan[a].append((tri, bool(forward[side])))
            fan[b].append((tri, not forward[side]))
        for name, incident in fan.items():
            if len(incident)!=2:
                raise ValueError(f"Region {name!r} must have two bordering faces along each edge. "
                                 "Supply one conforming interface per material contact")
            (u, a), (v, b) = incident
            adj[u].append((v, a==b))
            adj[v].append((u, a==b))
    done = np.zeros(len(f), bool)
    flip = done.copy()
    patches = []
    for seed in range(len(f)):
        if done[seed]:
            continue
        todo = deque([seed])
        done[seed] = True
        ids = []
        while todo:
            i = todo.popleft()
            ids.append(i)
            for j, invert in adj[i]:
                bit = flip[i]^invert
                if not done[j]:
                    done[j], flip[j] = True, bit
                    todo.append(j)
                elif flip[j]!=bit:
                    raise ValueError("Conflicting material labels around a junction")
        ids = np.array(ids)
        patches.append(ids)
        tri = mesh.points[f[ids]]
        tri[flip[ids]] = tri[flip[ids], ::-1]
        # An exterior air boundary fixes global sign; on a simple closed
        # component the minus material occupies the bounded side by contract.
        distinct = {pairs[b] for b in labels[ids]}
        if len(distinct)==1:
            reverse = signed_volume(tri)<0
        else:
            air = np.array([incidence_sign(pairs[b], 'air') for b in labels[ids]])
            sign = air
            if not air.any():
                interior = 'pec' if any('pec' in pair for pair in distinct) else next(iter(sorted(distinct)))[0]
                sign = -np.array([incidence_sign(pairs[b], interior) for b in labels[ids]])
            tri[sign<0] = tri[sign<0, ::-1]
            reverse = signed_volume(tri[sign!=0])<0
        if reverse:
            flip[ids] = ~flip[ids]
    f[flip] = f[flip, ::-1]
    if validate:
        _check_sides(mesh, pairs, patches, cancel)
    return np.diff(off).max()>2


def _check_sides(mesh, pairs, patches, cancel):
    """Test points on both sides of each sampled interface against all skins."""
    t = mesh.triangles
    sample = []
    for ids in patches:
        for tag in np.unique(mesh.block[ids]):
            sel = ids[mesh.block[ids]==tag]
            sample.extend(sel[np.linspace(0, len(sel)-1, min(4, len(sel)), dtype=int)])
    sample = np.asarray(sample)
    d = normals(t[sample])*(mesh.size*1.e-8)
    centers = t[sample].mean(1)
    points = np.concatenate([centers-d, centers+d])
    expected = np.array([pairs[b][j] for j in (0,1) for b in mesh.block[sample]])
    for region in set(expected):
        check(cancel)
        sign = np.array([incidence_sign(pair, region) for pair in pairs])[mesh.block]
        # Winding uses outward normals, opposite to the representation sign.
        skin = np.concatenate([t[sign<0], t[sign>0, ::-1]])
        desired = (expected==region).astype(float)-int(region=='air')
        if np.max(abs(winding(skin, points)-desired))>.01:
            raise ValueError(f"The declared sides of {region!r} disagree with the enclosed volumes. "
                             "Check nesting, side names and unresolved gaps")


def prepare_regions(t, block, specs, *, weld=None, cancel=None):
    pairs = sides(specs)
    if any(a==b for a,b in pairs):
        raise ValueError("Remove identical materials on opposite sides of an active interface")
    m = index(t, block, weld)
    if len(contacts(m, cancel)):
        raise ValueError("Material surfaces intersect. Split them into a single shared conforming interface")
    junctions = orient_regions(m, pairs, cancel)
    return m, junctions


def _null(fan, magnetic):
    """Fundamental cycles of the incident region graph form the flux basis."""
    adj = defaultdict(list)
    columns = []
    for i, (a, b) in enumerate(fan):
        if magnetic and 'pec' in (a,b):
            continue
        # Tree path from b to a closes a cycle with oriented link a -> b.
        prev = {b: None}
        q = deque([b])
        while q and a not in prev:
            v = q.popleft()
            for u, index, sign in adj[v]:
                if u not in prev:
                    prev[u] = (v, index, sign)
                    q.append(u)
        if a in prev:
            entries = [(i, 1.)]
            while a!=b:
                a, j, s = prev[a]
                entries.append((j, s))
            columns.append(entries)
        else:
            adj[a].append((b, i, 1.))
            adj[b].append((a, i, -1.))
    return columns


def junction_fluxes(mesh, pairs):
    _, order, off = edge_index(mesh.faces)
    def build(magnetic):
        rows, cols, vals = [], [], []
        count = 0
        cache = {}
        for i,j in zip(off[:-1], off[1:]):
            elements = order[i:j]
            fan = tuple(pairs[b] for b in mesh.block[elements//3])
            if fan not in cache:
                cache[fan] = _null(fan, magnetic)
            for basis in cache[fan]:
                for side, v in basis:
                    rows.append(elements[side])
                    cols.append(count)
                    vals.append(v)
                count += 1
        return coo_matrix((vals, (rows, cols)), shape=(mesh.faces.size, count)).tocsr()
    j, m = build(False), build(True)
    ej = hstack([j, csr_matrix(m.shape)], format='csr')
    mm = hstack([csr_matrix(j.shape), m], format='csr')
    if not j.shape[1] or not m.shape[1]:
        raise ValueError("No independent currents at the transmission boundary. Refine the mesh")
    return ej, mm


def _restrict(a, sign):
    out = a.multiply(np.repeat(sign, 3)[:, None]).tocsr()
    out.eliminate_zeros()
    return out


class RegionalOperator:
    def __init__(self, ops, load=None):
        self.load = load
        self.ops = ops
        self.share = 0.
        self.k0 = ops[0].k0
        self.size = ops[0].size

    def submatrix(self, rows, columns=None, **kwargs):
        result = self.ops[0].submatrix(rows, columns, **kwargs)
        for op in self.ops[1:]:
            result += op.submatrix(rows, columns, **kwargs)
        if self.load is not None:
            z = self.load[rows]
            if columns is not None:
                z = z[:,columns]
            z = z.tocoo(copy=False)
            result[z.row,z.col] += z.data
        return result


def transmission_system(mesh, symmetry, k, pairs, media, high, cancel, screen=None):
    junctions = orient_regions(mesh, pairs, cancel)
    uniform = all(len({pairs[j] for j in mesh.block[group//3]})==1 for group in
                  _edge_groups(mesh)) if not junctions else False
    delta = load = None
    if screen is not None:
        from . import screens
        ej,delta,mm = screens.fluxes(mesh,pairs,screen,cancel)
        load = screens.loading(mesh,screen,delta,mm,cancel)
        parts = flux_sectors(mesh, symmetry, [(ej,False),(delta,False),(mm,True)])
    elif uniform:
        j, edges = fluxes(mesh)
        mask = np.array(['pec' not in p for p in pairs])[mesh.block]
        ej, mm, subset = opaque_maps(j, mask)
        parts = sectors(mesh, symmetry, j, edges, subset)
    else:
        ej, mm = junction_fluxes(mesh, pairs)
        parts = flux_sectors(mesh, symmetry, [(ej,False),(mm,True)])
    ops = []
    air = None
    for name, (eps, mu) in media.items():
        sign = np.array([incidence_sign(pair, name) for pair in pairs])[mesh.block]
        if not sign.any():
            continue
        a, b = _restrict(ej, sign), _restrict(mm, sign)
        if delta is not None:
            # With sign -1, the regional trace is -J_minus = -J_plus + jump.
            a += _restrict(delta, sign<0)
            a.eliminate_zeros()
        if name=='air':
            air = a, b
        total = vstack([a,b], format='csr')
        ops.append(Operator(mesh, total, k, high=high, eps=eps, mu=mu, both=True))
    if air is None:
        raise ValueError("An air exterior is required")
    return RegionalOperator(ops,load), *air, parts


def _edge_groups(mesh):
    _, order, off = edge_index(mesh.faces)
    for i, j in zip(off[:-1], off[1:]):
        yield order[i:j]


def coat(t, labels, specs, materials, *, weld=None, cancel=None):
    """Build explicit shell interfaces and rim walls for PEC-backed layers."""
    from .topology import prepare_pec
    base = prepare_pec(t, labels, weld=weld, cancel=cancel, join=False)
    stacks = []
    for spec in specs:
        if (set(spec)-{'minus','plus','layers'} or spec.get('minus')!='pec' or
                spec.get('plus')!='air' or not isinstance(spec.get('layers', []), list)):
            raise ValueError("Drawn layers require a PEC substrate with air outside")
        stack = []
        for item in spec.get('layers', []):
            if not isinstance(item, dict) or set(item)!={'material','thickness_m'}:
                raise ValueError("Each layer needs a material name and thickness_m")
            name, depth = item['material'], float(item['thickness_m'])
            if name not in materials or not 0<depth<np.inf:
                raise ValueError("Each coating needs a defined bulk material and positive thickness")
            stack.append((name, depth))
        stacks.append(tuple(stack))
    tags = []
    pieces = []
    out = []
    def append(t, a, b):
        if len(t):
            spec = dict(minus=a, plus=b)
            if spec not in out:
                out.append(spec)
            tags.append(np.full(len(t), out.index(spec), int))
            pieces.append(t)
    assigned = set()
    for stack in dict.fromkeys(stacks):
        check(cancel)
        keep = np.array([stacks[b]==stack for b in base.block])
        if not keep.any():
            continue
        if not stack:
            append(base.triangles[keep], 'pec', 'air')
            continue
        f = base.faces[keep]
        used = np.unique(f)
        if assigned.intersection(used):
            raise ValueError("Adjacent patches with different layer stacks need explicit interface meshes")
        assigned.update(used)
        n = normals(base.points[f])
        a = np.zeros((len(base.points), 3, 3))
        b = np.zeros_like(base.points)
        for i in range(3):
            np.add.at(a, f[:, i], n[:, :, None]*n[:, None, :])
            np.add.at(b, f[:, i], n)
        delta = np.zeros_like(b)
        delta[used] = (np.linalg.pinv(a[used], rcond=.03)@b[used, :, None])[..., 0]
        if (norm(delta[used])>5.).any() or np.min(np.einsum('bti,bi->bt', delta[f], n))<.5:
            raise ValueError("Coating offset is ambiguous at a fold or tip. Draw explicit layer interfaces")
        edges, order, off = edge_index(f)
        rim = order[off[:-1][np.diff(off)==1]]
        u, v = f[rim//3, (rim+1)%3], f[rim//3, (rim+2)%3]
        lower = base.points
        append(lower[f], 'pec', stack[0][0])
        for j, (name, depth) in enumerate(stack):
            upper = lower+depth*delta
            tri = upper[f]
            if np.any(np.sum(normals(tri)*n, axis=1)<.5):
                raise ValueError("Coating would invert or fold a face. Draw explicit layer interfaces")
            append(tri, name, stack[j+1][0] if j+1<len(stack) else 'air')
            append(np.stack([lower[u], lower[v], upper[v]], 1), name, 'air')
            append(np.stack([lower[u], upper[v], upper[u]], 1), name, 'air')
            lower = upper
    return np.concatenate(pieces), np.concatenate(tags), out


def _component_orbits(mesh,group,count,sym,cancel):
    """Group only disconnected skins mapped onto one another by an isometry.

    A reflection can exchange whole objects. Sector clipping must then
    start with both of those objects. Keep nested coatings in separate
    projection trees to avoid snapping from one layer to the next.
    """
    from scipy.sparse.csgraph import connected_components
    from .native import project
    if count==1 or sym.order==1:
        return group,count
    t = mesh.triangles
    owners = group[mesh.faces[:,0]]
    sample = []
    for i in range(count):
        ids = np.flatnonzero(owners==i)
        sample.extend(ids[np.linspace(0,len(ids)-1,min(12,len(ids)),dtype=int)])
    points = t[sample].mean(1)
    links = np.eye(count)
    for op in sym.transforms():
        check(cancel)
        target = (points-sym.center)@op.T+sym.center
        match,ids = project(t,target)
        mapped = owners[ids]
        perm = np.empty(count,int)
        perm[owners[sample]] = mapped
        if (np.max(norm(match-target))>mesh.size*1.e-8 or not np.all(perm[owners[sample]]==mapped)
                or len(np.unique(perm))!=count):
            raise ValueError("Ambiguous symmetry exchange between components. Use symmetry=false")
        links[np.arange(count),perm] = 1.
    n,labels = connected_components(csr_matrix(links),directed=False)
    return labels[group],n


def mesh_regions(scene, h, *, grading, fit, cancel, max_faces):
    """Keep projections local to a connected skin in narrow multilayers."""
    from scipy.sparse.csgraph import connected_components
    from .remesh import fit_surface
    from .symmetry import symmetric_mesh
    original = scene.mesh
    f = original.faces
    adjacency = coo_matrix((np.ones(f.size), (f.ravel(), np.roll(f, 1, axis=1).ravel())),
                           shape=(len(original.points),)*2)
    count, group = connected_components(adjacency, directed=False)
    if count>256:
        raise ValueError("Too many disconnected interfaces for the regional mesher")
    group,count = _component_orbits(original,group,count,scene.symmetry,cancel)
    submeshes = []
    for i in range(count):
        check(cancel)
        take = group[f[:, 0]]==i
        local = index(original.triangles[take], original.block[take])
        sym = scene.symmetry
        new = symmetric_mesh(local, sym, h, grading=grading, cancel=cancel, max_faces=max_faces)
        if fit:
            new = fit_surface(new, local, sym, h, cancel)
        submeshes.append(new)
    m = index(np.concatenate([v.triangles for v in submeshes]), np.concatenate([v.block for v in submeshes]))
    m.notes = original.notes.copy()
    return m


def material_contacts(t,labels,specs,weld,cancel):
    """Replace independent solid-to-air skins by one surface per interface.

    Same-medium overlaps are a Boolean union. A contact of unlike solids
    needs a surface with different media on its two sides. A finite volume
    occupied by both is ambiguous, so the caller must choose the interface.
    """
    from .topology import separate_solids,partition_faces,_conform,prepare_pec
    if not all(s['plus']=='air' and s['minus']!='air' for s in specs):
        raise ValueError("Contact recovery requires independently closed solid-to-air blocks")
    if len(specs)==1:
        m = prepare_pec(t,labels,weld=weld,cancel=cancel)
        junction = orient_regions(m,sides(specs),cancel)
        return m,junction,specs
    m,owner,hits = separate_solids(t,labels,weld,cancel)
    count = int(owner.max())+1
    part_media = np.empty(count,int)
    part_media[owner] = m.block
    if np.any(part_media[owner]!=m.block):
        raise ValueError("Each separately drawn solid must have a single interior medium")
    polys,parent,center,normal,tol = partition_faces(m,hits,cancel)
    triangles = m.triangles
    piece = owner[parent]
    inner = part_media[piece]
    other = np.full(len(parent),-1)
    keep = np.ones(len(parent),bool)
    for i in range(count):
        check(cancel)
        skin = triangles[owner==i]
        lo = skin.min((0,1))-tol
        hi = skin.max((0,1))+tol
        test = np.flatnonzero((piece!=i)&np.all((center>=lo)&(center<=hi),1))
        if not len(test):
            continue
        d = 4*tol*normal[parent[test]]
        inside = winding(skin,center[test]-d)
        outside = winding(skin,center[test]+d)
        values = np.r_[inside,outside]
        if abs(values-np.rint(values)).max()>.01:
            raise ValueError("A material contact is too close to distinguish the two sides")
        plus,minus = outside>.5,inside>.5
        same = inner[test]==part_media[i]
        if np.any(minus&~same):
            raise ValueError("Different solids occupy the same volume. Choose one shared material interface")
        bury = same&(plus|(minus&(piece[test]>i)))
        keep[test[bury]] = False
        contact = test[plus&~same]
        if np.any((other[contact]>=0)&(other[contact]!=part_media[i])):
            raise ValueError("More than two different materials occupy a face")
        other[contact] = part_media[i]
        keep[contact[piece[contact]>i]] = False
    ids = np.flatnonzero(keep)
    pairs,new = {},[]
    for j in ids:
        a = specs[inner[j]]['minus']
        b = 'air' if other[j]<0 else specs[other[j]]['minus']
        key = (b,a) if (b,a) in pairs else (a,b)
        new.append(pairs.setdefault(key,len(pairs)))
    if 'air' not in {x for key in pairs for x in key}:
        raise ValueError("No exposed material exterior after joining solids")
    proposed = [dict(minus=a,plus=b) for a,b in pairs]
    m = _conform([polys[j] for j in ids],new,tol,cancel)
    if len(contacts(m,cancel)):
        raise ValueError("Contact left a nonconforming seam. Supply one shared material interface")
    junction = orient_regions(m,list(pairs),cancel)
    if not junction and len(hits):
        raise ValueError("Solids touch without a resolved common face. Give them contact area or a gap")
    m.notes.append(f"Cut {count} closed material solids into {len(pairs)} types of shared interface")
    return m,junction,proposed
