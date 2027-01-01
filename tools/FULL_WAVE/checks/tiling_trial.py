"""Change only the worker or slab division of one projected physical rectangle."""
from argparse import ArgumentParser
from math import ceil
from time import perf_counter,process_time
import numpy as np
from scipy.spatial import cKDTree

from fullwave import axial
from fullwave.direct import Stats,slab_rows,support_points
from fullwave.hierarchy import Budget,Hierarchy,Settings
from fullwave.lowrank import block_norm
from .axial_cost import setup
from .metrics import peak_mib,report
from .tiling import METHODS,direct,edges
from .mesh_trace import order


def pairs(mapping,nt,rows,cols,points,a,b,ends,threads,cap,method):
    """Count unique physical triangle pairs on each native call."""
    if method in ('cluster','joint'):
        rows = rows[cKDTree(points[rows],leafsize=8).indices]
    tiles = list(edges(a,b,ends,len(rows),cap)) if method in ('tiles','joint') else []
    if tiles and tiles[-1][1]==b and len(tiles)>1:
        chunks = [(rows,cols[ends[lo]-ends[a]:ends[hi]-ends[a]]) for lo,hi in tiles]
    else:
        n = slab_rows(len(cols))
        if method!='rows':
            n = min(n,max(1,cap//len(cols)))
        chunks = [(rows[i:i+n],cols) for i in range(0,len(rows),n)]

    def count(ids):
        return len(np.unique(mapping[:,ids].indices//3 % nt))

    total = 0
    calls = 0
    peak = 0
    for r,c in chunks:
        if method=='columns':
            r,c = c,r
        each = ceil(len(r)/threads)
        nc = count(c)
        total += nc*sum(count(r[i:i+each]) for i in range(0,len(r),each))
        calls += ceil(len(r)/each)
        peak = max(peak,len(r)*len(c))
    return dict(calls=calls,slabs=len(chunks),pairs=total,largest=peak)


def compare(x,y):
    scale = max(1.e-150,block_norm(y))
    sq = 0.
    peak = 0.
    for i in range(0,len(y),96):
        d = x[i:i+96]-y[i:i+96]
        sq += block_norm(d)**2
        peak = max(peak,float(abs(d).max()))
    return dict(relative=sq**.5/scale,peak=peak)


def run(ghz,kind,leaf,level,width,threads,cap,methods,offset,old):
    begin = perf_counter()
    with order(not old):
        p = setup(ghz,kind,'survey',leaf,1.e-5,threads,None)
    op = p.operator
    h = p.diagnostics['hierarchy']
    sym = h['symmetric']
    count = 1<<h['depth']
    raw,cuts,parts,_,sources,ends = axial._layout(op,p.blocks,count,sym)
    i = count//2+offset
    span = count//2**level
    if not 0<=i<count or not span or width>span:
        raise ValueError('Choose a valid strip and sibling')
    a = (i//span ^ 1)*span
    if sym and a<=i:
        raise ValueError('Choose an upper sibling')
    b = a+(width or span)
    rows = raw[cuts[i]:cuts[i+1]]
    cols = sources[ends[a]:ends[b]]
    samples = np.random.default_rng(847).choice(len(rows),min(24,len(rows)),replace=False)
    witness = np.zeros(len(raw),bool)
    witness[cuts[i]+samples] = True
    points = support_points(op)
    mapping = op.map.tocsc()
    cfg = Settings(np.complex64,1.e-5,leaf,96,Budget(5_000_000_000),None,symmetric=sym)
    for k,part in enumerate(parts):
        part.matrix = Hierarchy(part.order,cfg,seed=1453+k,cuts=part.cuts,witness=witness[part.rows])
        if sym:
            part.matrix.weight = p.blocks[k].multiplicity[part.order].astype(float)
    base = None
    assert methods[0]=='rows'
    first = perf_counter()-begin
    for j,m in enumerate(methods):
        layout = pairs(mapping,op.nt,rows,cols,points,a,b,ends,threads,cap,m)
        stats = Stats()
        targets = [axial.Target(part,i,count,cuts,samples,stats,threads) for part in parts]
        for t in targets:
            t.h.sketch.fill(0)
        it = axial.Interactions(op,rows,samples,threads,cfg,stats,dict(integrated_entries=0),
                                np.random.default_rng(804))
        tic,cpu = perf_counter(),process_time()
        direct(it,targets,cols,a,b,method=m,ends=ends,positions=points,cap=cap)
        wall,ticks = perf_counter()-tic,process_time()-cpu
        value = [t.data for t in targets]
        test = [t.h.sketch[:,t.selection] for t in targets] if not sym else []
        resident = peak_mib()
        if base is None:
            base = value,[t.copy() for t in test]
        error = [compare(u,v) for u,v in zip(value,base[0],strict=True)]
        check = [compare(u,v) for u,v in zip(test,base[1],strict=True)]
        report('rectangle',tic,ghz=ghz,kind=kind,level=level,leaf=leaf,offset=offset,width=width,
               old=old,parameters=dict(setup_s=first,dof=op.size,rows=len(rows),columns=len(cols),
               strip=i,strips=count,interval=[a,b],threads=threads,triangles=op.nt),cap=cap,**layout,
               minimum=len(np.unique(mapping[:,rows].indices//3 % op.nt))*
               len(np.unique(mapping[:,cols].indices//3 % op.nt)),
               worker_s=ticks,wall_s=wall,times=stats.seconds,iteration=j,method=m,
               integration_MiB=resident,entries=it.info['integrated_entries'],blocks=error,sketch=check,
               worst=max(r['relative'] for r in error),probe=max([r['relative'] for r in check] or [0.]))
        del it,targets,t,value,test


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=4.)
    p.add_argument('--kind',choices=('pec','loaded'),default='loaded')
    p.add_argument('--leaf',type=int,default=2048)
    p.add_argument('--offset',type=int,default=-1)
    p.add_argument('--level',type=int,default=1)
    p.add_argument('--width',type=int,default=0)
    p.add_argument('--cap',type=int,default=8_388_608)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--methods',choices=METHODS,nargs='+',default=list(METHODS)+['rows'])
    p.add_argument('--old',action='store_true')
    args = p.parse_args()
    if args.cap<=0 or args.width<0 or args.level<1 or args.methods[0]!='rows':
        p.error('Use a positive capacity, a valid interval and rows as the initial reference')
    run(**vars(args))
