"""Equivariant directions on a regular lattice cut by a symmetric skin."""
from __future__ import annotations

from itertools import permutations,product
import numpy as np
from scipy.spatial import cKDTree

from fullwave.topology import check
from fullwave.native import project


def motions(shape):
    shape = np.array(shape)
    for perm in permutations(range(3)):
        if np.array_equal(shape[list(perm)],shape):
            for sign in product((1,-1),repeat=3):
                yield np.eye(3)[list(perm)]*np.array(sign)[:,None]


def canonical(f,labels):
    # The cyclic order beginning with the smallest index is unique.
    a = np.argmin(f,axis=1)
    v = np.take_along_axis(f,(a[:,None]+np.arange(3))%3,axis=1)
    return v[np.lexsort((v[:,2],v[:,1],v[:,0],labels))]


def invariant(mesh,center,shape,cancel):
    """A reflection must reverse winding. Preserve every triangle and label."""
    radius = mesh.size
    tol = 256.*np.finfo(float).eps*radius
    xyz = mesh.points-center
    tree = cKDTree(xyz)
    f = canonical(mesh.faces,mesh.block)
    for rot in motions(shape):
        check(cancel)
        if np.array_equal(rot,np.eye(3)):
            yield rot
            continue
        # Fail fast on a handful of vertices for nonsymmetric bodies.
        if np.max(tree.query(xyz[::max(1,len(xyz)//64)]@rot.T)[0])>tol:
            continue
        d,img = tree.query(xyz@rot.T)
        if np.max(d)>tol or not np.all(np.bincount(img,minlength=len(xyz))==1):
            continue
        g = img[mesh.faces]
        if np.linalg.det(rot)<0:
            g = g[:,::-1]
        if np.array_equal(f,canonical(g,mesh.block)):
            yield rot


def rotate(rot,index,shape):
    axis = np.argmax(abs(rot),axis=1)
    return np.where(rot.sum(axis=1)>0,index[:,axis],shape-1-index[:,axis])


def align(mesh,center,shape,active,part,normal,cancel):
    """Project the clipped fraction and the unoriented local normal dyad.

    All cells must have a partner with the same fill to within roundoff.
    Skip the adjustment wherever a large dihedral angle would be smoothed.
    """
    group = list(invariant(mesh,center,shape,cancel))
    stats = dict(geometry=len(group))
    if len(group)<2:
        return stats
    shape = np.array(shape)
    ii = np.full(tuple(shape),-1,np.int32)
    ii[tuple(active.T)] = np.arange(len(active))
    # Only boundary cells need new normals. Check every cell for fill.
    select = np.flatnonzero(part<1.-1.e-10)
    q = np.zeros_like(part)
    average = np.zeros((len(select),3,3))
    worst = 0.
    for rot in group:
        check(cancel)
        dest = ii[tuple(rotate(rot,active,shape).T)]
        if np.min(dest)<0:
            return dict(stats,unmatched=True)
        delta = np.max(abs(part[dest]-part))
        if not delta<5.e-13:
            return dict(stats,unmatched=True)
        worst = max(worst,float(delta))
        q += part[dest]
        n = normal[dest[select]]@rot
        average += n[...,None]*n[:,None,:]
    part[:] = q/len(group)
    e,v = np.linalg.eigh(average/len(group))
    # Refuse large angular spreads even on a small part of an orbit.
    use = e[:,-1]>.995
    u = v[use,:,-1]
    old = normal[select[use]]
    cross = np.cross(u,old)
    change = np.linalg.norm(cross,axis=1)
    normal[select[use]] = u
    return dict(stats,max_fill_change=worst,
                changed=int(np.sum(change>1.e-8)),skipped=int(np.sum(~use)),
                max_sine=float(change.max(initial=0.)))


def adjust(data,mode,mesh,shape,d,lower,cancel):
    active,points,fills,flat,normal,external = data
    assert len(fills)==1 and external is None
    ids,part,_ = next(iter(fills.values()))
    assert np.array_equal(ids,flat)
    stats = {}
    if mode in ('point','both'):
        mask = part<1.-1.e-10
        x = points[mask]
        delta = (x-project(mesh.triangles,x)[0])/d
        size = np.linalg.norm(delta,axis=1)
        move = size>1.e-6
        m = np.flatnonzero(mask)[move]
        v = delta[move]/size[move,None]
        stats['point'] = int(np.sum(np.linalg.norm(np.cross(normal[m],v),axis=1)>1.e-8))
        normal[m] = v
    if mode in ('align','both'):
        center = lower+.5*d*np.array(shape)
        stats.update(align(mesh,center,shape,active,part,normal,cancel))
    return stats
