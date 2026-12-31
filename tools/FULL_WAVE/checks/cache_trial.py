"""Repeated assembly of the same spatial strip. Includes a scalar-rule comparison."""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np
from fullwave.direct import row_plan,support_points
from fullwave.solver import Options,_preflight,_model
from .baseline import fixture
from .metrics import report


def setup(ghz,rows,quality='survey'):
    t,_,_,_ = fixture('rocket',ghz)
    options = Options(quality=quality)
    scene = _model(t,np.zeros(len(t),int),('',),None,{},'.',options,None,ghz)
    p = _preflight(scene,ghz,181,options,None,None)
    raw = row_plan(p.blocks)[0]
    xyz = support_points(p.operator)[raw]
    order = raw[np.argsort(xyz[:,np.ptp(xyz,axis=0).argmax()],kind='stable')]
    offset = len(raw)*3//10
    return p.operator,order[offset:offset+rows]


def run(ghz,rows,threads,repeats):
    op,take = setup(ghz,rows)
    def slice_at(cache,tile,affine):
        op.cache = cache
        op.par[12:14] = [tile,affine]
        return op.submatrix(take,threads=threads)
    truth = slice_at(False,0,False)
    # Alternate order to reduce any drift in CPU speed.
    configs = [(False,0,False),(True,0,False),(True,0,True),
               (True,128,True),(True,384,True),(True,1024,True)]
    for repeat in range(repeats):
        for cache,tile,affine in configs[::1 if repeat%2==0 else -1]:
            start = perf_counter()
            tick = process_time()
            data = slice_at(cache,tile,affine)
            cpu = process_time()-tick
            wall = perf_counter()-start
            change = np.linalg.norm(data-truth)/np.linalg.norm(truth)
            report('cache',start,ghz=ghz,dof=op.size,rows=len(take),repeat=repeat,
                   native_threads=threads,cache=cache,tile=tile,affine=affine,
                   assembly_s=wall,process_s=cpu,relative_frobenius=float(change))
            del data


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=3.)
    p.add_argument('--rows',type=int,default=48)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--repeats',type=int,default=3)
    run(**vars(p.parse_args()))
