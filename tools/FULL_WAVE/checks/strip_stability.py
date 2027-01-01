"""Check basis quality and prefix errors for actual complex64 strip inputs."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time

import numpy as np
from scipy.linalg import blas,eigh,qr

from fullwave.lowrank import approximate,block_norm,sample_columns,project,trim_projection
from fullwave.correction import row_cut
from .condense import compare
from .metrics import report,peak_mib
from .strip_replay import panels

METHODS = ('ordinary','adaptive','polish','once','twice','rotate','joint')


def thin_qr(y):
    return qr(y,mode='economic',overwrite_a=True,check_finite=False)


def rotate(q,b):
    """Put the energy in the *current pass* in decreasing order."""
    x = np.asfortranarray(b,dtype=complex)
    g = blas.zherk(1.,x,lower=1)
    _,u = eigh(g,overwrite_a=True,check_finite=False,driver='evd')
    s = np.asfortranarray(u[:,::-1],dtype=q.dtype)
    return q@s,s.conj().T@b


def reduced(source,tol,limit,batch,method):
    if method in ('ordinary','adaptive','polish'):
        trial = approximate(source,tol,limit,None,batch=batch,adaptive=method=='adaptive')
        if method!='polish' or trial is None:
            return trial
        u,v,bound = trial
        q,r = thin_qr(np.asfortranarray(u))
        return q,r@v,bound
    rng = np.random.default_rng(163)
    a = np.array(source,order='F',copy=True)
    size = block_norm(a)
    h,w = source.shape
    limit = min(limit,h,w)
    q = np.empty((h,limit),dtype=a.dtype,order='F')
    v = np.empty((limit,w),dtype=a.dtype)
    start = 0
    while start<limit:
        k = min(limit-start,batch)
        z = (sample_columns(w,k,rng,a.dtype)@a.T).T
        if start and method in ('once','twice','joint'):
            left = q[:,:start]
            z -= left@(left.conj().T@z)
            if method in ('twice','joint'):
                z = thin_qr(z)[0]
                z -= left@(left.conj().T@z)
        u = thin_qr(z)[0]
        b,rem = project(a,u,None)
        relative = rem/size
        if method in ('rotate','joint'):
            u,b = rotate(u,b)
        stop = start+k
        q[:,start:stop],v[start:stop] = u,b
        if relative<=tol:
            keep,bound = trim_projection(b,size,relative,tol)
            end = start+keep
            return q[:,:end].copy(order='F'),v[:end].copy(),bound
        start = stop
    return None


def evaluate(a,info,name,turn):
    tol,limit = info['tolerance'],info['limit']
    start,cpu = perf_counter(),process_time()
    out = reduced(a,tol,limit,info['batch'],name)
    wall_s,cpu_s = perf_counter()-start,process_time()-cpu
    peak = peak_mib()
    if out is None:
        data = dict(rank=0,bound=0.,error=0.,orth=0.,storage=a.nbytes,
                    short_rank=0,short_error=0.,short_bound=0.)
    else:
        q,v,bound = out
        r = len(v)
        err = float(compare(a,q,v))
        assert 0<r<=limit and bound<=tol and q.dtype==v.dtype==a.dtype
        y = np.asarray(q,complex)
        orth = block_norm(y.conj().T@y-np.eye(r))/np.sqrt(r)
        keep = row_cut(v,.03,None)
        reduced_error = float(compare(a,q[:,:keep],v[:keep]))
        estimate = block_norm(v[keep:])/block_norm(a) if keep<r else 0.
        data = dict(rank=r,bound=float(bound),error=err,orth=float(orth),
                    storage=q.nbytes+v.nbytes,short_rank=int(keep),
                    short_error=reduced_error,short_bound=estimate)
    report('strip_stability',start,**info,variant=name,turn=turn,shape=list(a.shape),
           original_bytes=a.nbytes,wall_s=wall_s,cpu_s=cpu_s,peak_during_MiB=peak,**data)


def main():
    p = ArgumentParser()
    p.add_argument('--path',type=Path,default=Path('results/strip_profile.jsonl'))
    p.add_argument('--count',type=int,default=4)
    p.add_argument('--cycles',type=int,default=2)
    p.add_argument('--methods',choices=METHODS,nargs='+',default=METHODS)
    args = p.parse_args()
    for a,info in panels(args.path,args.count):
        a.setflags(write=False)
        for turn in range(args.cycles):
            for name in (args.methods if turn%2==0 else args.methods[::-1]):
                evaluate(a,info,name,turn)


if __name__=='__main__':
    main()
