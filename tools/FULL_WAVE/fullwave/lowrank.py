"""Range approximation of a dense off-diagonal block with full residual tracking."""
from __future__ import annotations
import math
from time import perf_counter
import numpy as np
from scipy.linalg import blas,qr
from scipy.sparse import csr_matrix

from .blocked import product
from .topology import check

_PROJECTION_WORK = 640_000_000


def _resident(a):
    """At most one factor array is fetched for an individual BLAS operation."""
    return a if isinstance(a,np.ndarray) else a.read()


def block_norm(a):
    return float(blas.get_blas_funcs('nrm2',(a,))(a.ravel(order='K')))


def sample_columns(width,k,rng,dtype):
    """Mix all columns. A signed sketch is cheaper than a dense random matrix."""
    signs = rng.choice([-1.,1.],width).astype(dtype)
    return csr_matrix((signs,(rng.integers(k,size=width),np.arange(width))),shape=(k,width))


def project(a,q,cancel):
    """Compute Q* A and replace A by the residual in cancellable panels.

    A is a writable Fortran-order work array. Each column is independent.
    Accumulate the norm of the entire residual, including the last panel.
    """
    h,w = a.shape
    k = q.shape[1]
    gemm = blas.get_blas_funcs('gemm',(a,))
    width = max(1,_PROJECTION_WORK//(h*k))
    b = np.empty((k,w),dtype=a.dtype,order='F')
    residual = 0.
    for first in range(0,w,width):
        check(cancel)
        cols = slice(first,first+width)
        right = b[:,cols]
        part = a[:,cols]
        v = gemm(1.,q,part,trans_a=2,c=right,overwrite_c=True)
        if v is not right:
            right[:] = v
        check(cancel)
        r = gemm(-1.,q,right,1.,part,overwrite_c=True)
        if r is not part:
            part[:] = r
        residual = math.hypot(residual,block_norm(part))
    return b,residual


def trim_projection(b,original,residual,tolerance):
    """Bound the effect of omitting trailing rows of the last Q*B.

    The columns in this Q come from one Householder QR. The norm of
    Q_tail @ B_tail equals that of B_tail. The triangle inequality with
    the measured residual avoids cancellation in squared differences.
    Return the retained row count and the updated relative error bound.
    """
    margin = .96*tolerance-residual
    if margin<=0:
        return len(b),residual
    row = np.einsum('ij,ij->i',b.real,b.real,dtype=np.float64)
    row += np.einsum('ij,ij->i',b.imag,b.imag,dtype=np.float64)
    tail = np.sqrt(np.cumsum(row[::-1]))/original
    drop = min(len(b)-1,int(np.searchsorted(tail,margin)))
    return len(b)-drop,residual+(float(tail[drop-1]) if drop else 0.)


def approximate(data, tolerance, limit, cancel, batch=48, seed=163, consume=False,
                *,trim=True,adaptive=False,reserve=None,allowance=None):
    """Return U,V with a measured residual plus any tail bound, or None.

    Successive projections onto orthonormal sketches of the current residual.
    Restrict the work to 'limit' columns. A failed trial may have consumed the
    supplied array only when consume=True.
    """
    h,w = data.shape
    a = np.asfortranarray(data) if consume else np.array(data,copy=True,order='F')
    rng = np.random.default_rng(seed)
    original = block_norm(a)
    if original==0:
        return np.zeros((h,1),a.dtype),np.zeros((1,w),a.dtype),0.
    rank = 0
    us,vs = [],[]
    limit = min(limit,h,w)
    previous = 1.
    step = batch
    while rank<limit:
        check(cancel)
        k = min(limit-rank,step)
        # The full stack, one accumulated range and a concatenated
        # output of that range. Include an extra QR/sketch work panel.
        # Charge only iterations actually entered.
        if allowance is not None:
            free = int(allowance)//a.dtype.itemsize-a.size-2*rank*(h+w)
            k = min(k,max(1,free//(3*h+2*w)))
        if reserve is not None:
            reserve((a.size+2*(rank+k)*(h+w)+k*h)*a.dtype.itemsize)
        # a.T is contiguous. Hash into k columns without sampling away
        # sources near a thin edge. Use a fresh map on each residual.
        omega = sample_columns(w,k,rng,a.dtype)
        y = (omega@a.T).T
        q = qr(y,mode='economic',overwrite_a=True,check_finite=False)[0]
        b,remainder = project(a,q,cancel)
        rank += k
        us.append(q)
        vs.append(b)
        residual = remainder/original
        if residual<=tolerance:
            if trim:
                keep,residual = trim_projection(b,original,residual,tolerance)
                us[-1],vs[-1] = q[:,:keep],b[:keep]
            return np.concatenate(us,axis=1),np.concatenate(vs,axis=0),residual
        if adaptive and np.isfinite(residual):
            # Follow measured residual decay, leaving room for a slower
            # tail. Selection never substitutes for the full residual.
            rate = max(.01,math.log(previous/residual))
            remaining = k*math.log(residual/tolerance)/rate
            step = min(2*batch,max(32,16*math.ceil((1.16*remaining+12.)/16.)))
            previous = residual
    return None


class Dense:
    """Diagonal leaf with full row pivoting within the leaf."""
    def __init__(self,a,cancel,*,consume=False):
        from .blocked import decompose
        self.lu = a if consume and a.flags.f_contiguous else np.array(a,order='F',copy=True)
        self.piv = decompose(self.lu,128,cancel)
        self.n = len(a)
        self.largest_rank = 0
        self.bytes = self.lu.nbytes+self.piv.nbytes
        diag = abs(self.lu.diagonal())
        self.pivot = float(diag.min()/diag.max())

    def solve(self,b,cancel=None,*,overwrite=False):
        from .blocked import substitute
        return substitute(_resident(self.lu),self.piv,b,cancel=cancel,overwrite=overwrite)


class Join:
    """HODLR factor joining two adjacent subdomains by a Woodbury correction."""
    def __init__(self,left,right,upper,lower,cancel,*,consume=False):
        self.left,self.right = left,right
        self.n = left.n+right.n
        check(cancel)
        # A12=U1 V2, A21=U2 V1. Premultiply by the inverse
        # diagonal blocks once. The original U factors can be discarded.
        u1,self.v2 = upper
        u2,self.v1 = lower
        self.y1 = left.solve(u1,cancel,overwrite=consume and u1.flags.f_contiguous)
        self.y2 = right.solve(u2,cancel,overwrite=consume and u2.flags.f_contiguous)
        check(cancel)
        self.f = product(self.v2,self.y2,cancel)
        self.g = product(self.v1,self.y1,cancel)
        small = product(self.f,self.g,cancel,negative=True)
        diag = np.arange(len(self.f))
        small[diag,diag] += 1.
        self.inner = Dense(small,cancel,consume=True)
        self.largest_rank = max(left.largest_rank,right.largest_rank,*self.f.shape)
        self.bytes = left.bytes+right.bytes+self.inner.bytes+sum(
            v.nbytes for v in (self.y1,self.y2,self.v1,self.v2,self.f,self.g))
        self.pivot = min(left.pivot,right.pivot,self.inner.pivot)

    def solve(self,b,cancel=None,*,overwrite=False):
        from .blocked import subtract_product
        check(cancel)
        x = b if overwrite else np.array(b,dtype=self.y1.dtype,order='F',copy=True)
        u = self.left.solve(x[:self.left.n],cancel,overwrite=True)
        v = self.right.solve(x[self.left.n:],cancel,overwrite=True)
        right = product(_resident(self.v1),u,cancel)
        p = self.inner.solve(product(_resident(self.v2),v,cancel)-product(self.f,right,cancel),cancel)
        q = right-product(self.g,p,cancel)
        subtract_product(_resident(self.y1),p,u,cancel)
        subtract_product(_resident(self.y2),q,v,cancel)
        return x


class Responses:
    """Reduce far incident panels during construction of one reciprocal join.

    Each trial has access to its original panel. A failed range test
    or insufficient workspace simply leaves the full substitution in
    place. No trial changes the interface rank, stored incident basis
    or the right sides in the final far-field solve.
    """
    minimum = 900
    batch = 64

    def __init__(self,budget,base,tolerance,cancel):
        self.budget,self.base = budget,base
        self.tolerance,self.cancel = tolerance,cancel

    def reduce(self,node,b):
        """Return true only after overwriting b with a lifted solution."""
        n,k = b.shape
        if n<self.minimum:
            return False
        work = node.bytes/(n*b.itemsize)
        limit = int(.9*min(.48*k,k*work/(work+3*k)))
        if limit<48:
            return False
        # Hold the normal substitution allowance throughout. Add one
        # full residual or lifted image, two copies of both factors,
        # sketch, QR and projection panels. A successful solve of U has
        # fewer columns and uses the ordinary substitution workspace.
        extra = (n*k+(2*limit+3*self.batch)*(n+k))*b.itemsize
        info = self.budget.responses
        if self.base+extra>self.budget.room:
            info['memory_skips'] += 1
            return False
        self.budget.need(self.base+extra)
        info['attempts'] += 1
        start = perf_counter()
        trial = approximate(b,self.tolerance,limit,self.cancel,batch=self.batch)
        info['projection_s'] += perf_counter()-start
        if trial is None:
            return False
        u,w,err = trial
        x = node.solve(u,self.cancel)
        start = perf_counter()
        b[:] = product(x,w,self.cancel)
        info['lift_s'] += perf_counter()-start
        info['accepted'] += 1
        info['input_columns'] += k
        info['solved_columns'] += len(w)
        info['maximum_error'] = max(info['maximum_error'],err)
        return True

    def inverse(self,node,b,left):
        """Apply the child factor. A left child faces sources to its right."""
        if not isinstance(node,SymmetricJoin):
            return node.solve(b,self.cancel)

        def visit(child,part,is_left):
            # The leftmost grandchild is farthest from a source to
            # the right. Reverse the condition for sources to the left.
            if left==is_left and self.reduce(child,part):
                return
            if isinstance(child,SymmetricJoin):
                child.solve(part,self.cancel,overwrite=True,visit=visit)
            else:
                child.solve(part,self.cancel,overwrite=True)

        return node.solve(b,self.cancel,visit=visit)


class SymmetricJoin:
    """Join two complex symmetric blocks with upper corner U V.

    The lower corner is V.T U.T. With Y1=A11^-1 U, Y2=A22^-1 V.T,
    U.T A11^-1 b1 = Y1.T b1, and similarly for the second subdomain.
    Thus U and V can both be released once the small system is built.
    """
    def __init__(self,left,right,corner,cancel,responses=None):
        self.left,self.right = left,right
        self.n = left.n+right.n
        # Once G is available the first basis is no longer needed.
        # Release it before computing the second inverse image.
        self.y1 = (left.solve(corner.q,cancel) if responses is None else
                   responses.inverse(left,corner.q,True))
        self.g = product(corner.q.T,self.y1,cancel)
        corner.q = None
        check(cancel)
        self.y2 = (right.solve(corner.v.T,cancel) if responses is None else
                   responses.inverse(right,corner.v.T,False))
        self.f = product(corner.v,self.y2,cancel)
        small = product(self.f,self.g,cancel,negative=True)
        diag = np.arange(len(self.f))
        small[diag,diag] += 1.
        self.inner = Dense(small,cancel,consume=True)
        self.largest_rank = max(left.largest_rank,right.largest_rank,*self.f.shape)
        self.bytes = left.bytes+right.bytes+self.inner.bytes+sum(
            a.nbytes for a in (self.y1,self.y2,self.f,self.g))
        self.pivot = min(left.pivot,right.pivot,self.inner.pivot)

    def solve(self,b,cancel=None,*,overwrite=False,visit=None):
        from .blocked import subtract_product
        check(cancel)
        x = b if overwrite else np.array(b,dtype=self.y1.dtype,order='F',copy=True)
        u,v = x[:self.left.n],x[self.left.n:]
        g = product(_resident(self.y1).T,u,cancel)
        p = self.inner.solve(product(_resident(self.y2).T,v,cancel)-product(self.f,g,cancel),cancel)
        q = g-product(self.g,p,cancel)
        if visit is None:
            self.left.solve(u,cancel,overwrite=True)
            self.right.solve(v,cancel,overwrite=True)
        else:
            visit(self.left,u,True)
            visit(self.right,v,False)
        subtract_product(_resident(self.y1),p,u,cancel)
        subtract_product(_resident(self.y2),q,v,cancel)
        return x


def from_dense(a,tolerance,leaf=1024,batch=64,cancel=None,log=None):
    """Recursive direct factorization of a spatially ordered dense pilot."""
    n = len(a)
    if n<2*leaf:
        return Dense(a,cancel)
    cut = n//2
    start = perf_counter()
    blocks = []
    for data in (a[:cut,cut:],a[cut:,:cut]):
        result = approximate(data,tolerance,int(.38*cut),cancel,batch=batch,trim=False)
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
