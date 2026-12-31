"""Measure adaptive randomized range compression on real finned-body blocks."""
import argparse
from time import perf_counter
import numpy as np

from fullwave.lowrank import approximate
from .metrics import report


def main(ghz,level,first,second,tol,single,batch):
    with np.load(f'scratch/factor-{ghz:g}.npz') as data:
        p = data['points']
        pieces = np.array_split(np.argsort(p[:,np.ptp(p,axis=0).argmax()]),2**level)
        z = data['z'][np.ix_(pieces[first],pieces[second])]
    dtype = np.complex64 if single else np.complex128
    a = np.array(z,dtype=dtype,order='F')
    tic = perf_counter()
    result = approximate(a,tol,min(a.shape)//2,None,batch=batch,consume=True,trim=False)
    elapsed = perf_counter()-tic
    if result is None:
        r = 0
        rem = 0.
        err = 0.
        share = 1.
        peak = 0.
    else:
        u,v,rem = result
        r = len(v)
        diff = z-u@v
        err = float(np.linalg.norm(diff)/np.linalg.norm(z))
        peak = float(abs(diff).max()/abs(z).max())
        share = (u.size+v.size)/z.size
    report('range',tic,ghz=ghz,level=level,first=first,second=second,size=z.shape,rank=r,
           residual=rem,relative_frobenius=err,peak_relative=peak,compression_s=elapsed,
           share=share,tolerance=tol,single=single,batch=batch)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--ghz',type=float,default=3.)
    p.add_argument('--tol',type=float,default=1.e-5)
    p.add_argument('--batch',type=int,default=48)
    p.add_argument('--double',action='store_true')
    args = p.parse_args()
    for level,first,second in [(1,0,1),(2,0,1),(2,2,3),(3,0,2),(3,0,7)]:
        main(args.ghz,level,first,second,args.tol,not args.double,args.batch)
