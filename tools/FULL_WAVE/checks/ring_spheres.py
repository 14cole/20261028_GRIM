"""Independent spherical series checks on the surface-of-revolution comparator."""
from argparse import ArgumentParser
from time import perf_counter

import numpy as np
from orchestration.checks.full_wave import bodies
from .ring_trace import C,ETA,backscatter
from .sweeps import surface
from .metrics import score,report


def trial(count,name,ghz):
    z = dict(pec=0.,loaded=70.+35j,inductive=1.+310j)[name]
    r = .1
    p = np.linspace(0.,np.pi,count+1)
    profile = r*np.stack([np.sin(p),np.cos(p)],axis=-1)
    profile[[0,-1],0] = 0.
    obj = [(2,int(bool(z)),0,0,profile)],{},{1:z}
    theta = np.arange(0.,180.01,5.)
    x = 2.e9*np.pi*ghz*r/C
    exact = r*surface(np.array([x]),z/ETA)[0] if z else bodies.ball_field(r,ghz)
    tic = perf_counter()
    result,diag = backscatter(obj,ghz,theta,per_wave=12,grading=0,modes=12,order=6,near=11,angular=27)
    report('ring_series',tic,segments=count,ghz=ghz,name=name,**diag,**score(result,exact))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('count',type=int)
    p.add_argument('name',choices=('pec','loaded','inductive'))
    p.add_argument('--ghz',type=float,default=1.2)
    trial(**vars(p.parse_args()))
