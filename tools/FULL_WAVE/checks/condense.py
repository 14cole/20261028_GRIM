"""Compress [N, L R] without expanding the separated part of a physical strip."""
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.linalg import blas,cholesky,qr,solve_triangular

from fullwave.assembly import reduce_rows
from fullwave.blocked import product
from fullwave.lowrank import approximate,block_norm
from fullwave.topology import check


MODES = ('expand','gram','gram32','qr','qr32')


def metric(right,cancel):
    """C C* = R R* + delta I. Work in double, including the HERK updates.

    The map C^-1 R is contractive for an exact factorization. Inflate the
    diagonal slightly to allow a semidefinite right Gram and roundoff.
    A final check against the original rectangle remains part of the trial.
    """
    k,n = right.shape
    g = np.zeros((k,k),complex,order='F')
    for j in range(0,n,4096):
        check(cancel)
        a = np.asfortranarray(right[:,j:j+4096],dtype=complex)
        g = blas.zherk(1.,a,lower=1,beta=1.,c=g,overwrite_c=True)
    scale = np.trace(g).real
    if not scale>1.e-150:
        return None
    d = np.diag_indices(k)
    for shift in (4.e-14,4.e-12):
        check(cancel)
        g[d] += shift*scale
        try:
            return cholesky(g,lower=True,check_finite=False)
        except np.linalg.LinAlgError:
            pass
    return None


@dataclass
class Rectangle:
    near: np.ndarray
    left: np.ndarray
    right: np.ndarray
    above: bool = True

    @property
    def shape(self):
        return len(self.left),self.near.shape[1]+self.right.shape[1]

    def panel(self,data):
        return np.concatenate((self.near,data) if self.above else (data,self.near),axis=1)

    def expanded(self,cancel=None):
        m,n = self.shape
        w = self.near.shape[1]
        a = np.empty((m,n),self.near.dtype)
        a[:,slice(0,w) if self.above else slice(n-w,n)] = self.near
        first = w if self.above else 0
        for j in range(0,n-w,2048):
            check(cancel)
            sl = slice(j,j+2048)
            part = product(self.left,self.right[:,sl],cancel)
            a[:,first+j:first+j+part.shape[1]] = part
        return a

    def trial(self,mode,tolerance,cancel=None,*,limit=None,batch=96):
        """Return one strip and the timings of the dimension changes."""
        if mode not in MODES:
            raise ValueError('Unknown right reduction')
        tic = perf_counter()
        m,n = self.shape
        p,f = self.right.shape
        h = n-f
        if limit is None:
            limit = int(.78*m*n/(m+n))
        limit = min(m,n,limit)
        dtype = self.near.dtype
        opts = dict(batch=min(batch,max(32,limit)))
        if mode=='expand':
            a = self.expanded(cancel)
        else:
            if p>=f:
                return None
            check(cancel)
            short = dtype if mode.endswith('32') else np.dtype(complex)
            if mode.startswith('gram'):
                c = metric(self.right,cancel)
                if c is None:
                    return None
            else:
                b = np.array(self.right.T,dtype=short,order='F',copy=True)
                u,r = qr(b,mode='economic',overwrite_a=True,check_finite=False)
                del b
                c = r.T
            lc = product(self.left.astype(c.dtype,copy=False),c,cancel)
            a = self.panel(np.asarray(lc,dtype=dtype))
            del lc
        ready = perf_counter()
        reduced = approximate(a,.45*tolerance,limit,cancel,**opts)
        del a
        if reduced is None:
            return None
        q,v,err = reduced
        lift = perf_counter()
        if mode!='expand':
            far = v[:,h:] if self.above else v[:,:p]
            sub = v[:,:h] if self.above else v[:,p:]
            k = q.shape[1]
            value = np.empty((k,n),dtype,order='F')
            base = h if self.above else 0
            value[:,slice(0,h) if self.above else slice(f,n)] = sub
            if mode.startswith('gram'):
                coeff = solve_triangular(c,np.asarray(far.T,complex),lower=True,trans=1,
                                          check_finite=False).T
                if not np.isfinite(coeff).all():
                    return None
                source = self.right
            else:
                coeff = far
                source = u.T
            coeff = coeff.astype(short,copy=False)
            for j in range(0,f,4096):
                check(cancel)
                block = np.asarray(source[:,j:j+4096],dtype=short)
                z = product(coeff,block,cancel)
                value[:,base+j:base+j+z.shape[1]] = z
            v = value
        return q,v,dict(prep_s=ready-tic,range_s=lift-ready,lift_s=perf_counter()-lift,
                        internal=float(err),rank=len(v),stored_bytes=q.nbytes+v.nbytes)


def draw(target,near,far,cols,coeff,raw):
    """Keep L and R from each disjoint projection before multiplying them."""
    cfg = target.cfg
    lo,hi = target.cols[list(far)]
    rank = coeff.shape[1]
    count = sum(bool(len(dest)) for dest,*_ in target.transforms)
    left = np.zeros((target.m,count*rank),complex,order='F')
    right = np.empty((count*rank,hi-lo),complex)
    i = 0
    for dest,rows,sign,probe,lift in target.transforms:
        if not len(dest):
            continue
        projection = lift[cols,lo:hi].tocsr()
        values = reduce_rows(raw,projection,target.threads,cfg.cancel)
        hit = np.flatnonzero(probe>=0)
        if len(hit) and not cfg.symmetric:
            target.h.sketch[:,lo:hi] += target.sketch[:,dest[hit]]@(
                sign[hit,None]*values[rank+probe[hit]])
        sl = slice(i,i+rank)
        left[dest,sl] = sign[:,None]*coeff[rows]
        right[sl] = values[:rank]
        del values
        i += rank
    return Rectangle(target.data,left,right,near[0]<far[0])


def compare(a,q,v):
    """Measure the error of the stored representation in complex double."""
    norm = block_norm(a)
    diff = 0.
    high = np.asarray(q,complex)
    for j in range(0,a.shape[1],1024):
        sl = slice(j,j+1024)
        block = product(high,np.asarray(v[:,sl],complex))
        diff += block_norm(block-a[:,sl])**2
    return diff**.5/max(norm,1.e-150)
