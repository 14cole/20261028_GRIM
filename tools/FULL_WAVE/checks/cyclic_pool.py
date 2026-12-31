"""Recheck rotational sweeps with modal GEMM in either BLAS worker pool."""
from __future__ import annotations
from argparse import ArgumentParser
from contextlib import contextmanager,ExitStack
from pathlib import Path
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import solve,cyclic,blocked,interior
from .rim_compete import TARGETS,cache,profile,SIDES,THETA,bodies,model
from .metrics import report,score


@contextmanager
def products(mode):
    """Only switch the modal residual and interior probe projection."""
    with ExitStack() as group:
        if mode in ('shared','mixed'):
            def dispatch(a,b,cancel=None):
                if mode=='mixed':
                    return np.asarray(a)@np.asarray(b)
                return blocked.product(np.asarray(a),np.asarray(b),cancel)
            if hasattr(cyclic,'modal_product'):
                group.enter_context(patch.object(cyclic,'modal_product',dispatch))
            else:
                # Test a proposed change before modifying the production driver.
                matrix = cyclic.matrix_modes
                class Operand(np.ndarray):
                    def __matmul__(self,x):
                        return dispatch(self,x)
                def fft(*args,**kw):
                    return matrix(*args,**kw).view(Operand)
                group.enter_context(patch.object(cyclic,'matrix_modes',fft))
            def projection(instance,i,x):
                instance.field += dispatch(instance.modal[i],x)
            group.enter_context(patch.object(interior.Interior,'add_mode',projection))
        yield


def run(key,method,label,minimum,threads,*,mirror=False):
    name,kind,g,_ = TARGETS[key]
    props = {} if kind=='pec' else model(kind)
    t = bodies.turned(profile(name),SIDES)[:,:,[0,2,1]]*[1.,-1.,1.]
    opts = dict(threads=threads,algorithm='cyclic',minimum=minimum,mirror_rings=mirror)
    block = dict(key=key,method=method,tag=label,ghz=g,minimum=minimum,**props)
    with np.load(cache(key,'reference'),allow_pickle=False) as f:
        truth = f['field']
        np.testing.assert_array_equal(THETA,f['theta'])
    with np.load(cache(key,'standard'),allow_pickle=False) as f:
        original = f['field']
        np.testing.assert_array_equal(THETA,f['theta'])
    with products(method):
        start,cpu = perf_counter(),process_time()
        try:
            out = solve(t,[g],[0.],90.-THETA,options=opts,**props)
        except ValueError as reason:
            return report('refused',start,**block,reason=str(reason))
        wall,ticks = perf_counter()-start,process_time()-cpu
    field = out.field[0,:,0]
    path = Path('scratch')/f'pool-{key}-{label}.npy'
    np.save(path,field)
    report('rotation',start,**block,details=out.diagnostics[0],wall_s=wall,cpu_s=ticks,
           control=score(field[:,:2],original[:,:2]),cross_m=float(abs(field[:,2:]).max()),
           save=str(path),**score(field[:,:2],truth))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('key',choices=TARGETS)
    p.add_argument('method',choices=['mixed','shared','public'])
    p.add_argument('label')
    p.add_argument('--minimum',default=None,type=int)
    p.add_argument('--threads',type=int,default=4)
    run(**vars(p.parse_args()))
