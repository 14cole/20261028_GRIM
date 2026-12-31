"""Compare untrimmed, bounded-tail and variable-batch compression on the same blocks."""
import numpy as np
from time import perf_counter,process_time

from fullwave.lowrank import approximate
from .compression_profile import cases
from .metrics import report


def trial(a,index,trim,adaptive,tol=4.5e-6,batch=96):
    tic = process_time()
    start = perf_counter()
    result = approximate(a.astype(np.complex64,order='F'),tol,min(a.shape)//2,
                         None,batch=batch,consume=True,trim=trim,adaptive=adaptive)
    wall = perf_counter()-start
    cpu = process_time()-tic
    if result is None:
        raise ValueError('Unexpected dense fallback')
    u,v,estimated = result
    diff = a-u.astype(complex)@v.astype(complex)
    error = np.linalg.norm(diff)/np.linalg.norm(a)
    report('trim_trial',start,block=index,trim=trim,adaptive=adaptive,shape=a.shape,batch=batch,
           wall_s=wall,process_s=cpu,rank=len(v),storage=u.nbytes+v.nbytes,
           residual_limit=tol,estimated=estimated,relative_frobenius=float(error),
           maximum_column=float(np.max(np.linalg.norm(diff,axis=0)/np.linalg.norm(a,axis=0))))


if __name__=='__main__':
    for i,a in enumerate(cases()):
        variants = [(False,False),(True,False),(True,True)]
        for trim,adaptive in variants[::(-1 if i%2 else 1)]:
            trial(a,i,trim,adaptive)
