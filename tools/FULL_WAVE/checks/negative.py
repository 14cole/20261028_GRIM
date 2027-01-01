"""Passive sign-changing homogeneous regions. Keep failed trials beside the passes."""
from argparse import ArgumentParser
from contextlib import ExitStack
from time import perf_counter
from unittest.mock import patch

import numpy as np

from fullwave import solve,regions
from fullwave.materials import C0,bulk
from orchestration.checks.full_wave.bodies import ball_mesh
from .equations import transmission
from .metrics import report,score
from .multipoles import Ball,fields
from .sweeps import exact


MEDIA = {
    'electric':(-2.4-.38j,1.),
    'magnetic':(1.,-2.4-.38j),
    'double':(-2.4-.38j,-1.3-.19j),
    'conductor':(0.-3.j,1.),
    'foil':(-5.2-.6j,1.),
    'close':(-1.08-.06j,1.),
    'slow':(-1.01-.002j,1.),
    'zero':(.0-.02j,1.),
    'cancel':(-2.1-.3j,-2.09-.3j),
    'near':(-1.6-.04j,-1.1-.08j),
}


def trial_laws(specs,root,ghz):
    only, = specs
    return {'air':(1.+0j,1.+0j),only:bulk(specs[only],ghz,root)}


def run(name,kind,quality,minimum,public,threads):
    eps,mu = MEDIA[name]
    g = .73
    k = 2.e9*np.pi*g/C0
    a = .1
    az,el = np.arange(0.,360.,7.5),np.array([-38.,0.,11.,58.])
    rows = np.array(np.meshgrid(az,el,indexing='ij')).reshape(2,-1)
    args = dict(materials=dict(target=dict(eps=[eps.real,eps.imag],mu=[mu.real,mu.imag])))
    transmit = None
    check = None
    if kind=='layer':
        args['blocks'] = {'*':dict(minus='pec',plus='air',layers=[dict(material='target',thickness_m=.02)])}
        ref = exact.sphere(.08,[(.1,eps,mu)],g)
        a = .08
    else:
        args['blocks'] = {'*':dict(minus='target',plus='air')}
        balls = [Ball((0.,0.,0.),a,(eps,mu))]
        transmit = [33.,-17.] if kind=='bi' else None
        if kind=='solid':
            ref = a*transmission(np.array([a*k]),eps,mu,'exact')[0][0]
            low = fields(balls,g,*rows[:,:3],degree=12)
            check = float(np.max(abs(low[:,:2]-ref)))
        else:
            ref = fields(balls,g,*rows,degree=13,tx=transmit)
            low = fields(balls,g,*rows,degree=10,tx=transmit)
            check = float(np.max(abs(ref-low)))
    mesh = ball_mesh(a,3)
    options = dict(quality=quality,minimum=minimum,threads=threads,power_check='passive')
    meta = dict(ghz=g,name=name,kind=kind,options=options,model=args,public=public,tx=transmit,
                az=az.tolist(),el=el.tolist(),control_m=check)
    start = perf_counter()
    try:
        with ExitStack() as stack:
            if not public:
                # Replay the original exploratory run with only the scalar
                # passivity check and resolution by the bulk index.
                stack.enter_context(patch.object(regions,'media_at',trial_laws))
                stack.enter_context(patch.object(regions,'surface_modes',lambda *args:None))
            out = solve(mesh,[g],az,el,transmitter=transmit,**args,progress=None,options=options)
    except ValueError as exc:
        return report('refused',start,**meta,reason=str(exc))
    elapsed = perf_counter()-start
    x = out.field.reshape(-1,4)
    co = x if transmit is not None else x[:,:2]
    metrics = score(co,ref)
    leak = None if transmit is not None else float(abs(x[:,2:]).max())
    def pack(a):
        return np.ascontiguousarray(a).view(float).tolist()
    report('sign',start,**meta,details=out.diagnostics[0],elapsed=elapsed,fields=pack(x),
           reference=pack(ref),metrics=metrics,leak_m=leak)


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('name',choices=MEDIA)
    p.add_argument('kind',choices=['solid','bi','layer'],nargs='?',default='solid')
    p.add_argument('--public',action='store_true')
    p.add_argument('--quality',default='survey')
    p.add_argument('--minimum',default=600,type=int)
    p.add_argument('--threads',default=1,type=int)
    run(**vars(p.parse_args()))
