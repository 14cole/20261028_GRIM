"""Complete complementary factors on a stored physical symmetry sector."""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np
from scipy import linalg

from .butterfly import Butterfly
from .plane_tree import NearFactor,gmres,relative
from .metrics import score,report


def run(method,ghz,columns,block,groups,tolerance,depth):
    with np.load(f'scratch/factor-{ghz:g}.npz') as data:
        xyz = data['points']
        order = np.argsort(xyz[:,np.ptp(xyz,axis=0).argmax()],kind='stable')
        z = data['z'][np.ix_(order,order)]
        b,x,w = (data[k][order,:columns] for k in ('b','x','w'))
    n = len(z)
    parts = np.array_split(np.arange(n),groups)
    far = {}
    rank = []
    loss = 0.
    start = perf_counter()
    cpu = process_time()
    if method=='dense':
        factor = linalg.lu_factor(z,check_finite=False)
        mem = sum(a.nbytes for a in factor)
        stored = z.size
    else:
        near = {(i,j):z[np.ix_(g,h)] for i,g in enumerate(parts) for j,h in enumerate(parts)
                if abs(i-j)<=1}
        factor = NearFactor(parts,near)
        mem = factor.bytes
        if method=='direct':
            stored = z.size
        else:
            stored = sum(a.size for a in near.values())
            for i,g in enumerate(parts):
                for j,h in enumerate(parts):
                    if (i,j) not in near:
                        piece = Butterfly(z[np.ix_(g,h)],tolerance,depth)
                        far[i,j] = piece
                        stored += piece.entries
                        rank.append(piece.max_rank)
                        loss = max(loss,piece.error_bound)
    ready = perf_counter()

    def apply(v):
        if method=='direct':
            return z@v
        row = [v[g] for g in parts]
        out = [np.zeros_like(a) for a in row]
        for (i,j),mat in near.items():
            out[i] += mat@row[j]
        for (i,j),tree in far.items():
            out[i] += tree.apply(row[j])
        return np.concatenate(out)

    if method=='dense':
        y = linalg.lu_solve(factor,b,check_finite=False)
        steps,residuals = [],[relative(z@y-b,b)]
    else:
        steps,residuals = [],[]
        y = np.empty_like(b)
        for i in range(0,b.shape[1],block):
            sl = slice(i,i+block)
            y[:,sl],count,err = gmres(apply,factor,b[:,sl],tol=1.e-8,maxiter=32)
            steps.append(count)
            residuals.append(err)
    end = perf_counter()
    proc = process_time()-cpu
    report('complementary_trial',start,method=method,depth=depth,ghz=ghz,dof=n,groups=groups,
           columns=b.shape[1],block=block,tolerance=tolerance,steps=steps,
           converged=bool(max(residuals)<=1.e-8),relative_residual=max(residuals),
           residual_full=relative(z@y-b,b),solution_error=relative(y-x,x),
           operator_fraction=stored/z.size,factor_bytes=mem,peak_ranks=rank,discarded=loss,
           setup_s=ready-start,solve_s=end-ready,wall_s=end-start,cpu_s=proc,
           **score(np.sum(w*y,axis=0),np.sum(w*x,axis=0)))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('method',choices=('dense','direct','butterfly'))
    p.add_argument('--ghz',type=float,default=2.)
    p.add_argument('--columns',type=int,default=32)
    p.add_argument('--groups',type=int,default=4)
    p.add_argument('--block',type=int,default=8)
    p.add_argument('--tolerance',type=float,default=1.e-5)
    p.add_argument('--depth',type=int,default=2)
    run(**vars(p.parse_args()))
