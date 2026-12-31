"""Check coupled conductor and volume fields against two independent series."""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np
from fullwave import solve
from orchestration.checks.full_wave import bodies
from .metrics import report,score
from .sweeps import exact
from .multipoles import Ball,fields


def model(case,ghz,levels,az,el):
    eps,mu = 2.25-.041j,1.16-.015j
    if case=='air':
        eps = mu = 1.
    if case=='dielectric':
        mu = 1.
    offset = np.array([.153,-.083,.021])
    coat = case!='separated'
    m = Ball(tuple(offset+([0.,0.,0.] if coat else [-.087,.018,-.013])),.06 if coat else .055)
    v = Ball(tuple(offset+([0.,0.,0.] if coat else [.068,-.018,.012])),.10 if coat else .067,(eps,mu))
    media = dict(body=dict(eps=eps,mu=mu))
    # Enter a constant diagonal tensor to exercise the same dispatch as
    # actual spatial tensors. Its isotropic limit has independent truth.
    if case=='tensor':
        media['body']['eps'] = dict(diagonal=[eps]*3)
    t = bodies.ball_mesh(1.,levels)
    shape = (np.concatenate([m.radius*t+m.center,v.radius*t+v.center]),
             np.repeat([0,1],len(t)),('metal','outer'))
    blocks = dict(metal=dict(minus='pec',plus='body' if coat else 'air'),
                  outer=dict(minus='body',plus='air'))
    elev = np.full(len(az),el)
    if coat:
        look = bodies.looks_of(az,elev)[0]
        truth = exact.sphere(m.radius,[(v.radius,eps,mu)],ghz)
        truth = truth*np.exp((4j*np.pi*1.e9*ghz/bodies.C0)*(look@offset))[:,None]*np.ones((1,2))
        label = 'concentric'
    else:
        truth = fields([m,v],ghz,az,elev,degree=9)
        label = 'spherical translations'
    return shape,blocks,media,truth,label


def run(case,cells,minimum,ghz,levels,looks,extrapolate,label):
    az = 12.+np.arange(looks)*(180./looks)
    el = 24.
    shape,b,m,truth,control = model(case,ghz,levels,az,el)
    opts = dict(threads=1,minimum=minimum,volume_cells=cells,volume_extrapolate=extrapolate)
    args = dict(name=case,options=opts,ghz=ghz,az=az.tolist(),el=el,levels=levels,control=control,
                label=label)
    start,prev = perf_counter(),process_time()
    try:
        result = solve(shape,[ghz],az,[el],blocks=b,materials=m,options=opts,progress=None)
    except ValueError as e:
        return report('refused',start,**args,reason=str(e))
    value = result.field[:,0,0]
    measured = value[:,:truth.shape[1]]
    args.update(cpu_s=process_time()-prev,solver_s=perf_counter()-start,details=result.diagnostics[0],
                cross_m=float(abs(value[:,2:]).max()),**score(measured,truth))
    err = 20*np.log10(np.maximum(abs(measured),1.e-100)/np.maximum(abs(truth),1.e-100))
    args['misses'] = [dict(az=float(az[i]),pol=('VV','HH','VH','HV')[j],db=float(err[i,j]),
                           truth_m=float(abs(truth[i,j])),weak=bool(abs(truth[i,j])<.01*abs(truth).max()))
                      for i,j in np.argwhere(abs(err)>1.)]
    report('hybrid',start,**args)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('case',choices=['air','dielectric','magnetic','tensor','separated'])
    p.add_argument('--cells',type=int,default=8)
    p.add_argument('--minimum',type=int,default=280)
    p.add_argument('--ghz',type=float,default=.57)
    p.add_argument('--levels',type=int,default=3)
    p.add_argument('--looks',type=int,default=6)
    p.add_argument('--extrapolate',action='store_true')
    p.add_argument('--label',choices=('taps','stationary','matched','phase','exterior','slab','aligned'),
                   default='aligned')
    args = p.parse_args()
    from .hybrid_stages import variant
    with variant(args.label):
        run(**vars(args))
