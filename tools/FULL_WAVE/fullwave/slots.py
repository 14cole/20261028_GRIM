"""Narrow air channels on conductors, including rectangular grooves of revolution."""
from dataclasses import replace

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from .proximity import facing
from .topology import norm,check


def parallel_air(mesh,sign,h,k,cancel=None):
    """Screen parallel exterior patches without confusing a gap with a thin wall."""
    check(cancel)
    f = np.concatenate([mesh.faces[sign>0],mesh.faces[sign<0,::-1]])
    if not len(f):
        return None
    t = mesh.points[f]
    cross = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    twice = norm(cross)
    n = cross/twice[:,None]
    center = t.mean(1)
    q,j = facing(t,center,n,.5*h,cancel)
    sep = q-center
    gap = norm(sep)
    keep = ((j>=0)&(gap>2.e-9*mesh.size)&(np.sum(n*sep,axis=1)>.98*gap)
            &(np.sum(n*n[j],axis=1)<-.98))
    if not keep.any():
        return None
    check(cancel)
    # Avoid pooling isolated close samples on distant parts of the body.
    touched,ids = np.unique(f[keep],return_inverse=True)
    ids = ids.reshape(-1,3)
    links = coo_matrix((np.ones(2*len(ids),bool),
                        (np.repeat(ids[:,0],2),ids[:,1:].ravel())),shape=(len(touched),)*2)
    count,labels = connected_components(links,directed=False)
    group = labels[ids[:,0]]
    area = .5*np.bincount(group,twice[keep])
    scale = np.sqrt(area)
    upper = np.zeros(count)
    np.maximum.at(upper,group,gap[keep])
    merit = scale/np.maximum(4*upper,.1*2*np.pi/k)
    index = int(merit.argmax())
    check(cancel)
    return dict(samples=int(keep.sum()),groups=int(count),minimum_m=float(gap[keep].min()),
                fraction_h=float(gap[keep].min()/h),largest_merit=float(merit[index]),
                area_m2=float(area[index]),width_m=float(upper[index]),
                wavelengths=float(scale[index]*k/(2*np.pi)),warn=bool(merit[index]>=1.))


def _lines(p,strips,cancel):
    """Group collinear profile pieces for recognition, preserving all original stations."""
    adjacent = {}
    for i,(a,b,tag) in enumerate(strips):
        adjacent.setdefault(a,[]).append((b,i))
        adjacent.setdefault(b,[]).append((a,i))
    straight = set()
    for node,neighbors in adjacent.items():
        if len(neighbors)!=2:
            continue
        (a,i),(b,j) = neighbors
        u,v = p[a]-p[node],p[b]-p[node]
        if (strips[i][2]==strips[j][2] and u@v<0 and
                abs(u[0]*v[1]-v[0]*u[1])<1.e-8*abs(u@v)):
            straight.add(node)
    used = set()
    lines = []
    ends = {}
    for a,neighbors in adjacent.items():
        if a in straight:
            continue
        check(cancel)
        for b,i in neighbors:
            if i in used:
                continue
            path = [a,b]
            edges = [i]
            used.add(i)
            while b in straight:
                left,right = adjacent[b]
                b,i = left if left[1]!=i else right
                if i in used:
                    raise ValueError("Repeated flat segment on a closed conductor")
                path.append(b)
                edges.append(i)
                used.add(i)
            number = len(lines)
            ends.setdefault(a,[]).append((number,b))
            ends.setdefault(b,[]).append((number,a))
            lines.append((path,edges))
    return lines,ends


def _inside(p,edges,q):
    """Parity of crossings from q toward increasing radius in a closed PEC meridian."""
    r,z = q
    a,b = p[edges[:,0]],p[edges[:,1]]
    cut = (a[:,1]>z)!=(b[:,1]>z)
    u,v = a[cut],b[cut]
    radii = u[:,0]+(z-u[:,1])*(v[:,0]-u[:,0])/(v[:,1]-u[:,1])
    return np.count_nonzero(radii>r)%2


