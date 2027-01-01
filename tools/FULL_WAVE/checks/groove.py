"""Blind axial groove in a PEC cylinder. Cross-check deep, narrow air gaps."""
from argparse import ArgumentParser
from itertools import product
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from orchestration.checks.full_wave import bodies
from .ghost_compare import reference
from .metrics import report


WIDTHS = [0.,8.,2.,.5,.125,.027,.0027]
FREQUENCIES = [.83,1.2]
THETA = np.linspace(0.,180.,61)
SIDES = 64
MODES = {
    'standard':{},'smooth':dict(smooth_rings=True),'fine':dict(quality='fine',smooth_rings=True),
    'ordered':dict(quality='fine',smooth_rings=True,near_tolerance=.0001),
    'triangle':dict(algorithm='dense',minimum=1600),
    'triangle-fine':dict(algorithm='dense',quality='fine',minimum=3000),
    'edge':dict(algorithm='dense',minimum=1600,fin_refine=True),
    'magnetic':dict(share=.05,smooth_rings=True),
    'electric':dict(share=0.,smooth_rings=True),
    'partial':dict(share=.002,smooth_rings=True)
}


def profile(width):
    """Millimeter coordinates, traversal from upper to lower pole."""
    if not 0.<=width<50.:
        raise ValueError('Choose a groove width from 0 up to 50 mm')
    lip = 35.-width*.5
    notch = [(lip,43.),(lip,-17.),(lip+width,-17.),(lip+width,43.)] if width else []
    return np.array([(0.,43.),*notch,(64.,43.),(64.,-43.),(0.,-43.)])*.001


def run(mode,width,ghz,plan):
    pts = profile(width)
    args = dict(method=mode,mm=width,ghz=ghz)
    tic,start = perf_counter(),process_time()
    try:
        if mode.isdigit():
            if plan:
                raise ValueError("Reference calls do not have a planning pass")
            v = reference('groove',ghz,THETA,int(mode),geometry=([(2,0,0,0,pts)],{},{}))
        else:
            t = bodies.turned(pts,SIDES)[:,:,[0,2,1]]*[1.,-1.,1.]
            options = dict(threads=1,**MODES[mode])
            args.update(options=options,sides=SIDES)
            value = solve(t,[ghz],[0.],90.-THETA,options=options,plan=plan,progress=None)
            if plan:
                return report('plan',tic,details=value[0],**args)
            v = value.field[0,:,0,:]
            args.update(details=value.diagnostics[0])
    except (ValueError,ArithmeticError,RuntimeError,MemoryError) as exc:
        return report('refused',tic,reason=str(exc),**args)
    assert v.shape in ((len(THETA),2),(len(THETA),4)) and np.isfinite(v).all()
    report('groove',tic,wall=perf_counter()-tic,cpu_s=process_time()-start,
           fields=np.ascontiguousarray(v).view(float).tolist(),**args)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('modes',nargs='+')
    p.add_argument('--ghz',nargs='+',type=float,default=FREQUENCIES)
    p.add_argument('--width',nargs='+',type=float,default=WIDTHS)
    p.add_argument('--plan',action='store_true')
    args = p.parse_args()
    for case in product(args.modes,args.width,args.ghz):
        run(*case,args.plan)
