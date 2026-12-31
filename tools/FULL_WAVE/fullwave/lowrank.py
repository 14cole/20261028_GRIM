"""Range approximation of a dense off-diagonal block with full residual tracking."""
from __future__ import annotations
from dataclasses import dataclass
from time import perf_counter
import numpy as np
from scipy.linalg import blas,qr
from scipy.sparse import csr_matrix

from .topology import check


def block_norm(a):
    return float(blas.get_blas_funcs('nrm2',(a,))(a.ravel(order='K')))


def sample_columns(width,k,rng,dtype):
    """Mix all columns. A signed sketch is cheaper than a dense random matrix."""
    signs = rng.choice([-1.,1.],width).astype(dtype)
    return csr_matrix((signs,(rng.integers(k,size=width),np.arange(width))),shape=(k,width))


def approximate(data, tolerance, limit, cancel, batch=48, seed=163, consume=False):
    """Return U,V with a measured Frobenius error, or None if over budget.

    Successive projections onto orthonormal sketches of the current residual.
    Restrict the work to 'limit' columns. A failed trial may have consumed the
    supplied array only when consume=True.
    """
    h,w = data.shape
    a = np.asfortranarray(data) if consume else np.array(data,copy=True,order='F')
    gemm = blas.get_blas_funcs('gemm',(a,))
    rng = np.random.default_rng(seed)
    original = block_norm(a)
    if original==0:
        return np.zeros((h,1),a.dtype),np.zeros((1,w),a.dtype),0.
    rank = 0
    us,vs = [],[]
    limit = min(limit,h,w)
    while rank<limit:
        check(cancel)
        k = min(limit-rank,batch)
        # a.T is contiguous. Hash into k columns without sampling away
        # sources near a thin edge. Use a fresh map on each residual.
        omega = sample_columns(w,k,rng,a.dtype)
        y = (omega@a.T).T
        q = qr(y,mode='economic',overwrite_a=True,check_finite=False)[0]
        b = gemm(1.,q,a,trans_a=2)
        a = gemm(-1.,q,b,1.,a,overwrite_c=True)
        rank += k
        us.append(q)
        vs.append(b)
        residual = block_norm(a)/original
        if residual<=tolerance:
            return np.concatenate(us,axis=1),np.concatenate(vs,axis=0),residual
    return None


class Dense:
    """Diagonal leaf with full row pivoting within the leaf."""
    def __init__(self,a,cancel):
        from .blocked import decompose
        self.lu = np.array(a,order='F',copy=True)
        self.piv = decompose(self.lu,128,cancel)
        self.n = len(a)
        self.bytes = self.lu.nbytes+self.piv.nbytes
        diag = abs(self.lu.diagonal())
        self.pivot = float(diag.min()/diag.max())

    def solve(self,b,cancel=None):
        from .blocked import substitute
        return substitute(self.lu,self.piv,b,cancel=cancel)


class Join:
    """HODLR factor joining two adjacent subdomains by a Woodbury correction."""
    def __init__(self,left,right,upper,lower,cancel):
        self.left,self.right = left,right
        self.n = left.n+right.n
        check(cancel)
        # A12=U1 V2, A21=U2 V1. Premultiply by the inverse
        # diagonal blocks once. The original U factors can be discarded.
        u1,self.v2 = upper
        u2,self.v1 = lower
        self.y1 = left.solve(u1,cancel)
        self.y2 = right.solve(u2,cancel)
        check(cancel)
        self.f = self.v2@self.y2
        self.g = self.v1@self.y1
        small = np.eye(len(self.f),dtype=self.f.dtype)-self.f@self.g
        self.inner = Dense(small,cancel)
        self.bytes = left.bytes+right.bytes+self.inner.bytes+sum(
            v.nbytes for v in (self.y1,self.y2,self.v1,self.v2,self.f,self.g))
        self.pivot = min(left.pivot,right.pivot,self.inner.pivot)

    def solve(self,b,cancel=None):
        check(cancel)
        u = self.left.solve(b[:self.left.n],cancel)
        v = self.right.solve(b[self.left.n:],cancel)
        right = self.v1@u
        p = self.inner.solve(self.v2@v-self.f@right,cancel)
        q = right-self.g@p
        u -= self.y1@p
        v -= self.y2@q
        return np.vstack((u,v))


def from_dense(a,tolerance,leaf=1024,batch=64,cancel=None,log=None):
    """Recursive direct factorization of a spatially ordered dense pilot."""
    n = len(a)
    if n<2*leaf:
        return Dense(a,cancel)
    cut = n//2
    start = perf_counter()
    blocks = []
    for data in (a[:cut,cut:],a[cut:,:cut]):
        result = approximate(data,tolerance,int(.38*cut),cancel,batch=batch)
        if result is None:
            if log is not None:
                log.append(dict(n=n,dense=True))
            return Dense(a,cancel)
        blocks.append(result)
    if log is not None:
        log.append(dict(n=n,rank=[len(b) for u,b,e in blocks],errors=[e for u,b,e in blocks],
                        compression=perf_counter()-start))
    left = from_dense(a[:cut,:cut],tolerance,leaf,batch,cancel,log)
    right = from_dense(a[cut:,cut:],tolerance,leaf,batch,cancel,log)
    return Join(left,right,blocks[0][:2],blocks[1][:2],cancel)
