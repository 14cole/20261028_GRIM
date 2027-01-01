"""Estimate a possible discrepancy between an input chord and a smooth surface.

This is a diagnostic experiment. A polygon can be the intended shape.
No user geometry is altered by the solver.
"""
from dataclasses import dataclass
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from fullwave.topology import Mesh,norm,normals,edge_index,index,check
from fullwave.native import project
from orchestration.checks.full_wave.bodies import turned,ball_mesh,box
from .metrics import report


def dot(x,y):
    return np.einsum('ij,ij->i',x,y)


def corner(i,shift):
    return 3*(i//3)+(i+shift)%3


def fans(mesh,angle=30.,cancel=None):
    """At a vertex use an independent normal on each side of a crease."""
    p,f = mesh.points,mesh.faces
    check(cancel)
    edge,idx,off = edge_index(f)
    t = p[f]
    ns = normals(t)
    check(cancel)
    shared = np.flatnonzero(np.diff(off)==2)
    a,b = (idx[off[shared]+i] for i in (0,1))
    join = dot(ns[a//3],ns[b//3])>np.cos(np.radians(angle))
    smooth = np.zeros(len(edge),bool)
    smooth[shared[join]] = True
    a,b = a[join],b[join]
    # Mesh winding need only agree on this patch.
    u = np.r_[corner(a,1),corner(a,2)]
    v = np.r_[corner(b,2),corner(b,1)]
    if not np.array_equal(f.flat[u],f.flat[v]):
        raise ValueError('Orient adjacent surface triangles consistently for chord reconstruction')
    check(cancel)
    g = coo_matrix((np.ones(len(u),np.int8),(u,v)),shape=(f.size,f.size)).tocsr()
    count,patch = connected_components(g,directed=False)
    del g,u,v
    weighted = np.zeros((count,3))
    for i in range(3):
        check(cancel)
        u,v = (t[:,(i+j)%3]-t[:,i] for j in (1,2))
        angle = np.arctan2(norm(np.cross(u,v)),dot(u,v))
        np.add.at(weighted,patch[i::3],angle[:,None]*ns)
    scale = norm(weighted)
    weighted /= np.maximum(scale,1.e-14)[:,None]
    n = weighted[patch]
    # Reject an undefined or reversed mean at an extreme tip.
    mask = np.einsum('ik,ijk->ij',ns,n.reshape(-1,3,3))<.5
    n[mask.ravel()] = ns[np.nonzero(mask)[0]]
    return edge,idx,off,smooth,n


@dataclass
class Chords:
    edge: np.ndarray
    middle: np.ndarray
    shift: np.ndarray
    smooth: np.ndarray
    weight: np.ndarray
    side: np.ndarray

    def split(self,mesh):
        """Use the projected midpoints only as targets for a trial surface fit."""
        p = np.r_[mesh.points,self.middle+self.shift]
        a,b,c = mesh.faces.T
        x,y,z = self.side.reshape(-1,3).T+len(mesh.points)
        fine = np.stack([np.c_[a,z,y],np.c_[b,x,z],np.c_[c,y,x],np.c_[x,y,z]],axis=1)
        return Mesh(p,fine.reshape(-1,3),np.repeat(mesh.block,4))


def reconstruct(mesh,angle=30.,mode='tangent',cancel=None):
    edge,idx,off,smooth,n = fans(mesh,angle,cancel)
    check(cancel)
    p,f = mesh.points,mesh.faces
    side = np.arange(f.size)
    a,b = corner(side,1),corner(side,2)
    e = p[f.ravel()[b]]-p[f.ravel()[a]]
    # Cubic Hermite with unit chord time and the chord projected onto
    # the two endpoint tangent planes as derivatives. Discard longitudinal
    # movement and keep the transverse midpoint estimate.
    da,db = dot(n[a],e),dot(n[b],e)
    shift = (n[b]*db[:,None]-n[a]*da[:,None])*.125
    shift -= e*(dot(shift,e)/dot(e,e))[:,None]
    i = idx[off[:-1]]
    displacement = shift[i].copy()
    if mode=='tangent':
        displacement[~smooth] = 0.
    elif mode=='crease':
        # Shared tangent at each endpoint on a curved crease.
        sharp = np.flatnonzero(~smooth&(np.diff(off)==2))
        first,other = i[sharp],idx[off[sharp]+1]
        q = e[first]
        ends = []
        for l in (1,2):
            s = np.cross(n[corner(first,l)],n[corner(other,3-l)])
            ends.append(s*(dot(s,q)/np.maximum(dot(s,s),.0001))[:,None])
        corr = (ends[0]-ends[1])*.125
        corr -= q*(dot(corr,q)/dot(q,q))[:,None]
        displacement[sharp] = corr
        displacement[np.diff(off)>2] = 0.
    else:
        raise ValueError(mode)
    check(cancel)
    t = p[f]
    area = norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))/6.
    weight = np.add.reduceat(area[idx//3],off[:-1])
    side[idx] = np.repeat(np.arange(len(edge)),np.diff(off))
    return Chords(edge,p[edge].mean(1),displacement,smooth,weight,side)


def shape(name,n):
    r = .1
    if name=='can':
        return turned([(0.,.25),(r,.25),(r,-.25),(0.,-.25)],n)
    if name=='box':
        return box((-.1,-.25,-.1),(.1,.25,.1))
    if name in ('ellipsoid','sphere'):
        return ball_mesh(r,n)*([1.,2.,.85] if name=='ellipsoid' else [1.,1.,1.])
    from .prime import surface
    return surface(name,str(n))*[-1.,-1.,1.]


def distance(name,xyz,cc):
    if name=='can':
        a = norm(xyz[:,[0,2]])-.1
        b = abs(xyz[:,1])-.25
        outer = np.hypot(a.clip(min=0.),b.clip(min=0.))
        return np.maximum(outer,-np.maximum(a,b))
    if name=='sphere':
        return abs(norm(xyz)-.1)
    if name=='ellipsoid':
        # Euclidean nearest point on an axis-aligned ellipsoid by a
        # Lagrange multiplier. Points are close to the surface.
        a = np.array([.1,.2,.085])**2
        lm = np.zeros((len(xyz),1))
        for _ in range(12):
            w = xyz**2*a/(a+lm)**2
            lm[:,0] += .5*(w.sum(1)-1.)/(w/(a+lm)).sum(1)
        q = xyz*a/(a+lm)
        assert np.max(abs((q**2/a).sum(1)-1.))<1.e-9
        return norm(q-xyz)
    return norm(project(cc,xyz)[0]-xyz)


def statistics(data,weights):
    return dict(maximum_m=float(data.max()),rms_m=float(np.sqrt(np.average(data**2,weights=weights))),
                mean_m=float(np.average(data,weights=weights)),p99_m=float(np.quantile(data,.99)))


def run(name,level,mode,angle):
    n = int(level) if level.isdigit() else level
    t = shape(name,n)
    ref = t if not name.startswith('IV') else shape(name,'CC')
    start,cpu = perf_counter(),process_time()
    mesh = index(t)
    c = reconstruct(mesh,angle,mode)
    wall = perf_counter()-start
    compute = process_time()-cpu
    x,y = c.middle,c.middle+c.shift
    d = norm(c.shift)
    a,b = distance(name,x,ref),distance(name,y,ref)
    v = c.weight
    report('chord',start,name=name,level=level,mode=mode,angle=angle,faces=len(t),edges=len(c.edge),
           smooth=int(c.smooth.sum()),wall=wall,cpu_s=compute,estimate=statistics(d,v),
           original=statistics(a,v),altered=statistics(b,v),local=statistics(abs(d-a),v),
           outside=int((a>d+1.e-11).sum()),worse=int((b>a+1.e-11).sum()))


BASE = [('box','1')]+[('can',str(n)) for n in (16,36,72,144)]+[
        (name,str(n)) for name in ('sphere','ellipsoid') for n in (2,3,4)]
AIRCRAFT = [(name,k) for name in ('IVA','IVC') for k in ('AA','AB','BB','BC','CC')]


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name')
    p.add_argument('level')
    p.add_argument('mode',choices=['tangent','crease'])
    p.add_argument('--angle',type=float,default=30.)
    run(**vars(p.parse_args()))
