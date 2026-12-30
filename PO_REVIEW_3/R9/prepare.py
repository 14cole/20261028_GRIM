"""Two independent experiments on triangles, before the unmodified PO calculation."""
from collections import defaultdict, deque
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def align(t,az):
    """Find the principal horizontal direction, point its longer end toward +y."""
    area2 = np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
    w = area2 / area2.sum()
    v = t[:,:,:2]
    center = w @ v.mean(axis=1)
    mid = (v+v[:,[1,2,0]])/2 - center
    moment = np.einsum("tij,tik,t->jk",mid,mid,w)/3.
    values, vecs = np.linalg.eigh(moment)
    axis = vecs[:,-1]
    longitudinal = (v-center) @ axis
    skew = longitudinal.min()+longitudinal.max()
    if values[1] < 1.01*values[0] or abs(skew)<1e-9*np.sqrt(values[1]):
        raise ValueError("ambiguous horizontal direction")
    x,y = axis * np.sign(skew)
    yaw = np.degrees(np.arctan2(x,y))
    out = t.copy()
    out[:,:,:2] = np.rint((v @ np.array([[y,x],[-x,y]]))*2.**32)/2.**32
    out[out==0.] = 0.
    if len(np.unique(out.reshape(-1,3),axis=0)) != len(np.unique(t.reshape(-1,3),axis=0)):
        raise ValueError("coordinate collision")
    return out,np.round(az+yaw,9),yaw


def sides(face):
    a,b,c = face
    for i,j in ((a,b),(b,c),(c,a)):
        yield (min(i,j),max(i,j))


def reroute(uv, original):
    """Apply constrained Delaunay flips. Use exact integer tests in one projection."""
    def cross(a,b,c):
        ax,ay = uv[a]
        bx,by = uv[b]
        cx,cy = uv[c]
        return (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)

    def det(a,b,c,d):
        x,y = uv[d]
        def r2(k):
            return (uv[k][0]-x)**2 + (uv[k][1]-y)**2
        return (r2(a)*cross(b,c,d) - r2(b)*cross(a,c,d) + r2(c)*cross(a,b,d))

    faces = list(original)
    adjacent = defaultdict(set)
    for i,tri in enumerate(faces):
        for e in sides(tri):
            adjacent[e].add(i)
    boundary = {e for e,p in adjacent.items() if len(p)==1}
    pending = deque(sorted(e for e,p in adjacent.items() if len(p)==2))
    scale = max(max(abs(x),abs(y)) for x,y in uv.values())
    tolerance = 16 * scale
    count = 0
    while pending:
        e = pending.popleft()
        if len(adjacent[e])!=2:
            continue
        i,j = sorted(adjacent[e])
        a,b = e
        c,d = (sum(faces[k])-a-b for k in (i,j))
        replace = (min(c,d),max(c,d))
        if adjacent[replace] or c==d:
            continue
        ab,ad,ca,cb = cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)
        if min(abs(ab),abs(ad),abs(ca),abs(cb)) <= tolerance or ab*ad>=0 or ca*cb>=0:
            continue
        incircle = det(a,b,c,d) * (1 if ab>0 else -1)
        if incircle < 0 or (incircle==0 and replace>=e):
            continue
        for k in (i,j):
            for edge in sides(faces[k]):
                adjacent[edge].remove(k)
        faces[i],faces[j] = (a,c,d),(b,c,d)
        for k in (i,j):
            for edge in sides(faces[k]):
                adjacent[edge].add(k)
                if edge!=replace:
                    pending.append(edge)
        count += 1
        if count > 100*len(faces):
            raise RuntimeError("flip loop")
    if boundary != {e for e,p in adjacent.items() if len(p)==1}:
        raise ValueError("patch boundary changed")
    return faces,count


def planar(t, canonical=None):
    """Constrain each coplanar patch's complete boundary, including interior holes."""
    out, source, inv = np.unique((t if canonical is None else canonical).reshape(-1,3),
                                 axis=0,return_inverse=True,return_index=True)
    q = t.reshape(-1,3)[source]
    ids = inv.reshape(-1,3)
    lines = np.stack([ids,np.roll(ids,1,axis=1)],axis=-1).reshape(-1,2)
    _,opp,count = np.unique(np.sort(lines),axis=0,return_counts=True,return_inverse=True)
    if np.any(count!=2):
        raise ValueError("requires conforming closed input")
    a,b = (np.argsort(opp.ravel()).reshape(-1,2)//3).T
    n = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    area2 = np.linalg.norm(n,axis=1)
    n /= area2[:,None]
    span = np.linalg.norm(np.ptp(q,axis=0))
    def height(i,j):
        return abs(np.einsum("nkj,nj->nk",t[i]-t[j,0,None],n[j])).max(axis=1)
    coplanar = np.maximum(height(a,b),height(b,a))<1e-13*span
    adj = coo_matrix((np.ones(coplanar.sum()),(a[coplanar],b[coplanar])),shape=(len(t),)*2)
    _, labels = connected_components(adj,directed=False)
    replacements = 0
    order = np.argsort(labels)
    for rows in np.split(order,np.where(np.diff(labels[order]))[0]+1):
        if len(rows)<2:
            continue
        old = ids[rows]
        idx = np.unique(old)
        p = q[idx]-q[idx[0]]
        normal = n[rows[np.argmax(area2[rows])]]
        if max(abs(p @ normal))>1e-12*span:
            continue
        # Use the same dropped coordinate even in a near tie.
        if canonical is not None:
            # Preserve coplanarity decisions from the supplied mesh. Select diagonals
            # and break ties in the common frame using only its distinct vertices.
            p = out[idx] - out[idx[0]]
            far = p[np.argmax(np.linalg.norm(p,axis=1))]
            across = np.cross(far,p)
            normal = across[np.argmax(np.linalg.norm(across,axis=1))]
            normal /= np.linalg.norm(normal)
        drop = int(np.argmax(np.round(abs(normal),10)))
        coords = np.delete(p,drop,axis=1)
        uv = np.rint(coords*1e12/(span if canonical is None else np.linalg.norm(np.ptp(out,axis=0)))).astype(np.int64)
        mapping = dict(zip(idx.tolist(),uv.tolist()))
        new,num = reroute(mapping,old.tolist())
        new = np.array(new)
        if not np.array_equal(np.unique(new),idx):
            raise ValueError("vertex set changed")
        v = q[new]
        normals = np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        area = np.linalg.norm(normals,axis=1)
        if np.min(area)<=0 or abs(area.sum()-area2[rows].sum())>1e-12*span**2:
            raise ValueError("area changed")
        ids[rows] = new
        replacements += num
    ids.sort(axis=1)
    ids = ids[np.lexsort(ids[:,::-1].T)]
    return out[ids],replacements


def handed(t,az):
    """Resolve left vs right, independent of the viewing direction."""
    other = t * [-1.,1.,1.]
    q = np.unique(t.reshape(-1,3),axis=0)
    h = np.unique(other.reshape(-1,3),axis=0)
    diff = np.flatnonzero(q!=h)
    tie = not len(diff)
    if tie:
        # A perfectly mirrored vertex set supplies no left or right. Retain the
        # ambiguity in diagnostics. This tie break assumes stable vertex order.
        q,h=t,other
        diff = np.flatnonzero(q!=h)
    if not len(diff):
        raise ValueError("all vertices on the mirror plane")
    if q.flat[diff[0]] > h.flat[diff[0]]:
        return other, np.round(180.-az,9), True, tie
    return t,az,False,tie
