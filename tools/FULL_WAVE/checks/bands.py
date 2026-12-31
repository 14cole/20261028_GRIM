"""Can spatially ordered column bands avoid applying every basis to every row?"""
import argparse
from time import perf_counter,process_time
import math

import numpy as np
from scipy.linalg import qr,svd

from fullwave.lowrank import block_norm,approximate,project
from fullwave.interpolation import interpolate
from .stack_trial import read,errors
from .metrics import report


def tail_svd(a,tol,limit):
    u,s,v = svd(a,full_matrices=False,overwrite_a=True,check_finite=False)
    tail = np.sqrt(np.cumsum(s[::-1].astype(float)**2))/np.linalg.norm(s.astype(float))
    drop = min(len(s)-1,int(np.searchsorted(tail,.965*tol)))
    k = len(s)-drop
    if k>limit:
        return None
    return u[:,:k],s[:k,None]*v[:k],float(tail[drop-1]) if drop else 0.


def bands(a,tol,limit,batch,fractions,normalize=False,tail=False):
    h,w = a.shape
    norm = block_norm(a)
    cuts = [w]+[round(w*f) for f in fractions]+[0]
    us,vs,steps = [],[],[]
    error = 0.
    rank = 0
    for end,start in zip(cuts,cuts[1:]):
        slab = a[:,start:end]
        mag = block_norm(slab)
        local = tol*norm/math.sqrt(len(cuts)-1)
        if mag<=local:
            error = math.hypot(error,mag)
            continue
        if tail and not start:
            trial = tail_svd(slab,local/mag,limit-rank)
        else:
            trial = approximate(slab,local/mag,limit-rank,None,batch=batch,consume=True)
        if trial is None:
            return None,steps
        q,v,bound = trial
        k = len(v)
        error = math.hypot(error,bound*mag)
        if start:
            if normalize:
                q,r = qr(q,mode='economic',check_finite=False)
                v = r@v
                size = len(v)
            else:
                size = batch
            values = np.empty((k,end),dtype=a.dtype,order='F')
            values[:,start:] = v
            for j in range(0,k,size):
                ids = slice(j,j+size)
                values[ids,:start] = project(a[:,:start],q[:,ids],None)[0]
        else:
            values = v
        steps.append((int(end),k,float(mag/norm),float(bound)))
        rank += k
        us.append(q)
        vs.append(values)
    if not rank:
        return None,steps
    v = np.zeros((rank,w),a.dtype,order='F')
    pos = 0
    for part in vs:
        v[pos:pos+len(part),:part.shape[1]] = part
        pos += len(part)
    return (np.concatenate(us,axis=1),v,error/norm),steps


CASES = dict(two=(.125,),two32=(.03125,),tri=(.25,.03125),tri8=(.125,.015625),
             quad=(.5,.125,.03125),norm=(.25,.03125),
             svd=(.0625,),svd8=(.125,),svd32=(.03125,),svd3=(.25,.03125),svdwide=(.25,.0625))


def run(path,methods,batch,tol,cycles):
    left,ranks,heights,z = read(path)
    h,w = z.shape
    m = int(sum(heights))
    limit = min(int(.82*m*w/(m+w)),int(.86*h))
    energy = [block_norm(chunk) for chunk in np.array_split(z,8,axis=1)]
    for i in range(cycles):
        for method in methods[::1 if i%2==0 else -1]:
            a = z.copy(order='F')
            start,cpu = perf_counter(),process_time()
            steps = []
            if method=='original':
                out = approximate(a,tol,limit,None,batch=batch,consume=True)
            elif method=='current':
                out = interpolate(a,tol,limit,None)
                if out is None:
                    out = approximate(a,tol,limit,None,batch=batch,consume=True)
            else:
                out,steps = bands(a,tol,limit,batch,CASES[method],normalize=method=='norm',
                                  tail=method.startswith('svd'))
            ticks,seconds = process_time()-cpu,perf_counter()-start
            del a
            data = {}
            if out is not None:
                u,v,bound = out
                data.update(rank=len(v),bound=float(bound),entries=(w+m)*len(v))
                data.update(errors(left,ranks,z,u,v))
                del u,v
            report('bands',start,path=path,cycle=i,variant=method,batch=batch,
                   tolerance=tol,limit=limit,shape=z.shape,physical=m,cpu_s=ticks,wall_s=seconds,
                   energy=energy,steps=steps,success=bool(out is not None and bound<=tol),**data)
            del out


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('path')
    p.add_argument('--methods',nargs='+',choices=('current','original',*CASES),
                   default=['current','two','tri','quad'])
    p.add_argument('--batch',type=int,default=96)
    p.add_argument('--cycles',type=int,default=1)
    p.add_argument('--tol',type=float,default=1.5e-6)
    run(**vars(p.parse_args()))
