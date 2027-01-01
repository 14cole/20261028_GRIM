"""Time repeated projections from a common directly integrated rectangle."""
from argparse import ArgumentParser
from time import perf_counter,process_time
from types import SimpleNamespace
import numpy as np

from fullwave import axial
from fullwave.direct import Stats,slab_rows
from fullwave.hierarchy import Budget,Hierarchy,Settings
from . import orbit
from .axial_cost import setup
from .mesh_trace import order
from .metrics import report
from .tiling_trial import compare


def experiment(ghz,kind,leaf,width,threads):
    """Use the last row leaf of the first half and one or more right leaves."""
    with order(False):
        plan = setup(ghz,kind,'survey',leaf,1.e-5,threads,None)
    h = plan.diagnostics['hierarchy']
    sym = h['symmetric']
    op = plan.operator
    count = 1<<h['depth']
    raw,cuts,parts,_,sources,ends = axial._layout(op,plan.blocks,count,sym)
    a = count//2
    i,b = a-1,a+(width or a)
    if i<0 or not i<b<=count:
        raise ValueError('Invalid source leaf count')
    rows = raw[cuts[i]:cuts[i+1]]
    cols = sources[ends[a]:ends[b]]
    samples = np.random.default_rng(847).choice(len(rows),min(24,len(rows)),replace=False)
    witness = np.zeros(len(raw),bool)
    witness[cuts[i]+samples] = True
    cfg = Settings(np.dtype('complex64'),1.e-5,leaf,96,Budget(5_000_000_000),None,symmetric=sym)
    for j,p in enumerate(parts):
        p.matrix = Hierarchy(p.order,cfg,seed=1453+j,cuts=p.cuts,witness=witness[p.rows])
        if sym:
            p.matrix.weight = plan.blocks[j].multiplicity[p.order].astype(float)
    stats = Stats()
    info = dict(integrated_entries=0)
    source = axial.Interactions(op,rows,samples,threads,cfg,stats,info,np.random.default_rng(804))
    slab = slab_rows(len(cols))
    cache = [source.integrate(rows[lo:lo+slab],cols) for lo in range(0,len(rows),slab)]
    def replay(sequence,columns):
        assert columns is cols
        lo = (sequence.ctypes.data-rows.ctypes.data)//rows.strides[0]
        assert lo%slab==0 and len(sequence)==len(cache[lo//slab])
        return cache[lo//slab]
    def problem():
        worker = Stats()
        it = SimpleNamespace(rows=rows,stats=worker,integrate=replay,cfg=cfg,threads=threads)
        targets = [axial.Target(part,i,count,cuts,samples,worker,threads) for part in parts]
        for t in targets:
            t.h.sketch.fill(0)
        return it,targets,cols,a,b
    return problem,dict(dof=int(op.size),n=len(rows),w=len(cols),strips=count,strip=i,
                        source=[a,b],symmetric=sym,slabs=len(cache),integrate_s=stats.seconds['assembly'])


def run(ghz,kind,leaf,width,threads,cycles,tiles):
    lib = orbit.build()
    begin = perf_counter()
    problem,size = experiment(ghz,kind,leaf,width,threads)
    size['setup_s'] = perf_counter()-begin
    args = dict(ghz=ghz,kind=kind,leaf=leaf,width=width,threads=threads,cycles=cycles,tiles=tiles)
    rng = np.random.default_rng(647)
    original = None
    for cycle in range(cycles):
        for tile in ([-1,*tiles] if cycle==0 else rng.permutation([-1,*tiles]).tolist()):
            it,targets,cols,a,b = problem()
            start,cpu = perf_counter(),process_time()
            if tile<0:
                axial._reduce_exact(it,targets,cols,a,b)
            else:
                orbit.direct(it,targets,cols,a,b,lib,tile)
            elapsed,ticks = perf_counter()-start,process_time()-cpu
            blocks = [t.data for t in targets]
            sketches = [t.h.sketch[:,t.selection] for t in targets] if not it.cfg.symmetric else []
            if original is None:
                original = blocks,[s.copy() for s in sketches]
            errors = [compare(u,v) for u,v in zip(blocks,original[0],strict=True)]
            probes = [compare(u,v) for u,v in zip(sketches,original[1],strict=True)]
            diff = max(x['peak'] for x in errors)
            check = max([x['relative'] for x in probes] or [0.])
            report('orbit',start,size=size,args=args,cycle=cycle,layout=tile,
                   wall_s=elapsed,worker_s=ticks,max_abs=diff,max_sketch=check,
                   projections=errors,witness=probes)
            if not diff==0 or not check<=1.e-13:
                raise AssertionError("Direct projection disagrees with the ordinary reduction")
            del targets,blocks,sketches


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=('pec','loaded'))
    p.add_argument('ghz',type=float)
    p.add_argument('--leaf',type=int,default=2048)
    p.add_argument('--width',type=int,default=0)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--cycles',type=int,default=4)
    p.add_argument('--tiles',type=int,nargs='+',default=[0,8192,2048])
    run(**vars(p.parse_args()))
