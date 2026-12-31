"""Checked interpolation of wide stacks during off-diagonal recompression."""
from __future__ import annotations

import numpy as np
from scipy.linalg import blas,qr,solve_triangular
from scipy.sparse import csr_matrix

from .lowrank import block_norm
from .topology import check


def dimensions(h,w,limit):
    """Keep pivoted QR small even on the widest stacks."""
    width = min(1280,5*h//4,int(38400/np.sqrt(max(1,h))))
    rank = min(limit,3*width//4,h)
    return width,rank


def workspace(h,w,dtype,limit):
    """Bytes including the input itself, the sketch, the result and check panels."""
    size = np.dtype(dtype).itemsize
    width,rank = dimensions(h,w,limit)
    # A sparse signed mapping and permutation scratch, one dense sketch,
    # two complex-double copies for pivoted QR and its extracted R.
    sample = (size+32)*w+(size+40)*h*width+1024*1024
    # Triangular solve, range normalization and the full output.
    transfer = 32*h*width+(48+2*size)*h*rank+16*rank**2
    # A column panel can hold selected rows, their transform and an
    # entire output residual. The input is never destroyed on failure.
    verify = size*((w+h+rank)*rank+min(w,1024)*(2*h+3*rank))
    return h*w*size+max(sample,transfer,verify)


def _sample(a,width):
    """Preserve endpoints and avoid within-strip hash collisions."""
    n = a.shape[1]
    rng = np.random.default_rng(163)
    direct = width//4
    span = width-2*direct
    buckets = np.empty(n,np.int32)
    buckets[:direct] = np.arange(direct)
    buckets[n-direct:] = np.arange(width-direct,width)
    for j in range(direct,n-direct,span):
        end = min(n-direct,j+span)
        buckets[j:end] = direct+rng.permutation(span)[:end-j]
    signs = rng.choice([-1.,1.],n).astype(a.dtype)
    sketch = csr_matrix((signs,(buckets,np.arange(n,dtype=np.int32))),shape=(width,n))
    return sketch@a.T


def _interpolant(a,width,limit,tol,cancel):
    check(cancel)
    # Rank detection alone runs in double. A real pivot permutation
    # applied to the transpose preserves the outgoing complex phases.
    sample = np.array(_sample(a,width),dtype=complex,order='F',copy=True)
    check(cancel)
    r,p = qr(sample,mode='r',pivoting=True,overwrite_a=True,check_finite=False)
    del sample
    check(cancel)
    energy = np.einsum('ij,ij->i',r.real,r.real)
    energy += np.einsum('ij,ij->i',r.imag,r.imag)
    if not np.sum(energy)>0.:
        return None
    tail = np.sqrt(np.cumsum(energy[::-1])[::-1]/np.sum(energy))
    allowed = tol*.62*(1.-np.arange(len(r))/width)
    candidates = np.flatnonzero(tail<allowed)
    if not len(candidates) or candidates[0]>limit:
        return None
    k = max(1,int(candidates[0]))
    try:
        off = solve_triangular(r[:k,:k],r[:k,k:],check_finite=False)
    except np.linalg.LinAlgError:
        return None
    if not np.all(np.isfinite(off)) or np.max(abs(off),initial=0.)>12.:
        return None
    u = np.empty((len(a),k),dtype=a.dtype,order='F')
    u[p[:k]] = np.eye(k,dtype=a.dtype)
    u[p[k:]] = off.T
    return u,p[:k]


def interpolate(a,tol,limit,cancel):
    """Try one ID. Keep a Householder basis for later merges or decline.

    Never infer accuracy from the small training matrix. Test every
    entry after normalizing the basis, before releasing the input.
    """
    h,w = a.shape
    if h<96 or w<4*h or limit<32:
        return None
    width,maximum = dimensions(h,w,limit)
    trial = _interpolant(a,width,maximum,tol,cancel)
    if trial is None:
        return None
    u,ids = trial
    del trial
    check(cancel)
    q,r = qr(u,mode='economic',overwrite_a=True,check_finite=False)
    del u
    k = len(ids)
    v = np.empty((k,w),a.dtype,order='F')
    gemm,trmm = blas.get_blas_funcs(('gemm','trmm'),(a,))
    step = max(32,min(1024,160_000_000//(h*k)))
    error2 = 0.
    magnitude = block_norm(a)
    if not magnitude>0.:
        return None
    for j in range(0,w,step):
        check(cancel)
        sl = slice(j,j+step)
        v[:,sl] = a[ids,sl]
        v[:,sl] = trmm(1.,r,v[:,sl],overwrite_b=True)
        d = np.array(a[:,sl],copy=True,order='F')
        d = gemm(-1.,q,v[:,sl],1.,d,overwrite_c=True)
        error2 += block_norm(d)**2
        del d
        if error2>(tol*magnitude)**2:
            return None
    error = float(np.sqrt(error2)/magnitude)
    if not error<=tol:
        return None
    return q,v,error
