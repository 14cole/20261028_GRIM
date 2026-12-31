"""Do cheap static reorderings or diagonal scaling stabilize panel pivoting?"""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np

from fullwave.reciprocal import PackedLDL
from .metrics import report


METHODS = ('natural','reverse','diagonal','equilibrate','binary','strength','local','odd','random')


def ordering(a,method):
    n = len(a)
    diag = np.abs(a.diagonal())
    scale = np.ones(n,dtype=diag.dtype)
    index = np.arange(n)
    if method=='reverse':
        index = index[::-1]
    if method=='diagonal':
        index = np.argsort(-diag,kind='stable')
    if method=='strength':
        index = np.argsort(-diag/np.linalg.norm(a,axis=0),kind='stable')
    if method=='local':
        index = np.lexsort((-diag,index//1024))
    if method=='odd':
        index = np.argsort(index%2,kind='stable')
    if method=='random':
        index = np.random.default_rng(991).permutation(n)
    if method in ('equilibrate','binary'):
        scale = 1/np.sqrt(diag)
        if method=='binary':
            scale = np.exp2(np.rint(np.log2(scale)))
    return index,scale


def run(path,methods,rhs,panel):
    z = np.asfortranarray(np.load(path))
    n = len(z)
    rng = np.random.default_rng(9182)
    x = np.asfortranarray(rng.normal(size=(n,rhs))+1j*rng.normal(size=(n,rhs)))
    b = np.asfortranarray((z@x).astype(z.dtype))
    def error(y,ref):
        return float(np.max(np.linalg.norm(y-ref,axis=0)/np.linalg.norm(ref,axis=0)))
    for method in methods:
        start,tick = perf_counter(),process_time()
        perm,s = ordering(z,method)
        a = np.empty_like(z)
        for j in range(0,n,256):
            sl = slice(j,j+256)
            a[:,sl] = z[perm[:,None],perm[sl]]*(s[:,None]*s[sl])
        try:
            factor = PackedLDL(a,panel,verify=False)
        except ValueError as exc:
            report('rejected',start,path=path,method=method,panel=panel,dof=n,rhs=rhs,reason=str(exc),
                   setup_s=perf_counter()-start,setup_cpu=process_time()-tick)
            continue
        setup,work = perf_counter()-start,process_time()-tick
        tic,cpu = perf_counter(),process_time()
        y = np.empty_like(b)
        y[perm] = s[:,None]*factor.solve(s[:,None]*b[perm])
        elapsed,cost = perf_counter()-tic,process_time()-cpu
        report('ordering',start,path=path,method=method,dof=n,rhs=rhs,panel=panel,
               setup_s=setup,setup_cpu=work,solve_s=elapsed,solve_cpu=cost,
               pivot=factor.pivot,growth=factor.growth,factor_bytes=factor.bytes,
               residual=error(z@y.astype(complex),b),relative_solution=error(y,x))
        del a,y,factor


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('path')
    p.add_argument('--methods',choices=METHODS,nargs='+',default=METHODS)
    p.add_argument('--rhs',type=int,default=256)
    p.add_argument('--panel',type=int,default=256)
    run(**vars(p.parse_args()))
