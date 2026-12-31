"""Time packed block LDL^T on a reciprocal matrix with multiple excitations."""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np
from scipy.linalg import get_lapack_funcs

from fullwave.lowrank import Dense
from fullwave.reciprocal import PackedLDL
from .metrics import report


class Lapack:
    def __init__(self,a):
        trf,self.trs = get_lapack_funcs(('sytrf','sytrs'),(a,))
        self.lu,self.piv,info = trf(a,lower=0,overwrite_a=True,lwork=128*len(a))
        if info:
            raise ValueError(f'LAPACK SYTRF failed with status {info}')
        self.bytes = self.piv.nbytes+self.lu.nbytes

    def solve(self,b):
        x,info = self.trs(self.lu,self.piv,b,lower=0)
        if info:
            raise ValueError(f'LAPACK SYTRS failed with status {info}')
        return x


def run(path,rhs,methods,cycles,verify):
    z = np.asfortranarray(np.load(path))
    if np.max(abs(z-z.T))!=0:
        raise ValueError('Need an exactly symmetric leaf')
    rng = np.random.default_rng(9182)
    x = np.asfortranarray(rng.normal(size=(len(z),rhs))+1j*rng.normal(size=(len(z),rhs)))
    b = np.asfortranarray((z@x).astype(z.dtype))
    def error(y,ref):
        return float(np.max(np.linalg.norm(y-ref,axis=0)/np.linalg.norm(ref,axis=0)))
    for i in range(cycles):
        for method in methods[::1 if i%2==0 else -1]:
            a = z.copy(order='F')
            tic,cpu = perf_counter(),process_time()
            refusal = None
            if method=='lu':
                factor = Dense(a,None,consume=True)
            elif method=='sytrf':
                factor = Lapack(a)
            else:
                try:
                    factor = PackedLDL(a,int(method.removeprefix('local')),verify=verify,
                                       regional=method.startswith('local'))
                except ValueError as exc:
                    refusal = str(exc)
                if refusal:
                    factor = Dense(a,None,consume=True)
            setup,ticks = perf_counter()-tic,process_time()-cpu
            start,begin = perf_counter(),process_time()
            y = factor.solve(b)
            elapsed,work = perf_counter()-start,process_time()-begin
            result = error(y,x)
            residual = error(z@y.astype(complex),b)
            report('leaf_trial',tic,method=method,cycle=i,verify=verify,path=path,dof=len(z),rhs=rhs,
                   setup_s=setup,setup_cpu=ticks,solve_s=elapsed,solve_cpu=work,fallback=refusal,
                   pivot=getattr(factor,'pivot',None),growth=getattr(factor,'growth',None),
                   factor_bytes=factor.bytes,relative_solution=result,residual=residual)
            del factor,a,y


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('path')
    p.add_argument('--cycles',type=int,default=3)
    p.add_argument('--methods',nargs='+',default=['lu','sytrf','128','256','512'])
    p.add_argument('--rhs',type=int,default=256)
    p.add_argument('--verify',action='store_true')
    run(**vars(p.parse_args()))
