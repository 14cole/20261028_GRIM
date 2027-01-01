"""Measure physical face work and CPU cost on the same source and test coefficients."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from fullwave.axial import _layout
from .axial_cost import setup
from .mesh_trace import order
from .metrics import report
from .workers import Kernel


METHODS = ('row','source','natural','spatial','band')


def run(kind,ghz,tiles,workers,repeats,serial,tests):
    start = perf_counter()
    with order(False):
        p = setup(ghz,kind,'survey',2048,1.e-5,workers,None)
    op,h = p.operator,p.diagnostics['hierarchy']
    count = 1<<h['depth']
    raw,cuts,_,_,sources,ends = _layout(op,p.blocks,count,h['symmetric'])
    a = count//2
    tiles = tiles or count-a
    if not 0<tiles<=count-a:
        raise ValueError('Too many tiles')
    part = raw[cuts[a-1]:cuts[a]]
    cache = Kernel(op,workers)
    setup_s = perf_counter()-start
    rng = np.random.default_rng(1221)
    for test in tests:
        rows = part[:int(test)] if test.isdigit() else part[rng.choice(len(part),24,replace=False)]
        if test=='near':
            rows = part[:128]
            cols = sources[ends[a-1]:ends[a-1+tiles]]
        else:
            cols = sources[ends[a]:ends[a+tiles]]
        control = op.submatrix(rows,cols,threads=1)
        scale = max(np.linalg.norm(control),1.e-100)
        peak = max(float(abs(control).max()),1.e-100)
        # As in an axial batch, reuse one source window on multiple row requests.
        kernels = dict.fromkeys(METHODS,cache)
        kernels['source'] = Kernel(op,workers)
        for name,dev in kernels.items():
            dev.sources(cols,name=='source')
        for cycle in range(repeats):
            for name in rng.permutation(METHODS):
                dev = kernels[name]
                clock,proc = perf_counter(),process_time()
                value,detail = dev.matrix(rows,cols,name,serial=serial)
                elapsed,cpu = perf_counter()-clock,process_time()-proc
                delta = value-control
                relative = float(np.linalg.norm(delta)/scale)
                top = float(abs(delta).max()/peak)
                if not max(relative,top)<=1.e-12:
                    raise ValueError('The worker split changed the matrix')
                del value,delta
                report('worker_partition',clock,kind=kind,ghz=ghz,tiles=tiles,workers=workers,
                       repeats=repeats,serial=serial,test=test,method=str(name),cycle=cycle,
                       dof=int(op.size),strips=count,setup_s=setup_s,wall_s=elapsed,cpu_s=cpu,
                       relative=relative,change=top,**detail)


if __name__=='__main__':
    a = ArgumentParser(description=__doc__)
    a.add_argument('kind',choices=['pec','loaded'])
    a.add_argument('ghz',type=float)
    a.add_argument('--tiles',type=int,default=1)
    a.add_argument('--workers',type=int,default=4)
    a.add_argument('--repeats',type=int,default=3)
    a.add_argument('--serial',action='store_true')
    a.add_argument('--tests',nargs='+',default=['64','128','256','control','near'])
    run(**vars(a.parse_args()))
