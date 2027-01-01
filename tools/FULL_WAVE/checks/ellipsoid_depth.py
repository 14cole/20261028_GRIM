"""Separate the effect of the normal from that of cells per mean thickness."""
from argparse import ArgumentParser
from functools import partial
from math import ceil
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import solve,volume
from fullwave.topology import signed_volume
from . import interface_probe
from .ellipsoid import STUDY,KA,target,job,compare,report,pack


DEPTHS = (1,3,4,5)


def selection(name):
    t = job(name,0,KA,3,False)['mesh']
    u,v = t[:,1]-t[:,0],t[:,2]-t[:,0]
    s = .5*np.linalg.norm(np.cross(u,v),axis=1).sum()
    h = 2.*abs(signed_volume(t))/s
    size = np.ptp(t.reshape(-1,3),axis=0).max()
    return {d:max(16,ceil(size*d/h)) for d in DEPTHS}


def cases():
    return [(k,n) for k in STUDY for n in dict.fromkeys(selection(k).values())]


def run(index):
    name,n = cases()[index]
    y,_ = target(name)
    args = job(name,n,KA,3,False)
    args['options']['volume_extrapolate'] = True
    extra = dict(general=True)
    with patch.object(volume,'_grid',partial(interface_probe.grid,volume._grid,extra,'gradient')):
        start,tick = perf_counter(),process_time()
        out = solve(**args)
        wall,cpu = perf_counter()-start,process_time()-tick
    x = out.field.reshape(-1,4)
    s = compare(x,y,False)
    s.pop('misses')
    a,b = out.comparison()
    report('ellipsoid_depth',start,index=index,n=n,kind=name,ka=KA,method='gradient',mono=False,
           wall=wall,cpu_s=cpu,detail=out.diagnostics[0],values=pack(x),score=s,
           fine=pack(a.reshape(-1,4)),coarse=pack(b.reshape(-1,4)))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,nargs='?')
    i = p.parse_args().index
    if i is None:
        print(len(cases()))
    else:
        run(i)
