"""Choose storage precision by measuring matrix and physical reaction errors.

These are format simulations. The byte count assumes one float maximum
per group and packed signed integers. Compute the quantization error in
double precision. No measurements here assume a particular disk speed.
"""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np
from scipy.linalg import lu_factor,lu_solve
from .metrics import report,score
from .plane_tree import relative


def rounded(z,bits,group):
    out = z.astype(np.complex64,copy=True,order='K')
    if bits>=32:
        return out,out.nbytes
    top = (1<<(bits-1))-1
    data = out.ravel(order='K').view(np.float32)
    step = 1<<18
    for j in range(0,len(data),step):
        a = data[j:j+step]
        b = np.zeros((len(a)+group-1)//group*group,dtype=float)
        b[:len(a)] = a
        v = b.reshape(-1,group)
        scale = np.max(np.abs(v),axis=1)
        scale[scale==0] = 1.
        v[:] = np.rint(v*(top/scale)[:,None])*(scale/top)[:,None]
        a[:] = b[:len(a)]
    return out,((len(data)+group-1)//group)*(4+group*bits//8)


def run(bits,group,ghz=2.,columns=32):
    with np.load(f'scratch/factor-{ghz:g}.npz') as data:
        z = data['z']
        b,x,w = (data[k][:,:columns] for k in ('b','x','w'))
    tic,cpu = perf_counter(),process_time()
    # For an upper exposure test include the diagonal. Factor and
    # evaluate fields in double to isolate the storage effect.
    out,amount = rounded(z,bits,group)
    duration = perf_counter()-tic
    error = np.linalg.norm(z-out)/np.linalg.norm(z)
    u = lu_solve(lu_factor(out.astype(complex,order='F'),overwrite_a=True,check_finite=False),
                 b,check_finite=False)
    report('quantization',tic,bits=bits,group=group,ghz=ghz,n=len(z),columns=len(b.T),
           cpu_s=process_time()-cpu,round_s=duration,fraction=amount/out.nbytes,
           relative_matrix=float(error),relative_current=relative(u-x,x),
           residual=relative(z@u-b,b),**score(np.sum(w*u,axis=0),np.sum(w*x,axis=0)))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('bits',type=int,choices=(16,18,20,22,24,32))
    p.add_argument('group',type=int,choices=(8,16,32,64,128))
    run(**vars(p.parse_args()))
