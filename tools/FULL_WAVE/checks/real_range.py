"""Compress one physical strip in real or complex row coordinates.

Compare the full product, then time the entire sector including the
off-diagonal solves. These are offline trials, never a solver setting.
"""
from argparse import ArgumentParser
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import lowrank as lr
from fullwave.materials import C0
from .metrics import score,report


CASES = [(1,0,1),(2,0,1),(2,2,3),(3,0,2),(3,0,7)]
METHODS = ('complex','real','plane','moment')
ORIGINAL = lr.approximate


def snapshot(ghz):
    return Path(f'scratch/range-{ghz:g}.npz')


def prepare(ghz):
    from .factor_trial import prepare as capture
    start,cpu = perf_counter(),process_time()
    path = snapshot(ghz)
    path.parent.mkdir(exist_ok=True,parents=True)
    capture(ghz,path,workers=1)
    wall,ticks = perf_counter()-start,process_time()-cpu
    z,order,_,b,x,w = matrix(ghz)
    residual = np.linalg.norm(z[np.ix_(order,order)]@x-b,axis=0)/np.linalg.norm(b,axis=0)
    report('real_control',start,ghz=ghz,dof=len(z),columns=b.shape[1],wall_s=wall,cpu_s=ticks,
           max_residual=float(residual.max()),input_bytes=path.stat().st_size,
           reference=np.ascontiguousarray(np.sum(w*x,axis=0)).view(float).tolist())


def matrix(ghz):
    with np.load(snapshot(ghz)) as data:
        points = data['points']
        axis = np.ptp(points,axis=0).argmax()
        order = np.argsort(points[:,axis])
        t = points[order,axis]
        z = data['z']
        basis,current,probes = [data[f][order] for f in ('b','x','w')]
    return z,order,t*2.*np.pi*ghz*1.e9/C0,basis,current,probes


