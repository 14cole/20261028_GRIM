"""Cost and sector response errors using a real spatially ordered matrix."""
import argparse
from time import perf_counter
import numpy as np

from fullwave.lowrank import from_dense
from .metrics import report, score


def main(ghz,tolerance,leaf,batch,double):
    path = f'scratch/factor-{ghz:g}.npz'
    with np.load(path) as data:
        points = data['points']
        order = np.argsort(points[:,np.ptp(points,axis=0).argmax()])
        z = data['z'][np.ix_(order,order)]
        x,b,w = (data[k][order] for k in ('x','b','w'))
    stages = []
    start = perf_counter()
    dtype = np.complex128 if double else np.complex64
    a = np.array(z,dtype=dtype,order='F',copy=True)
    factor = from_dense(a,tolerance,leaf,batch,log=stages)
    elapsed = perf_counter()-start
    tick = perf_counter()
    y = factor.solve(np.asarray(b,dtype=dtype))
    apply = perf_counter()-tick
    residual = np.linalg.norm(z@y-b,axis=0)/np.linalg.norm(b,axis=0)
    report('hodlr',start,ghz=ghz,dof=len(a),columns=b.shape[1],tolerance=tolerance,leaf=leaf,
           batch=batch,double=double,factor_s=elapsed,apply_s=apply,storage_share=factor.bytes/a.nbytes,
           pivot_ratio=factor.pivot,tree=stages,max_residual=float(residual.max()),
           relative_currents=float(np.linalg.norm(y-x)/np.linalg.norm(x)),
           **score(np.sum(w*y,axis=0),np.sum(w*x,axis=0)))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--ghz',type=float,default=3.)
    p.add_argument('--tol',type=float,default=1.e-5)
    p.add_argument('--leaf',type=int,default=640)
    p.add_argument('--batch',type=int,default=64)
    p.add_argument('--double',action='store_true')
    args = p.parse_args()
    main(args.ghz,args.tol,args.leaf,args.batch,args.double)
