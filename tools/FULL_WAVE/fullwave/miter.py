"""Conservative common-diagonal changes on paired coating meshes."""
from __future__ import annotations

import numpy as np
from .topology import Mesh,check,edge_index,norm


def _area(t):
    return np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])


def _dot(a,b):
    return np.einsum('ij,ij->i',a,b)


def _folded(t,motion,depths):
    """Test every retained interface and the intervening signed-area minimum.

    The oriented double area vector has the form a + b*s + c*s**2 for
    normalized offset s in [0,1]. Its projection on the original normal
    can vanish between two levels with well oriented faces.
    """
    a = _area(t)
    d = motion*depths[-1]
    end = _area(t+d)
    c = _area(d)
    b = end-a-c
    aa = _dot(a,a)
    ac,ab = _dot(a,c),_dot(a,b)
    bad = (aa<=0.) | (_dot(a,end)<=0.)
    interior = (ac>0.) & (ab<0.) & (ab> -2.*ac)
    bad |= interior & (4.*aa*ac<=ab**2)
    for h in depths:
        if h:
            area = end if h==depths[-1] else _area(t+h*motion)
            bad |= _dot(a,area)<=.5*np.sqrt(aa*_dot(area,area))
    return bad


def _candidate(points,old,ids,delta,depths,limit):
    """A smooth, almost coplanar replacement with good shape on all skins."""
    a,b,c,d = ids
    new = np.array([[a,b,d],[a,d,c]])
    t = points[new]
    v = delta[new]
    old_area = _area(points[old])
    old_n = old_area/norm(old_area)[:,None]
    area = _area(t)
    if np.any(norm(area)==0.):
        return
    n = area/norm(area)[:,None]
    if old_n[0]@old_n[1]<.99 or np.min(n@old_n.T)<.99:
        return
    # Keep the normal advance check from the common transport. Never
    # introduce a new connection across a ridge with unlike offsets.
    advance = np.einsum('bti,bi->bt',v,n)
    if np.min(advance)<.5 or np.max(advance)>1.5 or _folded(t,v,depths).any():
        return
    worst,quality = 0.,1.
    for h in depths:
        x = t+h*v
        ab = x[0,1]-x[0,0]
        ad = x[0,2]-x[0,0]
        bc = x[1,2]-x[0,1]
        cross = np.cross(ad,bc)
        if not norm(cross)>0.:
            return
        # Signed separation of the two diagonal lines.
        sag = abs(ab@cross)/norm(cross)
        if sag>limit:
            return
        worst = max(sag,worst)
        lengths2 = np.sum((x-np.roll(x,1,axis=1))**2,axis=(1,2))
        quality = min(quality,np.min(2.*np.sqrt(3.)*norm(_area(x))/lengths2))
    if quality>=.12:
        return quality,worst,new


def paired_faces(m,delta,depths,h,cancel):
    """Repair isolated reversals by swapping the same edge on every layer.

    No vertex changes and no independent triangulations. Reject competing
    choices, existing diagonals, adjacent swaps and unresolved folds.
    """
    f = m.faces
    failures = []
    for j in range(0,len(f),16384):
        check(cancel)
        part = f[j:j+16384]
        failures.extend(j+np.flatnonzero(_folded(m.points[part],delta[part],depths)))
    if not failures:
        return f,None
    message = "Remeshed coating folds at an edge. Refine or draw explicit interfaces"
    edges,order,off = edge_index(f)
    count = np.diff(off)
    if np.any(count>2):
        raise ValueError(message)
    neighbor = np.full(f.size,-1,int)
    both = off[:-1][count==2]
    u,v = order[both],order[both+1]
    neighbor[u],neighbor[v] = v,u
    base = np.int64(f.max())+1
    keys = edges[:,0]*base+edges[:,1]
    limit = min(.02*h,.1*np.min(depths[depths>0.]))
    used,diagonals = set(),set()
    result = f.copy()
    worst = 0.
    for i,k in enumerate(failures):
        if not i%64:
            check(cancel)
        if k in used:
            continue
        choices = []
        for j in range(3):
            slot = neighbor[3*k+j]
            if slot<0:
                continue
            l,r = divmod(slot,3)
            if m.block[k]!=m.block[l]:
                continue
            a,b,c = np.roll(f[k],-j)
            d = f[l,r]
            key = min(a,d)*base+max(a,d)
            index = np.searchsorted(keys,key)
            if index<len(keys) and key==keys[index]:
                continue
            proposal = _candidate(m.points,f[[k,l]],(a,b,c,d),delta,depths,limit)
            if proposal is not None:
                choices.append((*proposal,l,key))
        if not choices:
            raise ValueError(message)
        choices.sort(key=lambda choice:choice[0],reverse=True)
        value,sag,new,l,key = choices[0]
        if (l in used or key in diagonals or
                (len(choices)>1 and abs(value-choices[1][0])<1.e-9)):
            raise ValueError(message)
        result[[k,l]] = new
        used.update((k,l))
        diagonals.add(key)
        worst = max(sag,worst)
    return result,(f"Replaced {len(diagonals)} paired diagonals for {len(failures)} folded faces. "
                   f"Maximum diagonal separation {worst:.4g} m. No vertex displacement")


def split_offsets(points,faces,delta,depth,h,limit,cancel):
    """Bisect stretched edges on every skin without changing any surface.

    The norm of a linearly transported edge is convex in depth, so the
    endpoints bound the entire stack. Complete two marked edges to
    three before every split to preserve reflection and rotation orbits
    without a tie-breaking diagonal.
    """
    from .remesh import split_marked
    mesh = Mesh(points,faces,np.zeros(len(faces),int))
    initial = len(points)
    longest = 0.
    for _ in range(9):
        check(cancel)
        e,order,off = edge_index(mesh.faces)
        i,j = e.T
        v = mesh.points[i]-mesh.points[j]
        length = np.maximum(norm(v),norm(v+depth*(delta[i]-delta[j])))
        longest = max(length.max(),longest)
        marked = length>1.85*h
        if not marked.any():
            count = len(mesh.points)-initial
            note = (f"Added {count} paired edge midpoints. Longest edge "
                    f"{longest:.5g} m before and {length.max():.5g} m after") if count else None
            return mesh.triangles,delta[mesh.faces],note
        degree = np.diff(off)
        ids = np.empty(mesh.faces.size,int)
        ids[order] = np.repeat(np.arange(len(e)),degree)
        ids = ids.reshape(-1,3)
        while True:
            check(cancel)
            pairs = np.sum(marked[ids],axis=1)==2
            if not np.any(pairs):
                break
            marked[ids[pairs]] = True
        if len(mesh.faces)+degree[marked].sum()>limit:
            raise ValueError("Paired coating refinement exceeds the surface limit. Draw explicit interfaces")
        delta = np.vstack((delta,delta[e[marked]].mean(axis=1)))
        mesh,_,_ = split_marked(mesh,[],e,order,degree,marked)
    raise ValueError("A stretched coating edge exceeds the refinement limit. Draw explicit interfaces")
