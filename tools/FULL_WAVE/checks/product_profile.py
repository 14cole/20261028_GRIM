"""Profile logical products before tiling in a symmetric factor and its solves."""
from argparse import ArgumentParser
from collections import defaultdict
from contextlib import contextmanager,ExitStack,nullcontext
from pathlib import Path
import sys
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import blocked,lowrank,hierarchy
from fullwave.direct import Stats

from .metrics import peak_mib,report,score
from .prism_sweeps import pack
from .tree_data import load,audit


@contextmanager
def instrument(phase):
    """Attribute blocked multiply calls by caller and logical operand sizes.

    No private BLAS symbols. Intercept Python matrix operations before the
    existing checked capsule call. Leave SciPy QR and NumPy products alone.
    """
    raw = defaultdict(lambda:[0,0,0.,0.])
    def meter(name,op):
        def call(a,b,*args,**kw):
            owner = sys._getframe(1).f_locals.get('self')
            kind = type(owner).__name__ if owner is not None else 'other'
            tag = name
            if name=='product' and isinstance(owner,lowrank.SymmetricJoin):
                if sys._getframe(1).f_code.co_name=='__init__':
                    tag = 'schur' if kw.get('negative') else 'symmetric'
                else:
                    tag = 'response'
            row = raw[(phase[0],tag,kind,a.shape[0],b.shape[1],a.shape[1])]
            start,cpu = perf_counter(),process_time()
            value = op(a,b,*args,**kw)
            row[2] += perf_counter()-start
            row[3] += process_time()-cpu
            row[0] += 1
            row[1] += 8*a.shape[0]*b.shape[1]*a.shape[1]
            return value
        return call
    with ExitStack() as context:
        wrap = meter('product',blocked.product)
        for module in blocked,lowrank,hierarchy:
            context.enter_context(patch.object(module,'product',wrap))
        for name in 'subtract_product','subtract_view':
            context.enter_context(patch.object(blocked,name,meter(name,getattr(blocked,name))))
        yield raw


def run(path,variant,trial):
    start = perf_counter()
    h,b,w,meta = load(path)
    assert h.cfg.symmetric and h.cfg.dtype==np.complex64
    samples = {}
    phase = ['factor']
    stats = Stats()
    if variant=='profile':
        method = instrument(phase)
    elif variant=='ordinary':
        method = nullcontext()
    else:
        from .product_tiles import alternative
        method = alternative(variant)
    # Save one independent current solution for full-vector comparisons,
    # but keep per-excitation reactions in each committed record.
    control = path.with_name(path.stem+'-product-fields.npz')
    original = h.cfg.budget.bytes
    h.cfg.budget.enter('factorization',h.cfg.budget.limit)
    with method as detail:
        begin,cpu = perf_counter(),process_time()
        fact = h.factor(stats,None)
        ft,fc = perf_counter()-begin,process_time()-cpu
        h.cfg.budget.enter('substitution',h.cfg.budget.limit)
        phase[0] = 'solve'
        then,tick = perf_counter(),process_time()
        x = h.solve(b,stats,None,fact)
        st,sc = perf_counter()-then,process_time()-tick
        if variant=='profile':
            samples['products'] = [dict(phase=p,tag=k,owner=owner,m=m,n=n,k=d,calls=c,
                                        flops=flops,wall=t,cpu_s=u)
                                   for (p,k,owner,m,n,d),(c,flops,t,u) in detail.items()]
        elif detail is not None:
            samples['change'] = detail
    peak = peak_mib()
    size,rank = fact.bytes,fact.largest_rank
    h.cfg.budget.finish_factor(fact)
    assert h.cfg.budget.bytes==0
    del fact,h
    # Audit in complex128 against every freshly loaded row in original order.
    h,rhs,test,_ = load(path)
    np.testing.assert_array_equal(b,rhs)
    np.testing.assert_array_equal(w,test)
    measured = audit(h,b,x)
    n = len(h)
    del h,rhs,test
    z = np.sum(x*w,axis=0)
    if variant=='profile':
        np.savez(control,z=z,x=x)
        baseline = z
        delta = 0.
    else:
        with np.load(control,allow_pickle=False) as f:
            baseline,ref = f['z'],f['x']
        delta = float((np.linalg.norm(x-ref,axis=0)/np.linalg.norm(ref,axis=0)).max())
    report('product_trial',start,**meta,path=str(path),variant=variant,trial=trial,n=n,columns=b.shape[1],
           setup=ft,solve=st,setup_cpu_s=fc,solve_cpu_s=sc,wall=ft+st,cpu_s=fc+sc,
           factor_peak_MiB=peak,max_rank=rank,factor_bytes=size,initial_bytes=original,
           projected=stats.residual,profile=stats.factor_detail,solution_change=delta,
           score=score(z,baseline),values=pack(z),**measured,**samples)


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('variant')
    parser.add_argument('--trial',type=int,default=0)
    parser.add_argument('--path',type=Path,default=Path('scratch/tree4.npz'))
    run(**vars(parser.parse_args()))
