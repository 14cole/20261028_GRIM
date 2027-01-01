"""Paired product timings on one stored free-space dyad with complete output checks."""
from argparse import ArgumentParser
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from .fft_control import Convolution
from .fft_ops import MODES,TILES,variant
from .metrics import report


GRIDS = {'short':(10,12,13),'ordinary':(20,20,20),'odd':(21,23,19),
         'long':(37,17,14),'sheet':(25,31,6),'large':(30,32,32)}


def run(name,kind,cycles,threads,methods):
    shape = GRIDS[name]
    rng = np.random.default_rng(108)
    xyz = np.argwhere(rng.uniform(size=shape)<.66)
    kd = 3./max(shape)
    magnetic = kind=='both'
    a = Convolution(shape,kd,xyz,magnetic)
    size = (len(xyz),a.components)
    args = dict(name=name,kind=kind,shape=shape,padded=a.shape,count=len(xyz),
                nthreads=threads,methods=methods,kd=kd)
    # Every implementation sees the same initialized spectrum.
    def copy(self,*_):
        self.__dict__.update(vars(a))
    impl = {'original':a}
    timing = {}
    with patch.object(Convolution,'__init__',copy):
        for mode in methods:
            if mode!='original':
                cls = variant(mode,threads,timing.setdefault(mode,{}))
                impl[mode] = cls(shape,kd,xyz,magnetic)
    errors = {s:0. for s in methods}
    measurements = {s:[] for s in methods}
    start = perf_counter()
    for i in range(-1,cycles):
        v = rng.normal(size=size)+1j*rng.normal(size=size)
        y = a.apply(v)
        den = np.linalg.norm(y)
        order = rng.permutation(methods) if i%2==0 or i<0 else order[::-1]
        for mode in order:
            op = impl[mode]
            t,c = perf_counter(),process_time()
            z = op.apply(v)
            wall,proc = perf_counter()-t,process_time()-c
            if i>=0:
                measurements[mode].append((wall,proc))
            rel = float(np.linalg.norm(z-y)/den)
            if not rel<=3.e-13 or z.shape!=size or not np.isfinite(z).all():
                raise ValueError(f'{mode} produced relative error {rel}')
            errors[mode] = max(rel,errors[mode])
    report('FFT products',start,**args,cycles=cycles,errors=errors,times=measurements,stages=timing)


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('name',choices=GRIDS)
    p.add_argument('kind',choices=['electric','both'])
    p.add_argument('--cycles',type=int,default=10)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--methods',nargs='+',choices=['original',*MODES,*TILES],default=['original',*MODES])
    run(**vars(p.parse_args()))
