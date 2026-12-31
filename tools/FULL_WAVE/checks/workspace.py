"""Gauge hierarchical LU high-water marks with known complex currents.

Each separate process materializes only diagonal leaves and low-rank
off-diagonal generators. Right sides come from the original matrix
before any destructive factorization. The check compares recovered
currents against those used to synthesize the excitation.
"""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np
from fullwave.hierarchy import Node,Settings,Budget,Piece
from .metrics import report


def run(leaf,depth,rank,columns,dtype,label):
    dtype = np.dtype(dtype)
    rng = np.random.default_rng(573)
    n = leaf<<depth
    cfg = Settings(dtype,1.e-5,leaf,96,Budget(6_000_000_000),None)
    def random(m,k,scale):
        x = np.empty((m,k),dtype,order='F')
        for j in range(0,k,128):
            part = x[:,j:j+128]
            part.real = scale*rng.normal(size=part.shape)
            part.imag = scale*rng.normal(size=part.shape)
        return x
    def setup(node,x):
        m = node.n
        if not node.children:
            node.diag = cfg.store(random(m,m,.12/np.sqrt(m)))
            ids = np.arange(m)
            node.diag[ids,ids] += 1.
            return node.diag@x
        l,r = node.children
        y = np.vstack([setup(l,x[:l.n]),setup(r,x[l.n:])])
        for target,src,entry in [(y[:l.n],x[l.n:],node.upper),(y[l.n:],x[:l.n],node.lower)]:
            u = cfg.store(random(len(target),rank,.38/np.sqrt(m)))
            v = cfg.store(random(rank,len(src),.38/np.sqrt(m)))
            target += u@(v@src)
            entry.append(Piece(u,v))
        return y
    root = Node(0,n,depth)
    known = random(n,columns,1.)
    b = setup(root,known)
    start = perf_counter()
    tic = process_time()
    f = root.factor(cfg)
    factored = perf_counter()
    solution = f.solve(b)
    wall = perf_counter()-factored
    cpu = process_time()-tic
    report('workspace',start,label=label,leaf=leaf,depth=depth,rank=rank,
           n=n,columns=columns,dtype=dtype.name,factor_bytes=f.bytes,
           managed_peak=cfg.budget.peak,ledger=cfg.budget.bytes,
           factor_s=factored-start,solution_s=wall,cpu_s=cpu,
           relative_currents=float(np.linalg.norm(solution-known)/np.linalg.norm(known)))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--leaf',type=int,default=896)
    p.add_argument('--depth',type=int,default=3)
    p.add_argument('--rank',type=int,default=128)
    p.add_argument('--columns',type=int,default=192)
    p.add_argument('--dtype',default='complex64')
    p.add_argument('--label',default='original')
    run(**vars(p.parse_args()))
