"""Compare complete 3-D edge-element solutions to the mapped-sphere series."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time

import numpy as np

from . import edge_fem as fem
from .metrics import report
from .tensor_cases import compare,target,directions
from .tensor_reference import PROFILES,SHIFTS,R,CENTER,material,C0


def sphere(level,rescale):
    points,cells = fem.ball(level,R,CENTER)
    if rescale:
        t = points[cells]
        volume = abs(np.linalg.det(t[:,1:]-t[:,:1])).sum()/6.
        points = CENTER + (points-CENTER)*np.cbrt(4.*np.pi*R**3/(3.*volume))
    return fem.domain(points,cells)


def run(name,kind,ka,levels,mono,threads,rescale):
    k = ka/R
    ghz = k*C0/(2.e9*np.pi)
    az,el,tx = directions(mono)
    reference = target(name,ghz,mono,degree=22,tolerance=1.e-12)
    profile = PROFILES[name]
    settings = dict(name=name,mapping=kind,ka=ka,ghz=ghz,mono=mono,rescale=rescale)
    eps,mu = material(profile.eps,kind),material(profile.mu,kind)
    previous = None
    for level in levels:
        save = Path('scratch')/f'fem-{name}-{kind}-{ka:g}-{mono}-{level}-{rescale}.npz'
        tic,cpu = perf_counter(),process_time()
        dom = sphere(level,rescale)
        mesh = perf_counter()-tic
        values,details = fem.run(dom,k,eps,mu,np.repeat(az,len(el)),np.tile(el,len(az)),
                                 tx,threads=threads)
        duration,ticks = perf_counter()-tic,process_time()-cpu
        data = values.copy()
        if previous and previous[0]==level-1:
            for key,x in values.items():
                data[key+'_R'] = x+(x-previous[1][key])/3.
        previous = level,values
        tests = {}
        for key,x in data.items():
            stats = compare(x,reference,mono)
            stats.pop('misses',None)
            tests[key] = stats
        np.savez(save,reference=reference,az=az,el=el,**data)
        report('fem',tic,**settings,level=level,details=details,path=str(save),
               mesh_s=mesh,wall_s=duration,cpu_s=ticks,errors=tests)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=PROFILES)
    p.add_argument('kind',choices=SHIFTS)
    p.add_argument('--ka',type=float,default=1.32)
    p.add_argument('--mono',action='store_true')
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--levels',nargs='+',type=int,choices=range(4),default=[1,2,3])
    p.add_argument('--rescale',action='store_true')
    Path('scratch').mkdir(exist_ok=True)
    run(**vars(p.parse_args()))
