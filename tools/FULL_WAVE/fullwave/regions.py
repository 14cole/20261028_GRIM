"""Piecewise homogeneous transmission with shared interface currents."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, hstack, vstack

from .assembly import fluxes, Operator
from .boundary import opaque_maps
from .materials import bulk, require_damping
from .symmetry import sectors, flux_sectors
from .topology import (Mesh, index, orient, edge_index, contacts, normals,
                       check, winding, signed_volume, norm)


def sides(specs):
    return [(spec['minus'], spec['plus']) for spec in specs]


def surface_modes(pairs,media):
    """Screen the local planar TE and TM dispersion relations for sign changes.

    Write tangential wavenumber as k0 b. Enforce both decaying roots and
    check the original equation after solving the squared relation.
    """
    names = {name for p in pairs for name in p if name!='pec'}
    signed = sorted(name for name in names if any(x.real<=0 for x in media[name]))
    if not signed:
        return None
    poles = []
    bound = 1.
    match = False
    for a,b in sorted({tuple(sorted(p)) for p in pairs if 'pec' not in p}):
        if a==b or not (a in signed or b in signed):
            continue
        e,m = media[a]
        f,n = media[b]
        if abs(e*n-f*m)<.02*max(abs(e*n),abs(f*m)):
            match = True
        k1,k2 = e*m,f*n
        for p,q,pol in ((e,f,'TM'),(m,n,'TE')):
            if p.real>0 and q.real>0:
                continue
            scale = max(abs(p),abs(q))
            p,q = p/scale,q/scale
            if abs(p+q)<1.e-10:
                raise ValueError(f"Almost complementary {pol} coefficients at {a}/{b}. "
                                 "The interface wave cannot be resolved reliably")
            if p==q:
                continue
            z = (q*q*k1-p*p*k2)/((q-p)*(q+p))
            g,h = np.sqrt(complex(z-k1)),np.sqrt(complex(z-k2))
            if not (np.isfinite(g) and np.isfinite(h)):
                raise ValueError("A surface-wave estimate overflowed. Check material scales")
            if (min(g.real,h.real)<=0. or
                    abs(q*g+p*h)>1.e-7*(abs(q*g)+abs(p*h))):
                continue
            beta = np.sqrt(complex(z))
            if abs(beta.imag)>.35*beta.real:
                continue
            bound = max(bound,float(beta.real))
            poles.append(dict(interface=[a,b],polarization=pol,index=float(beta.real),
                              attenuation=float(abs(beta.imag))))
    if bound>6.:
        raise ValueError(f"Bound interface wave needs {bound:.2f} times free-space resolution. "
                         "The sign-changing material is outside the validated mesh range")
    return dict(regions=signed,nearly_matched=match,index=bound,planar_modes=poles)


def media_at(materials, root, ghz):
    found = {'air': (1.+0j, 1.+0j)}
    for name, spec in materials.items():
        if not name or name in ('pec', 'air'):
            raise ValueError("The material names air and pec are reserved")
        eps, mu = bulk(spec, ghz, root)
        require_damping(eps,mu)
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


def acute_wedges(mesh,pairs,cancel=None):
    """Find material corners with a small opening on either side of the skin.

    Each material has exactly two bordering surface halves per edge,
    even at junctions shared by more than two regions. Equal-side
    sheets do not define a volume. Count each incident material once.
    """
    check(cancel)
    names = {name for a,b in pairs if a!=b for name in (a,b) if name not in ('air','pec')}
    if not names:
        return None
    ids = {key:i for i,key in enumerate(sorted(names))}
    index = np.array([[ids.get(a,-1),ids.get(b,-1)] if a!=b else [-1,-1]
                      for a,b in pairs],int)[mesh.block]
    face,side = np.nonzero(index>=0)
    if not len(face):
        return None
    labels = index[face,side]
    order = np.argsort(labels,kind='stable')
    starts = np.r_[0,1+np.flatnonzero(np.diff(labels[order])),len(labels)]
    used = total = 0
    smallest = np.pi
    length = 0.
    for first,last in zip(starts[:-1],starts[1:]):
        check(cancel)
        group = order[first:last]
        f = mesh.faces[face[group]]
        edges,j,off = edge_index(f)
        if np.any(np.diff(off)!=2):
            raise ValueError("Each closed material must have two bordering faces at every edge")
        ns = normals(mesh.points[f])*(1.-2.*side[group,None])
        a,b = (j.reshape(-1,2)//3).T
        # The supplement of the angle between outward normals measures
        # the smaller of an interior angle and its exterior counterpart.
        dot = -np.einsum('ij,ij->i',ns[a],ns[b])
        selected = dot>.5+1.e-12
        if not np.any(selected):
            continue
        used += 1
        total += int(selected.sum())
        idx = int(dot.argmax())
        smallest = min(smallest,float(np.arctan2(norm(np.cross(ns[a[idx]],ns[b[idx]])),dot[idx])))
        u,v = edges[selected].T
        length += float(norm(mesh.points[u]-mesh.points[v]).sum())
    if not total:
        return None
    return dict(minimum_deg=float(np.degrees(smallest)),threshold_deg=60.,
                edges_by_material=total,regions=used,length_by_material_m=length)


def orient_regions(mesh, pairs, cancel=None, *, validate=True, directed=False):
    """Orient each material's induced skin; require one closed fan per region."""
    f, labels = mesh.faces, mesh.block
    free = np.asarray([a==b for a,b in pairs])[labels]
    if np.any(free):
        if np.all(free):
            raise ValueError("A sheet in a named medium needs an enclosing material boundary")
        skin = Mesh(mesh.points,f[~free],labels[~free])
        joined = orient_regions(skin,pairs,cancel,validate=validate,directed=directed)
        mesh.faces = f.copy()
        mesh.faces[~free] = skin.faces
        if validate:
            _check_hosts(mesh,pairs,free,cancel)
        return joined or np.any(np.diff(edge_index(mesh.faces)[2])>2)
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
        if directed:
            # A geometric cutter already classified each side in the
            # original space. In a sealed cavity the air itself can be
            # bounded even where several different materials meet.
            if np.any(flip[ids]):
                raise ValueError("The cut interface reverses direction within a connected patch")
            continue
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


