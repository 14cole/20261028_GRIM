"""Row interpolation experiment for a wide stack of source weights."""
from time import process_time
from collections import defaultdict
import numpy as np
from scipy.linalg import blas,qr,solve_triangular
from scipy.sparse import csr_matrix
from fullwave.lowrank import block_norm,sample_columns


def interpolated(a,limit,tol,variant,*,oversample=1.25,safety=.62,seed=163):
    times = defaultdict(float)
    timer = process_time()
    def tick(key):
        nonlocal timer
        end = process_time()
        times[key] += end-timer
        timer = end
    h,w = a.shape
    rng = np.random.default_rng(seed)
    s = int(h*oversample)
    original = block_norm(a)
    if variant in ('striped','fast','direct','protected'):
        # Consecutive source columns often have high leverage at a
        # cut. Avoid ever mixing two nearby columns into one bucket
        # in the first strip. Protected keeps both ends explicit.
        block = (s//4 if variant=='protected' else 0)
        length = s-2*block
        parts = [np.arange(block)]
        for j in range(block,w-block,length):
            parts.append(block+rng.permutation(length)[:w-block-j])
        parts.append(np.arange(s-block,s))
        signs = rng.choice([-1.,1.],w).astype(a.dtype)
        omega = csr_matrix((signs,(np.concatenate(parts),np.arange(w))),shape=(s,w))
    else:
        omega = sample_columns(w,s,rng,a.dtype)
    sample = omega@a.T
    tick('sample')
    sketch = np.array(sample,a.dtype if variant in ('id32','fast') else complex,order='F')
    del sample
    r,p = qr(sketch,mode='r',pivoting=True,overwrite_a=True,check_finite=False)
    del sketch
    tick('pivot')
    energy = np.einsum('ij,ij->i',r.real,r.real,dtype=np.float64)
    energy += np.einsum('ij,ij->i',r.imag,r.imag,dtype=np.float64)
    tail = np.sqrt(np.cumsum(energy[::-1])[::-1]/np.sum(energy))
    allowed = tol*safety*(1.-np.arange(len(r))/s)
    candidates = np.flatnonzero(tail<allowed)
    if not len(candidates) or candidates[0]>limit:
        return None,times,[]
    k = max(1,int(candidates[0]))
    off = solve_triangular(r[:k,:k],r[:k,k:],check_finite=False).T.astype(a.dtype,copy=False)
    del r
    u = np.empty((h,k),dtype=a.dtype,order='F')
    u[p[:k]] = np.eye(k,dtype=a.dtype)
    u[p[k:]] = off
    b = np.empty((k,w),dtype=a.dtype,order='F')
    for j in range(0,w,1024):
        b[:,j:j+1024] = a[p[:k],j:j+1024]
    tick('select')
    gemm,trmm = blas.get_blas_funcs(('gemm','trmm'),(a,))
    if variant in ('direct_id','direct'):
        # Only omitted rows differ. The skeleton block is exact. This
        # variant gives up an orthogonal basis for a cheaper check.
        error2 = 0.
        for j in range(0,w,1024):
            z = np.asfortranarray(a[p[k:],j:j+1024])
            y = gemm(-1.,off,b[:,j:j+1024],1.,z,overwrite_c=True)
            error2 += block_norm(y)**2
        err = float(np.sqrt(error2)/original)
        tick('check')
    else:
        u,r = qr(u,mode='economic',overwrite_a=True,check_finite=False)
        b = trmm(1.,r,b,overwrite_b=True)
        tick('normalize')
        a = gemm(-1.,u,b,1.,a,overwrite_c=True)
        err = block_norm(a)/original
        tick('check')
    return (u,b,err),times,[(k,err)]
