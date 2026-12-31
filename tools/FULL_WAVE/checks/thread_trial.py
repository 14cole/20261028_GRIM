"""Measure an ordinary BLAS call between successive small residual sketches.

The two numpylib and scipy BLAS libraries can use independent worker pools.
Use the same physical strips and the same approximant at each setting.
"""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np
from scipy.linalg import blas
from fullwave.lowrank import approximate,block_norm
from .metrics import report


def gemm(left,right):
    a = not left.flags.f_contiguous
    b = not right.flags.f_contiguous
    return blas.get_blas_funcs('gemm',(left,right))(
        1.,left.T if a else left,right.T if b else right,trans_a=a,trans_b=b)


def strips(ghz):
    with np.load(f'scratch/factor-{ghz:g}.npz') as data:
        xyz = data['points']
        order = np.argsort(xyz[:,np.ptp(xyz,axis=0).argmax()])
        z = data['z']
    n = len(z)//8
    for i in range(4):
        yield z[np.ix_(order[n*i:n*(i+1)],order[4*n:])].astype(np.complex64)


def trial(data,method,cycle,batch):
    multiply = np.matmul if method=='mixed' else gemm
    ticks = {'approximate':0.,'reconstruct':0.,'check':0.}
    ranks = []
    worst = 0.
    start = perf_counter()
    proc = process_time()
    for a in data:
        t = perf_counter()
        out = approximate(a,4.e-6,int(len(a)*.78),None,batch=batch)
        ticks['approximate'] += perf_counter()-t
        if out is None:
            ranks.append(0)
            continue
        q,v,error = out
        ranks.append(len(v))
        t = perf_counter()
        full = multiply(q,v)
        ticks['reconstruct'] += perf_counter()-t
        t = perf_counter()
        worst = max(worst,block_norm(full-a)/block_norm(a))
        ticks['check'] += perf_counter()-t
    report('thread_trial',start,method=method,cycle=cycle,batch=batch,process_s=process_time()-proc,
           ranks=ranks,times=ticks,relative=worst,shape=data[0].shape)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=3.)
    p.add_argument('--cycles',type=int,default=4)
    p.add_argument('--batch',type=int,default=96)
    args = p.parse_args()
    rows = list(strips(args.ghz))
    for i in range(args.cycles):
        for label in ['mixed','shared'][::1-2*(i%2)]:
            trial(rows,label,i,args.batch)
