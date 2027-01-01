"""Project narrow wave panels before applying the same factor to wider groups."""
from __future__ import annotations
from time import perf_counter

import numpy as np

from .assembly import reduce_rows
from .direct import contract,rhs_subset,expand_rhs
from .topology import check


def workspace(rows,lifts,length,chunk,n,peak):
    """Allow simultaneous receive, incident, projected and reconstruction arrays."""
    allocated = 16*2*chunk*(n+12*peak)
    return max(0,10*16*2*length*lifts*rows-allocated)


def size(z,factor,q,chunk,looks,maximum,n,peak):
    """Return a whole number of physical wave panels and its extra work budget.

    Retain the original wave workspace. Credit only the solution reservation
    made by hierarchy.plan. Leave the storage for one physical product in
    the room calculation if a correction is requested. The actual work
    buffer is then charged inside the inverse when it is needed.
    """
    guard = z.cfg.budget
    extra = getattr(factor,'transfer',0)
    # A final partial panel may be included. Every other boundary must
    # coincide with a physical panel so that earlier cache entries work.
    high = (looks+chunk-1)//chunk if maximum>=looks else maximum//chunk
    low = 1
    result = chunk,0
    while low<high:
        count = (low+high+1)//2
        length = min(looks,count*chunk)
        columns = 2*length*len(q.lifts)
        reserve = workspace(len(z),len(q.lifts),length,chunk,n,peak)
        work = extra+min(columns,128)*len(z)*64 if hasattr(factor,'transfer') else 0
        if reserve+work<=guard.room:
            result = length,reserve
            low = count
        else:
            high = count-1
    return result


def project(z,q,start,end,chunk,waves,threads,cancel):
    """P^T b is both a test column and the receive row before division by D."""
    size = 2*(end-start)
    cols = size*len(q.lifts)
    dual = np.empty((len(z),cols),complex,order='F')
    use = np.zeros(cols,dtype=bool)
    norm = q.multiplicity[:,None]
    for lo in range(start,end,chunk):
        check(cancel)
        hi = min(lo+chunk,end)
        b,w = waves(slice(lo,hi))
        if b is not w:
            raise ValueError('Shared projection requires identical transmit and receive weights')
        limit = abs(b).max()*2.e-13
        for j,p in enumerate(q.lifts):
            check(cancel)
            sl = slice(j*size+2*(lo-start),j*size+2*(hi-start))
            dst = dual[:,sl]
            reduce_rows(b.T,p,threads,cancel,dst.T)
            use[sl] = np.max(np.abs(dst)/norm,axis=0)>limit
        del b,w
    return dual,use


def group(z,factor,q,start,end,chunk,waves,threads,cancel,compress_rhs,stats,observe):
    tic = perf_counter()
    dual,use = project(z,q,start,end,chunk,waves,threads,cancel)
    stats.record('sector_waves',tic)
    if not use.any():
        return 0.
    tic = perf_counter()
    active = dual[:,use]
    active /= q.multiplicity[:,None]
    stats.incident_columns += active.shape[1]
    select = len(q.rows)>=1400 if compress_rhs is None else compress_rhs
    basis,transform,error = rhs_subset(active,cancel,2.e-10 if select else 0.)
    stats.rhs_error = max(stats.rhs_error,error)
    del active
    stats.record('selection',tic)
    short = z.solve(basis,stats,cancel,factor)
    del basis
    tic = perf_counter()
    values = expand_rhs(short,transform,cancel)
    del short,transform
    if use.all():
        x = values
    else:
        x = np.zeros_like(dual)
        x[:,use] = values
    del values
    stats.record('expansion',tic)
    tic = perf_counter()
    out = 0.
    callback = observe(slice(start,end)) if observe is not None else None
    for i,p in enumerate(q.lifts):
        check(cancel)
        sl = slice(2*(end-start)*i,2*(end-start)*(i+1))
        out += contract(dual[:,sl],x[:,sl])
        if callback is not None:
            callback(p,x[:,sl])
    stats.record('far_field',tic)
    return out


def sector(z,factor,q,chunk,waves,n,peak,result,threads,cancel,compress_rhs,stats,
           observe,maximum):
    """Retain a group only through the contraction and observation callbacks."""
    guard = z.cfg.budget
    length,extra = size(z,factor,q,chunk,len(result),maximum,n,peak)
    guard.add(extra)
    report = dict(dof=len(z),length=length,extra_bytes=extra,panels=0,groups=0,
                  uses=stats.solved_columns,incident=stats.incident_columns)
    try:
        for start in range(0,len(result),length):
            check(cancel)
            stop = min(start+length,len(result))
            result[start:stop] += group(z,factor,q,start,stop,chunk,waves,threads,cancel,
                                        compress_rhs,stats,observe)
            report['groups'] += 1
            report['panels'] += (stop-start+chunk-1)//chunk
            stats.notify('Projected block directions',stop,len(result))
    finally:
        guard.add(-extra)
    report['uses'] = stats.solved_columns-report['uses']
    report['incident'] = stats.incident_columns-report['incident']
    return report
