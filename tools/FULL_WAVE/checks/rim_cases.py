"""General 3-D mesh tests of a fixed crease sizing rule against a meridian method.

The last three shapes are held back until the choice of rule. Save the
complex fields as well as reporting changes for every co-polarized sample.
"""
from __future__ import annotations
import argparse
from pathlib import Path
from time import perf_counter
import numpy as np

from fullwave import solve
from orchestration.checks.full_wave import bodies
from .ghost_compare import data,misses,reference
from .metrics import report,score


TRIALS = {'fin':1.7,'duct':2.4,'washer':1.8}
HOLD = {'spool':1.95,'skirt':2.15,'channel':1.63}
SIDES = 80
PANELS = 36
THETA = np.linspace(0.,180.,145)
OPTIONS = {
    # Force a general 3-D mesh even on these bodies of revolution.
    'base':dict(algorithm='dense',fin_refine=False),
    'refine':dict(algorithm='dense',fin_refine=True),
    'ring':dict(algorithm='auto'),
    'fine':dict(algorithm='dense',quality='fine',fin_refine=True),
}


def profile(name):
    if name in ('fin','duct'):
        return data(name)[0][0][-1]
    if name=='washer':
        return [(0.,.081),(.036,.081),(.036,.009),(.102,.009),
                (.102,.006),(.036,.006),(.036,-.05),(0.,-.05)]
    if name=='spool':
        return [(0.,.086),(.029,.086),(.029,.055),(.081,.055),(.081,.052),
                (.029,.052),(.029,-.044),(.092,-.044),(.092,-.048),
                (.029,-.048),(.029,-.071),(0.,-.071)]
    if name=='skirt':
        return [(0.,.097),(.039,.046),(.039,.009),(.096,-.021),(.096,-.0235),
                (.039,.003),(.039,-.056),(0.,-.056)]
    if name=='channel':
        # A deep circumferential recess with a thin outer wall.
        return [(0.,.061),(.041,.061),(.041,-.101),(.062,-.101),
                (.062,.092),(.066,.092),(.066,-.108),(0.,-.108)]
    raise ValueError('Unknown test')


def path(name,tag):
    return Path('scratch')/f'rims-{name}-{tag}.npz'


def run(name,method,plan=False):
    freq = {**TRIALS,**HOLD}[name]
    pts = profile(name)
    meta = dict(name=name,ghz=freq,method=method,held=name in HOLD,panels=PANELS,sides=SIDES)
    start = perf_counter()
    try:
        if method=='reference':
            geom = [(2,0,0,0,pts)],{},{}
            prior = reference(name,freq,THETA,PANELS//2,geometry=geom)
            fine = perf_counter()
            f = reference(name,freq,THETA,PANELS,geometry=geom)
            dt = perf_counter()-fine
            np.savez(path(name,method),theta=THETA,field=f,coarse=prior)
            report('rim_ref',start,**meta,fine_seconds=dt,workers=1,
                   misses=misses(prior,f,THETA),**score(prior,f))
            return
        t = bodies.turned(pts,SIDES)[:,:,[0,2,1]]*[1.,-1.,1.]
        opts = dict(threads=4,**OPTIONS[method])
        out = solve(t,[freq],[0.],90.-THETA,options=opts,plan=plan)
        if plan:
            report('plan',start,**meta,options=opts,details=out[0])
            return
        field = out.field[0,:,0,:]
        with np.load(path(name,'reference')) as ref:
            np.testing.assert_array_equal(THETA,ref['theta'])
            y = ref['field']
        np.savez(path(name,method),theta=THETA,field=field)
        s = score(field[:,:2],y)
        i,j = divmod(s['index'],2)
        report('rims',start,**meta,options=opts,details=out.diagnostics[0],
               worst_theta=float(THETA[i]),channel=('VV','HH')[j],leakage_m=float(abs(field[:,2:]).max()),
               misses=misses(field[:,:2],y,THETA),**s)
    except ValueError as exc:
        report('refused',start,**meta,reason=str(exc))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('name',choices=[*TRIALS,*HOLD])
    p.add_argument('method',choices=['reference',*OPTIONS])
    p.add_argument('--plan',action='store_true')
    Path('scratch').mkdir(exist_ok=True)
    run(**vars(p.parse_args()))
