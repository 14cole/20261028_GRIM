"""Benchmark identical three- or six-point quadrature on supported vector paths."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np
from scipy.sparse import vstack
from fullwave.assembly import Operator
from fullwave.boundary import opaque_maps
from fullwave.topology import index
from .cache_trial import setup
from .metrics import report


def run(ghz,rows,repeats,threads,kinds,stages,high=False):
    base,order = setup(ghz,rows)
    hw = base.native.fw_lanes()
    for kind in kinds:
        op,take = base,order
        if high and kind=='pec':
            op = Operator(index(base.t),base.map,base.k0,high=True,share=base.share)
        if kind=='dual':
            mesh = index(base.t)
            j,m,_ = opaque_maps(base.map,np.ones(len(base.t)))
            op = Operator(mesh,vstack([j,m],format='csr'),base.k0,both=True,high=high)
            take = np.r_[order,order+base.size]
            op.par[13] = 2.
        if kind=='efie':
            op = Operator(index(base.t),base.map,base.k0,share=0.,high=high)
        def kernel(lanes):
            op.par[11] = {0:0.,2:2.,4:3.,8:4.}[lanes]
            return op.submatrix(take,threads=threads)
        truth = kernel(0)
        selected = [n for n in stages if n<=hw]
        for rep in range(repeats):
            for lanes in selected[::1 if rep%2==0 else -1]:
                start = perf_counter()
                cpu = process_time()
                data = kernel(lanes)
                process = process_time()-cpu
                wall = perf_counter()-start
                diff = data-truth
                report('wide',start,ghz=ghz,dof=op.size,rows=len(take),repeat=rep,kind=kind,
                       supported=hw,lanes=lanes,native_threads=threads,high=high,
                       assembly_s=wall,process_s=process,
                       relative_peak=float(abs(diff).max()/abs(truth).max()),
                       relative_frobenius=float(np.linalg.norm(diff)/np.linalg.norm(truth)))
                del data,diff


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',default=3.,type=float)
    p.add_argument('--rows',default=48,type=int)
    p.add_argument('--repeats',default=3,type=int)
    p.add_argument('--threads',default=1,type=int)
    p.add_argument('--high',action='store_true')
    p.add_argument('--kinds',nargs='+',choices=['pec','efie','dual'],default=['pec','efie','dual'])
    p.add_argument('--stages',nargs='+',type=int,choices=[0,2,4,8],default=[2,4,8])
    run(**vars(p.parse_args()))
