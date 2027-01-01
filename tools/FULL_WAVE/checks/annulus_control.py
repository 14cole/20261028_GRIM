"""Build the off-axis control for checks.blind without changing a target."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from .blind import model,GHOST,co_rotate,receive,FRAME,SHIFT,transform,pack,C0
from .equations import transmission
from .metrics import report,score
from .ring_sources import ball,polygon,fields


# Number of bisector samples per corner and side, smooth sources per
# segment, log spacing, last retained azimuthal order and angular nodes.
TRIALS = {
    'ball12':(12,0,0,8,56),
    'ball24':(24,0,0,10,80),
    'start':(4,3,.7,7,56),
    'middle':(7,5,.7,8,72),
    'near':(11,7,.7,9,96),
    'deep':(16,9,.7,10,112),
    'shifted':(18,11,.57,11,144),
    'edge':(20,11,.78,11,144),
    'tighter':(24,13,.67,12,176),
}


def run(case):
    start,cpu = perf_counter(),process_time()
    r,t,q = co_rotate(*receive(),FRAME)
    x = GHOST['annulus']
    profile,materials,_ = model('annulus')
    eps,mu = materials['solid']
    line = profile[0][-1]
    k = 2*np.pi*1.e9*x/C0
    layers,n,step,m,quad = TRIALS[case]
    smooth = case.startswith('ball')
    geometry = ball(.052,layers) if smooth else polygon(line,layers,n,step)
    diag,stats = fields(t,geometry,k,eps,mu,last=m,quad=quad)
    f = transform(r,q,diag,SHIFT,x)
    assert np.isfinite(f).all()
    extra = {}
    if smooth:
        a = transmission(np.array([k*.052]),eps,mu,'exact')[0][0]*.052
        y = transform(r,q,np.full_like(diag,a),SHIFT,x)
        extra.update(target=pack(y),**score(f[:,:2],y[:,:2]),leak=float(abs(f[:,2:]).max()))
    report('auxiliary_rings',start,name=case,ghz=x,field=pack(f),layers=layers,
           edge=n,spacing=step,details=stats,cpu_s=process_time()-cpu,**extra)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('case',choices=TRIALS)
    run(**vars(p.parse_args()))
