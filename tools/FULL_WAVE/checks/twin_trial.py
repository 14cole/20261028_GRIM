"""Compare physical projection with and without anti-commutation of the two currents."""
from argparse import ArgumentParser
from time import perf_counter, process_time

import numpy as np
from scipy.spatial import cKDTree

from fullwave import axial
from fullwave.direct import Stats, support_points
from fullwave.hierarchy import Budget, Hierarchy, Settings
from . import twins, orbit
from .axial_cost import setup
from .mesh_trace import order
from .metrics import report
from .tiling_trial import compare


METHODS = ['current','orbit','cluster','pair','ordered']


def prepare(op,blocks,count,which,interval,threads=4,*,layout=None):
    """A fresh set of rectangular targets with the same row and column maps."""
    if layout is None:
        layout = axial._layout(op,blocks,count,True)
    raw,cuts,parts,_,sources,ends = layout
    i = which
    a,b = interval
    if not 0<=i<count or not 0<=a<b<=count:
        raise ValueError('Invalid test or source range')
    samples = np.arange(min(24,cuts[i+1]-cuts[i]))
    witness = np.zeros(len(raw),bool)
    witness[cuts[i]+samples] = True
    cfg = Settings(np.dtype('complex64'),1.e-5,2048,96,Budget(5_000_000_000),None,symmetric=True)
    for k,part in enumerate(parts):
        part.matrix = Hierarchy(part.order,cfg,seed=1453+k,cuts=part.cuts,witness=witness[part.rows])
        part.matrix.weight = blocks[k].multiplicity[part.order].astype(float)
    rows = raw[cuts[i]:cuts[i+1]]
    cols = sources[ends[a]:ends[b]]
    points = support_points(op)
    pairs = twins.Pairs(op)

    def apply(method,lib,tile):
        stats = Stats()
        targets = [axial.Target(part,i,count,cuts,samples,stats,threads) for part in parts]
        it = axial.Interactions(op,rows,samples,threads,cfg,stats,dict(integrated_entries=0),
                                np.random.default_rng(804))
        tic,cpu = perf_counter(),process_time()
        info = dict(kept=len(rows),total=len(rows),width=len(cols),extended=len(cols))
        if method=='current':
            axial._reduce_exact(it,targets,cols,a,b)
        elif method in ('orbit','cluster'):
            if method=='cluster':
                perm = cKDTree(points[rows],leafsize=8).indices
                it.rows = rows[perm]
                index = np.argsort(perm)
                for t in targets:
                    t.transforms = [(d,index[r],s,w,p) for d,r,s,w,p in t.transforms]
            orbit.direct(it,targets,cols,a,b,lib,tile)
        elif method in ('pair','ordered'):
            coords = points if method=='ordered' else None
            info = twins.direct(it,targets,cols,a,b,lib,pairs,coords,tile=tile)
        else:
            raise ValueError('Unknown method')
        dt = perf_counter()-tic
        elapsed = process_time()-cpu
        values = [t.data for t in targets]
        return values,dict(tic=tic,method=method,layout=info,wall_s=dt,cpu_s=elapsed,times=stats.seconds,
                           entries=it.info['integrated_entries'])
    return apply


def run(ghz,width,offset,threads,cycles,tile):
    lib = orbit.build()
    start = perf_counter()
    args = dict(ghz=ghz,width=width,offset=offset,threads=threads,cycles=cycles,tile=tile)
    with order(False):
        plan = setup(ghz,'loaded','survey',2048,3.e-5,threads,None)
    count = 1<<plan.diagnostics['hierarchy']['depth']
    i = count//2+offset
    interval = (count//2,count//2+width)
    fun = prepare(plan.operator,plan.blocks,count,i,interval,threads=threads)
    setup_s = perf_counter()-start
    base = None
    for cycle in range(cycles):
        for method in (METHODS if cycle%2==0 else METHODS[::-1]):
            fields,values = fun(method,lib,tile)
            if base is None:
                base = fields
            errors = [compare(u,v) for u,v in zip(fields,base,strict=True)]
            worst = max(e['relative'] for e in errors)
            assert worst<1.e-12,errors
            report('twin',values.pop('tic'),**values,options=args,setup_s=setup_s,
                   dof=plan.operator.size,leaf=i,count=count,interval=interval,cycle=cycle,
                   sectors=errors,relative=worst,peak=max(e['peak'] for e in errors))
            del fields


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('ghz',type=float)
    p.add_argument('width',type=int)
    p.add_argument('--offset',type=int,default=-1)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--cycles',type=int,default=2)
    p.add_argument('--tile',type=int,default=8192)
    run(**vars(p.parse_args()))
