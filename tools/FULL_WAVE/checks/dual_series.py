"""Low-frequency transmission through the public solver, including shells."""
from argparse import ArgumentParser
from time import perf_counter, process_time

import numpy as np

from fullwave import solve
from fullwave.materials import C0
from .long_wave import R, CENTER, ball_mesh, directions, compare, report, pack
from .tensor_reference import Profile, coefficients, pattern
from .sweeps import exact


MEDIA = dict(solid=(2.25-.08j,1.18-.035j), magnetic=(1.,2.75-.02j),
             weak=(1.0001-.00001j,1.), matched=(1.5-.03j,1.5-.03j),
             strong=(6.4-.09j,1.07-.01j))
LAYERS = dict(shell=[(.1,*MEDIA['solid'])],
              double=[(.09,3.-.06j,1.4-.04j),(.1,*MEDIA['solid'])])
CASES = {**MEDIA,**LAYERS}


def target(kind,x,mono=False):
    az,el,tx = directions(mono)
    k = x/R
    if kind in LAYERS:
        coeff = exact.coefficients(.08,LAYERS[kind],k)
    else:
        e,m = MEDIA[kind]
        coeff = coefficients(Profile((e,0.,0.),(m,0.,0.)),x,degree=8,analytic=True)
    return pattern(coeff,k,np.repeat(az,len(el)),np.tile(el,len(az)),tx)


def setup(kind,x,minimum,mono=False):
    az,el,tx = directions(mono)
    f = x*C0/(R*2.e9*np.pi)
    if kind in LAYERS:
        radius = last = .08
        media = {}
        coat = []
        for i,(r,e,m) in enumerate(LAYERS[kind]):
            name = f'layer{i}'
            media[name] = dict(eps=e,mu=m)
            coat.append(dict(material=name,thickness_m=r-last))
            last = r
        spec = dict(minus='pec',plus='air',layers=coat)
    else:
        radius = R
        e,m = MEDIA[kind]
        media = {'body':dict(eps=e,mu=m)}
        spec = dict(minus='body',plus='air')
    options = dict(threads=1,power_check='passive')
    if minimum:
        options.update(minimum=minimum)
    if x>=.0005:
        options.update(algorithm='loop_tree')
    return dict(mesh=ball_mesh(radius,3)+CENTER,blocks={'*':spec},materials=media,options=options,
                frequencies=[f],azimuths=az,elevations=el,transmitter=tx,progress=None)


def run(kind,x,minimum,mono,plan):
    args = setup(kind,x,minimum,mono)
    y = target(kind,x,mono)
    assert np.isfinite(y).all()
    label = dict(kind=kind,ka=x,minimum=minimum,mono=mono,options=args['options'])
    start, tick = perf_counter(),process_time()
    try:
        out = solve(**args,plan=plan)
    except ValueError as exc:
        report('dual_refused',start,**label,reason=str(exc),cpu_s=process_time()-tick,plan=plan)
        return
    seconds,ticks = perf_counter()-start,process_time()-tick
    if plan:
        report('dual_plan',start,**label,detail=out[0],wall=seconds,cpu_s=ticks)
        return
    x = out.field.reshape(-1,4)
    stats = compare(x,y,mono)
    stats.pop('misses',None)
    report('dual_series',start,**label,wall=seconds,cpu_s=ticks,detail=out.diagnostics[0],
           score=stats,truth=pack(y),values=pack(x))


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=[*CASES,'all'])
    p.add_argument('x',type=float)
    p.add_argument('minimum',type=int,nargs='?',default=180)
    p.add_argument('--mono',action='store_true')
    p.add_argument('--plan',action='store_true')
    args = vars(p.parse_args())
    kind = args.pop('kind')
    for material in (CASES if kind=='all' else (kind,)):
        run(material,**args)
