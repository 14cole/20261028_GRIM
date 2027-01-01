"""Range finding in short coordinates for a strip with a distant end.

Represent one interaction as [N, L R] or [L R, N], with N a directly
integrated rectangle. Keep all N, change the coordinates of R, compress,
then restore the original column count. The directly integrated residual
sketch is independent of both the approximation and the extra lift check.
"""
from __future__ import annotations
from time import perf_counter
import numpy as np
from scipy.linalg import blas,cholesky,solve_triangular

from .assembly import reduce_rows
from .blocked import product
from .hierarchy import Piece
from .lowrank import approximate,block_norm,sample_columns
from .topology import check

_PROBES = 24
_TILE = 2048


def metric(right,cancel):
    """A square root of the regularized right Gram matrix in double."""
    p,f = right.shape
    g = np.zeros((p,p),complex,order='F')
    for j in range(0,f,_TILE):
        check(cancel)
        v = np.asfortranarray(right[:,j:j+_TILE],dtype=complex)
        g = blas.zherk(1.,v,lower=1,beta=1.,c=g,overwrite_c=True)
        del v
    scale = np.trace(g).real
    if not 1.e-150<scale<1.e150:
        return None
    ii = np.diag_indices(p)
    shift = 0.
    for inc in (4.e-14,4.e-12):
        check(cancel)
        shift += inc*scale
        g[ii] += inc*scale
        try:
            return cholesky(g,lower=True,check_finite=False),shift
        except np.linalg.LinAlgError:
            pass
    return None


def project_lift(left,right,q,v,coefficient,first,cancel):
    """Lift the short columns, checking all columns with a fresh row sketch."""
    rng = np.random.default_rng(64139+len(left))
    probe = sample_columns(len(left),_PROBES,rng,np.dtype(complex))
    ltest = probe@left
    qtest = probe@q
    total = 0.
    err = 0.
    for j in range(0,right.shape[1],_TILE):
        check(cancel)
        a = right[:,j:j+_TILE]
        b = v[:,first+j:first+j+a.shape[1]]
        b[:] = product(coefficient,a,cancel)
        # Test the actual rounded entries. This also detects unstable
        # triangular solves and transposition or placement mistakes.
        expected = product(ltest,a,cancel)
        delta = product(qtest,b.astype(complex),cancel)-expected
        total += block_norm(expected)**2
        err += block_norm(delta)**2
        del b,expected,delta
    return err,total


def reduce(near,left,right,above,tolerance,limit,batch,cancel):
    """Return Q, V, local error estimate and projected lift error, or None."""
    info = metric(right,cancel)
    if info is None:
        return None
    c,shift = info
    p,f = right.shape
    m,h = near.shape
    # For G = R R* + delta I = C C*, ||C^-1 R|| <= 1.
    # If this regularization dominates the actual strip, use the direct path.
    lc = product(left,c,cancel)
    norm = np.hypot(block_norm(near),block_norm(lc))
    delta = shift*block_norm(left)**2
    if not np.isfinite(norm) or not delta<.01*norm*norm:
        return None
    original = np.sqrt(norm*norm-delta)
    a = np.empty((m,h+p),dtype=near.dtype,order='F')
    small = slice(h,h+p) if above else slice(0,p)
    kept = slice(0,h) if above else slice(p,p+h)
    a[:,small] = lc
    a[:,kept] = near
    del lc
    step = min(batch,max(32,limit))
    reduced = approximate(a,.415*tolerance,limit,cancel,batch=step,consume=True)
    del a
    if reduced is None:
        return None
    q,short,error = reduced
    # For B C = V_small solve C^T B^T = V_small^T. Ordinary transpose.
    value = np.asarray(short[:,small].T,complex)
    coefficient = solve_triangular(c,value,lower=True,trans=1,check_finite=False).T
    if not np.isfinite(coefficient).all():
        return None
    # Allow for the triangular solve, products in double, and final casts.
    # Each QR panel is internally orthogonal, not necessarily to its peers.
    rel = block_norm(product(coefficient,c,cancel)-value.T)
    growth = block_norm(coefficient)*block_norm(right)
    eps = np.finfo(near.real.dtype).eps
    rounding = rel+8.*p*np.finfo(float).eps*growth+eps*block_norm(value)
    batches = (len(short)+step-1)//step
    estimated = ((float(error)+eps)*norm+np.sqrt(batches)*rounding)/original
    if not estimated<=.5*tolerance:
        return None
    v = np.empty((len(short),h+f),dtype=near.dtype,order='F')
    v[:,slice(0,h) if above else slice(f,f+h)] = short[:,kept]
    err,total = project_lift(left,right,q,v,coefficient,h if above else 0,cancel)
    # The near portion was measured in full in approximate(). Compare
    # the distant sketch to the scale of the whole strip.
    tested = np.sqrt(err/max(original**2,total,1.e-150))
    if not tested<=.65*tolerance:
        return None
    return q,v,float(estimated),float(tested)


