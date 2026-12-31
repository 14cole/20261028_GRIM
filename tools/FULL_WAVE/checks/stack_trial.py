"""Compare range algorithms on the same stacks of compressed physical strips."""
from argparse import ArgumentParser
from collections import defaultdict
from time import perf_counter,process_time

import numpy as np
from scipy.linalg import blas,qr
from fullwave.lowrank import approximate,block_norm,sample_columns,trim_projection
from .metrics import report


def measured(a,limit,tol,batch,variant,seed=163):
    """Instrument range passes. Always score with the full input afterward."""
    times = defaultdict(float)
    timer = process_time()
    def tick(key):
        nonlocal timer
        now = process_time()
        times[key] += now-timer
        timer = now
    m,n = a.shape
    rng = np.random.default_rng(seed)
    gemm = blas.get_blas_funcs('gemm',(a,))
    initial = block_norm(a)
    tick('norm')
    rank = 0
    us,vs = [],[]
    history = []
    size = n
    pilot = None
    if variant=='cache':
        size = max(256,32*((10<<20)//(32*m*a.dtype.itemsize)))
    if variant in ('pilot','small'):
        width = min(768,max(160,int(m*(.6 if variant=='pilot' else .3))))
        omega = sample_columns(n,width,rng,a.dtype)
        y = (omega@a.T).T
        # A thin QR provides an ordered basis. Estimate how far to
        # extend it using the lower part of R. The pilot never decides
        # final acceptance, and the last few columns are uninformative.
        tick('sample')
        q,r = qr(y,mode='economic',check_finite=False,overwrite_a=True)
        v = np.einsum('ij,ij->i',r.real,r.real,dtype=np.float64)
        v += np.einsum('ij,ij->i',r.imag,r.imag,dtype=np.float64)
        tail = np.sqrt(np.cumsum(v[::-1])[::-1]/np.sum(v))
        score = tail*np.sqrt(width/(width-np.arange(len(tail))))
        take = np.flatnonzero(score<tol*.8)
        count = int(take[0]) if len(take) else int(.86*min(width,len(tail)))
        pilot = q[:,:min(limit,max(16,count))]
        tick('pilot')
    while rank<limit:
        if pilot is not None:
            q,pilot = pilot,None
            k = q.shape[1]
        else:
            k = min(limit-rank,batch)
            omega = sample_columns(n,k,rng,a.dtype)
            y = (omega@a.T).T
            tick('sample')
            q = qr(y,mode='economic',overwrite_a=True,check_finite=False)[0]
            tick('qr')
        if size>=n:
            b = gemm(1.,q,a,trans_a=2)
            tick('project')
            a = gemm(-1.,q,b,1.,a,overwrite_c=True)
            tick('update')
            err = block_norm(a)/initial
            tick('norm')
        else:
            b = np.empty((k,n),dtype=a.dtype,order='F')
            error2 = 0.
            for j in range(0,n,size):
                sl = slice(j,j+size)
                b[:,sl] = gemm(1.,q,a[:,sl],trans_a=2)
                tick('project')
                updated = gemm(-1.,q,b[:,sl],1.,a[:,sl],overwrite_c=True)
                if not np.shares_memory(a,updated):
                    a[:,sl] = updated
                tick('update')
                error2 += block_norm(updated)**2
                tick('norm')
            err = np.sqrt(error2)/initial
        us.append(q)
        vs.append(b)
        rank += k
        history.append((rank,float(err)))
        if err<=tol:
            keep,bound = trim_projection(b,initial,err,tol)
            us[-1],vs[-1] = q[:,:keep],b[:keep]
            result = np.concatenate(us,axis=1),np.concatenate(vs,axis=0),bound
            tick('join')
            return result,times,history
    return None,times,history


def read(file):
    with np.load(file) as data:
        ranks = data['ranks']
        heights = data['heights']
        q = [data.get(f'q{i}') for i in range(len(ranks))]
        rows = [data[f'v{i}'] for i in range(len(ranks))]
        z = np.empty((sum(ranks),rows[0].shape[1]),np.complex64,order='F')
        np.concatenate(rows,axis=0,out=z)
    return q,ranks,heights,z


def errors(left,ranks,original,u,v):
    # Score in double precision, in small tiles to avoid a second large
    # product. Include amplification by the original, nonideal left bases.
    raw,raw_norm,full,full_norm = 0.,0.,0.,0.
    i = 0
    for q,k in zip(left,ranks):
        if q is not None:
            q = q.astype(complex)
        rows = slice(i,i+k)
        l = u[rows].astype(complex)
        for j in range(0,len(original.T),512):
            cols = slice(j,j+512)
            z = original[rows,cols].astype(complex)
            diff = z-l@v[:,cols].astype(complex)
            raw += np.linalg.norm(diff)**2
            raw_norm += np.linalg.norm(z)**2
            if q is not None:
                diff,z = q@diff,q@z
            full += np.linalg.norm(diff)**2
            full_norm += np.linalg.norm(z)**2
        i += k
    return dict(relative=float(np.sqrt(raw/raw_norm)),lifted=float(np.sqrt(full/full_norm)))


def run(path,variant,batch,tol,cycles):
    left,ranks,heights,z = read(path)
    h,w = z.shape
    m = int(sum(heights))
    limit = min(int(.82*m*w/(m+w)),int(.86*h))
    for i in range(cycles):
        a = z.copy(order='F')
        start,cpu = perf_counter(),process_time()
        times,history = {},[]
        if variant in ('current','adaptive'):
            out = approximate(a,tol,limit,None,batch=batch,consume=True,adaptive=variant=='adaptive')
        elif variant=='checked':
            from fullwave.interpolation import interpolate
            out = interpolate(a,tol,limit,None)
        elif variant=='wider':
            from unittest.mock import patch
            from fullwave.interpolation import interpolate
            with patch('fullwave.interpolation.dimensions',
                       return_value=(batch,min(limit,3*batch//4,h))):
                out = interpolate(a,tol,limit,None)
        elif variant in ('id','id32','direct_id','striped','fast','direct','protected'):
            from .row_id import interpolated
            out,times,history = interpolated(a,limit,tol,variant)
        else:
            out,times,history = measured(a,limit,tol,batch,variant)
        total,elapsed = process_time()-cpu,perf_counter()-start
        del a
        data = {}
        if out is not None:
            u,v,bound = out
            data.update(rank=len(v),bound=float(bound),entries=(w+m)*len(v))
            if not i:
                check = errors(left,ranks,z,u,v)
            data.update(check)
            del u,v
        report('stack_trial',start,path=path,cycle=i,variant=variant,batch=batch,
               tolerance=tol,limit=limit,shape=z.shape,physical=m,cpu_s=total,wall_s=elapsed,
               times=times,history=history,success=bool(out is not None and bound<=tol),**data)
        del out


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('path')
    p.add_argument('variant',choices=('current','adaptive','profile','cache','pilot','small','id','id32',
                                      'direct_id','striped','fast','direct','protected','checked','wider'))
    p.add_argument('--batch',type=int,default=96)
    p.add_argument('--tol',type=float,default=1.5e-6)
    p.add_argument('--cycles',type=int,default=1)
    run(**vars(p.parse_args()))
