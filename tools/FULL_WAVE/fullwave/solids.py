"""Resolve a user-ordered stack of independent, closed material solids.

Every component of a named block contributes the same medium. At a
point in several solids the last covering block in solid_order wins.
Keep exactly the interface separating the two final occupants.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from .regions import incidence_sign,orient_regions
from .topology import (_conform, _joined, check, contacts, edge_index, index,
                       partition_faces, separate_solids, signed_volume, winding)


def _canonical(t,labels,names,order):
    """Give the cutters a stable order without relying on CAD winding or face order."""
    points,faces = np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    faces = np.sort(faces.reshape(-1,3),axis=1)
    rank = {name:i for i,name in enumerate(order)}
    tags = np.array([rank[name] for name in names])[labels]
    take = np.lexsort((*faces.T[::-1],tags))
    return points[faces[take]],tags[take]


def _connected(size,i,j):
    graph = coo_matrix((np.ones(len(i),np.int8),(i,j)),shape=(size,size))
    return connected_components(graph,directed=False,return_labels=True)


def _check_vertices(mesh,cancel):
    """Require a connected fan at each vertex, including at multiple junctions."""
    check(cancel)
    f = mesh.faces
    _,order,off = edge_index(f)
    # A corner is indexed by 3*face+local vertex. Consecutive members
    # of a shared edge connect the corresponding corners at both ends.
    idx = np.arange(len(order)-1)
    idx = idx[~np.isin(idx,off[1:-1]-1)]
    a = order//3*3+(order+1)%3
    b = order//3*3+(order+2)%3
    swap = f.ravel()[a]>f.ravel()[b]
    u,v = np.where(swap,b,a),np.where(swap,a,b)
    n,_ = _connected(f.size,np.r_[u[idx],v[idx]],np.r_[u[idx+1],v[idx+1]])
    if n!=len(np.unique(f)):
        raise ValueError("Ordered solids touch only at a point. Give them contact area or a gap")


def _contains(skin,points,cancel):
    inside = np.empty(len(points),bool)
    size = max(1,200000//len(skin))
    for j in range(0,len(points),size):
        check(cancel)
        sl = slice(j,j+size)
        w = winding(skin,points[sl])
        if not np.all((abs(w)<.01)|(abs(w-1.)<.01)):
            raise ValueError("Unable to locate a material boundary. Check the gap or self-contact")
        inside[sl] = w>.5
    return inside


def _sides(i,skin,candidate,owner,hits,adj,parent,centers,normal,tol,cancel):
    """Test both sides on intersected faces, once per continuous patch elsewhere."""
    # Without a contact, the complete boundary of a connected closed
    # component lies on one side of this skin. At contacts remove all
    # faces touching the skin before finding connected components.
    a,b = hits.T
    touched = np.r_[a[owner[b]==i],b[owner[a]==i]]
    cut = np.zeros(len(owner),bool)
    cut[touched] = True
    if len(touched):
        x,y = adj
        walk = ~cut[x]&~cut[y]
        _,group = _connected(len(owner),x[walk],y[walk])
    else:
        group = owner
    near = cut[parent[candidate]]
    inside = np.empty(len(candidate),bool)
    outside = np.empty_like(inside)
    if not near.all():
        far = candidate[~near]
        _,reps,inv = np.unique(group[parent[far]],return_index=True,return_inverse=True)
        occupied = _contains(skin,centers[far[reps]],cancel)
        inside[~near] = outside[~near] = occupied[inv.ravel()]
    if near.any():
        cells = candidate[near]
        p = centers[cells]
        d = 4.*tol*normal[parent[cells]]
        inside[near] = _contains(skin,p-d,cancel)
        outside[near] = _contains(skin,p+d,cancel)
        # On coincident faces only one ordering is retained. Check at
        # shorter offsets to avoid silently closing a narrow passage.
        diff = inside[near]!=outside[near]
        if diff.any():
            q = p[diff]
            shift = d[diff]/8.
            if (np.any(_contains(skin,q-shift,cancel)!=inside[near][diff]) or
                    np.any(_contains(skin,q+shift,cancel)!=outside[near][diff])):
                raise ValueError("Ordered material faces are too close to separate. Resolve the gap")
    return inside,outside


def _interfaces(m,owner,hits,media,cancel):
    polys,parent,center,normal,tol = partition_faces(m,hits,cancel)
    t = m.triangles
    _,rows,offset = edge_index(m.faces)
    if not np.all(np.diff(offset)==2):
        raise ValueError("Each ordered input must be a closed solid")
    adj = (rows.reshape(-1,2)//3).T
    count = int(owner.max())+1
    _,first = np.unique(owner,return_index=True)
    block = m.block[first]
    # separate_solids enumerates the components in block order.
    if np.any(np.diff(block)<0) or not np.array_equal(m.block,block[owner]):
        raise ValueError("Give each ordered solid just one interior medium")
    piece = owner[parent]
    active = np.ones(len(parent),bool)
    other = np.full(len(parent),-1)
    for i in reversed(range(count)):
        check(cancel)
        skin = t[owner==i]
        lo,hi = skin.min((0,1))-tol,skin.max((0,1))+tol
        test = np.flatnonzero(active&(piece!=i)&(other<0)&np.all((center>=lo)&(center<=hi),1))
        if not len(test):
            continue
        minus,plus = _sides(i,skin,test,owner,hits,adj,parent,center,normal,tol,cancel)
        # A higher-ranked solid on either side masks this face. When
        # opposite solids share a face, only the higher rank owns it.
        active[test[(piece[test]<i)&(minus|plus)]] = False
        other[test[plus]] = i
    names = np.array([media[j] for j in block]+['air'],object)
    left,right = names[piece],names[other]
    keep = np.flatnonzero(active&(left!=right))
    if not len(keep):
        raise ValueError("solid_order leaves no exposed interface. Check the order and the air cutouts")
    pairs = sorted(set(zip(left[keep],right[keep])))
    lookup = {pair:j for j,pair in enumerate(pairs)}
    labels = [lookup[left[k],right[k]] for k in keep]
    if len(hits):
        out = _conform([polys[j] for j in keep],labels,tol,cancel)
    else:
        out = index(t[parent[keep]],labels,0.)
    _check_vertices(out,cancel)
    if len(contacts(out,cancel)):
        raise ValueError("Ordered solids left a nonconforming seam. Supply explicit shared interfaces")
    junctions = orient_regions(out,pairs,cancel,directed=True)
    volume = {}
    triangles = out.triangles
    for name in sorted(set(media)-{'air'}):
        check(cancel)
        sign = np.array([incidence_sign(p,name) for p in pairs])[out.block]
        if not np.any(sign):
            volume[name] = 0.
            continue
        skin = np.concatenate([triangles[sign<0],triangles[sign>0,::-1]])
        vol = float(signed_volume(skin))
        if not np.isfinite(vol) or vol<=0.:
            raise ValueError(f"Cannot confirm an enclosed volume for {name!r}. Check the interfaces")
        volume[name] = vol
    info = dict(solids=count,intersecting_pairs=len(hits),pieces=len(parent),volume_m3=volume,
                removed=len(parent)-len(keep),interfaces=[list(p) for p in pairs],
                junctions=bool(junctions),triangles=len(out.faces))
    return _joined(out),pairs,info


def _groups(f):
    """Connect all faces of each fan, accounting for multiway edges."""
    _,order,off = edge_index(f)
    idx = np.arange(len(order)-1)
    idx = idx[~np.isin(idx,off[1:-1]-1)]
    return _connected(len(f),order[idx]//3,order[idx+1]//3)


def _visible(mesh,pairs,info,cancel):
    """Eliminate sealed pockets before exposing the cut model to the field solver.

    A closed PEC that surrounds an opening includes the walls of the
    passage. Any other complete connected interface can only lie
    inside or outside this skin. One point per component suffices.
    """
    sign = np.array([incidence_sign(pair,'pec') for pair in pairs])[mesh.block]
    if not np.any(sign):
        return mesh,pairs
    count,patch = _groups(mesh.faces)
    t,b = mesh.triangles,mesh.block
    hidden = np.zeros(count,bool)
    if count>1:
        # Keep the two orientations distinct. A closed air pocket
        # has a negative signed volume on the PEC side.
        _,first = np.unique(patch,return_index=True)
        samples = t[first].mean(1)
        metal = np.flatnonzero(sign)
        n,group = _groups(mesh.faces[metal])
        for j in range(n):
            check(cancel)
            ids = metal[group==j]
            host = patch[ids[0]]
            if hidden[host]:
                continue
            shell = t[ids]
            flip = sign[ids]>0
            shell[flip] = shell[flip,::-1]
            if signed_volume(shell)<=0.:
                continue
            low,high = shell.min((0,1)),shell.max((0,1))
            test = np.flatnonzero(~hidden&(np.arange(count)!=host)&
                                  np.all((samples>=low)&(samples<=high),1))
            hidden[test] = _contains(shell,samples[test],cancel)
    keep = ~hidden[patch]
    if not np.any(keep):
        raise ValueError("No exposed exterior around the ordered conductor")
    if hidden.any():
        info.update(shielded_patches=int(hidden.sum()),shielded_faces=int((~keep).sum()))
    if not hidden.any() and not np.any(sign>0):
        return mesh,pairs
    # An exposed hole through one metal must use the same bare-metal
    # solver as its support. All walls face out of the PEC region.
    t[sign>0] = t[sign>0,::-1]
    keys = [(a,b) if b!='pec' else (b,a) for a,b in pairs]
    new = sorted({keys[j] for j in np.unique(b[keep])})
    remap = {pair:j for j,pair in enumerate(new)}
    labels = np.array([remap.get(key,-1) for key in keys])[b[keep]]
    out = index(t[keep],labels,0.)
    orient_regions(out,new,cancel,directed=True)
    info.update(exposed_interfaces=[list(p) for p in new],exposed_triangles=len(out.faces))
    return _joined(out),new


def resolve(t,labels,names,blocks,materials,order,weld,cancel):
    """Return a standard job with one boundary per surviving change of material."""
    check(cancel)
    if set(order)!=set(names) or len(np.unique(labels))!=len(order):
        raise ValueError(f"solid_order needs each nonempty mesh block exactly once. Found {names}")
    if not isinstance(blocks,dict) or set(blocks)!=set(order):
        raise ValueError("solid_order needs an explicit boundary for each block, without a wildcard")
    if set(materials)&{'pec','air'}:
        raise ValueError("The material names pec and air are reserved")
    media = []
    for name in order:
        spec = blocks[name]
        if (not isinstance(spec,dict) or set(spec)!={'minus','plus'} or spec['plus']!='air'):
            raise ValueError("solid_order requires closed blocks with minus and plus=air only. "
                             "Supply explicit shared interfaces for sheets, impedance or coatings")
        if spec['minus'] not in ('pec','air') and spec['minus'] not in materials:
            raise ValueError(f"Unknown interior material for ordered block {name!r}")
        media.append(spec['minus'])
    t,labels = _canonical(t,labels,names,order)
    try:
        m,owner,hits = separate_solids(t,labels,weld,cancel,strict_blocks=True)
        out,pairs,info = _interfaces(m,owner,hits,media,cancel)
        out,pairs = _visible(out,pairs,info,cancel)
    except ValueError as exc:
        raise ValueError(f"Cannot partition solid_order. {exc}") from exc
    info.update(order=list(order),media=media,input_triangles=len(t))
    rules = {f'interface{j}':dict(minus=a,plus=b) for j,(a,b) in enumerate(pairs)}
    return out.triangles,out.block,tuple(rules),rules,info
