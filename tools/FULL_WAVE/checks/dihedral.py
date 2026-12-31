"""Mirror planes of regular wedges and leakage from noninvariant diagonals."""
from argparse import ArgumentParser
from contextlib import contextmanager
from dataclasses import replace
from unittest.mock import patch

import numpy as np
from scipy.spatial import cKDTree

from fullwave import cyclic
from fullwave.topology import edge_index
from fullwave.remesh import split_marked
from .cyclic_pool import run,TARGETS


def paired(m,g):
    """Reflect alternate wedges through their angular bisectors. Keep all vertices."""
    if g.count%2:
        raise ValueError('Paired sectors need an even number of input wedges')
    u,v = (g.axis+1)%3,(g.axis+2)%3
    period = 2*np.pi/g.count
    off = m.triangles.mean(1)-g.center
    sector = np.floor((np.arctan2(off[:,v],off[:,u])-g.phase)/period).astype(int)%g.count
    mask = sector%2==1
    mid = g.phase+period*(sector[mask]+.5)
    direction = np.zeros((len(mid),3))
    direction[:,u] = -np.sin(mid)
    direction[:,v] = np.cos(mid)
    t = m.triangles[mask,::-1].copy()
    shift = np.einsum('ijk,ik->ij',t-g.center,direction)
    t -= 2*shift[:,:,None]*direction[:,None]
    distance,indices = cKDTree(m.points).query(t)
    if np.max(distance)>1.e-10*m.size:
        raise ValueError('Reflection missed a vertex of an angular wedge')
    f = m.faces.copy()
    f[mask] = indices
    return replace(m,faces=f)


def centers(m,g):
    """Split each quadrangle through the centroid of its four vertices."""
    u,v = (g.axis+1)%3,(g.axis+2)%3
    x = m.points-g.center
    period = 2*np.pi/g.count
    theta = np.arctan2(x[:,v],x[:,u])
    offset = (theta-g.phase)%period-.5*period
    radius = np.hypot(x[:,v],x[:,u])*np.cos(offset)/np.cos(period*.5)
    e,order,off = edge_index(m.faces)
    i,j = e.T
    # Identify diagonals by variation in both angular coordinate
    # and meridian coordinate. Do not split pole fans.
    tol = m.size*1.e-10
    diagonal = ((radius[i]>tol)&(radius[j]>tol)&
                (np.abs(np.sin(theta[i]-theta[j]))>1.e-10)&
                (np.hypot(radius[i]-radius[j],x[i,g.axis]-x[j,g.axis])>tol))
    if not np.all(np.diff(off)[diagonal]==2):
        raise ValueError('An angular diagonal is missing its neighbor')
    adj = order[off[:-1][diagonal,None]+np.arange(2)]
    if len(np.unique(adj//3))!=adj.size:
        raise ValueError('Ambiguous quadrangle')
    corners = np.column_stack([e[diagonal],m.faces.ravel()[adj]])
    q,_,count = split_marked(m,[],e,order,np.diff(off),diagonal)
    if count:
        q.points[-count:] = m.points[corners].mean(axis=1)
    return q


def check_plane(m,g):
    """Reflect through the first vertex ray and check all face supports."""
    u,v = (g.axis+1)%3,(g.axis+2)%3
    direction = np.zeros(3)
    direction[u],direction[v] = -np.sin(g.phase),np.cos(g.phase)
    p = m.points-g.center
    reflected = m.points-2*(p@direction)[:,None]*direction
    err,perm = cKDTree(m.points).query(reflected)
    if err.max()>1.e-9*m.size or len(np.unique(perm))!=len(perm):
        raise ValueError('No mirrored vertex permutation')
    def canonical(f):
        return {tuple(row) for row in np.column_stack([np.sort(f,axis=1),m.block])}
    if canonical(m.faces)!=canonical(perm[m.faces]):
        raise ValueError('No mirrored face permutation')


@contextmanager
def variant(mode):
    formula = cyclic.circular_resolution
    make = cyclic.ring_mesh
    def resolution(profile,*args,**kwargs):
        g,d = formula(profile,*args,**kwargs)
        d['diagonals'] = mode
        if mode=='paired':
            if g.count%2:
                raise ValueError('Incompatible rotational order')
            g = replace(g,count=g.count//2)
        return g,d
    def mesh(profile,*a,**kw):
        g = replace(profile,count=profile.count*2) if mode=='paired' else profile
        m = make(g,*a,**kw)
        if mode=='paired':
            m = paired(m,g)
        elif mode=='centers':
            m = centers(m,g)
        if mode!='original':
            check_plane(m,g)
        return m
    with patch.object(cyclic,'ring_mesh',mesh),patch.object(cyclic,'circular_resolution',resolution):
        yield


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('key',choices=TARGETS)
    p.add_argument('mode',choices=('original','paired','centers','public'))
    a = p.parse_args()
    if a.mode=='public':
        run(a.key,'public','mirror-public',None,4,mirror=True)
    else:
        with variant(a.mode):
            run(a.key,'shared','mirror-'+a.mode,None,4)
