"""Cross-check auxiliary rings against an independent modal Müller discretization."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from .blind import model,GHOST,co_rotate,receive,FRAME,SHIFT,transform,pack,C0
from .equations import transmission
from .metrics import report,score
from .meridian_trace import fields,Profile


# Meridian intervals per straight segment, grade exponent, interpolation
# nodes, Gauss nodes on each half of close panels, Gauss nodes on each
# azimuthal interval, highest Fourier harmonic.
TRIALS = {
    'sphere':(8,1,4,10,28,8),
    'smooth':(16,1,6,18,48,10),
    'linear':(2,1,4,10,28,8),
    'quadratic':(4,2,4,12,32,9),
    'corner':(6,3,5,15,40,10),
    'internal':(6,3,5,22,56,11),
    'graded':(8,4,6,20,48,11),
    'check':(10,4,7,22,54,12),
}


def run(case):
    start,cpu = perf_counter(),process_time()
    r,t,q = co_rotate(*receive(),FRAME)
    x = GHOST['annulus']
    profile,materials,_ = model('annulus')
    eps,mu = materials['solid']
    k = 2*np.pi*1.e9*x/C0
    intervals,grading,p,order,quad,m = TRIALS[case]
    smooth = case in ('sphere','smooth')
    line = .052 if smooth else profile[0][-1]
    y,stats = fields(t,Profile(line,intervals,grading),k,eps,mu,m,p,quad,order)
    f = transform(r,q,y,SHIFT,x)
    assert np.isfinite(f).all()
    extra = {}
    if smooth:
        a = transmission(np.array([k*.052]),eps,mu,'exact')[0][0]*.052
        truth = transform(r,q,np.full_like(y,a),SHIFT,x)
        extra.update(target=pack(truth),**score(f[:,:2],truth[:,:2]),
                     leak=float(abs(f[:,2:]).max()))
    report('meridian_trace',start,name=case,ghz=x,field=pack(f),intervals=intervals,
           grade=grading,details=stats,cpu_s=process_time()-cpu,**extra)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('case',choices=TRIALS)
    run(**vars(p.parse_args()))