def phase(data,method,centers,sign):
    if method=='plane':
        return np.exp(1j*sign*centers).astype(data.dtype)
    if method=='moment':
        # Per row find the complex unit phase that puts most of the
        # squared field in the real part. Use a sparse selection of
        # columns to avoid reading a full strip here.
        y = data[:,::max(1,data.shape[1]//128)]
        m = np.einsum('ij,ij->i',y,y,dtype=complex)
        return np.exp(.5j*np.angle(m)).astype(data.dtype)
    if method=='real':
        return None
    raise ValueError('Unexpected coordinate choice')


def search(data,method,centers,sign,tol,cap,batch,*,trim=True):
    if method=='complex':
        return ORIGINAL(data,tol,cap,None,batch=batch,trim=trim)
    x = np.empty((len(data),2*data.shape[1]),np.float32,order='F')
    unit = phase(data,method,centers,sign)
    if unit is None:
        x[:,::2],x[:,1::2] = data.real,data.imag
    else:
        for first in range(0,data.shape[1],256):
            last = first+256
            block = data[:,first:last]*unit.conj()[:,None]
            x[:,2*first:2*last:2],x[:,2*first+1:2*last:2] = block.real,block.imag
    result = ORIGINAL(x,tol,cap,None,batch=batch,trim=trim,consume=True)
    if result is None:
        return None
    q,v,rem = result
    right = np.empty((len(v),data.shape[1]),np.complex64,order='F')
    right.real,right.imag = v[:,::2],v[:,1::2]
    left = q.astype(np.complex64)
    if unit is not None:
        left *= unit[:,None]
    return left,right,rem


def timed(info):
    """CPU stages within the same range finder. No timing around reference products."""
    ctx = ExitStack()
    for stage in ['project','qr','sample_columns']:
        f = getattr(lr,stage)
        def wrap(*a,fn=f,key=stage,**kw):
            cpu = process_time()
            y = fn(*a,**kw)
            info[key] += process_time()-cpu
            return y
        ctx.enter_context(patch.object(lr,stage,wrap))
    return ctx


def delta(z,out):
    if out is None:
        return dict(rank=0,ratio=1.,bound=0.,relative=0.,peak=0.)
    q,v,err = out
    m,n = z.shape
    diff = total = peak = base = 0.
    for first in range(0,n,256):
        cols = slice(first,first+256)
        a = z[:,cols].astype(complex)
        e = a-q.astype(complex)@v[:,cols].astype(complex)
        diff += np.linalg.norm(e)**2
        total += np.linalg.norm(a)**2
        peak = max(peak,abs(e).max())
        base = max(base,abs(a).max())
    return dict(rank=len(v),ratio=(q.nbytes+v.nbytes)/(8*m*n),bound=float(err),
                relative=float(np.sqrt(diff/total)),peak=float(peak/base))


def block_runs(ghz,methods,repeat,tol,batch,cases):
    z,order,t,*_ = matrix(ghz)
    rng = np.random.default_rng(20270101)
    for case in cases:
        level,i,j = CASES[case]
        ids = np.array_split(np.arange(len(t)),2**level)
        a,b = ids[i],ids[j]
        data = np.array(z[np.ix_(order[a],order[b])],dtype=np.complex64,order='C')
        cap = int(.78*len(a)*len(b)/(len(a)+len(b)))
        for trial in range(repeat):
            for method in rng.permutation(methods):
                stages = defaultdict(float)
                with timed(stages):
                    start,cpu = perf_counter(),process_time()
                    result = search(data,method,t[a],1,tol,cap,batch)
                    wall,ticks = perf_counter()-start,process_time()-cpu
                detail = delta(data,result)
                report('real_block',start,ghz=ghz,method=str(method),trial=trial,block=case,
                       shape=data.shape,batch=batch,tol=tol,limit=cap,wall_s=wall,cpu_s=ticks,
                       stages=stages,**detail)
                del result


def solve_sector(ghz,method,tol,batch,leaf,trial):
    z,order,t,b,x,w = matrix(ghz)
    z = z[np.ix_(order,order)]
    a = np.array(z,dtype=np.complex64,order='F')
    # Hold the original dense pilot fixed, including the LU leaf size,
    # full current pivoting in each leaf and the dense fallback.
    stages,history = defaultdict(float),[]
    def compare(data,goal,cap,cancel,batch=96,trim=True):
        offset = (data.ctypes.data-a.ctypes.data)//a.itemsize
        col,row = divmod(offset,len(a))
        assert np.shares_memory(a,data) and row!=col
        return search(data,method,t[row:row+len(data)],1 if row<col else -1,goal,cap,batch,trim=trim)
    with timed(stages),patch.object(lr,'approximate',compare):
        start,cpu = perf_counter(),process_time()
        factor = lr.from_dense(a,tol,leaf=leaf,batch=batch,log=history)
        setup,build = perf_counter()-start,process_time()-cpu
        y = factor.solve(b.astype(np.complex64))
        wall,ticks = perf_counter()-start,process_time()-cpu
    residual = np.linalg.norm(z@y-b,axis=0)/np.linalg.norm(b,axis=0)
    projected = np.sum(w*y,axis=0)
    report('real_factor',start,ghz=ghz,method=method,trial=trial,columns=b.shape[1],dof=len(z),
           tol=tol,batch=batch,leaf=leaf,setup=setup,factor_cpu=build,wall_s=wall,cpu_s=ticks,
           storage_bytes=factor.bytes,pivot=factor.pivot,tree=history,max_residual=float(residual.max()),
           relative_currents=float(np.linalg.norm(y-x)/np.linalg.norm(x)),stages=stages,
           projected=np.ascontiguousarray(projected).view(float).tolist(),
           **score(projected,np.sum(w*x,axis=0)))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('mode',choices=['blocks','factor','prepare'])
    p.add_argument('--ghz',type=float,default=3.)
    p.add_argument('--methods',choices=METHODS,nargs='+',default=METHODS)
    p.add_argument('--batch',type=int,default=96)
    p.add_argument('--leaf',type=int,default=1024)
    p.add_argument('--repeat',type=int,default=1)
    p.add_argument('--trial',type=int,default=0)
    p.add_argument('--tol',type=float)
    p.add_argument('--cases',nargs='+',type=int,choices=range(len(CASES)),default=list(range(len(CASES))))
    a = p.parse_args()
    if a.mode=='prepare':
        prepare(a.ghz)
    elif a.mode=='blocks':
        block_runs(a.ghz,a.methods,a.repeat,a.tol or 4.5e-6,a.batch,a.cases)
    else:
        for m in a.methods:
            solve_sector(a.ghz,m,a.tol or 1.e-5,a.batch,a.leaf,a.trial)
