"""Build physical stacks before assigning a recompression method."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time

import numpy as np
from fullwave.axial import Target,_layout
from fullwave.direct import Stats,slab_rows
from fullwave.hierarchy import Settings,Budget,Hierarchy,reduce_piece
from .axial_cost import setup
from .metrics import report


def run(ghz,kind,leaf,sector,tag,quarters,threads=1):
    tol = 1.e-5
    start,cpu = perf_counter(),process_time()
    p = setup(ghz,kind,'survey',leaf,tol,threads,None)
    config = p.diagnostics['hierarchy']
    n = 1<<config['depth']
    assert n>=16
    raw,cuts,parts,x,sources,ends = _layout(p.operator,p.blocks,n,config['symmetric'])
    part = parts[sector]
    stats = Stats()
    cfg = Settings(np.complex64,tol,leaf,96,Budget(2_000_000_000),None,
                   symmetric=config['symmetric'])
    part.matrix = Hierarchy(part.order,cfg,cuts=part.cuts)
    if cfg.symmetric:
        part.matrix.weight = p.blocks[sector].multiplicity[part.order].astype(float)
    cols = sources[ends[n//2]:]
    for quarter in quarters:
        pieces = {}
        errors,norms,ranks,heights = [],[],[],[]
        begin = perf_counter()
        for i in range(quarter*n//8,(quarter+1)*n//8):
            lo,hi = cuts[i:i+2]
            target = Target(part,i,n,cuts,np.empty(0,int),stats,threads)
            target.direct(cols,n//2,n)
            height = slab_rows(len(cols))
            for pos in range(lo,hi,height):
                data = p.operator.submatrix(raw[pos:min(pos+height,hi)],cols,threads=threads)
                target.consume(data,pos-lo)
                del data
            piece = reduce_piece(target.data,cfg)
            norms.append(float(np.linalg.norm(target.data)))
            errors.append(float(np.linalg.norm(target.data-piece.full())))
            idx = len(ranks)
            ranks.append(len(piece.v))
            heights.append(len(target.data))
            pieces[f'v{idx}'] = piece.v
            if piece.q is not None:
                pieces[f'q{idx}'] = piece.q
            del piece,target
        name = f'scratch/{tag}-{quarter}.npz'
        np.savez(name,heights=heights,ranks=ranks,**pieces)
        report('stack_build',start,ghz=ghz,kind=kind,dof=p.operator.size,sector=sector,leaf=leaf,
               strips=n,quarter=quarter,ranks=ranks,heights=heights,width=pieces['v0'].shape[1],
               stored_bytes=sum(a.nbytes for a in pieces.values()),cpu_s=process_time()-cpu,native_threads=threads,
               section_s=perf_counter()-begin,path=name,
               relative=float(np.linalg.norm(errors)/np.linalg.norm(norms)))
        del pieces


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=4.)
    p.add_argument('--kind',choices=('pec','loaded','layer'),default='loaded')
    p.add_argument('--leaf',type=int,default=1100)
    p.add_argument('--sector',type=int,default=2)
    p.add_argument('--tag',default='stack')
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--quarters',type=int,nargs='+',default=[0,3],choices=range(4))
    Path('scratch').mkdir(exist_ok=True)
    run(**vars(p.parse_args()))
