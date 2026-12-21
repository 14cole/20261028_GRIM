"""Repeated application on real delivered batches with a fresh incident basis per arm.
No assembly inside the timing loop. Same frozen hierarchical inverse throughout."""
from time import perf_counter as clock
from unittest.mock import patch
import numpy as np
import hashlib
from ghost_backend.linalg import sweep
from reuse import Responses
from nested import Nested

def repeat(solve,factor,pair):
    # Run three variants against the exact RHS, with automatically compressed
    # angular batches. Include the cost of conversion and the two checked solves.
    baseline=factor.factor
    op=factor.a
    assert [x.shape[1] for x in pair]==[256,105]
    cyclic=('standard','nested','maps')
    out=[]
    # One untimed pass per path then rotate order. Retain all six repeats.
    for step in range(-1,6):
        idx=(max(step,0))%3
        for mode in cyclic[idx:]+cyclic[:idx]:
            start=clock()
            h=None
            if mode=='standard':
                ctx=patch.object(op,'matmul',op.matmul)
            elif mode=='nested':
                h=Nested(op)
                ctx=patch.object(op,'matmul',h.product)
            else:
                h=Responses(baseline)
                ctx=patch.object(baseline.root,'solve',h.invoke)
            basis=sweep.SweepBasis(256)
            hint=sweep.CompressionHint()
            ready=clock()
            with ctx:
                sols=[solve(factor,b,basis,hint=hint) for b in pair]
            stop=clock()
            assert op is factor.a and baseline is factor.factor
            assert len(sols)==2 and all(np.isfinite(x).all() for x in sols)
            hashes=[hashlib.sha256(x.tobytes()).hexdigest() for x in sols]
            if step>=0:
                d=max(float(np.linalg.norm(a-b)/np.linalg.norm(b)) for a,b in zip(sols,warm))
                out.append(dict(hashes=hashes,mode=mode,step=step,setup=ready-start,total=stop-start,
                                solve=stop-ready,diff=d,work=[] if h is None else h.calls))
            elif mode=='standard':
                warm=sols
            del sols,h,ctx,basis
    return out