def _check_hosts(mesh,pairs,free,cancel):
    """Locate a point in every connected patch of a conforming free sheet.

    Boundary intersections have already been imprinted and checked.
    The medium cannot change along a path crossing only two-sheet
    edges. Break at all material contacts, other junctions and tags.
    """
    from scipy.sparse.csgraph import connected_components
    _,order,off = edge_index(mesh.faces)
    two = off[:-1][np.diff(off)==2]
    a,b = order[two]//3,order[two+1]//3
    keep = free[a]&free[b]&(mesh.block[a]==mesh.block[b])
    index = np.cumsum(free)-1
    ids = np.flatnonzero(free)
    graph = coo_matrix((np.ones(np.sum(keep)),(index[a[keep]],index[b[keep]])),
                       shape=(len(ids),)*2)
    count,part = connected_components(graph,directed=False)
    # Use the largest triangle to reduce sensitivity at acute edges.
    t = mesh.triangles
    x,y,z = t[ids].transpose(1,0,2)
    area = norm(np.cross(y-x,z-x))
    rank = np.argsort(area,kind='stable')[::-1]
    chosen = ids[rank[np.unique(part[rank],return_index=True)[1]]]
    host = np.array([pairs[j][0] for j in mesh.block[chosen]])
    if count*len(t)>100_000_000:
        raise ValueError("Too many disconnected sheet pieces to check their surrounding materials")
    for name in np.unique(host):
        check(cancel)
        sign = np.array([incidence_sign(pair,name) for pair in pairs])[mesh.block]
        skin = np.concatenate([t[sign<0],t[sign>0,::-1]])
        centers = t[chosen[host==name]].mean(1)
        if not len(skin):
            raise ValueError(f"No closed material volume for the sheet in {str(name)!r}")
        for start in range(0,len(centers),max(1,250000//len(skin))):
            check(cancel)
            p = centers[start:start+max(1,250000//len(skin))]
            number = winding(skin,p)
            if not np.all(abs(number-float(name!='air'))<.01):
                raise ValueError(f"A sheet is outside its declared host {str(name)!r}. "
                                 "Split the sheet into blocks at each change of material")
    note = f"Checked the enclosing material on {count} connected free sheet patches"
    if note not in mesh.notes:
        mesh.notes.append(note)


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
    if any(a==b and 'sheet' not in s for (a,b),s in zip(pairs,specs)):
        raise ValueError("Remove identical materials on opposite sides of an active interface")
    m = index(t, block, weld)
    hits = contacts(m,cancel)
    free = np.array([a==b for a,b in pairs])[m.block]
    if len(hits) and np.all(free[hits].any(axis=1)):
        # Imprint the common line without trimming away sheets inside
        # propagation media. Only dielectric and PEC skins close volumes.
        from .topology import prepare_sheets
        m = prepare_sheets(t,block,np.ones(len(pairs),bool),weld=weld,cancel=cancel)
    elif len(hits):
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


def transmission_system(mesh, symmetry, k, pairs, media, high, cancel, screen=None, laws=None):
    junctions = orient_regions(mesh, pairs, cancel)
    uniform = all(len({pairs[j] for j in mesh.block[group//3]})==1 for group in
                  _edge_groups(mesh)) if not junctions else False
    delta = load = None
    wall = (laws.active&~laws.free if laws is not None else None)
    if screen is not None or (wall is not None and wall.any()):
        from . import screens
        if screen is None:
            screen = [None]*len(pairs)
        ej,delta,mm = screens.fluxes(mesh,pairs,screen,cancel,wall=wall)
        free = np.array([a==b for a,b in pairs])
        if laws is None:
            load = screens.loading(mesh,screen,delta,mm,cancel,free=free)
        else:
            # A film is loaded by the physical jump. On an opaque wall
            # the jump is the full exterior current, with no minus trace.
            physical = delta+_restrict(ej,wall[mesh.block]) if wall.any() else delta
            load = laws.loading(mesh,physical,mm,high)
        parts = flux_sectors(mesh, symmetry, [(ej,False),(delta,False),(mm,True)],load)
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
            # A sheet within this medium radiates only the jump.
            host = np.array([x==y==name for x,y in pairs])[mesh.block]
            a += _restrict(delta, (sign<0)|host)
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


def _coating_offsets(base,covered,miter_limit=5.,*,ordinary=True):
    """One common miter vector per vertex shared by all covered faces."""
    delta = np.zeros_like(base.points)
    if not covered.any():
        return delta
    f = base.faces[covered]
    n = normals(base.triangles[covered])
    a = np.zeros((len(base.points),3,3))
    b = np.zeros_like(base.points)
    for i in range(3):
        np.add.at(a,f[:,i],n[:,:,None]*n[:,None,:])
        np.add.at(b,f[:,i],n)
    used = np.unique(f)
    delta[used] = (np.linalg.pinv(a[used],rcond=.03)@b[used,:,None])[...,0]
    # Nearly parallel bevels can require a large outward shift. Keep the
    # original smoothing of gentle curves. Resolve only failed vertices
    # with a smaller singular-value cutoff, and still bound the travel.
    bad = np.unique(f[np.einsum('bti,bi->bt',delta[f],n)<.5])
    if len(bad):
        delta[bad] = (np.linalg.pinv(a[bad],rcond=.125/miter_limit**2)@b[bad,:,None])[...,0]
    # A beveled stack validates every corner after replacing the
    # single-vector solution at the selected ridge vertices.
    if ordinary and ((norm(delta[used])>miter_limit).any() or
                     np.min(np.einsum('bti,bi->bt',delta[f],n))<.5):
        raise ValueError("Coating offset is ambiguous at a fold or tip. Draw explicit layer interfaces")
    return delta


def _termination_walls(base,delta,groups,heights,media,append,cancel):
    """Make one interface per seam, subdividing all incident vertical edges.

    Stacks with different breakpoints require the union of the two sets
    of heights. At a corner a third stack can introduce an extra vertex
    on just one end of a wall. Triangulate between the two ordered lists
    to preserve such knots without propagating them to unrelated walls.
    """
    f = base.faces
    _,order,off = edge_index(f)
    if not np.all(np.diff(off)==2):
        raise ValueError("Coatings require a closed metal support")
    left,right = order[off[:-1]],order[off[:-1]+1]
    g,h = groups[left//3],groups[right//3]
    hit = g!=h
    if not hit.any():
        return
    pairs = np.column_stack([g[hit],h[hit]])
    first = np.where(pairs[:,0]<pairs[:,1],left[hit],right[hit])
    types,ids = np.unique(np.sort(pairs,axis=1),return_inverse=True,axis=0)
    knots = defaultdict(set)
    walls = []
    for j,(s,t) in enumerate(types):
        check(cancel)
        rim = first[ids.ravel()==j]
        u,v = f[rim//3,(rim+1)%3],f[rim//3,(rim+2)%3]
        unique = np.unique(np.r_[u,v])
        levels = np.union1d(heights[s],heights[t])
        for lo,hi in zip(levels,levels[1:]):
            a,b = (media[k][np.searchsorted(heights[k],lo,side='right')-1] for k in (s,t))
            if a==b:
                continue
            # For an exposed riser use the bounded medium on the minus side.
            walls.append((u,v,lo,hi,a,b) if a!='air' else (v,u,lo,hi,b,a))
            for p in unique:
                knots[p].update((lo,hi))
    levels = {k:np.array(sorted(stack)) for k,stack in knots.items()}
    def chain(p,lo,hi):
        depth = levels[p]
        h = depth[np.searchsorted(depth,lo):np.searchsorted(depth,hi)+1]
        return h,base.points[p]+h[:,None]*delta[p]
    for u,v,lo,hi,a,b in walls:
        triangles = []
        for j,(p,q) in enumerate(zip(u,v)):
            if j%512==0:
                check(cancel)
            t,x = chain(p,lo,hi)
            r,y = chain(q,lo,hi)
            l = m = 0
            while l+1<len(t) or m+1<len(r):
                if m+1==len(r) or (l+1<len(t) and t[l+1]<r[m+1]):
                    triangles.append([x[l],y[m],x[l+1]])
                    l += 1
                else:
                    triangles.append([x[l],y[m],y[m+1]])
                    m += 1
        append(np.array(triangles),a,b)


@dataclass
class UniformStack:
    base: object
    delta: np.ndarray
    depths: np.ndarray
    blocks: np.ndarray
    bevel: object = None

    def simplify(self,selected,indices):
        """Carry the stack through elimination of equal adjacent media."""
        keep = np.isin(self.blocks,selected)
        self.blocks = indices[np.searchsorted(selected,self.blocks[keep])]
        self.depths = self.depths[keep]

    def remesh(self,sym,h,*,grading,fit,cancel,max_faces,clearance=None):
        """Transport the CAD offset field on a single triangulated support.

        Independent faceting on either side can make chord errors larger
        than the layer. Transport the same geometric fit to both sides.
        """
        from scipy.spatial import cKDTree
        from .native import project
        from .miter import paired_faces,split_offsets
        from .remesh import fit_surface
        from .symmetry import symmetric_mesh
        m = symmetric_mesh(self.base,sym,h,grading=grading,cancel=cancel,max_faces=max_faces,
                           clearance=clearance)
        if fit:
            m = fit_surface(m,self.base,sym,h,cancel,clearance)
        orient(m)
        check(cancel)
        if self.bevel is not None:
            return self.bevel.remesh(m,self.blocks,self.depths,h,max_faces*sym.order,cancel)
        x,i = project(self.base.triangles,m.points)
        v = self.base.triangles[i]
        # Barycentric interpolation on the supporting input face, using
        # relative positions to retain translation invariance.
        p,q = v[:,1]-v[:,0],v[:,2]-v[:,0]
        t = x-v[:,0]
        area = np.cross(p,q)
        area /= np.sum(area*area,axis=1)[:,None]
        u = np.sum(area*np.cross(t,q),axis=1)
        w = np.sum(area*np.cross(p,t),axis=1)
        delta = np.einsum('bij,bi->bj',self.delta[self.base.faces[i]],np.c_[1.-u-w,u,w])
        notes = m.notes.copy()
        if sym.order>1:
            # Triangulation along the opposite diagonal of a planar CAD
            # quad can slightly change an interpolated miter. Symmetrize
            # the vector field on the already verified uniform substrate.
            tree = cKDTree(m.points)
            reduced = np.zeros_like(delta)
            for op in sym.transforms():
                check(cancel)
                d,ids = tree.query((m.points-sym.center)@op.T+sym.center)
                if d.max()>m.size*1.e-9 or len(np.unique(ids))!=len(ids):
                    raise ValueError("The layer support lost its symmetry. Disable symmetry")
                reduced += delta[ids]@op
            reduced /= sym.order
            change = norm(delta-reduced).max()
            if change>.4:
                raise ValueError("Inconsistent miter on a symmetric support. Disable symmetry")
            notes.append(f"Maximum miter symmetry adjustment {self.depths[-1]*change:.3g} m")
            delta = reduced
        faces,change = paired_faces(m,delta,self.depths,h,cancel)
        if change:
            notes.append(change)
        support,motion,change = split_offsets(m.points,faces,delta,self.depths[-1],h,
                                              max_faces*sym.order,cancel)
        if change:
            notes.append(change)
        n = normals(support)
        shift = np.einsum('bti,bi->bt',motion,n)
        if np.min(shift)<.5 or np.max(shift)>1.5:
            raise ValueError("Layer depth on the remeshed support is ambiguous. Refine the mesh")
        notes.append(f"Paired coating meshes. Miter length up to {norm(delta).max():.4g} times depth. "
                     f"Local normal advance {shift.min():.4g} to {shift.max():.4g} times depth")
        pieces = []
        for depth in self.depths:
            check(cancel)
            tri = support+depth*motion
            if np.min(np.sum(normals(tri)*n,axis=1))<.5:
                raise ValueError("Remeshed coating folds at an edge. Refine or draw explicit interfaces")
            pieces.append(tri)
        out = index(np.concatenate(pieces),np.repeat(self.blocks,len(support)))
        out.notes = notes
        return out


def coat(t,labels,specs,materials,*,weld=None,cancel=None,miter_limit=5.,layout=False,bevel_ratio=None):
    """Explicit PEC-backed layer surfaces, common interfaces and rim walls."""
    from .topology import prepare_pec
    from .miter import _folded
    stacks = []
    for spec in specs:
        if (set(spec)-{'minus','plus','layers'} or spec.get('minus')!='pec' or
                spec.get('plus')!='air' or not isinstance(spec.get('layers',[]),list)):
            raise ValueError("Drawn layers require a PEC substrate with air outside")
        stack = []
        for item in spec.get('layers',[]):
            if not isinstance(item,dict) or set(item)!={'material','thickness_m'}:
                raise ValueError("Each layer needs a material name and thickness_m")
            name,depth = item['material'],float(item['thickness_m'])
            if name not in materials or not 0<depth<np.inf:
                raise ValueError("Each coating needs a defined bulk material and positive thickness")
            if stack and stack[-1][0]==name:
                depth += stack.pop()[1]
            stack.append((name,depth))
        stacks.append(tuple(stack))
    unique = list(dict.fromkeys(stacks))
    # A uniform stack can follow a fused exterior. With unlike stacks the
    # assignment on a shared coplanar patch would be ambiguous.
    base = prepare_pec(t,labels,weld=weld,cancel=cancel,join=len(unique)==1)
    groups = np.array([unique.index(s) for s in stacks])[base.block]
    heights = [np.cumsum([0.]+[depth for name,depth in s]) for s in unique]
    media = [[name for name,depth in s]+['air'] for s in unique]
    # Canonicalize cumulative sums that differ by arithmetic rounding.
    scale = max(base.size,max(h[-1] for h in heights))
    eps = 64*np.finfo(float).eps*scale
    levels = np.unique(np.concatenate(heights))
    levels = levels[np.r_[True,np.diff(levels)>eps]]
    for h in heights:
        actual = levels[np.searchsorted(levels,h+eps,side='right')-1]
        if np.any(np.diff(actual)<=eps):
            raise ValueError("A layer is too thin to separate its interfaces")
        h[:] = actual
    tags,pieces,out = [],[],[]
    def append(tri,a,b):
        if len(tri):
            spec = dict(minus=a,plus=b)
            if spec not in out:
                out.append(spec)
            tags.append(np.full(len(tri),out.index(spec),int))
            pieces.append(tri)
    if bevel_ratio is not None:
        from .bevel import BeveledStack,bevel
        if len(unique)!=1 or not unique[0]:
            raise ValueError("Bevels require a uniform coating. Draw explicit partial layers")
        shape = bevel(base,heights[0],bevel_ratio,miter_limit,cancel)
        for j,depth in enumerate(heights[0]):
            check(cancel)
            append(shape.skin(base,depth),'pec' if j==0 else media[0][j-1],media[0][j])
        result = np.concatenate(pieces),np.concatenate(tags),out
        if not layout:
            return result
        base.block = np.zeros_like(base.block)
        feature = BeveledStack(bevel_ratio,miter_limit,shape)
        return (*result,UniformStack(base,shape.motion,heights[0],
                                     np.array([a[0] for a in tags]),feature))
    delta = _coating_offsets(base,np.array(list(map(bool,unique)))[groups],miter_limit)
    for i,stack in enumerate(unique):
        check(cancel)
        f = base.faces[groups==i]
        if not len(f):
            continue
        append(base.points[f],'pec',media[i][0])
        if not stack:
            continue
        for j in range(0,len(f),16384):
            check(cancel)
            part = f[j:j+16384]
            if _folded(base.points[part],delta[part],heights[i]).any():
                raise ValueError("Coating would invert or fold a face. Draw explicit layer interfaces")
        for j,depth in enumerate(heights[i][1:]):
            check(cancel)
            tri = base.points[f]+depth*delta[f]
            append(tri,media[i][j],media[i][j+1])
    _termination_walls(base,delta,groups,heights,media,append,cancel)
    result = np.concatenate(pieces),np.concatenate(tags),out
    if not layout:
        return result
    stack = None
    if len(unique)==1 and unique[0]:
        # All surface labels have the same stack. Retaining block borders
        # on the support would spuriously constrain the new triangulation.
        base.block = np.zeros_like(base.block)
        stack = UniformStack(base,delta,heights[0],np.array([a[0] for a in tags]))
    return (*result,stack)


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


def mesh_regions(scene, h, *, grading, fit, cancel, max_faces,clearance=None):
    """Keep projections local to a connected skin in narrow multilayers."""
    if scene.coating is not None:
        return scene.coating.remesh(scene.symmetry,h,grading=grading,fit=fit,cancel=cancel,
                                    max_faces=max_faces,clearance=clearance)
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
        new = symmetric_mesh(local,sym,h,grading=grading,cancel=cancel,max_faces=max_faces,clearance=clearance)
        if fit:
            new = fit_surface(new,local,sym,h,cancel,clearance)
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
