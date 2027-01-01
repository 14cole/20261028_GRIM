"""Public bistatic selection with a fixed sphere, static ellipsoids and unseen prisms."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from . import weak_boxes,weak_ellipsoid,dual_series,dual_orbits
from .box_dynamic import terms,response,error_bound
from .weak_boxes import law,C0,report,pack


BODIES = {
    'wafer': ((.165,.104,.039),(29.,-51.,40.),'eps'),
    'pin': ((.174,.051,.056),(-20.,31.,73.),'mu'),
    'block': ((.151,.128,.102),(-38.,17.,-61.),'eps'),
}
SERIES = {'sphere':.02,'static':2.e-8}
SIZES = dict(wafer=.31,pin=.45,block=.47)
SCALE = 1.e-6
TRIALS = [*SERIES,*weak_ellipsoid.PROBES,*SIZES]
MODES = ('standard','fine','survey','surface')


def job(name,mode):
    if name in SERIES:
        args = dual_series.setup('weak',SERIES[name],0)
    elif name in weak_ellipsoid.PROBES:
        args = weak_ellipsoid.setup(name,'surface',180)[1]
    else:
        args = weak_boxes.problem(name,SCALE,bodies=BODIES)
        k = SIZES[name]/np.linalg.norm(BODIES[name][0])
        args['frequencies'] = [k*C0/(2.e9*np.pi)]
    settings = dict(threads=1,power_check='passive')
    if mode=='surface':
        settings.update(air_reference=True)
    elif mode!='standard':
        settings.update(quality=mode)
    args['options'] = settings
    return args


def control(name,n=26):
    if name in SERIES:
        return dual_orbits.reference('weak',SERIES[name]),None
    if name in weak_ellipsoid.PROBES:
        return weak_ellipsoid.setup(name,'surface',180)[0],None
    a,b,p = terms(name,SIZES[name],n,BODIES)
    return response(a,b,p,SCALE),error_bound(law(SCALE)-1.,SIZES[name],p)


def run(index,mode):
    name = TRIALS[index]
    args = job(name,mode)
    e,m = (args['materials']['body'].get(k,1.) for k in ('eps','mu'))
    start,tick = perf_counter(),process_time()
    out = solve(**args)
    wall,cpu = perf_counter()-start,process_time()-tick
    x = out.field.reshape(-1,4)
    report('weak_dispatch',start,index=index,kind=name,mode=mode,eps=pack(np.array([e],complex)),
           mu=pack(np.array([m],complex)),wall=wall,cpu_s=cpu,
           detail=out.diagnostics[0],values=pack(x))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=range(len(TRIALS)))
    p.add_argument('mode',choices=MODES)
    run(**vars(p.parse_args()))
