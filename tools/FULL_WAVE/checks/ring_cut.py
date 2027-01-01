"""Run the public PEC ring correction on weak scattering directions and tips."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from .baseline import fixture
from .metrics import report
from .point_cases import CASES,ANGLES,SIDES,bodies
from .prism_sweeps import pack


TIPS = [k for k,(_,z,_) in CASES.items() if not z]
WEAK = ['can','spindle']


def inputs(name):
    if name in WEAK:
        ghz = 2.
        t,az,el,_ = fixture(name,ghz)
        assert np.array_equal(az,bodies.AZ) and np.array_equal(el,bodies.EL)
    else:
        ghz,z,curve = CASES[name]
        assert not z
        t = bodies.turned(curve,SIDES)[:,:,[0,2,1]]*[1.,-1.,1.]
        az,el = np.zeros_like(ANGLES),90.-ANGLES
    a,i = np.unique(az,return_inverse=True)
    e,j = np.unique(el,return_inverse=True)
    return t,ghz,a,e,i,j


def run(name):
    t,ghz,a,e,i,j = inputs(name)
    options = dict(threads=1,smooth_rings=True,ring_extrapolate=True)
    record = dict(name=name,ghz=ghz,options=options)
    start,cpu = perf_counter(),process_time()
    try:
        result = solve(t,[ghz],a,e,options=options,progress=None)
    except (ValueError,MemoryError,ArithmeticError,RuntimeError) as exc:
        return report('refused',start,reason=str(exc),**record)
    wall,cpu_s = perf_counter()-start,process_time()-cpu
    fine,coarse = result.comparison()
    for key,value in zip(('corrected','fine','standard'),(result.field,fine,coarse)):
        y = value[i,j,0,:]
        assert y.shape==(len(i),4) and np.isfinite(y).all()
        record[key] = pack(y)
    report('ring',start,**record,wall=wall,cpu_s=cpu_s,details=result.diagnostics[0])


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('name',choices=WEAK+TIPS)
    run(p.parse_args().name)
