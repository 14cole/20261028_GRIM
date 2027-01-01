"""Ordinary user options for a full material ending in an acute offset."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from .air_prism import THETA
from .bevel_wave import surface
from .ghost_compare import reference
from .prism_cases import LAYER
from .prism_sweeps import pack
from .metrics import report


# Slopes define the angle at the coating ridge. The exact miter
# ratio is sqrt(1+slope**2)/slope. Keep the last three independent.
CASES = {
    'medium':(.4,1.7,.002),
    'acute':(.285,1.25,.001),
    'sixty':(.55,2.1,.003),
    'broad':(.85,1.47,.0025),
}


def geometry_at(name,sides):
    slope,_,d = CASES[name]
    t,desc = surface('point',sides,False)
    t[:,:,2] *= slope/.1
    desc['blocks']['*']['layers'][0]['thickness_m'] = d
    return t,desc


def run(name,method,quality='standard',sides=72):
    slope,g,d = CASES[name]
    r = .096
    z = r*slope
    ratio = float(np.hypot(1.,slope)/slope)
    kwargs = dict(name=name,method=method,ghz=g,slope=slope,thickness_m=d,
                  ratio=ratio,sides=sides,quality=quality)
    tic,cpu = perf_counter(),process_time()
    try:
        if method.isdigit():
            inside = [(0.,z),(r,0.),(0.,-z)]
            outer = [(rho*(1.+ratio*d/r),x*(1.+ratio*d/r)) for rho,x in inside]
            geometry = ([(4,0,1,0,inside),(3,0,1,0,outer)],dict(outer=LAYER),{})
            f = reference(name,g,THETA,int(method),geometry=geometry)
        else:
            t,desc = geometry_at(name,sides)
            opt = dict(threads=1,quality=quality)
            if method=='triangle':
                opt.update(algorithm='dense')
            if method=='circular':
                opt.update(smooth_rings=True)
            if method=='mirror':
                opt.update(mirror_rings=True)
            if method.startswith('prism'):
                opt.update(prism_intervals=int(method[5:]))
            kwargs.update(options=opt)
            sol = solve(t,[g],[0.],90.-THETA,**desc,options=opt,progress=None)
            f = sol.field[0,:,0]
            kwargs.update(details=sol.diagnostics[0])
    except (ArithmeticError,MemoryError,ValueError,RuntimeError) as e:
        return report('refused',tic,**kwargs,reason=str(e))
    assert np.isfinite(f).all()
    report('edge_layer',tic,**kwargs,fields=pack(f),wall=perf_counter()-tic,cpu_s=process_time()-cpu)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('method',choices=['32','64','96','auto','triangle','circular','mirror','prism1','prism2'])
    p.add_argument('quality',choices=['survey','standard','fine'],nargs='?',default='standard')
    p.add_argument('--sides',type=int,default=72)
    run(**vars(p.parse_args()))
