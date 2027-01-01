"""Compare strip compression across matched sectors on the two-current assembly."""
from argparse import ArgumentParser
from time import perf_counter, process_time

import numpy as np

from fullwave.hierarchy import Settings, Budget, reduce_piece
from .axial_cost import setup
from .mesh_trace import order
from .metrics import peak_mib, report
from .twin_trial import prepare
from .sector_parity import aligned, match, opposite, repeated


def audit(piece,ref):
    if piece.q is None:
        np.testing.assert_array_equal(piece.v,ref)
        return dict(width=0,bytes=piece.bytes,relative=0.)
    q = piece.q.astype(complex)
    error,square = 0.,0.
    for i in range(0,ref.shape[1],512):
        z = ref[:,i:i+512].astype(complex)
        trial = q@piece.v[:,i:i+512].astype(complex)
        error += np.linalg.norm(z-trial)**2
        square += np.linalg.norm(z)**2
    return dict(width=len(piece.v),bytes=piece.bytes,relative=float(np.sqrt(error/max(square,1.e-100))))


def trial(inputs,rows,cols,tol,shared):
    start,cpu = perf_counter(),process_time()
    a = inputs[0]
    m,n = a.shape
    limit = int(.78*m*n/(m+n))
    details = {}
    parts = None
    if shared:
        algorithm = opposite if len(inputs)>1 else repeated
        parts = algorithm(*inputs,rows,cols,tol*.45,limit,96,None,details)
    fallback = shared and parts is None
    if parts is None:
        cfg = Settings(a.dtype,tol,2048,96,Budget(12_000_000_000),None,symmetric=True)
        parts = [reduce_piece(v,cfg) for v in inputs]
    wall_s,cpu_s = perf_counter()-start,process_time()-cpu
    peak = peak_mib()
    errors = [audit(p,ref) for p,ref in zip(parts,inputs,strict=True)]
    assert max(d['relative'] for d in errors)<=.46*tol
    return dict(tic=start,mode='shared' if shared else 'independent',wall_s=wall_s,cpu_s=cpu_s,
                cap=limit,details=details,fallback=fallback,storage=sum(d['bytes'] for d in errors),
                audits=errors,compression_MiB=peak)


def run(ghz,width,offset,threads,cycles,tolerance,groups):
    args = dict(ghz=ghz,width=width,offset=offset,threads=threads,cycles=cycles,
                tolerance=tolerance,groups=groups)
    start = perf_counter()
    with order(False):
        p = setup(ghz,'loaded','survey',2048,tolerance,threads,None)
    count = 1<<p.diagnostics['hierarchy']['depth']
    i,a = count//2+offset,count//2
    b = a+width
    tick = perf_counter()
    layout = aligned(p.operator,p.blocks,count)
    parts = layout[2]
    companions = match(parts)
    assert sorted(set(j for x in companions for j in [x.left,x.right]))==list(range(len(parts)))
    alignment = perf_counter()-tick
    fun = prepare(p.operator,p.blocks,count,i,(a,b),threads,layout=layout)
    elapsed = perf_counter()-start
    fields,stats = fun('current',None,0)
    for pair in companions:
        distinct = pair.left!=pair.right
        if (distinct and groups=='repeated') or (not distinct and groups=='distinct'):
            continue
        visits = (pair.left,pair.right) if distinct else (pair.left,)
        rects = [fields[j] for j in visits]
        assert all(x.shape==rects[0].shape for x in rects)
        rows = pair.interval(parts,i,i+1)
        cols = pair.interval(parts,a,b)
        m,n = rects[0].shape
        meta = dict(args=args,setup_s=elapsed,dof=p.operator.size,strip=i,count=count,columns=[a,b],
                    align_s=alignment,assembly_s=stats['wall_s'],sectors=visits,m=m,n=n)
        for cycle in range(cycles):
            for shared in ([False,True] if cycle%2==0 else [True,False]):
                info = trial(rects,rows,cols,tolerance,shared)
                report('parity',info.pop('tic'),**meta,**info,cycle=cycle)


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('ghz',type=float)
    p.add_argument('width',type=int)
    p.add_argument('--offset',type=int,default=-1)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--cycles',type=int,default=2)
    p.add_argument('--tolerance',type=float,default=3.e-5)
    p.add_argument('--groups',choices=['all','distinct','repeated'],default='all')
    run(**vars(p.parse_args()))