def _find(profile,h,k,cancel):
    p,strips = profile.points,profile.strips
    lines,ends = _lines(p,strips,cancel)
    edges = np.asarray(strips,int)[:,:2]

    def other(node,current):
        incoming = ends[node]
        if len(incoming)==2:
            a,b = incoming
            return b if a[0]==current else a
        return None

    slots = []
    for i,(path,_) in enumerate(lines):
        check(cancel)
        a,b = path[0],path[-1]
        d = p[b]-p[a]
        width = np.linalg.norm(d)
        if not 0.<width<.75*h:
            continue
        walls = other(a,i),other(b,i)
        if None in walls:
            continue
        (left,x),(right,y) = walls
        u,v = p[x]-p[a],p[y]-p[b]
        lu,lv = np.linalg.norm(u),np.linalg.norm(v)
        depth = min(lu,lv)
        if (depth<max(4*width,.1*2*np.pi/k) or abs(u@d)>1.e-6*lu*width
                or np.linalg.norm(u/lu-v/lv)>1.e-6):
            continue
        # A fin has precisely the same local incidence. Only a point in
        # air is eligible. Do not operate on an end at a pole.
        q = .5*(p[a]+p[b])+.5*depth*(u/lu)
        if min(p[a,0],p[b,0],p[x,0],p[y,0])<=0. or _inside(p,edges,q):
            continue
        lips = other(x,left),other(y,right)
        if None in lips:
            continue
        slots.append((width,depth,((x,left,lips[0][0]),(y,right,lips[1][0]))))
    return lines,slots


def _steps(length,h,width,wall):
    """Geometric grading from the opening, then a cap down the channel."""
    step = max(.25*width,h/64.)
    distance = step
    points = []
    while distance<min(.45*length,1.8*h) and step<.72*h:
        points.append(distance)
        step *= 1.8
        distance += step
    if wall:
        begin = points[-1] if points else 0.
        cap = max(h/3.,min(h,2.*width))
        n = max(1,int(np.ceil((length-begin)/cap)))
        if n>350000:
            raise ValueError("Too many axial samples for a narrow air channel. Check the units")
        points.extend(np.linspace(begin,length,n+1)[1:-1])
    return points


def grooves(profile,h,k,enabled,cancel=None):
    """Recognize deep rectangular air grooves on a verified PEC profile.

    Split meridian lines only. Never move a corner, alter the groove
    width or resample the polygon in azimuth.
    """
    check(cancel)
    if len(profile.strips)<5:
        return profile,None
    if len(profile.strips)*profile.count>350000:
        raise ValueError("Rotational mesh exceeds the face limit")
    lines,slots = _find(profile,h,k,cancel)
    if not slots:
        return profile,None
    widths,depths,_ = zip(*slots)
    info = dict(count=len(slots),minimum_m=float(min(widths)),maximum_depth_m=float(max(depths)),
                depths_wavelengths=[float(x*k/(2*np.pi)) for x in depths],
                extra_rings=0,enabled=bool(enabled),limited=bool(min(widths)<h/16.))
    if not enabled:
        return profile,info
    p = profile.points
    inserts = {}
    sense = {}
    for width,_,ends in slots:
        check(cancel)
        for mouth,wall,lip in ends:
            for number in (wall,lip):
                path,edges = lines[number]
                if path[0]!=mouth:
                    path,edges = path[::-1],edges[::-1]
                d = np.r_[0.,np.cumsum(norm(np.diff(p[path],axis=0)))]
                for j,i in enumerate(edges):
                    sense.setdefault(i,path[j])
                for iteration,a in enumerate(_steps(d[-1],h,width,number==wall)):
                    if iteration%512==0:
                        check(cancel)
                    j = int(np.searchsorted(d,a))-1
                    # Retain nearby CAD breaks instead of creating a sliver.
                    if (j<0 or j>=len(edges) or
                            min(a-d[j],d[j+1]-a)<.1*max(.25*width,h/64.)):
                        continue
                    i = edges[j]
                    t = (a-d[j])/(d[j+1]-d[j])
                    s = t if path[j]==profile.strips[i][0] else 1.-t
                    inserts.setdefault(i,[]).append(s)
    strips = []
    points = p.tolist()
    for i,(a,b,tag) in enumerate(profile.strips):
        if i%512==0:
            check(cancel)
        if i not in inserts:
            strips.append((a,b,tag))
            continue
        delta = p[b]-p[a]
        path = [a]
        last = 0.
        for t in sorted(inserts[i]):
            if (t-last)*np.linalg.norm(delta)<h/640.:
                continue
            if (len(points)+1-len(p)+len(profile.strips))*profile.count>350000:
                raise ValueError("Rotational mesh exceeds the face limit after groove refinement")
            path.append(len(points))
            points.append((p[a]+t*delta).tolist())
            last = t
        path.append(b)
        if sense[i]==b:
            path.reverse()
        strips.extend((v,w,tag) for v,w in zip(path,path[1:]))
    info['extra_rings'] = len(points)-len(p)
    if not info['extra_rings']:
        return profile,info
    return replace(profile,points=np.asarray(points),strips=strips),info
