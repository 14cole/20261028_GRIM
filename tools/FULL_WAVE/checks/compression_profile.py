"""Profile every adaptive rank increment and bound removal of excess columns."""
import argparse
from time import perf_counter,process_time
import numpy as np
from scipy.linalg import blas,qr
from fullwave.lowrank import block_norm,sample_columns
from .metrics import report


def excess(b,residual,goal):
    margin = max(0.,goal-residual)
    norm = np.sqrt(np.cumsum(np.sum(b.real*b.real+b.imag*b.imag,axis=1,dtype=float)[::-1]))
    return int(np.count_nonzero(norm<.98*margin))


def profile(z,tol,batch):
    dtype = np.complex64
    start = perf_counter()
    timing = {}
    def mark(phase,tic):
        now = perf_counter()
        timing[phase] = timing.get(phase,0.)+now-tic
        return now
    stamp = process_time()
    a = np.array(z,copy=True,order='F',dtype=dtype)
    h,w = a.shape
    rng = np.random.default_rng(163)
    gemm = blas.get_blas_funcs('gemm',(a,))
    tic = mark('copy',start)
    original = block_norm(a)
    tic = mark('norm',tic)
    parts = []
    log = []
    while len(log)*batch<min(h,w)//2:
        omega = sample_columns(w,batch,rng,dtype)
        y = (omega@a.T).T
        tic = mark('sample',tic)
        q = qr(y,mode='economic',overwrite_a=True,check_finite=False)[0]
        tic = mark('qr',tic)
        b = gemm(1.,q,a,trans_a=2)
        tic = mark('project',tic)
        a = gemm(-1.,q,b,1.,a,overwrite_c=True)
        tic = mark('subtract',tic)
        residual = block_norm(a)
        tic = mark('norm',tic)
        log.append(float(residual/original))
        parts.append((q,b))
        if log[-1]<=tol:
            break
    elapsed = perf_counter()-start
    cpu = process_time()-stamp
    rank = len(log)*batch
    cut = excess(b,residual,tol*original)
    full = z.astype(dtype)
    for u,v in parts:
        full -= u@v
    before = float(np.linalg.norm(full)/np.linalg.norm(z))
    if cut:
        full += q[:,-cut:]@b[-cut:]
    after = float(np.linalg.norm(full)/np.linalg.norm(z))
    report('compression_profile',start,wall_s=elapsed,process_s=cpu,times=timing,shape=z.shape,
           batch=batch,log=log,rank=rank,removable=cut,tolerance=tol,error=before,reduced_error=after)


def cases(ghz=3.):
    with np.load(f'scratch/factor-{ghz:g}.npz') as data:
        xyz = data['points']
        order = np.argsort(xyz[:,np.ptp(xyz,axis=0).argmax()])
        z = data['z']
    for i,j,n in [(0,1,2),(0,1,4),(2,3,4),(0,2,8),(0,7,8)]:
        a = np.array_split(order,n)
        yield z[np.ix_(a[i],a[j])]


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--batch',type=int,default=96)
    p.add_argument('--tolerance',type=float,default=4.5e-6)
    args = p.parse_args()
    for case in cases():
        profile(case,args.tolerance,args.batch)
