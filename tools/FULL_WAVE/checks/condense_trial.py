"""Compare recompression on the actual near and far pieces of one split."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np
from fullwave import axial
from fullwave.direct import Stats
from fullwave.hierarchy import Budget,Hierarchy,Settings
from .axial_cost import setup
from .condense import MODES,draw,compare
from .metrics import report,peak_mib
from .mesh_trace import order


def run(ghz,kind,leaf,level,offset,threads,tolerance,old,methods,blocks):
    start = perf_counter()
    with order(not old):
        p = setup(ghz,kind,'survey',leaf,tolerance,threads,None)
    h = p.diagnostics['hierarchy']
    count = 1<<h['depth']
    sym = h['symmetric']
    raw,cuts,parts,x,sources,ends = axial._layout(p.operator,p.blocks,count,sym)
    i = count//2+offset
    width = count//2**level
    if width<4 or not 0<=i<count:
        raise ValueError('Choose a leaf with a wide sibling')
    a = (i//width ^ 1)*width
    b = a+width
    above = i<a
    if sym and not above:
        raise ValueError('Select the reciprocal upper triangle')
    rows = raw[cuts[i]:cuts[i+1]]
    args = dict(ghz=ghz,kind=kind,dof=p.operator.size,leaf=leaf,level=level,offset=offset,
                old=old,native_threads=threads,tolerance=tolerance,strip=i,strips=count,
                rows=len(rows),physical_columns=int(ends[b]-ends[a]),requested=blocks)
    samples = np.random.default_rng(113).choice(len(rows),min(24,len(rows)),replace=False)
    witness = np.zeros(len(raw),bool)
    witness[cuts[i]+samples] = True
    cfg = Settings(np.complex64,tolerance,leaf,96,Budget(7_000_000_000),None,symmetric=sym)
    stats = Stats()
    info = dict(integrated_entries=0,trials=0,accepted=0,interpolated_entries=0,
                maximum_rank=0,maximum_column_check=0.,maximum_row_check=0.)
    rng = np.random.default_rng(7253+i)
    it = axial.Interactions(p.operator,rows,samples,threads,cfg,stats,info,rng)

    def select(bounds):
        u,v = ends[list(bounds)]
        return sources[u:v]

    for q in (1,2,3):
        skip = q*width//4
        near = (a,a+skip) if above else (b-skip,b)
        far = (a+skip,b) if above else (a,b-skip)
        distance = x[raw[cuts[far[0]]]]-x[rows[-1]] if above else x[rows[0]]-x[raw[cuts[far[1]]-1]]
        if distance<2.5:
            continue
        val = it.distant(select(far),above)
        if val is not None:
            break
    else:
        report('no_split',start,**args,**info)
        return
    coeff,values = val
    selected = blocks if blocks is not None else list(range(len(parts)))
    if not all(0<=k<len(parts) for k in selected):
        raise ValueError('No such sector')
    for k in selected:
        part = parts[k]
        part.matrix = Hierarchy(part.order,cfg,seed=1453+k,cuts=part.cuts,witness=witness[part.rows])
        if sym:
            part.matrix.weight = p.blocks[k].multiplicity[part.order].astype(float)
    targets = [axial.Target(parts[k],i,count,cuts,samples,stats,threads) for k in selected]
    axial._reduce_exact(it,targets,select(near),*near)
    report('setup',start,**args,**info,times=stats.seconds,q=q,gap=float(distance))
    for k,t in zip(selected,targets,strict=True):
        then = perf_counter()
        rect = draw(t,near,far,select(far),coeff,values)
        drawn = perf_counter()-then
        m,n = rect.shape
        exact = rect.expanded()
        tag = dict(**args,block=k,m=m,n=n,rank_width=len(rect.right),near=rect.near.shape[1],
                   far=rect.right.shape[1],q=q,projection_s=drawn,matrix_bytes=exact.nbytes)
        for step,method in enumerate(methods):
            tic,cpu = perf_counter(),process_time()
            result = rect.trial(method,tolerance)
            wall,ticks = perf_counter()-tic,process_time()-cpu
            rec = dict(**tag,step=step,method=method,cpu_s=ticks,wall_s=wall,trial_MiB=peak_mib())
            if result is None:
                report('no_fit',tic,**rec)
            else:
                u,v,r = result
                error = compare(exact,u,v)
                report('condensed',tic,**rec,**r,error=error,accept=error<=.5*tolerance)
                del u,v
            del result
        del rect,exact


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=6.)
    p.add_argument('--kind',choices=('pec','loaded'),default='loaded')
    p.add_argument('--leaf',type=int,default=2048)
    p.add_argument('--level',type=int,default=1)
    p.add_argument('--offset',type=int,default=-1)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--old',action='store_true')
    p.add_argument('--tolerance',type=float,default=3.e-5)
    p.add_argument('--methods',choices=MODES,nargs='+',default=list(MODES)+['expand'])
    p.add_argument('--blocks',type=int,nargs='+')
    args = p.parse_args()
    if not 1.e-8<=args.tolerance<=1.e-4 or args.level<1:
        p.error('Use an assembly tolerance and a valid sibling')
    run(**vars(args))
