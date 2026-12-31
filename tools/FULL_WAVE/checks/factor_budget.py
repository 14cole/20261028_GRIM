"""Solve a full-rank identity plus an oscillatory low-rank perturbation.

Stream all quadrants from the known factors, not a square in-memory
reference. Use a different set of exact solutions to form the RHS.
The cap here is on live factor arrays and their temporary work. It
excludes the test harness, Python and assembly. Report process peak too.
"""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np

from fullwave.axial import _slots
from fullwave.direct import Stats
from fullwave.disk import Files,Spool
from fullwave.hierarchy import Budget,Hierarchy,Settings,reduce_piece
from .metrics import report


def generate(n,rank,columns,symmetric):
    rng = np.random.default_rng(10539)
    def phase(shape):
        a = rng.normal(size=shape)+1j*rng.normal(size=shape)
        return np.asfortranarray(a/np.sqrt(2*n))
    u = phase((n,rank))
    v = u if symmetric else phase((n,rank))
    diag = 1.+.2j*rng.normal(size=n)
    trial = phase((n,columns))
    b = diag[:,None]*trial+u@(v.T@trial)
    return u,v,diag,b,trial


def build(u,v,diag,cfg):
    n = len(diag)
    count = 1<<max(0,int(np.ceil(np.log2(n/cfg.leaf))))
    cuts = np.arange(count+1)*n//count
    order = np.arange(n)
    h = Hierarchy(order,cfg,cuts=cuts)
    for i,(lo,hi) in enumerate(zip(cuts,cuts[1:])):
        z = u[lo:hi]@v.T
        k = np.arange(hi-lo)
        z[k,lo+k] += diag[lo:hi]
        h.sketch += h.test[:,lo:hi]@z
        for (a,b),slot in _slots(h.root,i,count).items():
            if b<=i and cfg.symmetric:
                continue
            data = np.ascontiguousarray(z[:,cuts[a]:cuts[b]],dtype=cfg.dtype)
            if isinstance(slot,list):
                slot.append(reduce_piece(data,cfg))
            else:
                slot.diag = cfg.store(np.asfortranarray(data))
    return h


def run(n,rank,columns,leaf,symmetric,mib,double):
    spec = dict(n=n,rank=rank,columns=columns,leaf=leaf,symmetric=symmetric,
                budget_MiB=mib,double=double)
    u,v,diag,b,x = generate(n,rank,columns,symmetric)
    Path('scratch').mkdir(exist_ok=True)
    files = Files('scratch')
    pool = Spool(files,16*n*n)
    budget = Budget(2**30)
    cfg = Settings(np.complex128 if double else np.complex64,1.e-8 if double else 1.e-5,
                   leaf,48,budget,None,pool,symmetric)
    stats = Stats()
    try:
        start = perf_counter()
        h = build(u,v,diag,cfg)
        packed = pool.end
        spec.update(packed=packed,assembly_s=perf_counter()-start)
        budget.enter('factorization',int(mib*2**20))
        try:
            y = h.solve(b,stats,None)
        except ValueError as exc:
            report('refused',start,**spec,reason=str(exc),scratch=pool.report())
            return
        true = diag[:,None]*y+u@(v.T@y)
        rel = lambda error,ref:float(np.max(np.linalg.norm(error,axis=0)/np.linalg.norm(ref,axis=0)))
        report('factors',start,**spec,times=stats.seconds,live=budget.bytes,scratch=pool.report(),
               high=budget.high_water,factor_bytes=stats.hierarchy_bytes,
               factor_disk=getattr(budget,'factor_disk',None),
               solution_error=rel(y-x,x),residual=rel(true-b,b),projection=stats.residual)
    finally:
        files.close()


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--n',type=int,default=4096)
    p.add_argument('--rank',type=int,default=48)
    p.add_argument('--leaf',type=int,default=512)
    p.add_argument('--columns',type=int,default=48)
    p.add_argument('--mib',type=float,default=100.)
    p.add_argument('--symmetric',action='store_true')
    p.add_argument('--double',action='store_true')
    run(**vars(p.parse_args()))
