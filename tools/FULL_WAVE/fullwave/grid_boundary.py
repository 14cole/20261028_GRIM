"""Remove projection ties in the geometry of a symmetric dielectric boundary."""
from itertools import permutations,product

import numpy as np
from scipy.spatial import cKDTree

from .grid_symmetry import subgroup
from .topology import check


def _canonical(f,labels):
    # The cyclic order beginning at the smallest index is unique.
    start = np.argmin(f,axis=1)
    g = np.take_along_axis(f,(start[:,None]+np.arange(3))%3,axis=1)
    return g[np.lexsort((g[:,2],g[:,1],g[:,0],labels))]


def _group(mesh,center,shape,cancel):
    """Find symmetries of the labeled skin, preserving the side of each medium."""
    xyz = mesh.points-center
    tol = 256.*np.finfo(float).eps*mesh.size
    tree = cKDTree(xyz)
    f = _canonical(mesh.faces,mesh.block)
    sample = xyz[::max(1,len(xyz)//64)]
    accepted = [np.eye(3)]
    for perm in permutations(range(3)):
        if not np.array_equal(shape[list(perm)],shape):
            continue
        for sign in product((1,-1),repeat=3):
            check(cancel)
            rot = np.eye(3)[list(perm)]*np.array(sign)[:,None]
            if np.array_equal(rot,accepted[0]):
                continue
            if np.max(tree.query(sample@rot.T)[0])>tol:
                continue
            d,img = tree.query(xyz@rot.T)
            if np.max(d)>tol or not np.all(np.bincount(img,minlength=len(xyz))==1):
                continue
            g = img[mesh.faces]
            if np.linalg.det(rot)<0:
                g = g[:,::-1]
            if np.array_equal(f,_canonical(g,mesh.block)):
                accepted.append(rot)
    return subgroup(np.stack(accepted))


def refine(mesh,center,shape,active,part,normal,points,projection,d,cancel):
    """Update only geometric quantities. Do this before sampling any material.

    At a shared edge or vertex, the shortest segment from the cell center
    is unique more often than the closest facet. Keep the original choice
    for a large angular correction or a segment too short to normalize.
    Restore symmetry of fractions and remove roundoff in direction using
    only signed permutations verified on the actual boundary.
    """
    if len(mesh.faces)>8192 or len(active)>262144:
        return
    cut = np.flatnonzero(part<1.-1.e-10)
    if not len(cut):
        return
    shape = np.asarray(shape)
    group = _group(mesh,center,shape,cancel)
    if len(group)<2:
        return
    delta = (points[cut]-projection[cut])/d
    size = np.linalg.norm(delta,axis=1)
    unit = delta/np.maximum(size[:,None],1.e-6)
    pick = (size>1.e-6)&(abs(np.einsum('ij,ij->i',normal[cut],unit))>.995)
    chosen = normal.copy()
    chosen[cut[pick]] = unit[pick]
    sine = np.linalg.norm(np.cross(normal[cut],chosen[cut]),axis=1)
    stats = dict(geometry=len(group))
    # Process one operation at a time. No workspace proportional to
    # the product of the number of isometries and the volume size.
    labels = np.full(tuple(shape),-1,np.int32)
    labels[tuple(active.T)] = np.arange(len(active))
    mean = np.zeros_like(part)
    total = np.zeros_like(unit)
    usable = np.ones(len(cut),bool)
    base = chosen[cut]
    for rot in group:
        check(cancel)
        perm = np.argmax(abs(rot),axis=1)
        mapped = active[:,perm]
        dest = labels[tuple(np.where(rot.sum(axis=1)>0,mapped,shape-1-mapped).T)]
        if dest.min()<0 or not np.max(abs(part[dest]-part))<5.e-13:
            # The cut may be too poorly resolved. Retain the unmodified
            # mesh and cell fractions in this case.
            return dict(stats,unmatched=True)
        mean += part[dest]
        transformed = chosen[dest[cut]]@rot
        # The laminate law is invariant to a reversal of the normal.
        transformed[np.einsum('ij,ij->i',transformed,base)<0] *= -1
        usable &= np.max(abs(transformed-base),axis=1)<1.e-8
        total += transformed
    check(cancel)
    mean /= len(group)
    change = float(np.max(abs(mean-part)))
    part[:] = mean
    total = total[usable]
    chosen[cut[usable]] = total/np.linalg.norm(total,axis=1)[:,None]
    normal[:] = chosen
    return dict(stats,max_fill_change=change,point=int(np.sum(sine>1.e-8)),
                max_sine=float(sine.max()),skipped=int(np.sum(~usable)))
