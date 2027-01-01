"""A uniform coating truncated at convex ridges of a closed skin."""
from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from .topology import check,edge_index,norm,normals,unit
from .miter import _area,_folded


def _fan(m,slots,start):
    """Walk the oriented vertex link, beginning on a ridge."""
    f = m.faces
    p,q = np.divmod(slots,3)
    link = {int(a): (int(k),int(b)) for k,a,b in zip(
        slots,f[p,(q+1)%3],f[p,(q+2)%3])}
    rays = []
    order = []
    a = start
    while a in link:
        rays.append(a)
        j,a = link.pop(a)
        order.append(j)
    if a!=start or len(order)!=len(slots):
        raise ValueError("Coating ridge needs a single closed fan at every vertex")
    return np.asarray(rays),np.asarray(order)


def _end(m,i,rays,slots,n):
    """Locate the cut opposite the ridge, retaining an unsplit terminal face."""
    # The first and last triangles share the ridge. Their
    # normals distinguish the sides independent of the face winding.
    diff = unit(n[slots[-1]//3]-n[slots[0]//3])
    a = unit(m.points[rays[1:]]-m.points[i])@diff
    if a[0]<0:
        a = -a
    a[np.abs(a)<1.e-7] = 0.
    p = np.count_nonzero(a>0)
    q = len(a)-np.count_nonzero(a<0)
    if (not 0<p<=q<len(a) or q>p+1 or (a[:p]<=0).any() or (a[q:]>=0).any()):
        raise ValueError("Ambiguous cut across the terminal fan of a coating ridge")
    # p rays before the cut, one ray exactly on the cut or a single
    # straddling face. Include such a face in both fits at the vertex.
    return p+1,q


def _validate(t,dx,n,depths,collapsed):
    """Check both ordinary and initially collapsed faces over the whole offset."""
    a,b,c = t.transpose(1,0,2)
    u,v,w = dx.transpose(1,0,2)
    da = np.cross(v-u,c-a)+np.cross(b-a,w-u)
    if _folded(t[~collapsed],dx[~collapsed],depths).any():
        raise ValueError("Offset inverts a coating patch. Draw explicit interfaces")
    if collapsed.any():
        # Initial area vanishes on a new bevel. Area / depth is affine.
        # The cone making at most 60 degrees with n is convex.
        for end in (da,da+depths[-1]*_area(dx)):
            if (np.einsum('ij,ij->i',end[collapsed],n[collapsed])<=.5*norm(end[collapsed])).any():
                raise ValueError("Bevel reverses or folds as the coating grows")


@dataclass
class Bevel:
    support: np.ndarray
    motion: np.ndarray
    note: str
    endpoints: np.ndarray
    ridges: np.ndarray

    def skin(self,m,depth):
        return self.support+depth*self.motion if depth else m.triangles


def bevel(m,depths,ratio,limit,cancel=None):
    """Replace each long convex dihedral miter with a pair of corner offsets.

    The plane that closes a ridge is normal to its outward bisector,
    at one coating depth. A common vertex on a chamfer is solved against
    all incident planes on that side and every adjoining closing plane.
    """
    check(cancel)
    from .regions import _coating_offsets
    f,x = m.faces,m.points
    t = m.triangles
    n = normals(t)
    edges,order,off = edge_index(f)
    if np.any(np.diff(off)!=2):
        raise ValueError("Beveled coating requires a closed support")
    a,b = order[off[:-1]],order[off[:-1]+1]
    dp = np.einsum('ij,ij->i',n[a//3],n[b//3])
    if np.any(np.abs(1.+dp-2./ratio**2)<1.e-10):
        raise ValueError("Bevel ratio lies on an edge threshold. Choose a distinct ratio")
    ids = np.flatnonzero(1.+dp<2./ratio**2)
    if not len(ids):
        raise ValueError("No sharp coating ridge at the selected bevel ratio")
    a,b = a[ids],b[ids]
    if np.any(np.einsum('ij,ij->i',n[a//3],x[f.ravel()[b]]-x[edges[ids,0]])>=0):
        raise ValueError("Cannot bevel a reentrant edge. Draw explicit layer interfaces")
    axis = unit(n[a//3]+n[b//3])
    inc = defaultdict(list)
    for (i,j),z in zip(edges[ids],axis):
        inc[i].append((j,z))
        inc[j].append((i,z))
    if max(map(len,inc.values()))>2:
        raise ValueError("Branched coating ridge. Draw explicit layer interfaces")
    delta = _coating_offsets(m,np.ones(len(f),bool),limit,ordinary=False)
    flat = f.ravel()
    corners = delta[flat].copy()
    slots = np.argsort(flat,kind='stable')
    ptr = np.r_[0,np.cumsum(np.bincount(flat,minlength=len(x)))]
    splits = []
    gaps = []
    for count,(i,ridges) in enumerate(inc.items()):
        if not count%128:
            check(cancel)
        rays,seq = _fan(m,slots[ptr[i]:ptr[i+1]],ridges[0][0])
        if len(ridges)==2:
            left = right = int(np.flatnonzero(rays==ridges[1][0])[0])
        else:
            left,right = _end(m,i,rays,seq,n)
        offsets = []
        for group in (seq[:left],seq[right:]):
            rows = np.vstack((n[group//3],[z for j,z in ridges]))
            v = np.linalg.pinv(rows,rcond=.08)@np.ones(len(rows))
            if np.max(np.abs(rows@v-1.))>.5:
                raise ValueError("Ambiguous local offset at a beveled ridge")
            corners[group] = v
            offsets.append(v)
        if left>right:
            splits.append((seq[right],*offsets))
        elif len(ridges)==1:
            gaps.append((seq[right],*offsets))
    if np.max(norm(corners))>limit:
        raise ValueError("An offset exceeds the miter limit after beveling")
    dx = corners.reshape(t.shape)
    advance = np.einsum('bti,bi->bt',dx,n)
    if np.min(advance)<.5 or np.max(advance)>1.5:
        raise ValueError("The local coating depth is unresolved after beveling")
    extra = []
    motion = []
    normal = []
    collapse = []
    def bridge(indices,v,target):
        y = x[indices]
        if len(indices)==3:
            collapse.append(True)
            extra.append(y)
            motion.append(v)
            normal.append(target)
            return
        c,d = y.mean(0),np.mean(v,axis=0)
        for k in range(4):
            collapse.append(len(set(indices))==2 or indices[k-1]==indices[k])
            extra.append([y[k-1],y[k],c])
            motion.append([v[k-1],v[k],d])
            normal.append(target)
    # If triangle A follows i -> j, the closing face follows jA ->
    # iA -> iB -> jB. The opposite side has j -> i on triangle B.
    for count,(l,r,z) in enumerate(zip(a,b,axis)):
        if not count%256:
            check(cancel)
        p,q = divmod(l,3)
        i,j = f[p,(q+1)%3],f[p,(q+2)%3]
        s,w = divmod(r,3)
        bridge([j,i,i,j],[dx[p,(q+2)%3],dx[p,(q+1)%3],
                            dx[s,(w+2)%3],dx[s,(w+1)%3]],z)
    keep = np.ones(len(f),bool)
    for k,u,v in gaps:
        p,q = divmod(k,3)
        i,j = f[p,q],f[p,(q+1)%3]
        if j in inc:
            raise ValueError("Two bevels end on the same edge. Draw explicit interfaces")
        bridge([i,j,i],[u,delta[j],v],n[p])
    for k,u,v in splits:
        p,q = divmod(k,3)
        i,j,l = np.roll(f[p],-q)
        if not keep[p] or j in inc or l in inc:
            raise ValueError("Two bevels end on the same face. Draw explicit interfaces")
        keep[p] = False
        bridge([i,j,l,i],[u,delta[j],delta[l],v],n[p])
    support = np.concatenate([t[keep],np.array(extra)])
    motion = np.concatenate([dx[keep],np.array(motion)])
    collapsed = np.r_[np.zeros(keep.sum(),bool),collapse]
    ref = np.vstack([n[keep],normal])
    for j in range(0,len(support),16384):
        check(cancel)
        sl = slice(j,j+16384)
        _validate(support[sl],motion[sl],ref[sl],depths,collapsed[sl])
    note = (f"Beveled {len(ids)} convex edges at {len(inc)} ridge vertices. "
            f"Maximum offset {norm(motion).max():.5g} times depth. "
            f"Normal advance {advance.min():.5g} to {advance.max():.5g} times depth")
    ends = [i for i,r in inc.items() if len(r)==1]
    return Bevel(support,motion,note,x[ends],x[edges[ids]])


def compare(a,b,h,depth,cancel):
    """Repeat the cut on the remeshed support only if it follows the CAD ridges."""
    from scipy.spatial import cKDTree
    error = "Remeshed bevel no longer follows the original ridge. Refine or draw explicit interfaces"
    def length(r):
        return norm(r[:,1]-r[:,0]).sum()
    if (len(a.endpoints)!=len(b.endpoints) or
            abs(length(a.ridges)/length(b.ridges)-1.)>.025):
        raise ValueError(error)
    tolerance = min(.03*h,.25*depth)
    for p,q in ((a,b),(b,a)):
        if len(p.endpoints):
            d,i = cKDTree(p.endpoints).query(q.endpoints)
            if d.max()>tolerance or len(np.unique(i))!=len(i):
                raise ValueError(error)
        # Query all candidate segments by dyadic size. A point within
        # tolerance of a segment must be in the midpoint ball.
        r = p.ridges
        centers = r.mean(1)
        half = norm(r[:,1]-r[:,0])*.5
        bins = np.frexp(half)[1]
        levels = []
        for k in np.unique(bins):
            take = np.where(bins==k)[0]
            levels.append((cKDTree(centers[take]),take,half[take].max()+tolerance))
        pts = np.vstack([q.ridges.reshape(-1,3),q.ridges.mean(1)])
        for j in range(0,len(pts),256):
            check(cancel)
            v = pts[j:j+256]
            unmatched = np.ones(len(v),bool)
            for tree,take,radius in levels:
                remaining = np.flatnonzero(unmatched)
                if not len(remaining):
                    break
                count = tree.query_ball_point(v[remaining],radius,return_length=True)
                if count.sum()>262144:
                    raise ValueError("Too many nearby bevel edges. Supply explicit interfaces")
                if not count.sum():
                    continue
                lists = tree.query_ball_point(v[remaining],radius)
                i = np.repeat(remaining,count)
                segments = r[take[np.concatenate(lists).astype(int)]]
                y = v[i]-segments[:,0]
                w = segments[:,1]-segments[:,0]
                t = np.einsum('ij,ij->i',y,w)/np.einsum('ij,ij->i',w,w)
                d = norm(y-np.clip(t,0.,1.)[:,None]*w)
                unmatched[i[d<=tolerance]] = False
            if unmatched.any():
                raise ValueError(error)


@dataclass
class BeveledStack:
    ratio: float
    limit: float
    initial: Bevel

    def remesh(self,m,blocks,depths,h,max_faces,cancel):
        from .topology import index
        current = bevel(m,depths,self.ratio,self.limit,cancel)
        compare(self.initial,current,h,depths[-1],cancel)
        if len(current.support)>max_faces:
            raise ValueError("Beveled skin exceeds the surface limit. Supply explicit interfaces")
        pieces = []
        for d in depths:
            check(cancel)
            pieces.append(current.skin(m,d))
        mesh = index(np.concatenate(pieces),np.repeat(blocks,list(map(len,pieces))))
        mesh.notes = m.notes+[self.initial.note,current.note]
        return mesh
