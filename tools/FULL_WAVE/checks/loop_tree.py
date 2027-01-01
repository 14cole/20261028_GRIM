"""Dense low-frequency pilots on the same flux space."""
from collections import deque

import numpy as np
from scipy.sparse import coo_matrix

from fullwave.assembly import quadrature
from fullwave.topology import check


def cycles(mapping,cancel=None):
    """Fundamental cycles of the oriented graph of integrated divergences."""
    div = sum(mapping[i::3] for i in range(3)).tocsc()
    div.eliminate_zeros()
    nt,n = div.shape
    if not np.all(np.diff(div.indptr)==2) or not np.all(div.data[::2]==-div.data[1::2]):
        raise ValueError("A loop basis needs an opposite pair of fluxes per edge")
    links = [[] for _ in range(nt)]
    for j,((a,b),s) in enumerate(zip(div.indices.reshape(-1,2),div.data[::2])):
        links[a].append((b,j,s))
        links[b].append((a,j,-s))
    seen = np.zeros(nt,bool)
    parent = [None]*nt
    level = np.zeros(nt,int)
    tree = np.zeros(n,bool)
    for root in range(nt):
        if seen[root]:
            continue
        check(cancel)
        q = deque([root])
        seen[root] = True
        while q:
            a = q.popleft()
            for b,j,s in links[a]:
                if seen[b]:
                    continue
                seen[b] = tree[j] = True
                parent[b] = (a,j,s)
                level[b] = level[a]+1
                q.append(b)
    rows,cols,values = [],[],[]
    rest = np.flatnonzero(~tree)
    for i,j in enumerate(rest):
        if not i%256:
            check(cancel)
        a,b = div.indices[2*j:2*j+2]
        sign = div.data[2*j]
        rows.append(j)
        cols.append(i)
        values.append(1.)
        while a!=b:
            if level[a]>=level[b]:
                a,p,s = parent[a]
                value = sign/s
            else:
                b,p,s = parent[b]
                value = -sign/s
            rows.append(p)
            cols.append(i)
            values.append(value)
    loops = coo_matrix((values,(rows,cols)),shape=(n,len(rest))).tocsr()
    null = div@loops
    if null.nnz and np.any(null.data!=0):
        raise ValueError("Incomplete charge cancellation on a current loop")
    return loops,np.flatnonzero(tree)


def potentials(operator,h,threads,cancel):
    """Separate both contributions before electric-size scaling.

    Keep the same Helmholtz kernel. Use two O(1) trial prefactors,
    reversing only the sign of the scalar contribution. These are
    quadrature coefficients, not physical parameters of the problem.
    """
    if operator.both or operator.share or operator.sheet is not None:
        raise ValueError("The trial needs an unloaded electric operator")
    ids = np.arange(operator.size)
    orig = operator.par
    operator.par = orig.copy()
    operator.par[0] = 1./h
    try:
        z = operator.submatrix(ids,threads=threads,cancel=cancel)
        operator.par[3] = -1.
        v = operator.submatrix(ids,threads=threads,cancel=cancel)
    finally:
        operator.par = orig
    v += z
    v *= .5
    z -= v
    return v,z


def assemble(v,s,loops,tree,factor):
    """Transform by [L, factor P] on both sides, divide by factor."""
    n = loops.shape[1]
    left = loops.T@v
    out = np.empty_like(v)
    out[:n,:n] = (loops.T@left.T).T
    out[:n,n:] = factor*left[:,tree]
    out[n:,:n] = factor*(loops.T@v[tree].T).T
    ix = np.ix_(tree,tree)
    out[n:,n:] = s[ix]+factor**2*v[ix]
    return out


def scaled_waves(mesh,mapping,k,r,basis,loops,tree,h,cancel=None):
    """The constant plane-wave term has exactly zero pairing with a loop."""
    center = .5*(mesh.points.min(0)+mesh.points.max(0))
    t = mesh.triangles-center
    rule = quadrature('twelve')
    sites = rule[:,:3]@t
    dc = .5*(t.mean(1)[:,None]-t)
    n = loops.shape[1]
    out = np.empty((mapping.shape[1],2*len(r)),complex)
    def project(moment,p):
        return mapping.T@np.einsum('tai,lji->talj',moment,p).reshape(len(t)*3,-1)
    for lo in range(0,len(r),24):
        check(cancel)
        sl = slice(lo,lo+24)
        dest = slice(lo*2,(lo+24)*2)
        p = basis[sl]
        phase = np.expm1(1j*k*(sites@r[sl].T))*rule[None,:,3:4]
        m = np.einsum('tqi,tql->tli',sites,phase)
        moment = .5*(m[:,None]-phase.sum(1)[:,None,:,None]*t[:,:,None])
        delta = mapping.T@np.einsum('tali,lji->talj',moment,p).reshape(len(t)*3,-1)
        out[:n,dest] = (loops.T@delta)/(k*h)
        out[n:,dest] = (delta+project(dc,p))[tree]
        out[:,dest] *= np.repeat(np.exp(1j*k*(r[sl]@center)),2)
    return out
