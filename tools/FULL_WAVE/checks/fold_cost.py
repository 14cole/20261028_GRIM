"""Recompression after intersecting an axial interpolant with symmetry sectors."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np
from scipy.linalg import eigh,blas

from fullwave.axial import Interactions,Target,_layout
from fullwave.direct import Stats
from fullwave.hierarchy import Budget,Hierarchy,Settings
from fullwave.lowrank import approximate
from .axial_cost import setup
from .metrics import report


def spectrum(a,tol,subset=0):
    """Test a sampled covariance, or all columns for a reference rank."""
    x = a
    if subset and len(a)*subset<a.shape[1]:
        use = np.random.default_rng(286).choice(a.shape[1],len(a)*subset,replace=False)
        x = a[:,use]
    x = np.asarray(x,complex,order='F')
    gram = blas.zherk(1.,x,lower=1)
    vals,u = eigh(gram,overwrite_a=True,check_finite=False,driver='evd')
    discarded = np.cumsum(np.maximum(vals,0.))
    cut = min(len(a)-1,int(np.searchsorted(discarded,discarded[-1]*tol**2)))
    q = np.array(u[:,cut:],dtype=a.dtype,order='F')
    return q,q.conj().T@a


def method(tag,a,tol):
    if tag=='sketch':
        output = approximate(a,tol,int(.8*len(a)),None,batch=32)
        return None if output is None else output[:2]
    if tag=='full':
        return spectrum(a,.8*tol)
    if tag=='sample':
        return spectrum(a,.4*tol,2)
    raise ValueError("Unknown method")


def probe(tag,part,settings,params):
    a = part.v
    u = part.q
    start = perf_counter()
    proc = process_time()
    result = method(tag,a,.4*settings.tolerance)
    if result is None:
        report('uncompressed',start,**params,method=tag)
        return
    q,v = result
    projected = u@q
    cpu = process_time()-proc
    wall = perf_counter()-start
    top = norm = 0.
    for j in range(0,v.shape[1],1536):
        ref = u@a[:,j:j+1536]
        diff = projected@v[:,j:j+1536]-ref
        top += np.linalg.norm(diff)**2
        norm += np.linalg.norm(ref)**2
    report('recompression',start,**params,method=tag,final=projected.nbytes+v.nbytes,
           rank=len(v),cpu_s=cpu,recompress_s=wall,relative=float(np.sqrt(top/norm)))


def run(ghz,kind,leaf,strip,threads,methods,quality):
    tol = 1.e-5
    tic = perf_counter()
    target = setup(ghz,kind,quality,leaf,tol,threads,None)
    cfg = target.diagnostics['hierarchy']
    symmetric = cfg['symmetric']
    count = 1<<cfg['depth']
    raw,cuts,parts,x,sources,ends = _layout(target.operator,target.blocks,count,symmetric)
    lo,hi = cuts[strip:strip+2]
    a,b = (count//2,count) if strip<count//2 else (0,count//2)
    if strip>=count//2 and symmetric:
        raise ValueError("Use the upper half with symmetric assembly")
    cols = sources[ends[a]:ends[b]]
    stats = Stats()
    params = dict(ghz=ghz,kind=kind,dof=target.operator.size,quality=quality,tol=tol,
                  leaf=leaf,strip=strip,strips=count,rows=int(hi-lo),columns=len(cols))
    rng = np.random.default_rng(983)
    settings = Settings(np.dtype(cfg['dtype']),tol,leaf,96,Budget(10_000_000_000),None,symmetric=symmetric)
    samples = np.random.default_rng(739).choice(hi-lo,24,replace=False)
    info = dict(integrated_entries=0,interpolated_entries=0,trials=0,accepted=0,maximum_rank=0,
                maximum_column_check=0.,maximum_row_check=0.)
    it = Interactions(target.operator,raw[lo:hi],samples,threads,settings,stats,info,rng)
    out = it.distant(cols,strip<count//2)
    report('training',tic,**params,**info,times=stats.seconds)
    if out is None:
        return
    for i,p in enumerate(parts):
        p.matrix = Hierarchy(p.order,settings,cuts=p.cuts)
        if symmetric:
            p.matrix.weight = target.blocks[i].multiplicity[p.order].astype(float)
        t = Target(p,strip,count,cuts,samples,stats,threads)
        tic = perf_counter()
        t.distant([(a,b)],cols,*out,compact=False)
        piece, = t.slots[a,b]
        if piece.q is not None:
            args = dict(**params,block=i,projected_columns=piece.v.shape[1],original=piece.bytes,
                        start_rank=len(piece.v),projected_rows=len(piece.q),fold_s=perf_counter()-tic)
            for tag in methods:
                probe(tag,piece,settings,args)
        p.matrix = None


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=3.)
    p.add_argument('--kind',choices=['pec','loaded'],default='pec')
    p.add_argument('--quality',default='survey')
    p.add_argument('--leaf',type=int,default=1280)
    p.add_argument('--strip',type=int,default=0)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--methods',nargs='+',default=['sketch','full','sample'])
    run(**vars(p.parse_args()))