def workspace(m,h,p,f,limit,batch,item,rank,controls,probes):
    """Bytes beyond the original near matrix and shared physical samples."""
    draw = (rank+controls+probes)*f*16
    common = (m*p+p*f+probes*f)*16
    gram = 16*(3*p*p+max(m*p,p*_TILE))
    search = item*((m+2*limit)*(h+p)+2*m*limit+4*batch*(m+h+p))
    lift = item*limit*(m+2*h+p+f)+16*(3*p*limit+(limit+3*_PROBES)*_TILE+
                                        _PROBES*(p+limit))
    return int(common+max(draw,gram+search,gram+lift))



def statistics():
    return dict(trials=0,accepted=0,memory_skips=0,declined=0,worst_projection=0.,
                worst_estimate=0.,input_bytes=0,short_bytes=0,stored_bytes=0,seconds=0.)


def attempt(target,near,far,cols,coeff,raw,log):
    """Prepare projected factors privately. Commit the sketch only on success."""
    cfg = target.cfg
    m,h = target.data.shape
    lo,hi = target.cols[list(far)]
    f = int(hi-lo)
    rank = coeff.shape[1]
    controls = len(raw)-rank
    probes = 0 if cfg.symmetric else target.sketch.shape[0]
    p = rank*sum(bool(len(dest)) for dest,*_ in target.transforms)
    limit = int(.78*m*(h+f)/(m+h+f))
    if (not p or p*5>=f or f<max(2048,h//2) or limit<64 or
            cfg.dtype!=np.complex64 or cfg.tolerance<5.e-6):
        return None
    log['trials'] += 1
    need = workspace(m,h,p,f,limit,cfg.batch,cfg.itemsize,rank,controls,probes)
    need += coeff.nbytes+raw.nbytes+target.data.nbytes
    if need>cfg.budget.room:
        log['memory_skips'] += 1
        return None
    cfg.budget.need(need)
    start = perf_counter()
    try:
        left = np.zeros((m,p),complex,order='F')
        right = np.empty((p,f),complex)
        sketch = np.zeros((probes,f),complex)
        i = 0
        for dest,rows,sign,probe,lift in target.transforms:
            check(cfg.cancel)
            if not len(dest):
                continue
            projection = lift[cols,lo:hi].tocsr()
            values = reduce_rows(raw,projection,target.threads,cfg.cancel)
            hit = np.flatnonzero(probe>=0)
            if len(hit) and probes:
                sketch += target.sketch[:,dest[hit]]@(sign[hit,None]*values[rank+probe[hit]])
            sl = slice(i,i+rank)
            left[dest,sl] = sign[:,None]*coeff[rows]
            right[sl] = values[:rank]
            del projection,values
            i += rank
        result = reduce(target.data,left,right,near[0]<far[0],
                        cfg.tolerance,limit,cfg.batch,cfg.cancel)
        if result is None:
            log['declined'] += 1
            return None
        del left,right
        q,v,error,test = result
        if probes:
            target.h.sketch[:,lo:hi] += sketch
        log['accepted'] += 1
        log['worst_projection'] = max(log['worst_projection'],test)
        log['worst_estimate'] = max(log['worst_estimate'],error)
        log['input_bytes'] += m*(h+f)*cfg.itemsize
        log['short_bytes'] += m*(h+p)*cfg.itemsize
        log['stored_bytes'] += q.nbytes+v.nbytes
        cfg.budget.record(len(v),error)
        return Piece(cfg.store(q),cfg.store(v))
    finally:
        log['seconds'] += perf_counter()-start
