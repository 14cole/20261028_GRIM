"""Reserved validation of rectangular PEC slot grading away from its training case."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from .groove import THETA,SIDES,bodies,reference
from .metrics import report


# All profiles are in mm. No change after inspecting the validation fields.
CASES = {
    'radial': ([(0,33),(91,33),(91,1.5),(38,1.5),(38,-1.5),
                (91,-1.5),(91,-33),(0,-33)], [.86,1.36,1.59]),
    'two': ([(0,41),(19.25,41),(19.25,-6),(20.75,-6),(20.75,41),
             (51,41),(51,-17),(53,-17),(53,41),(78,41),(78,-41),(0,-41)],
            [1.21,1.50]),
    'stepped': ([(0,49),(44.2,49),(44.2,-23),(45.8,-23),(45.8,38),(70,38),
                 (70,-43),(0,-43)], [.94,1.16])
}


def run(which,method,ghz):
    p = np.asarray(CASES[which][0],float)*.001
    data = dict(name=which,method=method,ghz=ghz)
    tic,cpu = perf_counter(),process_time()
    try:
        if method.isdigit():
            field = reference(which,ghz,THETA,int(method),geometry=([(2,0,0,0,p)],{},{}))
        else:
            t = bodies.turned(p,SIDES)[:,:,[0,2,1]]*[1.,-1.,1.]
            options = dict(threads=1,gap_refine=method!='plain',smooth_rings=method in ('fine','circular'),
                           quality='fine' if method=='fine' else 'standard')
            result = solve(t,[ghz],[0.],90.-THETA,options=options,progress=None)
            field = result.field[0,:,0,:]
            data.update(options=options,details=result.diagnostics[0])
    except (ArithmeticError,ValueError,RuntimeError,MemoryError) as e:
        return report('refused',tic,**data,reason=str(e))
    assert np.isfinite(field).all()
    report('validation',tic,**data,wall=perf_counter()-tic,cpu_s=process_time()-cpu,
           fields=np.ascontiguousarray(field).view(float).tolist())


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('methods',nargs='+')
    p.add_argument('--names',nargs='+',default=list(CASES),choices=list(CASES))
    args = p.parse_args()
    for method in args.methods:
        for name in args.names:
            for ghz in CASES[name][1]:
                run(name,method,ghz)
