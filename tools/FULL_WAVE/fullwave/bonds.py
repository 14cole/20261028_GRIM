"""Recover a closed PEC exterior from interleaved conforming contact faces.

This last resort is only for a union of conductors in the same medium.
It must neither bridge a gap nor infer an interface from near neighbors.
"""
from __future__ import annotations

import numpy as np

from .topology import (Mesh,check,contacts,edge_index,norm,normals,orient,
                       winding,index,_assemble_pec)


def coincident_patches(p,f,ids,span,cancel):
    """Find differently triangulated planar patches with the very same rim."""
    if not len(ids):
        return []
    # Cross regular edges only. Junctions separate the possible patches.
    _,order,offsets = edge_index(f[ids])
    degree = np.diff(offsets)
    if np.any(degree%2):
        raise ValueError("An unpaired boundary is open")
    junction = np.flatnonzero(degree>2)
    if not len(junction):
        return []
    mesh = Mesh(p,f[ids],ids)
    part,closed = orient(mesh,allow_open=True,junctions=True)
    rims = [[] for _ in closed]
    for k in junction:
        for face in order[offsets[k]:offsets[k+1]]//3:
            rims[part[face]].append(k)
    # Only a pair with an identical edge set and a common plane may
    # cancel. A repeated rim edge in one sheet is never eligible.
    members = np.argsort(part,kind='stable')
    start = np.r_[0,np.cumsum(np.bincount(part))]
    groups = {}
    tol = max(2.e-12*span,64*np.finfo(float).eps*np.max(abs(p)))
    for i,boundary in enumerate(rims):
        check(cancel)
        if not boundary or len(set(boundary))!=len(boundary):
            continue
        which = members[start[i]:start[i+1]]
        face = mesh.faces[which]
        t = p[face]
        cross = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        measure = norm(cross)
        normal = cross[measure.argmax()]/measure.max()
        if (np.max(abs((t-t[0,0])@normal))>tol or np.any(cross@normal<=0.)):
            continue
        pairs = contacts(Mesh(p,face,ids[which]),cancel)
        if len(pairs):
            continue
        groups.setdefault(tuple(boundary),[]).append((ids[which],normal,measure.sum()))
    result = []
    for patches in groups.values():
        if len(patches)!=2:
            continue
        (a,n,u),(b,m,v) = patches
        if norm(np.cross(n,m))<1.e-10 and abs(u-v)<1.e-10*max(u,v):
            result.extend((a,b))
    return result


def conforming(t,block,weld,cancel):
    """Discard only matching pairs of faces inside a verified closed exterior."""
    check(cancel)
    # Validate coordinates and reject collapsed triangles first. Exact
    # raw coordinates, not user weld distances, define repeated faces.
    m = index(t,block,weld)
    t = np.asarray(t,float)
    labels = np.zeros(len(t),int) if block is None else np.asarray(block,int)
    p,ids = np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    if len(p)!=len(m.points):
        raise ValueError("Near-coincident contacts need explicitly separated solids")
    f = ids.reshape(-1,3)
    _,first,counts = np.unique(np.sort(f,axis=1),axis=0,return_index=True,return_counts=True)
    if counts.max()>2:
        raise ValueError("Ambiguous multiple coincident faces")
    f = f[first]
    labels = labels[first]
    buried = counts==2
    for group in coincident_patches(p,f,np.flatnonzero(~buried),m.size,cancel):
        buried[group] = True
    if not buried.any() or buried.all():
        raise ValueError("No matching interior face pairs")
    # Removing a complete paired interface can expose two solids
    # that still meet over only part of a face. Keep the ordinary
    # closure and union checks. Never recurse on more face pairs.
    outside = _assemble_pec(p[f[~buried]],labels[~buried],weld,cancel,paired=False)
    # A patch edge may lie on a conforming exterior edge. A cut or
    # coplanar overlap with an exterior triangle would invalidate
    # the inside test at a representative point of that patch.
    pairs = contacts(Mesh(p,f,labels),cancel)
    if np.any(buried[pairs[:,0]]!=buried[pairs[:,1]]):
        raise ValueError("The candidate internal patch crosses the exterior")
    shell = outside.triangles
    faces = p[f[buried]]
    eps = max(8.e-10*m.size,2.*float(weld or 0.))
    chunk = max(1,500000//len(shell))
    for lo in range(0,len(faces),chunk):
        check(cancel)
        a = faces[lo:lo+chunk]
        center = a.mean(1)
        delta = eps*normals(a)
        for side in (-1.,1.):
            w = np.zeros(len(a))
            for first in range(0,len(shell),100000):
                check(cancel)
                w += winding(shell[first:first+100000],center+side*delta)
            if not np.isfinite(w).all() or np.any(abs(w-1.)>.001):
                raise ValueError("A matching patch is not shielded on both sides")
    discarded = int(counts[buried].sum())
    outside.notes.append(f"Joined interleaved metal skins. Removed {discarded} paired interior triangles")
    return outside
