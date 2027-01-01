"""Refine near close, facing portions of the exterior air boundary."""
from __future__ import annotations

import ctypes as ct
import numpy as np
from scipy.spatial import cKDTree

from .native import I,library,project
from .topology import norm,normals,check


def _dot(a,b):
    return np.sum(a*b,axis=-1)


def facing(t,p,n,radius,cancel=None):
    from .assembly import _parallel
    t,p,n = [np.ascontiguousarray(data,float) for data in (t,p,n)]
    if (not 0<len(t)<=10**8 or t.shape!=(len(t),3,3) or not 0<len(p)<=10**8 or
            p.shape!=(len(p),3) or n.shape!=p.shape or not radius>0):
        raise ValueError("Invalid clearance projection")
    q,i = np.empty_like(p),np.empty(len(p),np.int32)
    stop = I(0)
    lib = library()
    def search(start,end):
        status = lib.fw_clearance(len(t),t.ctypes.data,len(p),p.ctypes.data,n.ctypes.data,
                                  radius,q.ctypes.data,i.ctypes.data,ct.byref(stop))
        if status<0:
            raise MemoryError("Cannot allocate the air clearance tree")
        if status:
            raise InterruptedError("Air clearance check canceled")
    _parallel(1,1,search,stop,cancel,interruptible=len(p)>30000)
    return q,i


class Clearance:
    def __init__(self,x,y,sizes,pins):
        self.x,self.y = x,y
        self.gap = norm(y-x)
        self.tree = cKDTree(np.vstack([x,y]))
        self.sizes = sizes
        self.pins = pins

    def sizes_at(self,p):
        # Interpolate the lower envelope of local caps with gradual
        # growth toward the undisturbed mesh. Limit temporary storage.
        out = np.empty(len(p))
        k = min(self.tree.n,8)
        for j in range(0,len(p),65536):
            sl = slice(j,j+65536)
            d,i = self.tree.query(p[sl],k=k)
            out[sl] = np.min(self.sizes[i%len(self.x)]+.36*d,axis=1)
        return out

    def motion(self,p):
        d,i = self.tree.query(p)
        cap = .12*self.gap[i%len(self.x)]+.018*d
        if len(self.pins):
            cap[cKDTree(self.pins).query(p)[0]<self.gap.min()*1.e-6] = 0.
        return cap

    def inspect(self,t):
        direction = (self.y-self.x)/self.gap[:,None]
        a,ia = project(t,self.x,direction)
        b,ib = project(t,self.y,-direction)
        if (ia<0).any() or (ib<0).any():
            raise ValueError("Lost an exterior surface beside a narrow gap")
        width = _dot(b-a,direction)
        if width.min()<=0.:
            raise ValueError("The sampled air gap closed during meshing. Reduce the spacing")
        return dict(samples=len(width),pinned_vertices=len(self.pins),minimum_original_m=float(self.gap.min()),
                    minimum_fitted_m=float(width.min()),
                    minimum_target_m=float(self.sizes.min()),
                    maximum_fractional_change=float(abs(width/self.gap-1.).max()))


