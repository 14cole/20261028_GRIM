"""Directly integrate the near end of a sibling and interpolate its far end.

Test the whole process through final compression on a prescribed physical
strip. Keep the direct, projected matrix before compression for measuring
both the total and interpolation-only error per sector. One process per
case, no large saved files.
"""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np
from fullwave import axial
from fullwave.direct import Stats
from fullwave.hierarchy import Hierarchy,Budget,Settings
from fullwave.lowrank import block_norm
from .axial_cost import setup
from .metrics import report


class Capture(axial.Target):
    def finish(self,key):
        self.exact = self.data
        super().finish(key)
        self.piece = self.slots[key][0]


def run(ghz,kind,leaf,index,level,quality,threads,quarters):
    t = perf_counter()
    tol = 1.e-5
    p = setup(ghz,kind,quality,leaf,tol,threads,None)
    config = p.diagnostics['hierarchy']
    count = 1<<config['depth']
    sym = config['symmetric']
    raw,cuts,parts,_,sources,ends = axial._layout(p.operator,p.blocks,count,sym)
    i = count//2+index
    width = count//(2**level)
    a = (i//width^1)*width
    b = a+width
    if not 0<=i<count or width<4 or sym and i>=a:
        raise ValueError('Select a valid test leaf and sibling')
    cols = sources[ends[a]:ends[b]]
    rows = raw[cuts[i]:cuts[i+1]]
    samples = np.random.default_rng(113).choice(len(rows),24,replace=False)
    witness = np.zeros(len(raw),bool)
    witness[cuts[i]+samples] = True
    ctx = dict(ghz=ghz,kind=kind,dof=p.operator.size,leaf=leaf,strips=count,level=level,
               strip=i,index=index,quality=quality,native_threads=threads,quarters=quarters,
               rows=len(rows),columns=len(cols),setup_s=perf_counter()-t)

    def measure(split):
        cfg = Settings(np.complex64,tol,leaf,96,Budget(3200000000),None,symmetric=sym)
        stats = Stats()
        for k,part in enumerate(parts):
            part.matrix = Hierarchy(part.order,cfg,seed=1453+k,cuts=part.cuts,witness=witness[part.rows])
            if sym:
                part.matrix.weight = p.blocks[k].multiplicity[part.order].astype(float)
        targets = [Capture(part,i,count,cuts,samples,stats,threads) for part in parts]
        info = dict(integrated_entries=0,trials=0,accepted=0,interpolated_entries=0,
                    maximum_rank=0,maximum_column_check=0.,maximum_row_check=0.)
        it = axial.Interactions(p.operator,rows,samples,threads,cfg,stats,info,np.random.default_rng(7253+i))
        t0,cpu = perf_counter(),process_time()
        if split and axial._partial(it,targets,cols,a,b,i,ends,quarters):
            axial._finish(it,targets,a,b)
            q = info.pop('split')
            info.update(rank=q['rank'],quarter=q['quarters'].index(1)+1,
                        distant_columns=q['distant_columns'])
        else:
            axial._direct(it,targets,cols,a,b)
        return targets,dict(seconds=perf_counter()-t0,cpu_s=process_time()-cpu,times=stats.seconds,
                            compressed_bytes=sum(q.piece.bytes for q in targets),**info)
    x,direct = measure(False)
    y,trial = measure(True)
    def discrepancy(trial,reference):
        return block_norm(trial-reference)/max(1.e-100,block_norm(reference))
    errors = []
    for v,w in zip(x,y):
        errors.append(dict(direct=discrepancy(v.piece.full(),v.exact),
                           interpolation=discrepancy(w.exact,v.exact),
                           total=discrepancy(w.piece.full(),v.exact),
                           sketch=discrepancy(w.h.sketch,v.h.sketch) if not sym else None))
    report('split_trial',t,**ctx,direct=direct,trial=trial,errors=errors,
           worst=max(q['total'] for q in errors))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--kind',choices=('pec','loaded'),default='pec')
    p.add_argument('--ghz',type=float,default=6.)
    p.add_argument('--leaf',type=int,default=1280)
    p.add_argument('--index',type=int,default=-1)
    p.add_argument('--level',type=int,default=1)
    p.add_argument('--quality',default='survey')
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--quarters',nargs='+',type=int,default=[1,2,3])
    args = p.parse_args()
    if not set(args.quarters)<={1,2,3}:
        p.error("Select quarters from 1 through 3")
    run(**vars(args))
