"""Cases for the facet correction test. Geometry is completely analytic."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time

import numpy as np

from .metrics import report
from .star_series import Surface,solve
from .volume_series_report import error


AXES = Surface(axes=(1.084,.936,.98))
TWIST = Surface(axes=(1.055,.948,1.02),terms=((.16,(1,1,1)),(-.043,(2,1,0))))
SKEW = Surface(axes=(.98,1.043,1.011),rotation=(1.,.18,-.03),center=(-.021,.083,.11),
               terms=((-.047,(3,0,0)),(.091,(1,1,1)),(.054,(0,1,2))))
RESIN = (3.5-.02j,1.14-.09j)
CASES = {
    'axes':(AXES,0.,1.27),
    'twist':(TWIST,0.,2.86),
    'resin':(TWIST,RESIN,1.33),
    'magnet':(SKEW,(1.66-.085j,2.17-.12j),2.04),
    'film':(AXES,121.+32j,1.52),
    'inductive':(SKEW,12.+208j,1.97),
    'capacitive':(TWIST,14.-112j,1.24),
    'contrast':(SKEW,(6.4-.054j,1.068-.003j),2.36),
}
AZ = np.arange(-8.,352.,20.)
EL = np.array([-58.,-19.,6.,28.,66.])


def sample(name,degree):
    shape,load,ghz = CASES[name]
    az,el = np.repeat(AZ,len(EL)),np.tile(EL,len(AZ))
    return solve(shape,load,ghz,az,el,degree)


def control(name,degree):
    start,work = perf_counter(),process_time()
    f,diagnostics = sample(name,degree-4)
    first = perf_counter()-start
    g,last = sample(name,degree)
    q = error(f[:,None,:],g[:,None,:])
    path = Path('scratch')/f'star-{name}-{degree}.npz'
    path.parent.mkdir(exist_ok=True)
    np.savez(path,coarse=f,field=g,az=AZ,el=EL)
    report('control',start,label=name,ghz=CASES[name][2],degree=degree,first_s=first,
           cpu_s=process_time()-work,coarse=diagnostics,fine=last,
           error={k:q[k] for k in ('band','dark','peak','off','missed')})


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('--degree',type=int,default=16)
    control(**vars(p.parse_args()))