def discover(mesh,sign,h,cancel=None,*,sag=.0225):
    """Find outward rays ending on an opposed face.

    Estimate local curvature from each vertex's one-ring chords. For
    curvature K the chord error scales as K times the squared edge.
    Constrain the sag to a fraction of the measured gap. Keep both
    endpoints so even a sparsely sampled opposing face gets a target.
    """
    check(cancel)
    faces = np.concatenate([mesh.faces[sign>0],mesh.faces[sign<0,::-1]])
    if not len(faces):
        return None
    p = mesh.points
    t = p[faces]
    n = np.zeros_like(p)
    np.add.at(n,faces.ravel(),np.repeat(normals(t),3,axis=0))
    length = norm(n)
    ids = np.flatnonzero(length>1.e-10)
    if not len(ids):
        return None
    n[ids] /= length[ids,None]
    y,j = facing(t,p[ids],n[ids],.7*h,cancel)
    good = (j>=0)&(norm(y-p[ids])>mesh.size*2.e-9)
    if not good.any():
        return None
    y = y[good]
    ids = ids[good]
    x = p[ids]
    gap = norm(y-x)
    curvature = np.zeros(len(p))
    distance = np.full(len(p),np.inf)
    distance[ids] = gap
    adjacent = np.full(len(p),np.inf)
    for shift in [-1,1]:
        a,b = faces.ravel(),np.roll(faces,shift,axis=1).ravel()
        chord = p[b]-p[a]
        np.maximum.at(curvature,a,2*abs(_dot(n[a],chord))/_dot(chord,chord))
        np.minimum.at(adjacent,a,distance[b])
    # Limit a single very sharp corner's influence. Large flat regions
    # without curvature generally do not need a sub-gap surface grid.
    cap = np.sqrt((8*sag)*gap/np.maximum(curvature[ids],1.e-12/h))
    size = np.maximum(.09*h,cap)
    keep = size<.98*h
    if not keep.any():
        return None
    # Pin strict one-ring minima only. Pinning entire flat plates
    # would prevent coarsening over-resolved CAD triangulations.
    pins = x[keep & (gap<.999*adjacent[ids])]
    return Clearance(x[keep],y[keep],size[keep],pins)


class TipSizing:
    """Preserve the whole-skin tip field through sector and component cuts."""
    def __init__(self,base,points,h):
        self.base = base
        self.tree = cKDTree(points)
        self.tip = .16*h
        self.growth = .055
        self.pins = points if base is None else np.vstack([points,base.pins])

    def sizes_at(self,p):
        limit = self.tip+self.growth*self.tree.query(p)[0]
        return limit if self.base is None else np.minimum(limit,self.base.sizes_at(p))

    def motion(self,p):
        # Prevent the smooth surface fit from rounding a prescribed singularity.
        cap = .1*self.tree.query(p)[0]
        return cap if self.base is None else np.minimum(cap,self.base.motion(p))


class RimSizing:
    """Add a local edge size cap while retaining exterior gap protection."""
    def __init__(self,base,segments,h):
        self.base,self.segments,self.h = base,segments,h
        self.pins = np.empty((0,3)) if base is None else base.pins

    def sizes_at(self,p):
        q,_ = project(self.segments,p)
        limit = .42*self.h+.45*norm(p-q)
        return limit if self.base is None else np.minimum(limit,self.base.sizes_at(p))

    def motion(self,p):
        return np.full(len(p),np.inf) if self.base is None else self.base.motion(p)


def thin_rims(mesh,sign,h,cancel=None):
    """Find crease edges beside opposed *inward* walls of the same exterior.

    The sign excludes free sheets and buried walls. Crossing air in
    the opposite direction is handled by discover(). A nearest hit is
    a screening criterion only. It is not a solid thickness certificate.
    """
    from .topology import edge_index
    check(cancel)
    faces = np.concatenate([mesh.faces[sign>0],mesh.faces[sign<0,::-1]])
    if not len(faces):
        return None,None
    t = mesh.points[faces]
    n = normals(t)
    centers = t.mean(1)
    x,match = facing(t[:,::-1],centers,-n,1.4*h,cancel)
    thickness = norm(x-centers)
    hits = (match>=0)&(thickness>mesh.size*2.e-9)&(_dot(n,n[match])<-.8)
    if not hits.any():
        return None,None
    thin = hits.copy()
    thin[match[hits]] = True
    edges,order,off = edge_index(faces)
    a,b = order[off[:-1]]//3,order[off[1:]-1]//3
    ridge = (np.diff(off)==2)&(_dot(n[a],n[b])<np.cos(np.deg2rad(24.)))
    selected = edges[ridge&(thin[a]|thin[b])]
    if not len(selected):
        return None,None
    area = norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    info = dict(lines=len(selected),panels=int(thin.sum()),fraction=float(area[thin].sum()/area.sum()),
                minimum_m=float(thickness[hits].min()),target_m=float(.42*h))
    return mesh.points[selected[:,[0,1,1]]],info
