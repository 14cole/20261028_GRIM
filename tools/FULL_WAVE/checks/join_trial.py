"""Measure peak RAM of a single large symmetric Woodbury join.

Diagonal child systems isolate the coupling workspace. The test never
constructs the dense square parent and forms its own exact right sides.
"""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np
from fullwave.hierarchy import Piece
from fullwave.lowrank import SymmetricJoin
from .metrics import report


class Diagonal:
    def __init__(self,d):
        self.d = d
        self.n = len(d)
        self.bytes = d.nbytes
        self.largest_rank = 0
        self.pivot = float(abs(d).min()/abs(d).max())

    def solve(self,b,cancel=None,*,overwrite=False):
        x = b if overwrite else np.array(b,dtype=self.d.dtype,order='F',copy=True)
        x /= self.d[:,None]
        return x


def run(n,rank,label):
    gen = np.random.default_rng(384)
    def rand(n,m):
        a = np.empty((m,n),np.complex64)
        gen.standard_normal(a.shape+(2,),dtype=np.float32,out=a.view(np.float32).reshape(m,n,2))
        a *= (1./np.sqrt(n*2))
        return a.T
    cut = n//2
    d = 1.+.3j*gen.normal(size=n).astype(np.float32)
    corner = Piece(rand(cut,rank),rand(n-cut,rank).T)
    ref = rand(n,8).astype(complex)
    source = d[:,None]*ref
    # Use single-precision products then compare to the known solution.
    # Avoid keeping double-sized copies of U,V.
    u = ref.astype(np.complex64)
    source[:cut] += corner.q@(corner.v@u[cut:])
    source[cut:] += corner.v.T@(corner.q.T@u[:cut])
    left,right = Diagonal(d[:cut]),Diagonal(d[cut:])
    size = corner.bytes
    start = perf_counter()
    cpu = process_time()
    # The original run used the parent at 5e9a76c. Keep both bases
    # alive here to reproduce its storage behavior on current code.
    saved = corner.q if label=='before' else None
    obj = SymmetricJoin(left,right,corner,None)
    del saved,corner
    setup = perf_counter()-start
    solution = obj.solve(source)
    report('symmetric_join',start,label=label,n=n,rank=rank,columns=ref.shape[1],
           setup_s=setup,cpu_s=process_time()-cpu,factor_bytes=obj.bytes,corner_bytes=size,
           relative=float(np.max(np.linalg.norm(solution-ref,axis=0)/np.linalg.norm(ref,axis=0))))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('label',choices=['before','after'])
    p.add_argument('--n',type=int,default=16385)
    p.add_argument('--rank',type=int,default=512)
    run(**vars(p.parse_args()))
