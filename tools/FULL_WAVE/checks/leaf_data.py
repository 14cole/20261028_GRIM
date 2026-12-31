"""Freeze the reciprocal diagonal from the foot of a finned conductor."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time

import numpy as np
from fullwave import axial
from fullwave.direct import Stats
from fullwave.hierarchy import Settings,Budget,Hierarchy
from fullwave.lowrank import block_norm
from .axial_cost import setup
from .metrics import report


def main(ghz,groups,sector,index,kind,output):
    tic,clock = perf_counter(),process_time()
    p = setup(ghz,kind,'survey',1280,1.e-5,1,None)
    raw,cuts,parts,x,sources,ends = axial._layout(p.operator,p.blocks,groups,True)
    part = parts[sector]
    cfg = Settings(np.complex64,1.e-5,1280,96,Budget(1_000_000_000),None,symmetric=True)
    part.matrix = Hierarchy(part.order,cfg,cuts=part.cuts)
    part.matrix.weight = p.blocks[sector].multiplicity[part.order].astype(float)
    target = axial.Target(part,index,groups,cuts,np.empty(0,int),Stats(),1)
    cols = sources[ends[index]:ends[index+1]]
    target.direct(cols,index,index+1)
    rows = raw[cuts[index]:cuts[index+1]]
    for j in range(0,len(rows),128):
        a = p.operator.submatrix(rows[j:j+128],cols,threads=1)
        target.consume(a,j)
        del a
    defect = block_norm(target.data-target.data.T)/block_norm(target.data)
    if defect>1.e-6:
        raise ValueError('Nonsymmetric reference leaf')
    a = np.asfortranarray(.5*(target.data+target.data.T))
    path = Path('scratch')/output
    np.save(path,a)
    report('leaf',tic,kind=kind,ghz=ghz,dof=p.operator.size,size=len(a),strips=groups,sector=sector,
           index=index,native_threads=1,defect=defect,cpu_s=process_time()-clock,path=str(path))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=3.)
    p.add_argument('--kind',choices=['loaded','inductive','capacitive','layer'],default='loaded')
    p.add_argument('--index',type=int,default=0)
    p.add_argument('--groups',type=int,default=4)
    p.add_argument('--sector',type=int,default=2)
    p.add_argument('--output',default='leaf.npy')
    Path('scratch').mkdir(exist_ok=True)
    main(**vars(p.parse_args()))
