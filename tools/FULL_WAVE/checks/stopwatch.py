"""Polling intervals within off-diagonal compression on physical matrices."""
from argparse import ArgumentParser
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np
from scipy.linalg import blas

from fullwave import lowrank
from .metrics import report
from .stack_trial import read,errors


def entire(a,q,cancel):
    """Control from the original range iteration, one large GEMM per pass."""
    gemm = blas.get_blas_funcs('gemm',(a,))
    b = gemm(1.,q,a,trans_a=2)
    updated = gemm(-1.,q,b,1.,a,overwrite_c=True)
    if not np.shares_memory(updated,a):
        a[:] = updated
    return b,lowrank.block_norm(a)


def run(path,work,cycles):
    q,ranks,heights,z = read(path)
    h,w = z.shape
    m = int(sum(heights))
    limit = min(int(.82*m*w/(m+w)),int(.86*h))
    tol = 1.5e-6
    for cycle in range(cycles):
        a = z.copy(order='F')
        times = []
        def tick():
            times.append((perf_counter(),process_time()))
            return False
        if work:
            mode = patch('fullwave.lowrank._PROJECTION_WORK',work)
        else:
            mode = patch('fullwave.lowrank.project',entire,create=True)
        with mode:
            tick()
            out = lowrank.approximate(a,tol,limit,tick,batch=96,consume=True)
            tick()
        elapsed = np.diff(times,axis=0)
        del a
        if out is None:
            raise ValueError("Physical strip did not compress")
        u,v,bound = out
        if not cycle:
            error = errors(q,ranks,z,u,v)
        report('stopwatch',times[0][0],cycle=cycle,path=path,shape=z.shape,batch=96,
               rank=len(v),bound=float(bound),work=work,tolerance=tol,
               callbacks=len(times)-2,wall_s=float(elapsed[:,0].sum()),cpu_s=float(elapsed[:,1].sum()),
               max_wall_s=float(elapsed[:,0].max()),max_cpu_s=float(elapsed[:,1].max()),**error)
        del u,v,out


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('path')
    p.add_argument('--work',type=int,default=lowrank._PROJECTION_WORK,help='zero for original')
    p.add_argument('--cycles',type=int,default=3)
    run(**vars(p.parse_args()))
